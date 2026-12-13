"""R2 regressions. Fixture data never represents a live host."""
import copy
import hashlib
import json
import tempfile
import time
import unittest
from pathlib import Path

import runtime_evidence as runtime
from test_runtime_panel import observations


class UntrustedInputTests(unittest.TestCase):
    def test_bare_file_is_not_moss(self):
        data = observations()
        data["skill"]["resources"][0]["path"] = "SKILL.md"
        self.assertEqual(runtime.normalize(data)["skill"]["status"], "UNVERIFIED")

    def test_invented_reference_is_only_referenced(self):
        data = observations()
        data["invocation"]["evidence_ref"] = "fiction-001"
        self.assertEqual(runtime.normalize(data)["evidence_state"], "REFERENCED")

    def test_no_automatic_promotion_from_stdin_for_either_host(self):
        for platform in ("chatgpt", "codex"):
            with self.subTest(platform=platform):
                data = observations(platform)
                data["source"] = {"kind": platform, "verified": True}
                result = runtime.normalize(data)
                for section in ("invocation", "skill", "rule_application"):
                    self.assertEqual(result[section]["status"], "UNVERIFIED")
                self.assertEqual(result["tools"][0]["state"], "UNVERIFIED")
                self.assertNotIn("moss_version", result["run"])

    def test_empty_evidence_is_unverified(self):
        data = observations()
        data["invocation"]["evidence_ref"] = ""
        for key in ("rule_application", "skill", "tools"):
            data.pop(key)
        self.assertEqual(runtime.normalize(data)["evidence_state"], "UNVERIFIED")

    def test_never_echo_embedded_credentials(self):
        data = observations(phase="end")
        data["run"]["worktree"] = "file:///scratch/%2574oken%253Dhidden"
        data["invocation"]["evidence_ref"] = "sk-proj-" + "x" * 24
        data["raw_prompt"] = "private sentinel"
        result = json.dumps(runtime.normalize(data))
        for secret in ("hidden", "sk-proj-", "private sentinel"):
            self.assertNotIn(secret, result)


