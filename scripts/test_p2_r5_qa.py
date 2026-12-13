"""Native PowerShell contract tests, with explicitly selected local tools."""
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

import package_plugin as package


class WindowsQATests(unittest.TestCase):
    def setUp(self):
        self.powershell = shutil.which("pwsh")
        if not self.powershell or os.name != "nt":
            self.skipTest("Native PowerShell 7 unavailable")
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.project = self.folder / "project"
        self.project.mkdir()
        (self.project / "source.py").write_text("answer = 42\n", encoding="utf-8")
        self.tool_root = self.folder / "uninstalled"
        self.codex_home = self.folder / "unregistered"

    def invoke(self, name, *args):
        command = [self.powershell, "-NoLogo", "-NoProfile", "-NonInteractive", "-File",
                   str(package.PROJECT / "scripts" / name), *map(str, args)]
        return subprocess.run(command, capture_output=True, encoding="utf-8", check=False, timeout=90)

    def test_absent_tools_report_blocked_independently(self):
        result = self.invoke("validate-toolchain.ps1", "-ToolRoot", self.tool_root,
                             "-CodexHome", self.codex_home, "-AsJson")
        self.assertEqual(result.returncode, 0, result.stderr)
        items = json.loads(result.stdout)
        self.assertEqual(len(items), 4)
        self.assertEqual(({item["Status"] for item in items}, {item["SourceStatus"] for item in items}),
                         ({"BLOCKED"}, {"BLOCKED"}))

    def test_absent_scanners_report_scope_and_missing_outcome(self):
        report = self.folder / "report"
        result = self.invoke("run-security-scan.ps1", "-ScanRoot", self.project, "-ProjectRoot", self.project,
                             "-ProjectId", "test/isolated", "-ReportDirectory", report, "-ToolRoot", self.tool_root)
        self.assertEqual(result.returncode, 2, result.stderr)
        data = json.loads((report / "security-scan.json").read_text(encoding="utf-8"))
        self.assertEqual(data["Identity"]["ProjectId"], "test/isolated")
        self.assertEqual({item["Outcome"] for item in data["Results"]}, {"missing"})
        self.assertEqual(data["Before"]["SHA256"], data["After"]["SHA256"])
        self.assertTrue((report / "security-scan.md").is_file())

    def test_scan_rejects_outside_project_and_report_inside_project(self):
        nested = self.project / "src"
        nested.mkdir()
        for scan, report in ((self.folder, self.folder / "report"), (nested, self.project / "report")):
            with self.subTest(scan=scan):
                result = self.invoke("run-security-scan.ps1", "-ScanRoot", scan, "-ProjectRoot", self.project,
                                     "-ReportDirectory", report, "-ToolRoot", self.tool_root)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(report.exists())
