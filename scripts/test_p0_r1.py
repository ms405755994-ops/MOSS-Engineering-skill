"""Local contract checks and simulated scenarios. No host or upstream calls."""

import io
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import package_plugin as package
import project_evidence as evidence

SOURCE = package.PROJECT / "plugin"
RESOURCES = {
    "references/openspec-superpowers.md",
    "references/model-routing.md",
    "references/runtime-activation.md",
    "references/project-memory-and-handover.md",
    "references/quality-security.md",
    "references/windows-execution.md",
    "references/workflow.md",
    "templates/acceptance-report.md",
    "templates/task-handover.md",
}
STATE_ARGS = ("example/project", "TASK-001", "approved:req-v1")


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.files = package.read_bundle(SOURCE)

    def test_manifest_profile_and_duplicate_fields(self):
        manifest = json.loads(self.files["plugin.json"])
        self.assertEqual(package.validate(self.files), manifest["version"])
        for patch in ({"name": "bad name"}, {"version": "1.2"}, {"description": ""}, {"$schema": "other"}):
            with self.subTest(patch=patch):
                self.files["plugin.json"] = json.dumps(manifest | patch).encode()
                with self.assertRaises(ValueError):
                    package.validate(self.files)
        self.files["plugin.json"] = b'{"name":"one","name":"two"}'
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            package.validate(self.files)

    def test_all_resource_routes_resolve(self):
        markdown = self.files[package.SKILL].decode()
        targets = set(re.findall(r"\]\(((?:references|templates)/[^)\s]+)\)", markdown))
        self.assertEqual(targets, RESOURCES)
        missing = package.SKILL.removesuffix("SKILL.md") + "templates/task-handover.md"
        del self.files[missing]
        with self.assertRaisesRegex(ValueError, "Broken resource links"):
            package.validate(self.files)

    def test_zip_reproduces_bytes_and_matches_source(self):
        first = package.zip_bytes(self.files)
        second = package.zip_bytes(dict(reversed(list(self.files.items()))))
        self.assertEqual(first, second)
        with ZipFile(io.BytesIO(first)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.namelist(), sorted(self.files))
            self.assertEqual({name: archive.read(name) for name in archive.namelist()}, self.files)

    def test_existing_output_is_preserved(self):
        with TemporaryDirectory() as folder:
            output = Path(folder) / "candidate.zip"
            package.publish_local(output, b"first")
            package.publish_local(output, b"first")
            with self.assertRaises(FileExistsError):
                package.publish_local(output, b"different")
            self.assertEqual(output.read_bytes(), b"first")
            self.assertEqual(list(output.parent.iterdir()), [output])

    def test_scope_gate_and_simulated_example_routing(self):
        markdown = self.files[package.SKILL].decode().replace("\r\n", "\n")
        gate = markdown.split("## Applicability\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("skip the engineering workflow and answer directly", gate)
        self.assertIn("only to the software portion", gate)

        # Replay only explicit examples from the gate. This is a simulation, not host matching.
        allowed = re.search(r"Typical requests include (.+)\.", gate)[1]
        excluded = re.search(r"Examples include ([^.]+)\.", gate)[1]
        included_examples = re.split(r", (?:and )?", allowed)
        excluded_examples = [item.removeprefix("a ") for item in re.split(r", (?:or )?", excluded)]
        for prompt, expected in (
            ("Please do a code review of the patch", True),
            ("Help with architecture design for the project", True),
            ("Find a soup recipe for tonight", False),
            ("Suggest a travel itinerary for Monday", False),
            ("I need a general translation", False),
        ):
            with self.subTest(prompt=prompt):
                hits = {True for item in included_examples if item in prompt}
                hits.update(False for item in excluded_examples if item in prompt)
                self.assertEqual(hits, {expected})


class HandoverTests(unittest.TestCase):
    def setUp(self):
        self.workspace = self.enterContext(TemporaryDirectory())
        self.project = self.init_repo("a/project")

    def init_repo(self, relative):
        repository = Path(self.workspace) / relative
        repository.mkdir(parents=True)
        evidence.git(repository, "init", "--initial-branch=main", "--template=")
        return repository

    def current(self):
        return evidence.snapshot(self.project, *STATE_ARGS)

    def test_matching_handover_and_missing_fields(self):
        current = self.current()
        self.assertIsNone(current["head"])
        self.assertEqual(evidence.check_handover(current, current)[0], "PASS")
        incomplete = current.copy()
        del incomplete["head"]
        self.assertEqual(evidence.check_handover(incomplete, current)[0], "UNVERIFIED")

    def test_same_task_and_project_name_in_different_repositories(self):
        other = self.init_repo("b/project")
        first = self.current()
        second = evidence.snapshot(other, *STATE_ARGS)
        self.assertEqual(first["evidence_fingerprint"], second["evidence_fingerprint"])
        status, findings = evidence.check_handover(first, second)
        self.assertEqual(status, "BLOCKED")
        self.assertTrue(any("Cross-repository" in finding for finding in findings))
        status, findings = evidence.check_handover(first, second | {"project_id": "other/project"})
        self.assertEqual(status, "BLOCKED")
        self.assertTrue(any("Cross-project" in finding for finding in findings))

    def test_linked_worktrees_with_same_task_remain_separate(self):
        linked = Path(self.workspace) / "linked"
        evidence.git(self.project, "worktree", "add", "--orphan", "-b", "isolated", str(linked))
        first = self.current()
        second = evidence.snapshot(linked, *STATE_ARGS)
        self.assertEqual(first["repository_path"], second["repository_path"])
        self.assertNotEqual(first["worktree_path"], second["worktree_path"])
        status, findings = evidence.check_handover(first, second)
        self.assertEqual(status, "BLOCKED")
        self.assertTrue(any("Cross-worktree" in finding for finding in findings))

    def test_stale_head_and_unapproved_target_are_reported(self):
        current = self.current()
        status, findings = evidence.check_handover(current | {"head": "a" * 40}, current)
        self.assertEqual(status, "UNVERIFIED")
        self.assertTrue(any("Stale handover" in finding for finding in findings))
        status, findings = evidence.check_handover(current | {"approved_target": "proposal:v2"}, current)
        self.assertEqual(status, "BLOCKED")
        self.assertTrue(any("Unapproved target mismatch" in finding for finding in findings))

    def test_fingerprint_changes_with_staged_unstaged_and_untracked_changes(self):
        path = self.project / "sample.bin"
        before = self.current()
        path.write_bytes(b"\0first")
        created = self.current()
        self.assertNotEqual(before["evidence_fingerprint"], created["evidence_fingerprint"])
        path.write_bytes(b"\0other")
        modified = self.current()
        self.assertNotEqual(created["coverage"]["untracked"], modified["coverage"]["untracked"])
        self.assertEqual(evidence.check_handover(created, modified)[0], "UNVERIFIED")

        renamed = self.project / "renamed.bin"
        path.rename(renamed)
        moved = self.current()
        self.assertNotEqual(modified["evidence_fingerprint"], moved["evidence_fingerprint"])
        evidence.git(self.project, "add", "--", renamed.name)
        staged = self.current()
        self.assertNotEqual(moved["coverage"]["staged_diff_sha256"], staged["coverage"]["staged_diff_sha256"])
        self.assertEqual(staged["coverage"]["untracked"], [])

        renamed.write_bytes(b"\0later")
        unstaged = self.current()
        self.assertEqual(staged["coverage"]["staged_diff_sha256"], unstaged["coverage"]["staged_diff_sha256"])
        self.assertNotEqual(staged["coverage"]["unstaged_diff_sha256"], unstaged["coverage"]["unstaged_diff_sha256"])
        self.assertEqual(evidence.check_handover(staged, unstaged)[0], "UNVERIFIED")


if __name__ == "__main__":
    unittest.main()
