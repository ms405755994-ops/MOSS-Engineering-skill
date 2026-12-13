"""Regression checks for the three R7 review findings."""
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from model_routing import record_outcome, route
from package_plugin import PROJECT, SKILL, read_bundle, validate, zip_bytes


class ModelRemediationTests(unittest.TestCase):
    def setUp(self):
        self.catalog = [
            {"id": "used", "tier": "strong", "family": "a", "efforts": ["high", "xhigh"]},
            {"id": "sibling", "tier": "strong", "family": "a", "efforts": ["high"]},
            {"id": "unknown", "tier": "strong", "efforts": ["high"]},
            {"id": "unfit", "tier": "general", "family": "b", "efforts": ["medium"]},
            {"id": "independent", "tier": "strong", "family": "b", "efforts": ["xhigh"]},
        ]
        self.progress = {"failed_fixes": 2, "consecutive_stalls": 2,
                         "excluded_approaches": ["already-tried"], "log": "original log"}

    def test_stalled_prefers_a_known_distinct_capable_family(self):
        chosen = route("architecture", self.catalog, current_model="used", progress=self.progress)
        self.assertEqual((chosen["recommended_model"], chosen["recommended_effort"], chosen["action"]),
                         ("independent", "xhigh", "manual_switch"))
        self.assertEqual(chosen["backup_model"], "sibling")
        self.assertEqual(chosen["family_independence"], "PASS")

    def test_sibling_fallback_preserves_evidence_and_counter(self):
        chosen = route("architecture", self.catalog[:-1], current_model="used", progress=self.progress)
        self.assertEqual(chosen["recommended_model"], "sibling")
        self.assertEqual(chosen["family_independence"], "BLOCKED")
        passed = json.loads(json.dumps(self.progress))
        self.assertEqual(route("architecture", self.catalog, current_model="sibling", progress=passed,
                               proposed_approach="already-tried")["action"], "reject_repeat")
        passed = record_outcome(passed, "fix_failed", "new-approach")
        self.assertEqual((passed["failed_fixes"], passed["log"]), (3, "original log"))
        self.assertEqual(route("architecture", self.catalog, current_model="sibling", progress=passed)["action"], "stop")
        self.assertEqual(self.progress["failed_fixes"], 2)

    def test_unknown_current_family_does_not_claim_independence(self):
        decision = route("architecture", self.catalog, progress=self.progress, can_switch=True)
        self.assertEqual((decision["action"], decision.get("family_independence")),
                         ("renew_context", "UNVERIFIED"))

    def test_normalizes_and_validates_handover_exclusions(self):
        decision = route("complex", self.catalog, progress={"excluded_approaches": [" Already-Tried "]},
                         proposed_approach="already-tried")
        self.assertEqual(decision["action"], "reject_repeat")
        with self.assertRaisesRegex(ValueError, "excluded_approaches"):
            record_outcome({"excluded_approaches": "invalid-flat-form"}, "fix_failed")
        with self.assertRaisesRegex(ValueError, "approach"):
            record_outcome({}, "fix_failed", "   ")

    def test_json_cannot_override_stop_via_duplicate_keys(self):
        program = PROJECT / "scripts/model_routing.py"
        completed = subprocess.run([sys.executable, "-B", str(program)],
                                   input='{"difficulty":"regular","catalog":null,'
                                         '"progress":{"failed_fixes":3,"failed_fixes":0}}',
                                   capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(completed.returncode, 2)
        self.assertIn("failed_fixes", completed.stderr)
        self.assertEqual(completed.stdout, "")

    def test_rejects_invalid_counters_at_every_input_boundary(self):
        for key in ("failed_fixes", "consecutive_stalls"):
            for value in (-1, 0.0, 1.5, True, False, "1", "-2", "wrong", None, [], {}):
                with self.subTest(field=key, value=value):
                    with self.assertRaisesRegex(ValueError, key):
                        route("architecture", self.catalog, progress={key: value})
                    with self.assertRaisesRegex(ValueError, key):
                        record_outcome({key: value}, "fix_failed")


@unittest.skipUnless(os.name == "nt" and shutil.which("pwsh"), "Requires Windows PowerShell 7")
class SemgrepRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.installed = Path(os.environ["LOCALAPPDATA"]) / "MOSS-Engineering-tools" / "semgrep" / "1.189.0"
        if not (cls.installed / "Scripts" / "semgrep.exe").is_file():
            raise unittest.SkipTest("Existing approved Semgrep venv needed for isolated fixture")
        cls.scratch = Path(cls.enterClassContext(TemporaryDirectory(prefix="moss-r7-")))
        bundle = read_bundle(PROJECT / "plugin")
        assert validate(bundle) == json.loads(bundle["plugin.json"])["version"]
        with ZipFile(BytesIO(zip_bytes(bundle))) as archive:
            archive.extractall(cls.scratch / "candidate")
        cls.scripts = cls.scratch / "candidate" / Path(SKILL).parent / "scripts"
        cls.tool_root = cls.scratch / "relocated tools"
        cls.venv = cls.tool_root / "semgrep" / "1.189.0"
        shutil.copytree(cls.installed, cls.venv)
        cfg = cls.venv / "pyvenv.cfg"
        config = cfg.read_text(encoding="utf-8")
        base_home = Path(re.search(r"(?m)^home = (.+)$", config)[1])
        cls.base = cls.scratch / "separate python"
        cls.base.mkdir()
        for entry in base_home.iterdir():
            if entry.is_file():
                shutil.copy2(entry, cls.base / entry.name)
        for directory in ("Lib", "DLLs"):
            shutil.copytree(base_home / directory, cls.base / directory,
                            ignore=shutil.ignore_patterns("__pycache__", "site-packages"))
        cfg.write_text(re.sub(r"(?m)^home = .+$", lambda _: f"home = {cls.base}", config), encoding="utf-8")
        cls.launcher = cls.venv / "Scripts" / "semgrep.exe"
        cls.launcher_original = cls.launcher.read_bytes()
        pattern = rb'#![^\r\n]+\r?\n(?:\r?\n)?(?=PK\x03\x04)'
        relocated = b'#!"' + str(cls.venv / "Scripts/python.exe").encode() + b'"\n\r\n'
        cls.launcher_relocated, count = re.subn(pattern, lambda _: relocated, cls.launcher_original)
        secondary = cls.venv / "Scripts/pysemgrep.exe"
        new_secondary, secondary_count = re.subn(pattern, lambda _: relocated, secondary.read_bytes())
        assert count == secondary_count == 1, "Expected one binding per pip console launcher"
        secondary.write_bytes(new_secondary)
        cls.lock = cls.scratch / "without-runtime-lock.yaml"
        lock = (PROJECT / "docs/P2_TOOLCHAIN_LOCK.yaml").read_text(encoding="utf-8")
        cls.lock.write_text(re.sub(r"(?m)^    runtime_sha256: .+\n", "", lock), encoding="utf-8")
        cls.wheel = next(cls.venv.glob("*.whl"))

    def setUp(self):
        self.launcher.write_bytes(self.launcher_relocated)

    def invoke(self, script, *args):
        return subprocess.run([shutil.which("pwsh"), "-NoProfile", "-NonInteractive", "-File",
                               str(self.scripts / script), *map(str, args)],
                              capture_output=True, encoding="utf-8", timeout=150, check=False)

    def probe(self, root, *args):
        run = self.invoke("validate-toolchain.ps1", "-Tools", "Semgrep", "-ToolRoot", root, "-AsJson", *args)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)[0]

    def reviewed_fixture_digest(self):
        candidate = self.probe(self.tool_root, "-LockPath", self.lock)
        self.assertEqual(candidate["Status"], "BLOCKED")
        self.assertEqual(candidate["InstallStatus"], "UNVERIFIED")
        self.assertIsNone(candidate["Command"])
        self.assertRegex(candidate["RuntimeSHA256"], r"^[a-f0-9]{64}$")
        # Test-only trust root. All fixture bytes originate from the approved install except the relocation performed above.
        return candidate["RuntimeSHA256"]

    def test_known_normal_install_passes_all_gates(self):
        known = self.probe(self.installed.parents[1])
        self.assertEqual((known["SourceStatus"], known.get("InstallStatus"), known.get("ExecutionStatus")),
                         ("PASS", "PASS", "PASS"))
        self.assertEqual(Path(known["Path"]), self.installed / "Scripts" / "semgrep.exe")

    def test_relocated_install_accepts_its_own_trusted_digest(self):
        digest = self.reviewed_fixture_digest()
        observed = self.probe(self.tool_root, "-SemgrepRuntimeSHA256", digest)
        self.assertEqual(observed["Status"], "PASS")
        self.assertEqual(observed["ObservedVersion"], "1.189.0")
        self.assertEqual(Path(observed["Path"]), self.launcher)
        self.assertEqual(Path(observed["InterpreterPath"]), self.venv / "Scripts" / "python.exe")
        self.assertEqual(Path(observed["BasePythonPath"]), self.base / "python.exe")

    def test_relocated_install_scans_with_its_approved_runtime(self):
        digest = self.reviewed_fixture_digest()
        project = self.scratch / "clean-project"
        project.mkdir()
        source = project / "example.py"
        source.write_text("value = 42\n", encoding="utf-8")
        original = source.read_bytes()
        rule = self.scratch / "relocation-rule.yml"
        rule.write_text("rules:\n  - id: r7-smoke\n    message: fixture\n"
                        "    severity: WARNING\n    languages: [python]\n    pattern: eval(...)\n",
                        encoding="utf-8")
        report = self.scratch / "clean-report"
        result = self.invoke("run-security-scan.ps1", "-ScanRoot", project, "-ReportDirectory", report,
                             "-Tools", "Semgrep", "-ToolRoot", self.tool_root, "-SemgrepRuntimeSHA256", digest,
                             "-SemgrepRules", rule)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads((report / "security-scan.json").read_bytes())
        self.assertEqual(data["Toolchain"][0]["RuntimeSHA256"], digest)
        scan = data["Results"][0]
        self.assertEqual((scan["Status"], scan["Outcome"], scan["ExitCode"], scan["ScannedFileCount"]),
                         ("PASS", "clean", 0, 1))
        self.assertEqual(Path(scan["Command"][0]), self.launcher)
        self.assertEqual(data["Before"]["SHA256"], data["After"]["SHA256"])
        self.assertEqual(source.read_bytes(), original)

    def test_bad_launcher_or_dependency_blocks_launch_and_scan(self):
        digest = self.reviewed_fixture_digest()
        dependency = self.venv / "Lib/site-packages/semgrep/__init__.py"
        for artifact in (self.launcher, dependency, self.base / "Lib/site.py"):
            with self.subTest(artifact=artifact.name):
                original = artifact.read_bytes()
                artifact.write_bytes(original + b"\n# R7 inert fixture mutation\n")
                try:
                    observed = self.probe(self.tool_root, "-SemgrepRuntimeSHA256", digest)
                    self.assertEqual((observed["SourceStatus"], observed["InstallStatus"], observed["Status"]),
                                     ("PASS", "FAIL", "FAIL"))
                    self.assertIsNone(observed["Command"])
                finally:
                    if artifact != self.launcher:
                        artifact.write_bytes(original)
        project = self.scratch / "scan-project"
        project.mkdir()
        result = self.invoke("run-security-scan.ps1", "-ScanRoot", project, "-ReportDirectory", self.scratch / "scan-result",
                             "-Tools", "Semgrep", "-ToolRoot", self.tool_root, "-SemgrepRuntimeSHA256", digest)
        self.assertEqual(result.returncode, 1, result.stderr)
        scan = json.loads((self.scratch / "scan-result/security-scan.json").read_bytes())["Results"][0]
        self.assertEqual((scan["Status"], scan["Outcome"]), ("FAIL", "error"))
        self.assertIsNone(scan["Command"])

    def test_missing_launcher_still_checks_independent_wheel(self):
        backup = self.launcher.with_suffix(".detached")
        self.launcher.rename(backup)
        try:
            item = self.probe(self.tool_root)
            self.assertEqual((item["SourceStatus"], item["InstallStatus"], item["ExecutionStatus"], item["Status"]),
                             ("PASS", "BLOCKED", "BLOCKED", "BLOCKED"))
            self.assertIsNone(item["Command"])
        finally:
            backup.rename(self.launcher)

    def test_missing_official_or_installed_evidence_blocks_launch(self):
        digest = self.reviewed_fixture_digest()
        missing = self.wheel.with_suffix(".detached")
        self.wheel.rename(missing)
        try:
            observed = self.probe(self.tool_root, "-SemgrepRuntimeSHA256", digest)
            self.assertEqual((observed["SourceStatus"], observed["Status"]), ("UNVERIFIED", "BLOCKED"))
            self.assertIsNone(observed["Command"])
        finally:
            missing.rename(self.wheel)