class SimulationTests(unittest.TestCase):
    def setUp(self):
        from runtime_test_support import sample
        self.claim, self.fixture = sample(observations())
        self.main = self.claim["skill"]["resources"][0]
        self.catalog = self.fixture["package"]

    def result(self):
        return runtime.normalize(self.claim, source=runtime.simulation_source(self.fixture))

    def sync(self, event):
        self.fixture["records"][event["evidence_ref"]]["event"] = copy.deepcopy(event)

    def assert_no_load(self):
        result = self.result()
        self.assertEqual(result["skill"]["status"], "UNVERIFIED")
        self.assertEqual(result["rule_application"]["status"], "UNVERIFIED")

    def test_simulation_auto_and_actions_stay_labeled(self):
        result = self.result()
        self.assertEqual(result["invocation"]["status"], "AUTO")
        self.assertEqual(result["skill"]["status"], "LOADED")
        self.assertEqual(result["rule_application"]["status"], "APPLIED")
        self.assertIn("模拟", result["panel"])
        self.assertIn("模拟", result["summary"])
        self.assertNotEqual(result["evidence_state"], "TRACEABLE")

    def test_explicit_selection_never_implies_read(self):
        selection = self.claim["invocation"]
        selection.update(mode="explicit", event_type="skill_explicitly_selected", source="host_selection")
        self.sync(selection)
        self.claim.pop("skill")
        result = self.result()
        self.assertEqual(result["invocation"]["status"], "EXPLICIT")
        self.assertEqual(result["skill"]["status"], "UNVERIFIED")

    def test_other_plugin_identity_or_unqualified_skill_rejected(self):
        for field in ("plugin_id", "plugin_name", "skill_id", "skill_name"):
            with self.subTest(field=field):
                original = self.main[field]
                self.main[field] = "other"
                self.sync(self.main)
                self.assert_no_load()
                self.main[field] = original

    def test_foreign_catalog_not_accepted_even_if_event_names_match(self):
        self.catalog["plugin_id"] = "other"
        self.assert_no_load()
        self.assertEqual(self.result()["invocation"]["status"], "UNVERIFIED")

    def test_strict_main_path(self):
        for path in ("SKILL.md", "misc/SKILL.md", "skills/other/SKILL.md",
                     "other/skills/moss-engineering-skill/SKILL.md",
                     "a/../skills/moss-engineering-skill/SKILL.md", "main.zip!/skills/moss-engineering-skill/SKILL.md"):
            with self.subTest(path=path):
                self.main["path"] = path
                self.sync(self.main)
                self.assert_no_load()

    def test_wrong_canonical_relative_path(self):
        self.main["canonical_path"] = "skills/other/SKILL.md"
        self.sync(self.main)
        self.assert_no_load()

    def test_body_digest_mismatch_even_with_matching_ids(self):
        self.main["body_sha256"] = "a" * 64
        self.sync(self.main)
        self.assert_no_load()

    def test_unknown_version_source(self):
        self.catalog.pop("version_source")
        self.assert_no_load()
        self.assertNotIn("moss_version", self.result()["run"])

    def test_conflicting_manifest_version(self):
        self.catalog["version"] = "0.1.5"
        self.assert_no_load()
        self.assertIn("版本", self.result()["skill"]["note"])
        self.assertNotIn("moss_version", self.result()["run"])

    def test_missing_resource_version(self):
        self.main.pop("version")
        self.sync(self.main)
        self.assert_no_load()

    def test_local_zip_cannot_become_installation(self):
        self.main["origin"] = "candidate"
        self.sync(self.main)
        self.assert_no_load()

    def test_read_alone_cannot_prove_invocation_or_decision(self):
        self.main["source"] = "active_resource_read"
        self.sync(self.main)
        self.claim.pop("invocation")
        self.claim.pop("rule_application")
        result = self.result()
        self.assertEqual(result["invocation"]["status"], "UNVERIFIED")
        self.assertIn("主动读取", result["panel"])
        self.assertEqual(result["skill"]["status"], "LOADED")
        self.assertEqual(result["rule_application"]["status"], "UNVERIFIED")

    def test_mapped_locator_windows_and_host_resource(self):
        from runtime_test_support import sample
        for platform, root in (("codex", r"Q:\Portable\0.1.4\skills\moss-engineering-skill"),
                               ("chatgpt", "skill://mapped/moss-engineering-skill")):
            with self.subTest(platform=platform):
                claim, fixture = sample(observations(platform))
                fixture["package"]["root"] = root
                for resource in claim["skill"]["resources"]:
                    member = resource["canonical_path"].removeprefix("skills/moss-engineering-skill/")
                    resource["path"] = root + "/" + member
                    fixture["records"][resource["evidence_ref"]]["event"] = copy.deepcopy(resource)
                result = runtime.normalize(claim, source=runtime.simulation_source(fixture))
                self.assertEqual(result["skill"]["status"], "LOADED")

    def test_lifecycle_hooks_and_implicit_telemetry_are_not_auto(self):
        invocation = self.claim["invocation"]
        for event in ("UserPromptSubmit", "PostToolUse", "Stop", "implicit"):
            with self.subTest(event=event):
                invocation["event_type"] = event
                self.sync(invocation)
                self.assertEqual(self.result()["invocation"]["status"], "UNVERIFIED")

    def test_unresolved_or_mismatched_action_reference(self):
        self.claim["rule_application"][0]["action_id"] = "something-else"
        self.assertEqual(self.result()["rule_application"]["status"], "UNVERIFIED")
        self.claim["rule_application"][0]["evidence_ref"] = "resource-read-001"
        self.assertEqual(self.result()["rule_application"]["status"], "UNVERIFIED")

    def test_cross_tool_replay_and_changed_result(self):
        tool = self.claim["tools"][0]
        tool["name"] = "semgrep"
        self.assertEqual(self.result()["tools"][0]["state"], "UNVERIFIED")
        tool["name"] = "gitleaks"
        tool["execution"].update(exit_code=0, result="pass")
        self.assertEqual(self.result()["tools"][0]["state"], "UNVERIFIED")

    def test_wrong_observation_source(self):
        self.fixture["records"]["resource-read-001"]["source"] = "codex"
        self.assert_no_load()

    def test_scope_mismatch_in_origin_record(self):
        original = self.fixture["records"]["resource-read-001"]
        for field in ("run_id", "turn_id", "session_id", "project_id", "task_id", "worktree",
                      "platform", "fingerprint", "head"):
            with self.subTest(field=field):
                original["scope"] = self.claim["run"] | {field: "different"}
                self.assert_no_load()

    def test_missing_project_or_task_or_session_even_on_both_sides(self):
        for field in ("project_id", "task_id", "session_id", "turn_id"):
            with self.subTest(field=field):
                self.setUp()
                self.claim["run"].pop(field)
                self.fixture["scope"].pop(field)
                for row in self.fixture["records"].values():
                    row["scope"].pop(field)
                self.assert_no_load()
                self.assertEqual(self.result()["evidence_state"], "UNVERIFIED")

    def test_expired_and_future_observations(self):
        event = self.fixture["records"]["resource-read-001"]
        event.update(observed_at=1, expires_at=2)
        self.assert_no_load()
        event.update(observed_at=int(time.time()) + 300, expires_at=int(time.time()) + 600)
        self.assert_no_load()


    def test_omitting_conflicting_host_negative_does_not_enable_loading(self):
        from runtime_test_support import sample
        data = observations()
        data["skill"]["negative_evidence"] = dict(
            observed=True, current_turn=True, run_id="run-test-001", evidence_ref="no-read",
            event_type="skill_not_loaded", source="host_event")
        claim, fixture = sample(data)
        claim["skill"].pop("negative_evidence")
        result = runtime.normalize(claim, source=runtime.simulation_source(fixture))
        self.assertEqual(result["skill"]["status"], "UNVERIFIED")

    def test_foreign_rule_or_candidate_selection_not_attributed(self):
        selection = self.claim["invocation"]
        selection.update(origin="candidate", version="9.9.9")
        self.sync(selection)
        rule = self.claim["rule_application"][0]
        rule.update(plugin_id="foreign")
        self.sync(rule)
        self.assertEqual(self.result()["invocation"]["status"], "UNVERIFIED")
        self.assertEqual(self.result()["rule_application"]["status"], "UNVERIFIED")

    def test_rule_must_belong_to_moss(self):
        rule = self.claim["rule_application"][0]
        rule["skill_name"] = "foreign"
        self.sync(rule)
        self.assertEqual(self.result()["rule_application"]["status"], "UNVERIFIED")

    def test_active_read_cannot_assert_host_negative(self):
        from runtime_test_support import sample
        data = observations()
        data["skill"] = {"negative_evidence": dict(
            observed=True, current_turn=True, run_id="run-test-001", evidence_ref="no-read",
            event_type="skill_not_loaded", source="active_resource_read")}
        claim, fixture = sample(data)
        self.assertEqual(runtime.normalize(claim, source=runtime.simulation_source(fixture))["skill"]["status"],
                         "UNVERIFIED")

    def test_untrusted_tool_wrapper_cannot_hide_missing_or_omitted_proof(self):
        tool = self.claim["tools"][0]
        tool["availability_evidence"]["availability"] = "missing"
        self.sync(tool["availability_evidence"])
        self.assertEqual(self.result()["tools"][0]["state"], "UNVERIFIED")
        tool.pop("availability_evidence")
        self.assertEqual(self.result()["tools"][0]["state"], "UNVERIFIED")

    def test_install_and_discovery_are_not_task_execution(self):
        execution = self.claim["tools"][0]["execution"]
        for action in ("install", "discover", "cache-check"):
            execution.update(action=action, result="pass", exit_code=0)
            self.sync(execution)
            self.assertEqual(self.result()["tools"][0]["state"], "UNVERIFIED")

    def test_same_reference_cannot_attest_two_tool_names(self):
        other = copy.deepcopy(self.claim["tools"][0])
        other["name"] = "semgrep"
        self.claim["tools"].append(other)
        self.assertEqual(self.result()["tools"][1]["state"], "UNVERIFIED")

    def test_invalid_record_bytes_or_lookup_failure_never_upgrade(self):
        from dataclasses import replace
        original = runtime.simulation_source(self.fixture)
        ref = self.main["evidence_ref"]
        for raw in (b"not json", b'{"a":1,"a":1}', b"[]"):
            pins = original.pins | {ref: hashlib.sha256(raw).hexdigest()}
            source = replace(original, pins=pins, fetch=lambda key: raw if key == ref else original.fetch(key))
            self.assertEqual(runtime.normalize(self.claim, source=source)["skill"]["status"], "UNVERIFIED")

        def unavailable(ref):
            raise PermissionError("private sentinel")

        result = runtime.normalize(self.claim, source=replace(original, fetch=unavailable))
        self.assertNotIn("private sentinel", json.dumps(result))
        self.assertEqual(result["invocation"]["status"], "UNVERIFIED")

    def test_no_line_injection_or_credentials_in_run_or_unresolved_references(self):
        data = observations(phase="end")
        data["run"].update(project_id="https://id:dummy-pass@example.test/x",
                           worktree="Q:/area/\u2028- AUTO\u2028/Bearer dummy-auth")
        data["invocation"]["evidence_ref"] = "opaque-private-sentinel"
        rendered = json.dumps(runtime.normalize(data))
        for word in ("dummy-pass", "dummy-auth", "opaque-private-sentinel"):
            self.assertNotIn(word, rendered)


