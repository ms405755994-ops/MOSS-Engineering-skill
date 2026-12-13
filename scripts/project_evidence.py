"""Capture Git evidence or check a handover against the current approved task."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

IDENTITY = ("project_id", "repository_path", "worktree_path", "task_id")
DIFF = ("diff", "--no-ext-diff", "--no-textconv", "--binary", "--full-index", "--no-color",
        "--no-renames", "--src-prefix=a/", "--dst-prefix=b/", "--ignore-submodules=none")


def git(root, *args, allowed=(0,)):
    command = ["git", "--no-optional-locks", "-C", str(root), *args]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode not in allowed:
        raise ValueError(f"git {args[0]} exited {result.returncode}: {os.fsdecode(result.stderr).strip()}")
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(directory, project_id, task_id, approved_target):
    root = Path(os.fsdecode(git(directory, "rev-parse", "--show-toplevel").stdout.rstrip(b"\r\n"))).resolve()
    main = git(root, "worktree", "list", "--porcelain", "-z").stdout.split(b"\0", 1)[0]
    if not main.startswith(b"worktree "):
        raise ValueError("Could not identify the primary Git worktree")
    repository = Path(os.fsdecode(main.removeprefix(b"worktree "))).resolve()

    head_result = git(root, "rev-parse", "--verify", "--quiet", "HEAD", allowed=(0, 1))
    head = head_result.stdout.decode("ascii").strip() or None
    if head is None:
        git(root, "symbolic-ref", "--quiet", "HEAD")

    staged = git(root, *DIFF, "--cached", "--").stdout
    unstaged = git(root, *DIFF, "--").stdout
    names = git(root, "ls-files", "--others", "--exclude-standard", "-z").stdout.split(b"\0")
    untracked = []
    for name in sorted(filter(None, names)):
        relative = os.fsdecode(name)
        path = root / relative
        if path.is_symlink():
            kind, contents = "symlink", os.fsencode(os.readlink(path))
        elif path.is_file():
            kind, contents = "file", path.read_bytes()
        else:
            raise ValueError(f"Cannot fingerprint untracked path: {relative!r}")
        untracked.append([relative, kind, digest(contents)])

    coverage = {
        "head": head,
        "staged_diff_sha256": digest(staged),
        "unstaged_diff_sha256": digest(unstaged),
        "untracked": untracked,
    }
    canonical = json.dumps(coverage, sort_keys=True, separators=(",", ":")).encode("ascii")
    return {
        "project_id": project_id,
        "repository_path": repository.as_posix(),
        "worktree_path": root.as_posix(),
        "task_id": task_id,
        "approved_target": approved_target,
        "head": head,
        "evidence_fingerprint": digest(canonical),
        "coverage": coverage,
    }


def check_handover(record, current):
    required_text = (*IDENTITY, "approved_target", "evidence_fingerprint")
    if (not isinstance(record, dict)
            or any(not isinstance(record.get(key), str) or not record[key].strip() for key in required_text)
            or not re.fullmatch(r"[0-9a-f]{64}", record["evidence_fingerprint"])
            or "head" not in record
            or (record["head"] is not None
                and (not isinstance(record["head"], str)
                     or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", record["head"])))):
        return "UNVERIFIED", ["Missing or malformed handover identity or evidence fields"]

    issues = []
    messages = {
        "project_id": "Cross-project handover: project identity differs",
        "repository_path": "Cross-repository handover: repository path differs",
        "worktree_path": "Cross-worktree handover: worktree path differs",
        "task_id": "Different task: task ID differs",
    }
    for key, message in messages.items():
        if record[key] != current[key]:
            issues.append(message)
    if record["approved_target"] != current["approved_target"]:
        issues.append("Unapproved target mismatch: handover differs from the current approved target")
    if issues:
        return "BLOCKED", issues

    if record["head"] != current["head"]:
        issues.append("Stale handover: HEAD differs")
    if record["evidence_fingerprint"] != current["evidence_fingerprint"]:
        issues.append("Stale evidence: Git fingerprint differs")
    if issues:
        return "UNVERIFIED", issues
    return "PASS", ["Handover matches the current task and Git evidence fingerprint"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("snapshot", "check"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--approved-target", required=True, help="current approved target or stable approval reference")
    parser.add_argument("--handover", type=Path, help="JSON snapshot accompanying the handover")
    args = parser.parse_args()
    if (args.action == "check") != (args.handover is not None):
        parser.error("--handover is required for check and unavailable for snapshot")
    if not all(item.strip() for item in (args.project_id, args.task_id, args.approved_target)):
        parser.error("project ID, task ID and approved target must be nonempty")
    try:
        current = snapshot(args.root, args.project_id, args.task_id, args.approved_target)
        if args.action == "snapshot":
            print(json.dumps(current, indent=2))
            return 0
        record = json.loads(args.handover.read_text(encoding="utf-8-sig"))
        status, findings = check_handover(record, current)
        print(json.dumps({"status": status, "findings": findings}, indent=2))
        return 0 if status == "PASS" else 1
    except (ValueError, OSError) as error:
        print(json.dumps({"status": "BLOCKED", "findings": [str(error)]}, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
