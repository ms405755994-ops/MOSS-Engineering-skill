"""Read-only repository checks using the release and security entry points."""

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


BASELINE = "10c34b6c671a16a8e810211e006b74c5adb46142"
PAYLOAD_COUNT = 21
SKILL = "plugin/skills/moss-engineering-skill/"
ROOT = Path(__file__).resolve().parents[1]
MONITOR = ROOT / "architecture-intelligence"
LOCK = ROOT / "docs/P2_TOOLCHAIN_LOCK.yaml"

# Paths with one owner per responsibility. The packager owns bundled mirrors.
OWNERS = {
    "Skill instructions": (SKILL + "SKILL.md",),
    "Host activation": (SKILL + "agents/openai.yaml", "scripts/runtime_evidence.py"),
    "Package and installation": ("scripts/package_plugin.py", "scripts/install-moss.cmd",
                                 ".agents/plugins/marketplace.json"),
    "OpenSpec coordination and handoff": ("openspec/config.yaml",
                                         SKILL + "references/project-memory-and-handover.md"),
    "Model routing and task scan": ("scripts/model_routing.py", "scripts/model_dispatch.py",
                                    "scripts/task_scan.py"),
    "Toolchain and security": ("scripts/run-security-scan.ps1", "scripts/validate-toolchain.ps1",
                               "scripts/semgrep-integrity.ps1", "docs/P2_TOOLCHAIN_LOCK.yaml"),
    "Architecture intelligence": ("architecture-intelligence/monitor.py",
                                  "architecture-intelligence/health.py",
                                  "architecture-intelligence/watch.py",
                                  "architecture-intelligence/benchmark.py"),
}


def command(*args, timeout=180):
    return subprocess.run(args, cwd=ROOT, capture_output=True, timeout=timeout, check=False)


def git(*args):
    result = command("git", *args, timeout=20)
    if result.returncode:
        raise ValueError("Git query failed. Use a complete repository checkout.")
    return result.stdout


def source_digest():
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0")
    digest = hashlib.sha256()
    for name in sorted(set(names) - {b""}):
        path = ROOT / name.decode("utf-8")
        digest.update(name + b"\0")
        if path.is_symlink():
            digest.update(b"link\0" + str(path.readlink()).encode("utf-8"))
        elif path.is_file():
            digest.update(hashlib.sha256(path.read_bytes()).digest())
        else:
            digest.update(b"missing")
        digest.update(b"\0")
    return digest.hexdigest()


def finding(check, status, detail):
    return {"check": check, "status": status, "detail": detail}


def validate_marketplace():
    manifest = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
    entries = [entry for entry in manifest["plugins"] if entry["name"] == "moss-engineering-skill"]
    if len(entries) != 1 or entries[0]["source"] != {"source": "local", "path": "./plugin"}:
        raise ValueError("MOSS Marketplace entry must resolve to ./plugin.")
    members = git("ls-tree", "-rz", "--name-only", BASELINE, "--", "plugin").split(b"\0")
    expected = {name.decode() for name in members if name}
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT / "plugin").rglob("*") if p.is_file()}
    if len(expected) != PAYLOAD_COUNT or actual != expected:
        raise ValueError("Marketplace payload differs from the approved 21-path baseline.")
    check = command(sys.executable, "-B", "scripts/package_plugin.py", "--check")
    if check.returncode:
        raise ValueError("Canonical packager rejected the Marketplace payload.")
    return finding("Marketplace", "PASS", "Canonical packager accepted all 21 approved payload paths.")


def tool_pins():
    pins = {}
    current = None
    for line in LOCK.read_text(encoding="utf-8").splitlines():
        if match := re.fullmatch(r"  (openspec|superpowers|gitleaks|semgrep):", line):
            current = match[1]
        elif current and (match := re.fullmatch(r"    target: '([0-9]+\.[0-9]+\.[0-9]+)'", line)):
            if current in pins:
                raise ValueError("Duplicate toolchain pin.")
            pins[current] = match[1]
    if set(pins) != {"openspec", "superpowers", "gitleaks", "semgrep"}:
        raise ValueError("Toolchain lock is missing an exact version.")
    if LOCK.read_bytes() != (ROOT / SKILL / "scripts/P2_TOOLCHAIN_LOCK.yaml").read_bytes():
        raise ValueError("Packaged toolchain lock differs from the canonical copy.")
    return pins


