import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "runtime_evidence.py"
SKILL = ROOT / "plugin" / "skills" / "moss-engineering-skill" / "SKILL.md"
ACCEPTANCE = ROOT / "plugin" / "skills" / "moss-engineering-skill" / "templates" / "acceptance-report.md"
HANDOVER = ROOT / "plugin" / "skills" / "moss-engineering-skill" / "templates" / "task-handover.md"
RUNTIME_REFERENCE = ROOT / "plugin" / "skills" / "moss-engineering-skill" / "references" / "runtime-activation.md"
PLUGIN_MANIFEST = ROOT / "plugin" / "plugin.json"


def base_payload():
    return {
        "schema_version": 1,
        "run": {
            "run_id": "run-test-001",
            "platform": "codex",
            "moss_version": "0.1.3",
            "project_id": "project-test",
            "task_id": "task-test",
            "worktree": "D:/work/project",
            "head": "abc123",
            "fingerprint": "sha256:0123456789abcdef",
        },
        "invocation": {
            "run_id": "run-test-001",
            "mode": "auto",
            "source": "host_event",
            "event_type": "skill_auto_selected",
            "observed": True,
            "current_turn": True,
            "evidence_ref": "host-event-001",
        },
        "skill": {
            "resources": [
                {
                    "run_id": "run-test-001",
                    "observed": True,
                    "role": "main",
                    "path": "skills/moss-engineering-skill/SKILL.md",
                    "source": "host_load_event",
                    "read_success": True,
                    "current_turn": True,
                    "version": "0.1.3",
                    "evidence_ref": "resource-read-001",
                },
                {
                    "run_id": "run-test-001",
                    "observed": True,
                    "role": "reference",
                    "path": "references/runtime-activation.md",
                    "source": "active_resource_read",
                    "read_success": True,
                    "current_turn": True,
                    "version": "0.1.3",
                    "evidence_ref": "resource-read-002",
                },
            ]
        },
        "rule_application": [
            {
                "run_id": "run-test-001",
                "rule_id": "project-identity",
                "action_id": "rejected-cross-project-handover",
                "observed": True,
                "current_turn": True,
                "evidence_ref": "decision-001",
            }
        ],
        "tools": [
            {
                "name": "gitleaks",
                "required": True,
                "availability": "available",
                "availability_evidence": {
                    "run_id": "run-test-001", "observed": True, "current_turn": True,
                    "availability": "available", "evidence_ref": "availability-001"
                },
                "version_probe": {
                    "run_id": "run-test-001",
                    "observed": True,
                    "current_turn": True,
                    "version": "8.30.1",
                    "evidence_ref": "version-001",
                },
                "execution": {
                    "run_id": "run-test-001",
                    "observed": True,
                    "current_turn": True,
                    "action": "secret-scan",
                    "result": "fail",
                    "exit_code": 23,
                    "evidence_ref": "execution-001",
                },
            }
        ],
    }


def run_payload(payload):
    # Legacy positive examples are synthetic. Exercise the explicit replay CLI.
    from runtime_test_support import sample
    claim, fixture = sample(payload)
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), "--simulation"],
        input=json.dumps({"claim": claim, "fixture": fixture}),
        encoding="utf-8",
        capture_output=True,
        cwd=ROOT,
        check=False,
    )


