"""Validate operator-reviewed benchmark records and compare matched trials."""

from collections import defaultdict
from datetime import date
import hashlib
import json
import re

from health import BASELINE, MONITOR


ARMS = ("chatgpt-codex", "claude-code")
LAYERS = {"model", "harness", "skills", "engineering-tools", "end-to-end"}
QUALITY = ("correctness", "evidence", "maintainability", "governance")
SHA256 = r"[0-9a-f]{64}"
LABEL = r"[A-Za-z0-9][A-Za-z0-9._+:/-]{0,95}"
RESULTS = MONITOR / "benchmark-results"
REPOSITORY = "ms405755994-ops/MOSS-Engineering-skill"


def exact(value, keys):
    return isinstance(value, dict) and set(value) == set(keys.split())


def matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def count(value, minimum=0, maximum=1_000_000_000):
    return type(value) is int and minimum <= value <= maximum


def load_json(path):
    if path.is_symlink() or path.stat().st_size > 128_000:
        raise ValueError("Unsupported benchmark file.")
    return json.loads(path.read_bytes())


def task_catalog():
    manifest = MONITOR / "benchmark-tasks.json"
    catalog = load_json(manifest)
    canonical = manifest.read_text(encoding="utf-8").encode("utf-8")
    return catalog, hashlib.sha256(canonical).hexdigest()


def valid_models(models):
    return (isinstance(models, dict) and 1 <= len(models) <= 5 and
            all(matches(slot, LABEL) and matches(name, LABEL) for slot, name in models.items()))


def validate(record, tasks, spec):
    if not exact(record, "schema day trial task spec_sha256 repository commit layer arm "
                         "authorization harness models profile_sha256 permissions acceptance budget "
                         "elapsed_ms billed_microusd interventions checks quality evidence"):
        raise ValueError("Unexpected benchmark fields.")
    if (type(record["schema"]) is not int or record["schema"] != 1
            or not matches(record["day"], r"\d{4}-\d\d-\d\d")
            or not count(record["trial"], 1, 1000)
            or record["task"] not in tasks or record["spec_sha256"] != spec
            or record["repository"] != REPOSITORY or record["commit"] != BASELINE
            or record["layer"] not in LAYERS or record["arm"] not in ARMS
            or not matches(record["authorization"], LABEL) or not matches(record["harness"], LABEL)
            or not valid_models(record["models"]) or not matches(record["profile_sha256"], SHA256)
            or not matches(record["acceptance"], SHA256)):
        raise ValueError("Invalid benchmark identity, authorization or configuration.")
    date.fromisoformat(record["day"])
    task = tasks[record["task"]]
    if record["permissions"] != task["permissions"] or record["layer"] not in task["layers"]:
        raise ValueError("Trial does not match the task profile.")
    budget = record["budget"]
    if (not exact(budget, "time_ms cost_microusd")
            or not count(budget["time_ms"], 1, 86_400_000)
            or not count(budget["cost_microusd"], 1)
            or not count(record["elapsed_ms"], 1, 86_400_000)
            or not count(record["billed_microusd"])
            or not count(record["interventions"], 0, 1000)):
        raise ValueError("Invalid benchmark budget or measurements.")
    checks = record["checks"]
    if not exact(checks, " ".join(task["checks"])) or any(state not in ("PASS", "FAIL") for state in checks.values()):
        raise ValueError("Benchmark acceptance was not recorded for every check.")
    quality = record["quality"]
    if not exact(quality, " ".join(QUALITY)) or any(not count(score, 0, 5) for score in quality.values()):
        raise ValueError("Benchmark quality rubric is incomplete.")
    evidence = record["evidence"]
    if (not exact(evidence, "receipt_sha256 acceptance_sha256 review_sha256")
            or any(not matches(digest, SHA256) for digest in evidence.values())
            or len(set(evidence.values())) != 3):
        raise ValueError("Three independent evidence digests are required.")
    record["quality_100"] = sum(quality.values()) * 5
    record["within_budget"] = (record["elapsed_ms"] <= budget["time_ms"]
                               and record["billed_microusd"] <= budget["cost_microusd"])
    record["status"] = "PASS" if record["within_budget"] and all(s == "PASS" for s in checks.values()) else "FAIL"
    return record


def pairing_key(record):
    return (record["day"][:7], record["task"], record["trial"], record["layer"], record["commit"],
            record["spec_sha256"], record["permissions"], record["acceptance"],
            record["budget"]["time_ms"], record["budget"]["cost_microusd"])


def execution_profile(record):
    return (record["harness"], tuple(sorted(record["models"].items())), record["profile_sha256"])


def collect(periods, directory=RESULTS):
    catalog, spec = task_catalog()
    tasks = {task["id"]: task for task in catalog["tasks"]}
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Unsupported benchmark results directory.")
    records = []
    invalid = 0
    for path in sorted(directory.glob("*.json")):
        try:
            record = validate(load_json(path), tasks, spec)
        except (OSError, TypeError, KeyError, ValueError):
            invalid += 1
            continue
        if record["day"][:7] in periods:
            records.append(record)

    groups = defaultdict(lambda: defaultdict(list))
    for record in records:
        groups[pairing_key(record)][record["arm"]].append(record)

    comparisons = {}
    # One registration per period/task/trial/layer/arm. A budget or criteria
    # mismatch becomes unpaired rather than an advantage for either product.
    registrations = defaultdict(int)
    for record in records:
        registrations[(*pairing_key(record)[:4], record["arm"])] += 1
    duplicate = {key[:4] for key, n in registrations.items() if n > 1}
    for key, group in groups.items():
        if key[:4] in duplicate or not all(len(group[arm]) == 1 for arm in ARMS):
            continue
        cohort_key = (key[1], key[3], key[7:], tuple(execution_profile(group[arm][0]) for arm in ARMS))
        comparison = comparisons.setdefault(cohort_key, {arm: [] for arm in ARMS})
        for arm in ARMS:
            comparison[arm].append(group[arm][0])

    cohorts = []
    for (task, layer, criteria, _profiles), arms in sorted(comparisons.items()):
        summaries = {}
        for arm, entries in arms.items():
            summaries[arm] = {
                "samples": len(entries),
                "successes": sum(entry["status"] == "PASS" for entry in entries),
                "success_rate": sum(entry["status"] == "PASS" for entry in entries) / len(entries),
                "mean_quality_100": sum(entry["quality_100"] for entry in entries) / len(entries),
                "harness": entries[0]["harness"],
                "models": entries[0]["models"],
                "profile_sha256": entries[0]["profile_sha256"],
            }
        cohorts.append({"task": task, "layer": layer, "acceptance": criteria[0],
                        "budget": {"time_ms": criteria[1], "cost_microusd": criteria[2]}, "arms": summaries})
    paired = sum(item["arms"][ARMS[0]]["samples"] * 2 for item in cohorts)
    return {"periods": periods, "task_spec_sha256": spec, "tasks": catalog["tasks"],
            "status": "PASS" if paired and not invalid and not duplicate else "UNVERIFIED",
            "invalid": invalid, "duplicate_groups": len(duplicate), "unpaired": len(records) - paired,
            "records": records, "cohorts": cohorts}
