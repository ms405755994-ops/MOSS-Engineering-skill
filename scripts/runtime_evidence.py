#!/usr/bin/env python3
"""Verify MOSS claims against independently supplied evidence.

Stdin is untrusted. Only explicit Python callers can supply a live resolver or
actively read a pinned local ZIP. No background discovery or persistent log.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from plugin_identity import (
    CANDIDATE_ID, POLICY, PRIVATE_ID, PUBLIC_IDENTITY, SIMULATION_ID,
    DeploymentBinding, expected_identity, matches,
)

SCHEMA_VERSION = 1
MAX_INPUT_BYTES = 1_048_576
SAFE_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:+-]{0,255}$")
SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
SAFE_VERSION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}$")
SKILL_NAME = "moss-engineering-skill"
PLATFORMS = {"chatgpt": "ChatGPT", "codex": "Codex"}
TOOLS = {"openspec": "OpenSpec", "superpowers": "Superpowers", "gitleaks": "Gitleaks", "semgrep": "Semgrep"}
CREDENTIAL = re.compile(
    r"(?i)(?:gh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{16,}|"
    r"sk-(?:proj-)?[a-z0-9_-]{16,}|xox[baprs]-[a-z0-9-]{12,}|"
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|eyJ[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}|"
    r"\b(?:bearer|basic)\s+|(?:password|token|cookie|api[-_]?key|secret)\s*[=:])"
)


def _safe_path(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    decoded = unquote(value)
    if (not value or len(value) > 512 or CREDENTIAL.search(decoded) or unquote(decoded) != decoded
            or any(unicodedata.category(ch).startswith("C") or unicodedata.category(ch) in {"Zl", "Zp"}
                   or ch in "<>[]" + chr(96)
                   for ch in decoded)
            or "?" in decoded or "#" in decoded):
        return None
    if "://" in decoded:
        try:
            uri = urlsplit(decoded)
            if uri.scheme not in {"file", "skill", "plugin", "sandbox"} or "@" in uri.netloc:
                return None
        except ValueError:
            return None
    return value


def _safe(value: Any, pattern: re.Pattern[str] = SAFE_TOKEN) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not pattern.fullmatch(value) or CREDENTIAL.search(value) or PRIVATE_ID.search(value):
        return None
    return value


def _evidence_ref(record: dict[str, Any]) -> str | None:
    value = _safe(record.get("evidence_ref"))
    if value and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value):
        return value
    return None


def _is_current_observation(record: Any, run_id: str | None, platform: str | None) -> bool:
    return (
        isinstance(record, dict)
        and bool(run_id)
        and record.get("run_id") == run_id
        and ("platform" not in record or record["platform"] == platform)
        and record.get("observed") is True
        and record.get("current_turn") is True
        and _evidence_ref(record) is not None
    )


IDENTITY = dict(PUBLIC_IDENTITY, plugin_id=CANDIDATE_ID)
SKILL_ROOT = f"skills/{SKILL_NAME}"
MAIN = SKILL_ROOT + "/SKILL.md"
SCOPE = ("run_id", "session_id", "turn_id", "platform", "project_id", "task_id")
HASH = re.compile(r"[0-9a-f]{64}")
RELEASE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")


def _encode(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class EvidenceSource:
    """Trusted caller boundary. Never deserialize this object from the input claim.

    The caller supplies current context, catalog and independent event digests.
    fetch must resolve an opaque ID against authorized originals for this turn.
    """
    kind: str
    scope: dict = field(repr=False)
    package: dict = field(repr=False)
    pins: dict = field(repr=False)
    fetch: Callable[[str], bytes | None] = field(repr=False)
    binding: DeploymentBinding | None = field(default=None, repr=False)


def simulation_source(fixture: dict) -> EvidenceSource:
    """Only for labeled replay. A fixture cannot select the live adapter."""
    if not isinstance(fixture, dict) or not isinstance(fixture.get("records"), dict):
        raise ValueError("Invalid fixture")
    records = {key: _encode(row) for key, row in fixture["records"].items()}
    return EvidenceSource("simulation", fixture.get("scope"), fixture.get("package"),
                          {key: _sha(raw) for key, raw in records.items()}, records.get)


def read_candidate(path: Path, expected_sha256: str, current: dict) -> tuple[dict, EvidenceSource]:
    """Explicitly read a pinned local archive. No paths or pins come from stdin."""
    path = Path(path).resolve(strict=True)

    def checked_bytes():
        with path.open("rb") as handle:
            data = handle.read(16 * MAX_INPUT_BYTES + 1)
        if len(data) > 16 * MAX_INPUT_BYTES or _sha(data) != expected_sha256:
            raise ValueError("Candidate integrity check failed")
        return data

    with ZipFile(BytesIO(checked_bytes())) as archive:
        if (len(set(archive.namelist())) != len(archive.namelist())
                or any(info.file_size > MAX_INPUT_BYTES for info in archive.infolist())):
            raise ValueError("Invalid candidate entries")
        manifest = json.loads(archive.read("plugin.json"), object_pairs_hook=_unique_object)
        lock = archive.read(SKILL_ROOT + "/scripts/P2_TOOLCHAIN_LOCK.yaml").decode("utf-8")
        body = archive.read(MAIN)
    version = manifest.get("version") if isinstance(manifest, dict) else None
    front_matter = re.match(r"\A---\r?\nname: moss-engineering-skill\r?\ndescription: ([^\r\n]+)\r?\n---\r?\n",
                            body.decode("utf-8"))
    if (not _safe(version, RELEASE) or version != current.get("moss_version")
            or not isinstance(manifest, dict)
            or set(manifest) != {"$schema", "name", "version", "description"}
            or manifest.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
            or not isinstance(manifest.get("description"), str) or not manifest["description"].strip()
            or manifest.get("name") != SKILL_NAME
            or re.findall(r"(?m)^identity_policy: ([^ \r\n]+)\r?$", lock) != [POLICY]
            or re.search(r"(?m)^\s*private_plugin_id\s*:", lock)
            or not front_matter or not front_matter[1].strip()):
        raise ValueError("Candidate identity or version mismatch")
    scope = current.copy()
    catalog = dict(IDENTITY, origin="candidate", version=version, version_source="plugin.json",
                   root=SKILL_ROOT, files={MAIN: _sha(body)})
    ref = "zip-" + expected_sha256
    event = dict(IDENTITY, origin="candidate", run_id=scope.get("run_id"), role="main", path=MAIN,
                 source="active_resource_read", canonical_path=MAIN, version=version, body_sha256=_sha(body),
                 read_success=True, observed=True, current_turn=True, evidence_ref=ref)
    now = int(time.time())
    record = _encode(dict(source="candidate", scope=scope, kind="resource", event=event,
                          observed_at=now, expires_at=now + 600))

    def fetch(key):
        if key != ref:
            return None
        checked_bytes()
        return record

    claim = dict(schema_version=SCHEMA_VERSION, task_kind="engineering", run=scope.copy(),
                 skill={"resources": [event]})
    return claim, EvidenceSource("candidate", scope, catalog, {ref: _sha(record)}, fetch)


def _resource_matches(item, package):
    canonical = _safe_path(item.get("canonical_path"))
    path = _safe_path(item.get("path"))
    root = _safe_path(package.get("root"))
    if not canonical or not path or not root or not canonical.startswith(SKILL_ROOT + "/"):
        return False
    relative = canonical[len(SKILL_ROOT) + 1:]
    role = item.get("role")
    if role == "main":
        if canonical != MAIN:
            return False
    elif role not in ("reference", "template", "script") or not re.fullmatch(
            role + r"s/[a-zA-Z0-9_.-]+\.[a-zA-Z0-9]+", relative):
        return False
    root, path = root.replace("\\", "/"), path.replace("\\", "/")
    if (path != root + "/" + relative or any(part in (".", "..") for part in path.split("/"))
            or "%" in path or (package["origin"] == "installed" and re.search(r"(?i)\.zip(?:[!/]|$)", path))):
        return False
    if not (root == SKILL_ROOT or root.endswith("/" + SKILL_ROOT)
            or root.startswith(("skill://", "plugin://"))):
        return False
    digest = _safe(item.get("body_sha256"), HASH)
    return bool(digest and package["files"].get(canonical) == digest
                and item.get("origin") == package["origin"]
                and item.get("read_success") is True
                and item.get("source") in ("host_load_event", "active_resource_read")
                and (package["origin"] == "installed" or item["source"] == "active_resource_read"))


class _Verifier:
    """Match each claim to one independent, current, content-bound observation."""

    def __init__(self, run, source):
        self.source = source
        self.run = run.copy()
        self.cited = set()
        self.resolved = set()
        self.rejected = False
        self.version_conflict = False
        self.context = all(run.get(k) for k in SCOPE)
        self.plugin_id = expected_identity(source.kind, source.binding) if isinstance(source, EvidenceSource) else None
        self.bound = bool(self.context and self.plugin_id and isinstance(source, EvidenceSource)
                          and source.kind in (run["platform"], "simulation", "candidate")
                          and source.scope == run)
        self.inventory = {}
        if self.bound:
            # Resolve the complete, scoped manifest. A caller cannot hide a
            # conflicting observation by omitting its ID from the claim.
            try:
                for ref, pin in source.pins.items():
                    if _evidence_ref({"evidence_ref": ref}) != ref or not ref:
                        raise ValueError("Invalid reference")
                    raw = source.fetch(ref)
                    if not isinstance(raw, bytes) or len(raw) > MAX_INPUT_BYTES or _sha(raw) != pin:
                        raise ValueError("Unavailable or changed record")
                    row = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
                    if not isinstance(row, dict) or not isinstance(row.get("kind"), str):
                        raise ValueError("Invalid record")
                    self.inventory[ref] = row
            except Exception:
                # Resolver diagnostics may contain private data.
                self.bound = False
                self.rejected = True
                self.inventory.clear()
        package = source.package if self.bound else None
        self.package = None
        if matches(package, self.plugin_id):
            version = _safe(package.get("version"), RELEASE)
            self.version_conflict = not version or version != run.get("moss_version")
            if (not self.version_conflict and package.get("version_source") in ("plugin.json", "host_registry")
                    and package.get("origin") == ("candidate" if source.kind == "candidate" else "installed")
                    and isinstance(package.get("files"), dict) and _safe(package["files"].get(MAIN), HASH)):
                self.package = package

    def _match(self, kind, event, ref):
        source = self.source
        row = self.inventory.get(ref)
        if not row or not self.bound:
            return False
        start, end = row.get("observed_at"), row.get("expires_at")
        if (type(start) is not int or type(end) is not int or not start <= time.time() < end
                or row.get("scope") != self.run or row.get("source") != source.kind
                or row.get("kind") != kind or _encode(row.get("event")) != _encode(event)
                or not _is_current_observation(event, self.run["run_id"], self.run["platform"])
                or any(event[k] != self.run.get(k) for k in (*SCOPE, "worktree", "head", "fingerprint")
                       if k in event)):
            return False
        if source.kind == "candidate" and kind != "resource":
            return False
        if not self.package:
            return False
        if kind in ("model", "model_switch", "api_dispatch"):
            expected = dict(PUBLIC_IDENTITY, plugin_id=self.plugin_id, version=self.package["version"],
                            origin=self.package["origin"])
            if any(event[key] != value for key, value in expected.items() if key in event):
                return False
        if kind in ("resource", "invocation", "negative", "rule"):
            if not matches(event, self.plugin_id):
                return False
            if event.get("version") != self.package["version"]:
                self.version_conflict = True
                return False
            if event.get("origin") != self.package["origin"]:
                return False
            if kind == "resource":
                return _resource_matches(event, self.package)
            if kind == "negative":
                return event.get("source") == "host_event" and event.get("event_type") == "skill_not_loaded"
        return True

    def verify(self, kind, event):
        if not isinstance(event, dict):
            return None
        ref = _evidence_ref(event)
        if ref:
            self.cited.add(ref)
        try:
            if ref and ref == event["evidence_ref"] and self._match(kind, event, ref):
                self.resolved.add(ref)
                return event
        except Exception:
            # Adapters may fail or contain private diagnostics. Never echo these.
            pass
        self.rejected = True
        return None

    def filter(self, payload):
        skill = payload.get("skill")
        skill = skill if isinstance(skill, dict) else {}
        resources = skill.get("resources")
        rules = payload.get("rule_application")
        invocation = self.verify("invocation", payload.get("invocation"))
        negative = self.verify("negative", skill.get("negative_evidence"))
        reads = [self.verify("resource", item) for item in resources] if isinstance(resources, list) else []
        actions = [self.verify("rule", item) for item in rules] if isinstance(rules, list) else []
        model = self.verify("model", payload.get("model_observation"))
        switch = self.verify("model_switch", payload.get("model_switch"))
        api_dispatch = self.verify("api_dispatch", payload.get("api_dispatch"))
        tools = []
        for item in payload["tools"] if isinstance(payload.get("tools"), list) else []:
            if not isinstance(item, dict):
                continue
            tool = item.copy()
            required = int(item.get("required") is True)
            for key in ("availability_evidence", "version_probe", "execution",
                        "no_execution_evidence", "blocked_evidence"):
                tool[key] = self.verify(f"tool/{item.get('name')}/{key}/{required}", item.get(key))
            tools.append(tool)
        pending = {row["kind"] for ref, row in self.inventory.items() if ref not in self.resolved}
        if pending:
            self.rejected = True
            if "invocation" in pending:
                invocation = None
            if pending.intersection(("resource", "negative")):
                reads, negative = [], None
            if "rule" in pending:
                actions = []
            if pending.intersection(("model", "model_switch")):
                model, switch = None, None
            if "api_dispatch" in pending:
                api_dispatch = None
            for index, tool in enumerate(tools):
                if any(kind.startswith(f"tool/{tool.get('name')}/") for kind in pending):
                    tools[index] = {"name": tool.get("name")}
        if self.version_conflict:
            reads, negative, invocation = [], None, None
            model, switch, api_dispatch = None, None, None
        return {"invocation": invocation, "skill": {"resources": reads, "negative_evidence": negative},
                "rule_application": actions, "tools": tools, "model": model, "model_switch": switch,
                "api_dispatch": api_dispatch}


def _normalize_invocation(record: Any, run_id: str | None, platform: str | None) -> dict[str, Any]:
    if (not _is_current_observation(record, run_id, platform)
            or record.get("skill_name", SKILL_NAME) != SKILL_NAME):
        return {"status": "UNVERIFIED", "evidence_ref": None}

    mode = record.get("mode")
    source = record.get("source")
    event_type = record.get("event_type")
    status = "UNVERIFIED"

    if (
        mode == "auto"
        and source == "host_event"
        and event_type == "skill_auto_selected"
    ):
        status = "AUTO"
    elif (
        mode == "explicit"
        and isinstance(source, str)
        and source in {"host_selection", "host_event", "host_parsed_reference"}
        and isinstance(event_type, str)
        and event_type in {"skill_explicitly_selected", "skill_reference_parsed"}
    ):
        status = "EXPLICIT"

    return {
        "status": status,
        "evidence_ref": _evidence_ref(record) if status != "UNVERIFIED" else None,
        "source": source if status != "UNVERIFIED" else None,
        "event_type": event_type if status != "UNVERIFIED" else None,
    }


def _normalize_skill(
    record: Any, run_id: str | None, expected_version: str | None, platform: str | None
) -> dict[str, Any]:
    if not isinstance(record, dict):
        return {"status": "UNVERIFIED", "resources": []}

    resources_out: list[dict[str, Any]] = []
    main_loaded = False
    for resource in record.get("resources", []) if isinstance(record.get("resources", []), list) else []:
        if not isinstance(resource, dict):
            continue
        if resource.get("read_success") is not True or not _is_current_observation(resource, run_id, platform):
            continue
        path = _safe_path(resource.get("path"))
        source = resource.get("source")
        role = resource.get("role")
        evidence_ref = _evidence_ref(resource)
        version = _safe(resource.get("version"), SAFE_VERSION)
        if expected_version and version and version != expected_version:
            continue
        if not path or not isinstance(source, str) or source not in {"host_load_event", "active_resource_read"} or not evidence_ref:
            continue
        if not isinstance(role, str) or role not in {"main", "reference", "template", "script", "other"}:
            continue
        if role == "main" and resource.get("canonical_path") != MAIN:
            continue
        item = {
            "canonical_path": PRIVATE_ID.sub("[private-plugin]", resource["canonical_path"]),
            "origin": resource["origin"],
            "body_sha256": resource["body_sha256"],
            "role": role,
            "path": PRIVATE_ID.sub("[private-plugin]", path),
            "source": source,
            "version": version,
            "evidence_ref": evidence_ref,
        }
        resources_out.append(item)
        if role == "main":
            main_loaded = True

    negative = record.get("negative_evidence")
    not_loaded = (
        _is_current_observation(negative, run_id, platform)
        and negative.get("skill_name", SKILL_NAME) == SKILL_NAME
        and negative.get("event_type") == "skill_not_loaded"
    )

    if main_loaded and not_loaded:
        status = "UNVERIFIED"
    elif main_loaded:
        status = "LOADED"
    elif not_loaded:
        status = "NOT LOADED"
    else:
        status = "UNVERIFIED"

    output = {"status": status, "resources": resources_out}
    if not_loaded:
        output["negative_evidence_ref"] = _evidence_ref(negative)
    if main_loaded and not_loaded:
        output["note"] = "本轮正文读取与宿主未加载记录冲突，需核对来源"
    return output


def _normalize_rule_application(
    record: Any, run_id: str | None, skill_loaded: bool, platform: str | None
) -> dict[str, Any]:
    if not skill_loaded:
        return {
            "status": "UNVERIFIED",
            "items": [],
            "note": "主 Skill 未能在本轮确认加载，不能归因于 MOSS",
        }
    items_out: list[dict[str, str]] = []
    items = record if isinstance(record, list) else []
    for item in items:
        if not _is_current_observation(item, run_id, platform):
            continue
        rule_id = _safe(item.get("rule_id"), SAFE_NAME)
        action_id = _safe(item.get("action_id"), SAFE_NAME)
        evidence_ref = _evidence_ref(item)
        if not rule_id or not action_id or not evidence_ref:
            continue
        items_out.append({
            "rule_id": rule_id,
            "action_id": action_id,
            "evidence_ref": evidence_ref,
        })
    if items_out:
        return {"status": "APPLIED", "items": items_out}
    return {
        "status": "UNVERIFIED",
        "items": [],
        "note": "本轮仅阅读或缺少应用证据",
    }


def _normalize_tool(record: Any, run_id: str | None, platform: str | None) -> dict[str, Any] | None:
    if not isinstance(record, dict):
        return None
    name = _safe(record.get("name"), SAFE_NAME)
    if not name or name.lower() not in TOOLS:
        return None
    name = name.lower()

    result: dict[str, Any] = {"name": name}
    availability = record.get("availability")
    required = record.get("required") is True

    version_probe = record.get("version_probe")
    if _is_current_observation(version_probe, run_id, platform):
        version = _safe(version_probe.get("version"), SAFE_VERSION)
        if version:
            result["version"] = version
            result["version_evidence_ref"] = _evidence_ref(version_probe)

    availability_record = record.get("availability_evidence")
    availability_evidence = _is_current_observation(availability_record, run_id, platform)
    if availability_evidence and (availability_record.get("availability") != availability
                                  or availability not in ("missing", "available")):
        return {"name": name, "state": "UNVERIFIED"}
    if availability_evidence:
        result["availability_evidence_ref"] = _evidence_ref(availability_record)
    no_execution = record.get("no_execution_evidence")
    no_execution_confirmed = (
        _is_current_observation(no_execution, run_id, platform)
        and no_execution.get("event_type") == "no_task_execution"
    )

    blocked = record.get("blocked_evidence")
    blocked_reason = (
        _safe(blocked.get("reason_id"), SAFE_NAME)
        if required and _is_current_observation(blocked, run_id, platform)
        and blocked.get("event_type") == "prerequisite_blocked"
        else None
    )

    execution = record.get("execution")
    action = _safe(execution.get("action"), SAFE_NAME) if isinstance(execution, dict) else None
    execution_observed = (
        _is_current_observation(execution, run_id, platform)
        and action and action.lower().replace("-", "_").strip("_") not in {
            "version", "version_probe", "version_check", "install", "installation", "discover",
            "discovery", "cache_check", "availability", "probe",
        }
    )
    if execution_observed and (no_execution_confirmed or blocked_reason
                               or (availability_evidence and availability == "missing")):
        result["state"] = "UNVERIFIED"
        return result
    if execution_observed:
        result["state"] = "TOOL EXECUTED"
        result["action"] = action
        execution_result = execution.get("result")
        if execution_result == "pass":
            result["result"] = "PASS"
        elif execution_result == "fail":
            result["result"] = "FAIL"
        else:
            result["result"] = "UNVERIFIED"
        exit_code = execution.get("exit_code")
        if isinstance(exit_code, int) and not isinstance(exit_code, bool):
            result["exit_code"] = exit_code
            if exit_code != 0 and result["result"] == "PASS":
                result["result"] = "UNVERIFIED"
        result["evidence_ref"] = _evidence_ref(execution)
        return result

    if isinstance(execution, dict) and execution.get("observed") is True:
        result["state"] = "UNVERIFIED"
        return result

    if blocked_reason:
        result["state"] = "BLOCKED"
        result["reason_id"] = blocked_reason
        result["evidence_ref"] = _evidence_ref(blocked)
    elif availability_evidence and required and availability == "missing":
        result["state"] = "BLOCKED"
        result["evidence_ref"] = _evidence_ref(availability_record)
    elif availability_evidence and availability == "available" and no_execution_confirmed:
        result["state"] = "AVAILABLE · NOT EXECUTED"
        result["evidence_ref"] = _evidence_ref(no_execution)
    else:
        result["state"] = "UNVERIFIED"
    return result


def _model_panel(verified, task_profile, catalog, progress, trusted_host):
    from task_scan import EFFORTS, model_name, recommend

    observation = verified["model"] if trusted_host else None
    current = None
    effort = None
    if (observation and observation.get("source") == "host_event"
            and observation.get("event_type") == "host_model_observed"):
        model = _safe(observation.get("model_id"))
        if model_name(model):
            current = model
            value = observation.get("effort")
            effort = value if isinstance(value, str) and value in EFFORTS else None
    choice = recommend(task_profile, catalog, progress=progress, current_model=current) if task_profile is not None else {}
    switch = verified["model_switch"] if trusted_host else None
    panel = {
        "difficulty": choice.get("difficulty_level", "UNVERIFIED"),
        "recommended_model": choice.get("recommended_model"),
        "recommended_effort": choice.get("recommended_effort"),
        "actual_model": None,
        "actual_effort": None,
        "fallback_attempted": None,
        "fallback_succeeded": None,
        "switch_status": ("RECOMMENDED" if choice.get("action") in
                          ("manual_switch", "recommend_switch") else "UNVERIFIED"),
    }
    if current:
        panel.update(actual_model=current, actual_effort=effort, model_evidence_ref=_evidence_ref(observation))
    if switch and switch.get("source") == "host_event":
        event_type = switch.get("event_type")
        if event_type == "host_model_switch" and switch.get("next_model_id") == panel["actual_model"]:
            previous = _safe(switch.get("previous_model_id"))
            if model_name(previous) and panel["actual_model"] and previous != panel["actual_model"]:
                panel.update(switch_status="SWITCHED", switch_evidence_ref=_evidence_ref(switch))
        elif (event_type == "host_model_unchanged" and panel["actual_model"]
              and switch.get("model_id") == panel["actual_model"]):
            panel.update(switch_status="NOT_OCCURRED", switch_evidence_ref=_evidence_ref(switch))
    dispatch = verified["api_dispatch"] if trusted_host else None
    if (dispatch and dispatch.get("source") == "api_adapter"
            and dispatch.get("event_type") == "api_dispatch_outcome"):
        attempted, succeeded = (dispatch.get("fallback_attempted"), dispatch.get("fallback_succeeded"))
        if type(attempted) is bool and type(succeeded) is bool and (attempted or not succeeded):
            panel.update(fallback_attempted=attempted, fallback_succeeded=succeeded,
                         fallback_evidence_ref=_evidence_ref(dispatch))
    return panel


def normalize(payload: Any, *, source: EvidenceSource | None = None,
              task_profile: dict | None = None, catalog: list | None = None,
              progress: dict | None = None) -> dict[str, Any]:
    schema_version = payload.get("schema_version") if isinstance(payload, dict) else None
    if (
        not isinstance(payload, dict)
        or isinstance(schema_version, bool)
        or not isinstance(schema_version, int)
        or schema_version != SCHEMA_VERSION
    ):
        raise ValueError("Unsupported or invalid evidence schema.")

    if "task_kind" in payload and payload["task_kind"] != "engineering":
        return {
            "schema_version": SCHEMA_VERSION, "run": {},
            "invocation": {"status": "UNVERIFIED", "evidence_ref": None},
            "skill": {"status": "UNVERIFIED", "resources": []},
            "rule_application": {"status": "UNVERIFIED", "items": []},
            "tools": [], "evidence_state": "UNVERIFIED", "evidence_refs": [],
            "summary": None, "panel": None, "panel_digest": None,
        }

    run_in = payload.get("run") if isinstance(payload.get("run"), dict) else {}
    run: dict[str, Any] = {}
    for key in (*SCOPE, "moss_version", "worktree", "head", "fingerprint"):
        value = run_in.get(key)
        safe = _safe_path(value) if key == "worktree" else _safe(value, SAFE_VERSION if key == "moss_version" else SAFE_TOKEN)
        if safe and not PRIVATE_ID.search(unquote(safe)):
            run[key] = safe
        elif key == "head" and key in run_in and value is None:
            run[key] = None

    if run.get("platform") not in {"chatgpt", "codex"}:
        run.pop("platform", None)

    verifier = _Verifier(run, source)
    verified = verifier.filter(payload)
    if not verifier.package or verifier.version_conflict:
        run.pop("moss_version", None)
    current_run_id = run.get("run_id")
    platform = run.get("platform")
    invocation = _normalize_invocation(verified["invocation"], current_run_id, platform)
    skill = _normalize_skill(verified["skill"], current_run_id, run.get("moss_version"), platform)
    if verifier.version_conflict:
        skill["note"] = "版本缺失或冲突，无法核实来源"
    rules = _normalize_rule_application(
        verified["rule_application"], current_run_id, skill.get("status") == "LOADED", platform
    )

    tools_by_name: dict[str, dict[str, Any]] = {}
    tools_in = verified["tools"]
    for tool in tools_in:
        normalized = _normalize_tool(tool, current_run_id, platform)
        if normalized:
            name = normalized["name"]
            previous = tools_by_name.get(name)
            tools_by_name[name] = normalized if previous is None or previous == normalized else {
                "name": name, "state": "UNVERIFIED",
            }
    tools_out = [tools_by_name[name] for name in TOOLS if name in tools_by_name]

    refs: set[str] = set()
    if invocation.get("evidence_ref"):
        refs.add(invocation["evidence_ref"])
    for resource in skill["resources"]:
        refs.add(resource["evidence_ref"])
    if skill.get("negative_evidence_ref"):
        refs.add(skill["negative_evidence_ref"])
    for item in rules["items"]:
        refs.add(item["evidence_ref"])
    for tool in tools_out:
        for key in ("evidence_ref", "version_evidence_ref", "availability_evidence_ref"):
            if tool.get(key):
                refs.add(tool[key])

    model_panel = _model_panel(verified, task_profile, catalog, progress,
                               verifier.bound and source.kind in PLATFORMS)
    for key in ("model_evidence_ref", "switch_evidence_ref", "fallback_evidence_ref"):
        if model_panel.get(key):
            refs.add(model_panel[key])
    simulation = isinstance(source, EvidenceSource) and source.kind == "simulation"
    evidence_state = "REFERENCED" if verifier.cited else "UNVERIFIED"
    if not all(run.get(k) for k in ("run_id", "project_id", "task_id", "platform")):
        evidence_state = "UNVERIFIED"
    elif source is not None and not verifier.context:
        evidence_state = "UNVERIFIED"
    elif (refs and not simulation and verifier.bound and not verifier.rejected
          and not verifier.version_conflict and verifier.resolved == verifier.cited
          and refs == verifier.resolved and not skill.get("note")):
        evidence_state = "TRACEABLE"

    version_label = "v" + run["moss_version"] if run.get("moss_version") else "UNVERIFIED"
    summary = (
        f"MOSS-Engineering-skill | {version_label} · {invocation['status']} · "
        f"Skill {skill['status']} · Rules {rules['status']}"
    )

    if verifier.bound and source.kind == "candidate":
        summary = "【本地候选 ZIP · 主动读取】" + summary
    report = {
        "schema_version": SCHEMA_VERSION,
        "run": run,
        "invocation": invocation,
        "skill": skill,
        "rule_application": rules,
        "model_routing": model_panel,
        "tools": tools_out,
        "evidence_state": evidence_state,
        "evidence_refs": sorted(refs),
        "unresolved_refs": sorted(_sha(ref.encode()) for ref in verifier.cited - verifier.resolved),
        "evidence_source": source.kind if verifier.bound else "UNVERIFIED",
        "simulation": simulation,
        "summary": ("【模拟】" if simulation else "") + summary,
    }
    if payload.get("task_kind") != "engineering":
        return report | {"panel": None, "panel_digest": None}
    phase = payload.get("phase", "start")
    digest = _panel_digest(report)
    previous = payload.get("previous_panel")
    unchanged = (
        phase == "update" and current_run_id and isinstance(previous, dict)
        and previous.get("run_id") == current_run_id and previous.get("digest") == digest
    )
    panel = None if unchanged else render_panel(report, full=phase == "end")
    return report | {"panel": panel, "panel_digest": digest}


def _panel_digest(report: dict[str, Any]) -> str:
    def projection(value: Any) -> Any:
        if isinstance(value, dict):
            return {key: projection(item) for key, item in value.items()
                    if not key.endswith(("_ref", "_refs")) and key != "summary"}
        if isinstance(value, list):
            return sorted({json.dumps(projection(item), sort_keys=True, ensure_ascii=False)
                           for item in value})
        return value

    data = json.dumps(projection(report), sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def render_panel(report: dict[str, Any], *, full: bool) -> str:
    run, skill, invocation, rules = (report[key] for key in ("run", "skill", "invocation", "rule_application"))
    unknown = "UNVERIFIED"
    platform = PLATFORMS.get(run.get("platform"), unknown)
    title = "MOSS-Engineering-skill 运行状态 | v0.1.5"
    if report.get("simulation"):
        title += "【模拟，非宿主验收】"
    suffix = "（结束证据）" if full else ""
    title = f"**{title}{suffix}**" if platform == "ChatGPT" else title + suffix
    source = {"host_load_event": "宿主提供正文", "active_resource_read": "主动读取"}
    main = [item for item in skill["resources"] if item["role"] == "main"]
    main_source = "、".join(dict.fromkeys(source[item["source"]] for item in main))
    if any(item["origin"] == "candidate" for item in main):
        main_source += " · 本地候选 ZIP"
    lines = [title, "", f"- 宿主平台：{platform}", f"- 实际版本：{run.get('moss_version', unknown)}",
             f"- 调用方式：{invocation['status']}",
             f"- 主 Skill：{skill['status']}" + (f"（{main_source}）" if main_source else ""),
             f"- 工程规则：{rules['status']}"]
    routing = report["model_routing"]

    def model_label(name, effort):
        return (name or unknown) + (f" · {effort}" if effort else "")

    switch_labels = {"SWITCHED": "实际切换", "RECOMMENDED": "建议切换", "NOT_OCCURRED": "未发生"}
    lines.extend([f"- 任务难度：{routing['difficulty']}",
                  "- 推荐模型：" + model_label(routing["recommended_model"], routing["recommended_effort"]),
                  "- 实际模型：" + model_label(routing["actual_model"], routing["actual_effort"]),
                  "- 模型切换：" + switch_labels.get(routing["switch_status"], unknown)])
    fallback_labels = {True: "是", False: "否"}
    lines.extend(["- API 备用调用已尝试：" + fallback_labels.get(routing["fallback_attempted"], unknown),
                  "- API 备用调用成功：" + fallback_labels.get(routing["fallback_succeeded"], unknown)])
    if full:
        for field, name in (("model_evidence_ref", "实际模型证据"), ("switch_evidence_ref", "切换证据"),
                            ("fallback_evidence_ref", "API 备用调用证据")):
            if field in routing:
                lines.append(f"- {name}：{routing[field]}")
    if skill.get("note"):
        lines.append(f"- 加载说明：{skill['note']}")
    if rules.get("note"):
        lines.append(f"- 规则说明：{rules['note']}")
    lines.append("- 本轮读取资料")
    if not skill["resources"]:
        lines.append(f"  - {unknown}")
    for item in skill["resources"]:
        details = f" · {item['source']} · {item['version'] or unknown} · {item['evidence_ref']}" if full else ""
        lines.append(f"  - {item['path']}{details}")
    lines.append("- 本轮规则应用")
    if not rules["items"]:
        lines.append(f"  - {unknown}")
    for item in rules["items"]:
        details = f" · {item['evidence_ref']}" if full else ""
        lines.append(f"  - {item['rule_id']} → {item['action_id']}{details}")

    lines.append("- 上游工具")
    tools = {tool["name"]: tool for tool in report["tools"]}
    for name, label in TOOLS.items():
        tool = tools.get(name, {})
        state = tool.get("state", unknown)
        if state == "TOOL EXECUTED":
            state += " · " + tool["result"]
        if "exit_code" in tool:
            state += f" · 退出码 {tool['exit_code']}"
        lines.append(f"  - {label}：{state}")
        if full and tool.get("reason_id"):
            lines.append(f"    - 阻断原因：{tool['reason_id']}")
        if full and tool.get("action"):
            lines.append(f"    - 本轮操作：{tool['action']} · {tool['evidence_ref']}")
        elif full and tool.get("evidence_ref"):
            lines.append(f"    - 状态证据：{tool['evidence_ref']}")
        if full and tool.get("version"):
            lines.append(f"    - 版本探测：{tool['version']} · {tool['version_evidence_ref']}")

    lines.append(f"- 证据状态：{report['evidence_state']}")
    if full:
        if invocation.get("evidence_ref"):
            lines.append(f"- 调用证据：{invocation['source']} / {invocation['event_type']} · {invocation['evidence_ref']}")
        if skill.get("negative_evidence_ref"):
            lines.append(f"- 宿主未加载记录：{skill['negative_evidence_ref']}")
        if report["unresolved_refs"]:
            lines.append(f"- 待核引用数量：{len(report['unresolved_refs'])}")
        for key, label in (("run_id", "运行 ID"), ("session_id", "会话 ID"), ("turn_id", "轮次 ID"),
                           ("project_id", "项目 ID"), ("task_id", "任务 ID"),
                           ("worktree", "工作树"), ("head", "Git HEAD"), ("fingerprint", "源码指纹")):
            value = "null（尚无提交）" if key == "head" and key in run and run[key] is None else run.get(key, unknown)
            lines.append(f"- {label}：{value}")
    return "\n".join(lines)


def _unique_object(fields: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in fields:
        if key in result:
            raise ValueError("Duplicate runtime evidence key.")
        result[key] = value
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", action="store_true", help="emit only the current text panel")
    parser.add_argument("--simulation", action="store_true", help="replay a labeled synthetic fixture only")
    args = parser.parse_args()
    raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        print("Input exceeds the maximum supported size.", file=sys.stderr)
        return 2
    try:
        payload = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
        if args.simulation:
            if not isinstance(payload, dict):
                raise ValueError("Invalid replay")
            output = normalize(payload.get("claim"), source=simulation_source(payload.get("fixture")))
        else:
            output = normalize(payload)
    except (ValueError, RecursionError, TypeError):
        print("Invalid runtime evidence input.", file=sys.stderr)
        return 2
    text = output["panel"] if args.panel else json.dumps(output, ensure_ascii=False, sort_keys=True)
    if text is not None:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