def responsibility_checks():
    paths = [name for owned in OWNERS.values() for name in owned]
    if len(paths) != len(set(paths)) or any(not (ROOT / name).is_file() for name in paths):
        raise ValueError("Ownership inventory contains duplicate or missing paths.")
    mirrors = ROOT / SKILL / "scripts"
    canonical = {p.name: p for p in (ROOT / "scripts").iterdir() if p.is_file()}
    canonical[LOCK.name] = LOCK
    for resource in sorted(mirrors.iterdir()):
        if resource.is_dir() and resource.name == "__pycache__":
            continue
        if resource.name not in canonical or resource.read_bytes() != canonical[resource.name].read_bytes():
            raise ValueError("Packaged tool diverges from its declared canonical owner.")
    seen = {}
    for name in paths:
        digest = hashlib.sha256((ROOT / name).read_bytes()).digest()
        if digest in seen:
            raise ValueError("Identical source found across canonical ownership entries.")
        seen[digest] = name
    return finding("职责与重复", "PASS", "已核对职责登记、文件及打包镜像；语义重叠仍需架构评审。")


def trigger_config():
    policy = (ROOT / SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
    if len(re.findall(r"^policy:\n  allow_implicit_invocation: true$", policy, re.M)) != 1:
        raise ValueError("Expected exactly one enabled implicit-invocation policy.")
    return finding("触发配置", "PASS", "仓库声明 allow_implicit_invocation: true。")


def audit(run_tests):
    rows = []
    for name, check in (
        ("Marketplace", validate_marketplace),
        ("职责与重复", responsibility_checks),
        ("触发配置", trigger_config),
        ("工具锁", lambda: finding("工具锁", "PASS", ", ".join(
            f"{name} {version}" for name, version in tool_pins().items()))),
    ):
        try:
            rows.append(check())
        except (KeyError, ValueError, TypeError, OSError, subprocess.TimeoutExpired):
            rows.append(finding(name, "FAIL", "检查失败。请在当前提交复核对应清单及规范入口。"))

    rows.extend(host_evidence())
    if run_tests:
        try:
            tests = command(sys.executable, "-B", "-m", "unittest", "discover",
                            "-s", "scripts", "-p", "test_*.py", timeout=300)
            summary = re.search(rb"Ran (\d+) tests?", tests.stderr)
            skipped = re.search(rb"skipped=(\d+)", tests.stderr)
            counts = f"{summary[1].decode()} 项" if summary else "数量未确认"
            skip_note = f"（跳过 {skipped[1].decode()} 项）" if skipped else ""
            passed = tests.returncode == 0 and summary is not None and int(summary[1]) > 0
            rows.append(finding("现有回归测试", "PASS" if passed else "FAIL", counts + skip_note))
        except (OSError, subprocess.TimeoutExpired):
            rows.append(finding("现有回归测试", "FAIL", "回归测试未能启动或超过五分钟。"))
    else:
        rows.append(finding("现有回归测试", "UNVERIFIED", "本次使用基础检查；运行 --run-tests 获取结果。"))
    return rows


def host_evidence():
    scopes = {"xmjy": "XMJY 项目记忆", "handoff": "ChatGPT × Codex 交接", "activation": "双宿主触发实测"}
    try:
        manifest = json.loads((MONITOR / "host-evidence.json").read_text(encoding="utf-8"))
        if not isinstance(manifest, dict) or set(manifest) != set(scopes):
            raise ValueError("Unexpected host evidence scopes.")
        rows = []
        for key, label in scopes.items():
            item = manifest[key]
            if item is None:
                rows.append(finding(label, "UNVERIFIED", "缺少当前提交的经审查宿主证据。"))
                continue
            if (not isinstance(item, dict) or set(item) != {"head", "path", "sha256", "status"}
                    or item["status"] not in {"PASS", "FAIL"}
                    or not re.fullmatch(r"[a-f0-9]{40}", item["head"])
                    or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"])):
                raise ValueError("Malformed host evidence.")
            # The receipt is committed after its source. Accept it while the
            # actual Skill, Marketplace and canonical scripts match its scope.
            path = ROOT / item["path"]
            if (not path.is_file() or path.is_symlink()
                    or not path.resolve().is_relative_to(MONITOR / "host-receipts")
                    or hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]):
                raise ValueError("Host evidence receipt failed verification.")
            unchanged = command("git", "diff", "--quiet", item["head"], "--", "plugin", ".agents", "scripts")
            rows.append(finding(label, item["status"] if unchanged.returncode == 0 else "UNVERIFIED",
                                f"脱敏回执 {path.name}；受测提交 {item['head']}。"
                                if unchanged.returncode == 0 else "受测范围已变化或提交不可解析。"))
        return rows
    except (ValueError, TypeError, KeyError, OSError, subprocess.TimeoutExpired):
        return [finding("宿主证据登记", "FAIL", "证据清单或回执摘要无效。")]


def scan(tool_root=None, semgrep_rules=None, semgrep_runtime=None):
    """Use the approved PowerShell runner and return only allowlisted summaries."""
    pwsh = shutil.which("pwsh") if sys.platform == "win32" else None
    scopes = {("Gitleaks", "directory"), ("Gitleaks", "git-history"),
              ("Semgrep", "local-rules")}
    if not pwsh:
        return [finding("安全扫描", "BLOCKED", "批准的安全扫描入口需要 Windows 和 PowerShell 7。")]
    with TemporaryDirectory(prefix="moss-scan-") as temp:
        destination = Path(temp) / "scan"
        # Use a wrapper with named arguments and retain only scan summaries.
        wrapper = Path(temp) / "scan.ps1"
        wrapper.write_text(
            'param($OutputPath, $ToolRoot, $Rules, $Runtime)\n'
            '$ErrorActionPreference = "Stop"\n'
            '$scan = @{ScanRoot="."; ReportDirectory=$OutputPath; IncludeGitHistory=$true}\n'
            'if ($ToolRoot) { $scan.ToolRoot=$ToolRoot }\n'
            'if ($Rules) { $scan.SemgrepRules=$Rules }\n'
            'if ($Runtime) { $scan.SemgrepRuntimeSHA256=$Runtime }\n'
            '& ./scripts/run-security-scan.ps1 @scan\nexit $LASTEXITCODE\n', encoding="utf-8")
        args = [pwsh, "-NoProfile", "-NonInteractive", "-File", str(wrapper), str(destination)]
        for option, value in (("-ToolRoot", tool_root), ("-Rules", semgrep_rules),
                              ("-Runtime", semgrep_runtime)):
            if value:
                args.extend((option, str(value)))
        try:
            process = command(*args, timeout=300)
            raw = json.loads((destination / "security-scan.json").read_text(encoding="utf-8-sig"))
            rows = []
            for item in raw["Results"]:
                identity = (item["Tool"], item["Scope"])
                status = item["Status"]
                if identity not in scopes or status not in {"PASS", "FAIL", "BLOCKED", "UNVERIFIED"}:
                    raise ValueError("Unexpected scan result.")
                scopes.remove(identity)
                count = item.get("FindingCount")
                detail = f"发现 {count} 项" if type(count) is int and count >= 0 else "扫描入口未返回有效计数"
                if status == "BLOCKED":
                    detail = "缺少受信工具、运行时或获批本地规则。"
                rows.append(finding(" / ".join(identity), status, detail))
            codes = {"PASS": 0, "FAIL": 1, "BLOCKED": 2, "UNVERIFIED": 3}
            if scopes or process.returncode != codes[raw["Status"]]:
                raise ValueError("Incomplete scan evidence.")
            if raw["Status"] == "FAIL" and not any(row["status"] == "FAIL" for row in rows):
                rows.append(finding("安全扫描完整性", "FAIL", "扫描范围或汇总校验失败。"))
            if raw["Status"] == "UNVERIFIED" and raw.get("Before") != raw.get("After"):
                rows = [finding("安全扫描完整性", "UNVERIFIED", "扫描前后范围摘要不一致。")]
            return rows
        except (KeyError, ValueError, TypeError, OSError, subprocess.TimeoutExpired):
            return [finding("安全扫描", "FAIL", "安全扫描未生成完整的可验证摘要。")]
