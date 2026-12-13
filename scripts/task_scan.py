"""Calculate difficulty from eight caller-provided evidence-based scores.

ChatGPT, Codex or a human analyzes the task and supplies the assessment. This
module validates and scores the facts. The host owns actual model selection.
"""
from collections.abc import Mapping
import re

from model_routing import route
from plugin_identity import PRIVATE_ID

DIMENSIONS = {
    "complexity": "task complexity",
    "change_size": "code change size",
    "dependencies": "cross-module dependencies",
    "architecture": "architecture impact",
    "security": "security risk",
    "migration": "data migration risk",
    "uncertainty": "requirements uncertainty",
    "test_coverage": "test coverage required",
}
EFFORTS = frozenset(("low", "medium", "high", "xhigh", "max", "ultra", "persistent"))
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/+-]{0,79}")
SECRET_PATTERN = re.compile(r"(?i)(?:sk-(?:proj-)?[a-z0-9_-]{16,}|gh[pousr]_[a-z0-9]{20,}|"
                            r"github_pat_[a-z0-9_]{16,}|xox[baprs]-[a-z0-9-]{12,}|AKIA[A-Z0-9]{16})")


def model_name(value):
    return isinstance(value, str) and bool(NAME.fullmatch(value)) and not (
        PRIVATE_ID.search(value) or SECRET_PATTERN.search(value)
    )


def scan(profile):
    """Score explicit facts. Each dimension uses an integer from zero to three."""
    if not isinstance(profile, Mapping) or set(profile) != set(DIMENSIONS):
        raise ValueError("Task assessment requires all eight named dimensions")
    invalid = [name for name, value in profile.items() if type(value) is not int or not 0 <= value <= 3]
    if invalid:
        raise ValueError("Task dimension scores must be integers from zero to three")
    score = sum(profile.values())
    critical = any(profile[key] == 3 for key in ("architecture", "security", "migration"))
    if critical or score >= 18:
        level = "CRITICAL"
    elif score >= 10 or max(profile.values()) >= 3 or any(profile[k] >= 2 for k in ("security", "migration")):
        level = "HIGH"
    elif score >= 4 or max(profile.values()) >= 2:
        level = "MEDIUM"
    else:
        level = "LOW"
    return {"difficulty_level": level, "score": score,
            "reasons": [f"{label} ({profile[key]}/3)" for key, label in DIMENSIONS.items() if profile[key]],
            "independent_review_required": level == "CRITICAL"}


def validate_catalog(entries):
    if entries is None:
        return None
    if not isinstance(entries, list):
        raise ValueError("Host catalog must be an array")
    catalog = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise ValueError("Invalid host catalog entry")
        ident, tier, efforts = (entry.get(key) for key in ("id", "tier", "efforts"))
        family = entry.get("family")
        availability = entry.get("available", True)
        if (not model_name(ident) or ident in seen or tier not in ("economical", "general", "strong")
                or not isinstance(efforts, (list, tuple)) or not efforts
                or any(not isinstance(effort, str) or effort not in EFFORTS for effort in efforts)
                or (family is not None and not model_name(family)) or type(availability) is not bool):
            raise ValueError("Invalid or duplicated model in host catalog")
        seen.add(ident)
        if availability:
            catalog.append(dict(id=ident, tier=tier, efforts=tuple(efforts), family=family))
    return catalog


def recommend(profile, catalog, *, progress=None, current_model=None, preferred_model=None):
    """Compute advice only. The caller supplies the current host model inventory."""
    difficulty = scan(profile)
    catalog = validate_catalog(catalog)
    options = {"LOW": "simple", "MEDIUM": "regular", "HIGH": "architecture", "CRITICAL": "critical"}
    decision = route(options[difficulty["difficulty_level"]], catalog, progress=progress,
                     current_model=current_model, preferred_model=preferred_model)
    if decision["recommended_model"] and difficulty["difficulty_level"] == "LOW" and decision["action"] == "recommend":
        chosen = next(e for e in catalog if e["id"] == decision["recommended_model"])
        if "low" in chosen["efforts"]:
            decision["recommended_effort"] = "low"
            decision["basis"] = f"The host offers low effort for {chosen['id']} and task impact is low."
    reviewer = None
    review_status = "UNVERIFIED"
    if difficulty["independent_review_required"] and decision["recommended_model"]:
        primary = next(e for e in catalog if e["id"] == decision["recommended_model"])
        candidates = [e for e in catalog if e["id"] != primary["id"] and e["tier"] == "strong"
                      and ("xhigh" in e["efforts"] or "high" in e["efforts"])]
        candidates.sort(key=lambda e: (not (primary["family"] and e["family"] and primary["family"] != e["family"]),
                                       "xhigh" not in e["efforts"]))
        if candidates:
            review = candidates[0]
            reviewer = dict(model=review["id"], effort="xhigh" if "xhigh" in review["efforts"] else "high",
                            different_family=bool(primary["family"] and review["family"]
                                                  and primary["family"] != review["family"]))
        else:
            review_status = "BLOCKED"
    return decision | difficulty | {"reviewer_recommendation": reviewer, "review_execution": review_status}
