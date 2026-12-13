"""Select a model from a verified host catalog and carry repair state across contexts."""
import argparse
from collections.abc import Mapping
import json
import sys


ROUTES = {
    "simple": (("economical", "general", "strong"), ("medium", "low")),
    "regular": (("general", "economical", "strong"), ("medium",)),
    "complex": (("general", "strong"), ("high",)),
    "architecture": (("strong",), ("high", "xhigh")),
    "critical": (("strong",), ("high", "xhigh")),
}


def checked_progress(progress):
    if not isinstance(progress, Mapping):
        raise ValueError("progress must be an object")
    state = dict(progress)
    for key in ("failed_fixes", "consecutive_stalls"):
        value = state.get(key, 0)
        if type(value) is not int or value < 0:
            raise ValueError(f"{key} must be a non-negative integer")
        state[key] = value
    exclusions = state.get("excluded_approaches", ())
    if not isinstance(exclusions, (list, tuple)) or any(
        not isinstance(value, str) or not value.strip() for value in exclusions
    ):
        raise ValueError("excluded_approaches must be an array of nonempty strings")
    state["excluded_approaches"] = sorted({value.strip().casefold() for value in exclusions})
    return state


def family_rank(candidate, reference):
    if not reference or not candidate.get("family"):
        return 2
    return int(candidate["family"] == reference)


def record_outcome(progress, outcome, approach=None):
    """Return updated state. Only a diagnosis with evidence resets the stall streak."""
    if outcome not in ("diagnosis_stalled", "diagnostic_progress", "fix_failed", "fix_succeeded"):
        raise ValueError(f"Unknown outcome: {outcome}")
    state = checked_progress(progress)
    state["failed_fixes"] += int(outcome == "fix_failed")
    stalls = state["consecutive_stalls"]
    state["consecutive_stalls"] = stalls + 1 if outcome == "diagnosis_stalled" else (
        0 if outcome in ("diagnostic_progress", "fix_succeeded") else stalls
    )
    excluded = set(state.get("excluded_approaches", ()))
    if outcome == "fix_failed" and approach is not None:
        if not isinstance(approach, str) or not approach.strip():
            raise ValueError("approach must be a nonempty string when supplied")
        excluded.add(approach.strip().casefold())
    state["excluded_approaches"] = sorted(excluded)
    return state


def eligible(catalog, tiers, efforts):
    for tier in tiers:
        for effort in efforts:
            for entry in catalog:
                if entry["tier"] == tier and effort in entry["efforts"]:
                    yield entry, effort


def route(difficulty, catalog, *, current_model=None, progress=None, preferred_model=None,
          can_switch=False, proposed_approach=None):
    """Return a recommendation. The caller is responsible for host selection and evidence."""
    tiers, efforts = ROUTES[difficulty]
    state = checked_progress({} if progress is None else progress)
    failed = state["failed_fixes"]
    result = {
        "status": "PASS", "action": "recommend", "difficulty": difficulty,
        "recommended_model": None, "recommended_effort": None, "backup_model": None,
        "basis": None, "failed_fixes": failed, "family_independence": "UNVERIFIED",
        "upgrade_condition": "Raise effort when complexity requires it; stop and reassess after three failed fixes.",
        "switch_condition": "After two consecutive diagnoses without progress, prefer a capable strong model from a confirmed different family in a fresh context.",
    }
    if failed >= 3:
        return result | {"status": "BLOCKED", "action": "stop",
                         "basis": "Three failed fixes. Review requirements, architecture, dependencies and assumptions."}
    if proposed_approach and proposed_approach.strip().casefold() in state.get("excluded_approaches", ()):
        return result | {"status": "BLOCKED", "action": "reject_repeat",
                         "basis": "The handover already ruled out this approach."}
    if catalog is None:
        return result | {"status": "UNVERIFIED", "action": "verify_catalog",
                         "basis": "Verify available models and effort settings in the host."}

    stalls = state["consecutive_stalls"]
    choices = list(eligible(catalog, tiers, efforts))
    current_family = None
    if stalls >= 2:
        strong = list(eligible(catalog, ("strong",), ("high", "xhigh")))
        alternatives = [choice for choice in strong if choice[0]["id"] != current_model]
        if current_model and alternatives:
            current_family = next((entry.get("family") for entry in catalog if entry["id"] == current_model), None)
            choices = sorted(alternatives, key=lambda choice: family_rank(choice[0], current_family))
            result["action"] = "recommend_switch" if can_switch else "manual_switch"
        else:
            choices = list(eligible(catalog, ("strong",), ("xhigh", "high")))
            result["action"] = "renew_context"
    if not choices:
        return result | {"status": "BLOCKED", "action": "no_eligible_model",
                         "basis": "The verified catalog has no eligible model and effort for this task."}

    preferred = preferred_model if difficulty not in ("simple",) and stalls < 2 else None
    model, effort = next((item for item in choices if item[0]["id"] == preferred), choices[0])
    alternatives = [item[0] for item in choices if item[0]["id"] != model["id"]]
    if stalls < 2:
        alternatives.sort(key=lambda entry: family_rank(entry, model.get("family")))
    if result["action"] in ("recommend_switch", "manual_switch"):
        relationship = family_rank(model, current_family)
        result["family_independence"] = ("PASS", "BLOCKED", "UNVERIFIED")[relationship]
    return result | {
        "recommended_model": model["id"], "recommended_effort": effort,
        "backup_model": alternatives[0]["id"] if alternatives else None,
        "basis": f"Host catalog confirms {effort} for {model['id']} ({model['tier']}); decision is {result['action']}.",
    }


def unique_object(fields):
    result = {}
    for key, value in fields:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        inputs = json.load(sys.stdin, object_pairs_hook=unique_object)
        result = route(**inputs)
    except ValueError as error:
        parser.error(str(error))
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