class RuntimeActivationTests(unittest.TestCase):
    def assert_cli_result(self, payload):
        result = run_payload(payload)
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        return json.loads(result.stdout)

    def test_auto_requires_current_host_auto_selection_event(self):
        output = self.assert_cli_result(base_payload())
        self.assertEqual(output["invocation"]["status"], "AUTO")

    def test_explicit_requires_structured_host_selection_not_prompt_text(self):
        payload = base_payload()
        payload["invocation"] = {"mode": "explicit"}
        payload["raw_prompt"] = "Please use @moss-engineering-skill"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["invocation"]["status"], "UNVERIFIED")

    def test_skill_loaded_requires_successful_main_resource_read(self):
        payload = base_payload()
        payload["skill"]["resources"] = []
        payload["skill"]["file_exists"] = True
        output = self.assert_cli_result(payload)
        self.assertEqual(output["skill"]["status"], "UNVERIFIED")

    def test_not_loaded_requires_current_negative_host_evidence(self):
        payload = base_payload()
        payload["skill"] = {"negative_evidence": {"run_id": "run-test-001", "observed": True, "current_turn": True, "event_type": "skill_not_loaded", "evidence_ref": "negative-001"}}
        output = self.assert_cli_result(payload)
        self.assertEqual(output["skill"]["status"], "NOT LOADED")

    def test_not_loaded_negative_event_is_in_traceable_evidence(self):
        payload = base_payload()
        payload["skill"] = {"negative_evidence": {"run_id": "run-test-001", "observed": True, "current_turn": True, "event_type": "skill_not_loaded", "evidence_ref": "negative-001"}}
        output = self.assert_cli_result(payload)
        self.assertEqual(output["skill"]["status"], "NOT LOADED")
        self.assertIn("negative-001", output["evidence_refs"])

    def test_rule_application_requires_observed_action(self):
        payload = base_payload()
        payload["rule_application"] = []
        output = self.assert_cli_result(payload)
        self.assertEqual(output["rule_application"]["status"], "UNVERIFIED")
        self.assertEqual(output["rule_application"]["note"], "本轮仅阅读或缺少应用证据")

    def test_version_probe_is_not_tool_execution(self):
        payload = base_payload()
        payload["tools"][0].pop("execution")
        payload["tools"][0]["no_execution_evidence"] = {
            "run_id": "run-test-001", "observed": True, "current_turn": True,
            "event_type": "no_task_execution", "evidence_ref": "no-execution-001"
        }
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "AVAILABLE · NOT EXECUTED")

    def test_required_missing_tool_is_blocked(self):
        payload = base_payload()
        payload["tools"][0]["availability"] = "missing"
        payload["tools"][0]["availability_evidence"] = {
            "run_id": "run-test-001", "observed": True, "current_turn": True,
            "availability": "missing", "evidence_ref": "missing-tool-001"
        }
        payload["tools"][0].pop("execution")
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "BLOCKED")

    def test_execution_failure_keeps_exit_code_and_result(self):
        output = self.assert_cli_result(base_payload())
        tool = output["tools"][0]
        self.assertEqual(tool["state"], "TOOL EXECUTED")
        self.assertEqual(tool["result"], "FAIL")
        self.assertEqual(tool["exit_code"], 23)

    def test_old_session_event_cannot_prove_current_invocation(self):
        payload = base_payload()
        payload["invocation"]["current_turn"] = False
        output = self.assert_cli_result(payload)
        self.assertEqual(output["invocation"]["status"], "UNVERIFIED")

    def test_incomplete_project_task_context_is_unverified(self):
        payload = base_payload()
        payload["run"].pop("task_id")
        output = self.assert_cli_result(payload)
        self.assertEqual(output["evidence_state"], "UNVERIFIED")

    def test_sensitive_and_unapproved_input_fields_are_not_echoed(self):
        payload = base_payload()
        payload["password"] = "DO_NOT_ECHO_SECRET"
        payload["raw_prompt"] = "private prompt text"
        payload["tools"][0]["raw_output"] = "secret scan output"
        result = self.assert_cli_result(payload)
        serialized = json.dumps(result, ensure_ascii=False)
        self.assertNotIn("DO_NOT_ECHO_SECRET", serialized)
        self.assertNotIn("private prompt text", serialized)
        self.assertNotIn("secret scan output", serialized)


    def test_explicit_requires_current_host_parsed_reference(self):
        payload = base_payload()
        payload["invocation"] = {
            "run_id": "run-test-001", "mode": "explicit", "source": "host_parsed_reference",
            "event_type": "skill_reference_parsed", "observed": True,
            "current_turn": True, "evidence_ref": "parsed-ref-001"
        }
        output = self.assert_cli_result(payload)
        self.assertEqual(output["invocation"]["status"], "EXPLICIT")

    def test_stale_rule_application_does_not_count(self):
        payload = base_payload()
        payload["rule_application"][0]["current_turn"] = False
        output = self.assert_cli_result(payload)
        self.assertEqual(output["rule_application"]["status"], "UNVERIFIED")

    def test_execution_without_current_evidence_reference_is_unverified(self):
        payload = base_payload()
        payload["tools"][0]["execution"]["evidence_ref"] = ""
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "UNVERIFIED")

    def test_stale_tool_execution_is_not_current_execution(self):
        payload = base_payload()
        payload["tools"][0]["execution"]["current_turn"] = False
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "UNVERIFIED")

    def test_available_without_negative_execution_evidence_is_unverified(self):
        payload = base_payload()
        payload["tools"][0].pop("execution")
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "UNVERIFIED")

    def test_missing_tool_requires_current_availability_evidence(self):
        payload = base_payload()
        payload["tools"][0]["availability"] = "missing"
        payload["tools"][0]["availability_evidence"]["observed"] = False
        payload["tools"][0].pop("execution")
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "UNVERIFIED")

    def test_windows_worktree_path_with_spaces_is_preserved(self):
        payload = base_payload()
        payload["run"]["worktree"] = "D:\\MOSS Work\\Project A"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["run"]["worktree"], "D:\\MOSS Work\\Project A")

    def test_malformed_json_fails_without_echoing_input(self):
        result = subprocess.run([sys.executable, str(SCRIPT)], input='{"password":"hidden"', text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("hidden", result.stderr)


    def test_unknown_tool_result_is_not_upgraded_to_pass(self):
        payload = base_payload()
        payload["tools"][0]["execution"]["result"] = "unknown"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "TOOL EXECUTED")
        self.assertEqual(output["tools"][0]["result"], "UNVERIFIED")

    def test_canonical_manifest_has_authorized_candidate_version(self):
        plugin = json.loads(PLUGIN_MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(plugin["version"], "0.1.5")

    def test_runtime_reference_forbids_auto_inference_from_implicit_permission(self):
        text = RUNTIME_REFERENCE.read_text(encoding="utf-8")
        self.assertIn("Do not infer `AUTO` from `allow_implicit_invocation`", text)
        self.assertIn("A version probe is not a task execution", text)


    def test_boolean_schema_version_is_rejected(self):
        payload = base_payload()
        payload["schema_version"] = True
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(payload), text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_reference_read_without_main_skill_does_not_mark_loaded(self):
        payload = base_payload()
        payload["skill"]["resources"] = [payload["skill"]["resources"][1]]
        output = self.assert_cli_result(payload)
        self.assertEqual(output["skill"]["status"], "UNVERIFIED")

    def test_version_probe_action_is_not_a_tool_task_execution(self):
        payload = base_payload()
        payload["tools"][0]["execution"]["action"] = "version_probe"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "UNVERIFIED")


    def test_other_run_invocation_event_is_not_current(self):
        payload = base_payload()
        payload["invocation"]["run_id"] = "run-other"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["invocation"]["status"], "UNVERIFIED")

    def test_other_run_skill_read_is_not_current(self):
        payload = base_payload()
        payload["skill"]["resources"][0]["run_id"] = "run-other"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["skill"]["status"], "UNVERIFIED")

    def test_other_run_rule_application_is_not_current(self):
        payload = base_payload()
        payload["rule_application"][0]["run_id"] = "run-other"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["rule_application"]["status"], "UNVERIFIED")

    def test_other_run_tool_execution_is_not_current(self):
        payload = base_payload()
        payload["tools"][0]["execution"]["run_id"] = "run-other"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "UNVERIFIED")

    def test_other_run_availability_does_not_prove_blocked(self):
        payload = base_payload()
        payload["tools"][0]["availability"] = "missing"
        payload["tools"][0]["availability_evidence"]["availability"] = "missing"
        payload["tools"][0]["availability_evidence"]["run_id"] = "run-other"
        payload["tools"][0].pop("execution")
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "UNVERIFIED")



    def test_main_skill_version_mismatch_does_not_mark_loaded(self):
        payload = base_payload()
        payload["skill"]["resources"][0]["version"] = "0.1.1"
        output = self.assert_cli_result(payload)
        self.assertEqual(output["skill"]["status"], "UNVERIFIED")

    def test_rule_application_requires_main_skill_loaded(self):
        payload = base_payload()
        payload["skill"]["resources"] = []
        output = self.assert_cli_result(payload)
        self.assertEqual(output["skill"]["status"], "UNVERIFIED")
        self.assertEqual(output["rule_application"]["status"], "UNVERIFIED")


    def test_malformed_invocation_source_type_degrades_to_unverified(self):
        payload = base_payload()
        payload["invocation"]["mode"] = "explicit"
        payload["invocation"]["source"] = ["host_event"]
        output = self.assert_cli_result(payload)
        self.assertEqual(output["invocation"]["status"], "UNVERIFIED")

    def test_malformed_skill_resource_type_is_ignored_safely(self):
        payload = base_payload()
        payload["skill"]["resources"][0]["source"] = ["active_resource_read"]
        output = self.assert_cli_result(payload)
        self.assertEqual(output["skill"]["status"], "UNVERIFIED")

    def test_malformed_tool_action_type_degrades_to_unverified(self):
        payload = base_payload()
        payload["tools"][0]["execution"]["action"] = ["scan"]
        output = self.assert_cli_result(payload)
        self.assertEqual(output["tools"][0]["state"], "UNVERIFIED")

    def test_summary_uses_observed_states(self):
        output = self.assert_cli_result(base_payload())
        self.assertIn("AUTO", output["summary"])
        self.assertIn("LOADED", output["summary"])
        self.assertIn("APPLIED", output["summary"])

    def test_skill_and_templates_route_runtime_evidence(self):
        skill_text = SKILL.read_text(encoding="utf-8")
        acceptance_text = ACCEPTANCE.read_text(encoding="utf-8")
        handover_text = HANDOVER.read_text(encoding="utf-8")
        self.assertIn("references/runtime-activation.md", skill_text)
        self.assertTrue(RUNTIME_REFERENCE.is_file())
        self.assertIn("Runtime activation and evidence", skill_text)
        self.assertIn("Runtime evidence reference:", acceptance_text)
        self.assertIn("Runtime evidence reference:", handover_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
