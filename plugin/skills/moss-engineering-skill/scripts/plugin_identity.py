"""Public package identity and an optional, independently pinned deployment binding."""
from dataclasses import dataclass
import hashlib
import hmac
import json
from pathlib import Path
import re

SLUG = "moss-engineering-skill"
PUBLIC_IDENTITY = {
    "plugin_name": SLUG,
    "skill_name": SLUG,
    "skill_id": f"{SLUG}:{SLUG}",
}
CANDIDATE_ID = "moss-public-candidate"
SIMULATION_ID = "moss-simulated-plugin"
POLICY = "external-pinned-binding-v1"
HOSTS = frozenset(("chatgpt", "codex"))
PRIVATE_ID = re.compile(r"plugins_[0-9a-f]{32}", re.IGNORECASE)
SHA256 = re.compile(r"[0-9a-f]{64}")
MAX_BINDING_BYTES = 4096


def _unique(fields):
    parsed = {}
    for key, value in fields:
        if key in parsed:
            raise ValueError("Duplicate deployment binding field")
        parsed[key] = value
    return parsed


@dataclass(frozen=True, repr=False)
class DeploymentBinding:
    """Expected IDs for a trusted adapter. The binding is never a host event."""

    ids: tuple[tuple[str, str], ...]

    def expected(self, platform):
        return next((plugin_id for host, plugin_id in self.ids if host == platform), None)


def load_binding(path: Path, expected_sha256: str) -> DeploymentBinding:
    """Load a private sidecar selected by the trusted caller, using a separate pin."""
    if not isinstance(expected_sha256, str) or not SHA256.fullmatch(expected_sha256):
        raise ValueError("Deployment binding requires an independently approved SHA-256")
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BINDING_BYTES + 1)
    if len(raw) > MAX_BINDING_BYTES or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), expected_sha256):
        raise ValueError("Deployment binding integrity check failed")
    try:
        record = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise ValueError("Invalid deployment binding") from None
    if (not isinstance(record, dict)
            or set(record) != {"schema_version", "host_plugin_ids", *PUBLIC_IDENTITY}
            or type(record.get("schema_version")) is not int or record["schema_version"] != 1
            or any(record[key] != value for key, value in PUBLIC_IDENTITY.items())):
        raise ValueError("Deployment binding has an unexpected identity or version")
    ids = record["host_plugin_ids"]
    if (not isinstance(ids, dict) or not ids or not ids.keys() <= HOSTS
            or any(not isinstance(value, str) or not PRIVATE_ID.fullmatch(value) for value in ids.values())):
        raise ValueError("Deployment binding has invalid host identities")
    return DeploymentBinding(tuple(sorted(ids.items())))


def expected_identity(kind, binding):
    if kind == "candidate":
        return CANDIDATE_ID
    if kind == "simulation":
        return SIMULATION_ID
    if kind in HOSTS and isinstance(binding, DeploymentBinding):
        return binding.expected(kind)
    return None


def matches(record, plugin_id):
    return bool(plugin_id and isinstance(record, dict) and record.get("plugin_id") == plugin_id
                and all(record.get(key) == value for key, value in PUBLIC_IDENTITY.items()))