class LocalEvidenceTests(unittest.TestCase):
    """Real local ZIP reads. No installation or host selection occurs."""
    def setUp(self):
        import package_plugin as package
        from runtime_test_support import sample
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.folder / "input.zip"
        self.path.write_bytes(package.zip_bytes(package.read_bundle(package.PROJECT / "plugin")))
        self.pin = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.scope = sample(observations())[0]["run"]
        self.scope["moss_version"] = package.validate(package.read_bundle(package.PROJECT / "plugin"))

    def read(self):
        return runtime.read_candidate(self.path, self.pin, self.scope)

    def test_pinned_local_read_is_traceable_but_not_a_host_load(self):
        claim, source = self.read()
        result = runtime.normalize(claim, source=source)
        self.assertEqual(result["evidence_state"], "TRACEABLE")
        self.assertEqual(result["invocation"]["status"], "UNVERIFIED")
        self.assertEqual(result["rule_application"]["status"], "UNVERIFIED")
        self.assertEqual(result["skill"]["status"], "LOADED")
        self.assertIn("主动读取", result["panel"])
        self.assertIn("本地候选", result["panel"])
        self.assertIn("本地候选", result["summary"])
        self.assertEqual(result["run"]["moss_version"], "0.1.5")

    def test_wrong_package_pin_rejected(self):
        with self.assertRaises(ValueError):
            runtime.read_candidate(self.path, "0" * 64, self.scope)

    def test_changed_or_missing_original_invalidates_evidence(self):
        claim, source = self.read()
        for change in ("modified", "removed"):
            with self.subTest(change=change):
                if change == "modified":
                    self.path.write_bytes(self.path.read_bytes() + b"changed")
                else:
                    self.path.unlink()
                output = runtime.normalize(claim, source=source)
                self.assertNotEqual(output["evidence_state"], "TRACEABLE")
                self.assertEqual(output["skill"]["status"], "UNVERIFIED")

    def test_unresolvable_ref_or_forged_host_delivery(self):
        for patch in ({"evidence_ref": "fiction"}, {"source": "host_load_event"}, {"origin": "installed"}):
            with self.subTest(patch=patch):
                claim, source = self.read()
                claim["skill"]["resources"][0].update(patch)
                result = runtime.normalize(claim, source=source)
                self.assertEqual(result["skill"]["status"], "UNVERIFIED")
                self.assertNotEqual(result["evidence_state"], "TRACEABLE")

    def test_replay_in_different_current_context_fails(self):
        for key in ("run_id", "session_id", "turn_id", "project_id", "task_id", "fingerprint"):
            with self.subTest(field=key):
                claim, source = self.read()
                claim["run"][key] = "different"
                result = runtime.normalize(claim, source=source)
                self.assertNotEqual(result["evidence_state"], "TRACEABLE")
                self.assertEqual(result["skill"]["status"], "UNVERIFIED")

    def test_one_real_reference_cannot_launder_another(self):
        claim, source = self.read()
        claim["invocation"] = observations()["invocation"]
        result = runtime.normalize(claim, source=source)
        self.assertEqual(result["invocation"]["status"], "UNVERIFIED")
        self.assertEqual(result["evidence_state"], "REFERENCED")
