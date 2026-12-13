"""Bounded failover for authorized API adapters. No provider client or host control."""
from dataclasses import dataclass, field
import math
import re
import time

from model_routing import record_outcome, route
from task_scan import model_name, validate_catalog

TRANSIENT = {"timeout", "rate_limit", "provider_unavailable"}
TERMINAL = {"authentication", "invalid_request", "task_error", "adapter_error"}


class DispatchError(Exception):
    """Machine-readable adapter failure. No provider text is needed."""

    def __init__(self, category, retry_after=None):
        if category not in TRANSIENT | TERMINAL:
            raise ValueError("Unknown adapter failure category")
        if retry_after is not None and (
            type(retry_after) not in (int, float) or not math.isfinite(retry_after) or retry_after < 0
        ):
            raise ValueError("Invalid provider retry-after")
        self.category = category
        self.retry_after = retry_after
        super().__init__(category)


@dataclass(frozen=True)
class Deployment:
    id: str
    group: str
    model: str
    invoke: object = field(repr=False)

    def __post_init__(self):
        if not all(model_name(x) for x in (self.id, self.group, self.model)) or not callable(self.invoke):
            raise ValueError("Invalid deployment configuration")


class Dispatcher:
    """Dispatch a deadline-aware adapter with per-deployment circuit state.

    Adapters own transport credentials and must honor the supplied timeout.
    Retries are allowed only when the caller explicitly permits replay.
    """

    def __init__(self, deployments, *, timeout=20, total_timeout=45, max_attempts=4,
                 retries=1, failure_threshold=2, cooldown=30, now=time.monotonic):
        self.routes = {}
        for endpoint in deployments:
            if not isinstance(endpoint, Deployment) or endpoint.id in self.routes:
                raise ValueError("Deployment identifiers must be unique")
            self.routes[endpoint.id] = endpoint
        if any(type(n) is not int or not 0 <= n <= 16 for n in (max_attempts, retries, failure_threshold)):
            raise ValueError("Invalid attempt, retry or breaker limit")
        if not max_attempts or not failure_threshold or any(
            type(n) not in (int, float) or not math.isfinite(n) or not 0 < n <= 600
            for n in (timeout, total_timeout, cooldown)
        ):
            raise ValueError("Invalid timeout or circuit configuration")
        if not callable(now):
            raise ValueError("A monotonic clock is required")
        self.timeout, self.total_timeout = timeout, total_timeout
        self.max_attempts, self.retries = max_attempts, retries
        self.failure_threshold, self.cooldown = failure_threshold, cooldown
        self.now = now
        self._failures = {}
        self._open_until = {}

    def dispatch(self, request, *, primary_group, fallback_groups=(), replay_safe=False):
        """Try approved groups in order. Never invoke a Codex or ChatGPT control."""
        if type(replay_safe) is not bool or not isinstance(fallback_groups, (tuple, list)):
            raise ValueError("Invalid fallback or replay policy")
        order = [primary_group, *fallback_groups]
        if not all(model_name(group) for group in order) or len(set(order)) != len(order):
            raise ValueError("Approved model groups must be unique")
        deadline = self.now() + self.total_timeout
        audit = []
        attempts = 0
        selected = None
        fallback_attempted = False
        fallback_succeeded = False
        def outcome(status, reason, value=None):
            return {"status": status, "reason": reason, "result": value, "attempts": attempts,
                    "deployment": selected.id if selected else None,
                    "fallback_attempted": fallback_attempted,
                    "fallback_succeeded": fallback_succeeded,
                    # Compatibility alias. It reports a successful backup completion.
                    "api_fallback_used": fallback_succeeded,
                    "audit": audit}

        for group in order:
            for deployment in self.routes.values():
                if deployment.group != group:
                    continue
                row = dict(deployment=deployment.id, group=group, model=deployment.model)
                for _ in range(self.retries + 1):
                    started = self.now()
                    remaining = deadline - started
                    if attempts >= self.max_attempts or remaining <= 0:
                        return outcome("FAIL", "attempt_or_deadline_limit")
                    if self._open_until.get(deployment.id, 0) > self.now():
                        audit.append(row | {"event": "circuit_open"})
                        break
                    attempts += 1
                    selected = deployment
                    is_fallback = group != primary_group
                    fallback_attempted |= is_fallback
                    attempt_timeout = min(self.timeout, remaining)
                    attempt_deadline = min(deadline, started + attempt_timeout)
                    try:
                        value = deployment.invoke(request, timeout_s=attempt_timeout)
                    except TimeoutError:
                        category, retry_after = "timeout", None
                    except DispatchError as failure:
                        category, retry_after = failure.category, failure.retry_after
                    except Exception:
                        category, retry_after = "adapter_error", None
                    else:
                        if self.now() >= attempt_deadline:
                            audit.append(row | {"event": "failed", "category": "adapter_deadline_exceeded"})
                            return outcome("FAIL", "adapter_deadline_exceeded")
                        self._failures.pop(deployment.id, None)
                        self._open_until.pop(deployment.id, None)
                        fallback_succeeded = is_fallback
                        audit.append(row | {"event": "completed"})
                        return outcome("PASS", "completed", value)

                    audit.append(row | {"event": "failed", "category": category})
                    if category not in TRANSIENT:
                        return outcome("FAIL", category)
                    failures = self._failures.get(deployment.id, 0) + 1
                    self._failures[deployment.id] = failures
                    if category == "rate_limit" or retry_after or failures >= self.failure_threshold:
                        self._open_until[deployment.id] = self.now() + max(self.cooldown, retry_after or 0)
                        self._failures[deployment.id] = 0
                    if not replay_safe:
                        return outcome("FAIL", "replay_not_authorized")
                    # Avoid additional same-deployment calls after a timeout or explicit provider cooling.
                    if category == "timeout" or self._open_until.get(deployment.id, 0) > self.now():
                        break
        return outcome("FAIL" if attempts else "BLOCKED", "no_available_deployment")


def review_progress(progress, observation, catalog, *, difficulty="complex", current_model=None, approach=None,
                    evidence_before=None, evidence_after=None):
    """Review a diagnosis independently of provider and circuit state."""
    if observation in ("diagnosis", "diagnostic_progress", "fix_succeeded"):
        if not all(isinstance(x, str) and re.fullmatch(r"[0-9a-f]{64}", x)
                   for x in (evidence_before, evidence_after)):
            raise ValueError("Progress requires before and after diagnostic evidence SHA-256")
        if evidence_before == evidence_after:
            observation = "diagnosis_stalled"
        elif observation == "diagnosis":
            observation = "diagnostic_progress"
    state = record_outcome(progress, observation, approach)
    advice = route(difficulty, validate_catalog(catalog), current_model=current_model, progress=state)
    return {"progress": state, "advice": advice, "host_switch_performed": False}
