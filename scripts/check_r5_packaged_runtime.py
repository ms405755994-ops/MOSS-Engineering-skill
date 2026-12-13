"""Exercise the packaged QA entry points on an isolated Windows project."""
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import string
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import package_plugin as package


RULE = """rules:
  - id: moss-test-adapter
    message: Fixture-only check
    severity: WARNING
    languages: [python]
    pattern: subprocess.run(..., shell=True, ...)
"""


def main():
    ps = shutil.which("pwsh")
    if os.name != "nt" or ps is None:
        raise SystemExit("Native Windows PowerShell 7 required")
    bundle = package.read_bundle(package.PROJECT / "plugin")
    package.validate(bundle)
    archive_bytes = package.zip_bytes(bundle)
    out = {"status": "PASS", "bundle_sha256": hashlib.sha256(archive_bytes).hexdigest(), "runs": {}}
    with TemporaryDirectory(prefix="moss-r5-runtime-") as name:
        work = Path(name)
        project = work / "same-name"
        project.mkdir()
        source = project / "fixture.py"
        archive = work / "preview.zip"
        archive.write_bytes(archive_bytes)
        with ZipFile(archive) as zipped:
            zipped.extractall(work / "plugin")
        scripts = work / "plugin" / Path(package.SKILL).parent / "scripts"
        env = os.environ.copy()
        alphabet = string.ascii_letters + string.digits
        seed = random.Random(20261212)
        synthetic = "ghp_" + "".join(seed.choice(alphabet) for _ in range(36))
        rules = work / "rules.yml"
        rules.write_text(RULE, encoding="utf-8")

        def run(label, script, args, expected, *, extra_env=None):
            command = [ps, "-NoLogo", "-NoProfile", "-NonInteractive", "-File", str(scripts / script), *map(str, args)]
            process = subprocess.run(command, cwd=work, env=extra_env or env, capture_output=True,
                                     encoding="utf-8", timeout=120, check=False)
            assert synthetic not in process.stdout + process.stderr, "Output exposed fixture credential"
            assert process.returncode == expected, f"{label} exit {process.returncode}"
            out["runs"][label] = {
                "command": command, "exit": process.returncode,
                "stdout_sha256": hashlib.sha256(process.stdout.encode()).hexdigest(),
                "stderr_sha256": hashlib.sha256(process.stderr.encode()).hexdigest(),
            }
            return process.stdout

        def scan(label, expected, *extra):
            report = work / label
            before = source.read_bytes()
            args = ["-ScanRoot", project, "-ProjectRoot", project, "-ProjectId", "moss/r5-test",
                    "-ReportDirectory", report, "-SemgrepRules", rules, *extra]
            run(label, "run-security-scan.ps1", args, expected)
            assert source.read_bytes() == before, "Scanner changed fixture source"
            raw = (report / "security-scan.json").read_bytes()
            markdown = (report / "security-scan.md").read_bytes()
            assert synthetic.encode() not in raw + markdown, "A detached report exposed fixture credential"
            data = json.loads(raw)
            assert data["Before"]["SHA256"] == data["After"]["SHA256"]
            assert data["Identity"]["ProjectId"] == "moss/r5-test"
            out["runs"][label].update({"report": data, "json_sha256": hashlib.sha256(raw).hexdigest(),
                                       "markdown_sha256": hashlib.sha256(markdown).hexdigest()})
            return data

        installed = json.loads(run("installed", "validate-toolchain.ps1", ["-AsJson"], 0))
        out["runs"]["installed"]["toolchain"] = installed
        assert [item["Status"] for item in installed] == ["PASS", "UNVERIFIED", "PASS", "PASS"]
        assert all(item["SourceStatus"] == "PASS" for item in installed)
        source.write_text('import subprocess\nsubprocess.run(["echo", "fixture"], shell=False)\n', encoding="utf-8")
        clean = scan("clean", 0)
        assert {(r["Tool"], r["Outcome"]) for r in clean["Results"]} == {
            ("Gitleaks", "clean"), ("Semgrep", "clean")}
        source.write_text('import subprocess\nsubprocess.run(["echo", "fixture"], shell=True)\n'
                          f'example_token = "{synthetic}"\n', encoding="utf-8")
        findings = scan("findings", 1)
        assert {(r["Tool"], r["Outcome"]) for r in findings["Results"]} == {
            ("Gitleaks", "findings"), ("Semgrep", "findings")}
        assert findings["Before"]["SHA256"] != clean["After"]["SHA256"]
        rules.write_text("rules: [invalid_rule]\n", encoding="utf-8")
        failed = scan("scanner-error", 1)
        semgrep = failed["Results"][1]
        assert semgrep["Outcome"] == "error" and semgrep["ExitCode"] not in (0, None)
        empty_tools = work / "empty-tools"
        empty_home = work / "empty-home"
        missing = json.loads(run("tools-missing", "validate-toolchain.ps1",
                                 ["-ToolRoot", empty_tools, "-CodexHome", empty_home, "-AsJson"], 0))
        assert {r["Status"] for r in missing} == {"BLOCKED"}
        out["runs"]["tools-missing"]["toolchain"] = missing
        control_env = env | {"PATH": os.pathsep.join((str(Path(installed[0]["Path"]).parent),
                                                      str(Path(installed[2]["Path"]).parent),
                                                      str(Path(os.environ["SystemRoot"]) / "System32")))}
        selective = json.loads(run("single-missing", "validate-toolchain.ps1",
                                   ["-ToolRoot", empty_tools, "-UsePath", "-AsJson"], 0,
                                   extra_env=control_env))
        result_by_tool = {r["Tool"]: r for r in selective}
        assert result_by_tool["OpenSpec"]["Status"] == "PASS"
        assert result_by_tool["Gitleaks"]["Status"] == "PASS" and result_by_tool["Semgrep"]["Status"] == "BLOCKED"
        assert result_by_tool["Superpowers"]["SourceStatus"] == "PASS"
        out["runs"]["single-missing"]["toolchain"] = selective
        lock = scripts / "P2_TOOLCHAIN_LOCK.yaml"
        mismatched = work / "wrong-toolchain.yaml"
        mismatched.write_text(lock.read_text(encoding="utf-8").replace("target: '2.3.0'", "target: '9.9.9'", 1),
                              encoding="utf-8")
        mismatch = json.loads(run("wrong-version", "validate-toolchain.ps1",
                                  ["-LockPath", mismatched, "-AsJson"], 0))
        assert mismatch[0]["ObservedVersion"] == "2.3.0" and mismatch[0]["Status"] == "FAIL"
        out["runs"]["wrong-version"]["toolchain"] = mismatch
    json.dump(out, sys.stdout, indent=2, ensure_ascii=True)
    print()


if __name__ == "__main__":
    main()
