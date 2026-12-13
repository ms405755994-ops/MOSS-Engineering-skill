"""Detached, synthetic records for the pre-R2 scenarios. Never packaged."""
import copy
import hashlib
import json
import time

import runtime_evidence

NAME = "moss-engineering-skill"
IDENTITY = dict(plugin_id=runtime_evidence.SIMULATION_ID, plugin_name=NAME,
                skill_id=f"{NAME}:{NAME}", skill_name=NAME)
MAIN = f"skills/{NAME}/SKILL.md"
REF = f"skills/{NAME}/references/runtime-activation.md"
HASH = hashlib.sha256(b"synthetic skill body").hexdigest()


def sample(payload):
    claim = copy.deepcopy(payload)
    run = claim["run"]
    run.update(session_id="session-1", turn_id="turn-1")
    records = {}
    now = int(time.time())
    catalog = dict(IDENTITY, version=run.get("moss_version"), version_source="plugin.json",
                   origin="installed", files={MAIN: HASH, REF: HASH}, root=f"skills/{NAME}")

    def capture(kind, event):
        if not event:
            return
        ref = event.get("evidence_ref")
        if not ref:
            return
        if kind in ("invocation", "negative", "resource", "rule"):
            if kind != "resource":
                event.setdefault("version", run.get("moss_version"))
            event.setdefault("origin", "installed")
            if kind == "negative":
                event.setdefault("source", "host_event")
            for name, value in IDENTITY.items():
                event.setdefault(name, value)
        records[ref] = dict(scope=copy.deepcopy(run), kind=kind, event=copy.deepcopy(event),
                            source="simulation", observed_at=now, expires_at=now + 600)

    capture("invocation", claim.get("invocation"))
    skill = claim.get("skill", {})
    capture("negative", skill.get("negative_evidence"))
    for item in skill.get("resources", []):
        if item["path"] == "references/runtime-activation.md":
            item["path"] = REF
        item.update(body_sha256=HASH, canonical_path=MAIN if item["role"] == "main" else REF,
                    origin="installed")
        capture("resource", item)
    for rule in claim.get("rule_application", []):
        capture("rule", rule)
    for tool in claim.get("tools", []):
        for key in ("availability_evidence", "version_probe", "execution", "no_execution_evidence", "blocked_evidence"):
            capture(f"tool/{tool['name']}/{key}/{int(tool['required'])}", tool.get(key))
    return claim, dict(scope=copy.deepcopy(run), package=catalog, records=records)


def simulated(payload):
    claim, fixture = sample(payload)
    return runtime_evidence.normalize(claim, source=runtime_evidence.simulation_source(fixture))
