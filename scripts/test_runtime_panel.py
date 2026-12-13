"""Panel and evidence boundary regressions for MOSS 0.1.4."""
import copy
import json
import subprocess
import sys
import unittest

from runtime_test_support import simulated as normalize
from test_runtime_activation import base_payload, SCRIPT


def observations(platform="codex", phase="start"):
    payload = base_payload()
    payload["run"]["platform"] = platform
    payload["run"]["moss_version"] = "0.1.4"
    for resource in payload["skill"]["resources"]:
        resource["version"] = "0.1.4"
    payload.update(task_kind="engineering", phase=phase)
    return payload


class PanelTests(unittest.TestCase):
    def test_both_hosts_show_same_fields_and_four_tools(self):
        chatgpt, codex = tuple(normalize(observations(host)) for host in ("chatgpt", "codex"))
        for field in ("invocation", "skill", "rule_application", "tools", "evidence_state"):
            self.assertEqual(chatgpt[field], codex[field])
        for panel, host in ((chatgpt["panel"], "ChatGPT"), (codex["panel"], "Codex")):
            for label in ("宿主平台", "实际版本", "调用方式", "主 Skill", "工程规则", "读取资料", "规则应用",
                          "OpenSpec", "Superpowers", "Gitleaks", "Semgrep", host, "0.1.4"):
                self.assertIn(label, panel)
        self.assertTrue(chatgpt["panel"].startswith("**MOSS-Engineering-skill 运行状态"))
        self.assertTrue(codex["panel"].startswith("MOSS-Engineering-skill 运行状态"))
        self.assertIn("TOOL EXECUTED · FAIL", codex["panel"])

    def test_end_contains_source_result_and_evidence_links(self):
        initial = normalize(observations())
        final = normalize(observations(phase="end"))
        self.assertGreater(len(final["panel"]), len(initial["panel"]))
        for label in ("host_load_event", "active_resource_read", "resource-read-002", "decision-001",
                      "execution-001", "secret-scan", "23", "Git HEAD", "源码指纹", "project-test", "task-test", "run-test-001"):
            self.assertIn(label, final["panel"])

    def test_change_only_updates_and_never_reuses_another_run(self):
        payload = observations()
        initial = normalize(payload)
        payload["previous_panel"] = {"run_id": "run-test-001", "digest": initial["panel_digest"]}
        payload["phase"] = "update"
        self.assertIsNone(normalize(payload)["panel"])
        payload["invocation"]["evidence_ref"] = "different-ref-same-state"
        self.assertIsNone(normalize(payload)["panel"])
        payload["previous_panel"]["run_id"] = "old-run"
        self.assertIsNotNone(normalize(payload)["panel"])
        payload["previous_panel"]["run_id"] = "run-test-001"
        payload["tools"][0]["execution"].update(result="pass", exit_code=0)
        changed = normalize(payload)
        self.assertIn("TOOL EXECUTED · PASS", changed["panel"])
        self.assertNotEqual(changed["panel_digest"], initial["panel_digest"])
        payload["phase"] = "end"
        payload["previous_panel"]["digest"] = changed["panel_digest"]
        self.assertIsNotNone(normalize(payload)["panel"])

    def test_unknown_version_and_missing_host_auto_event(self):
        payload = observations("chatgpt")
        payload["run"].pop("moss_version")
        payload["invocation"].update(event_type="UserPromptSubmit")
        result = normalize(payload)
        self.assertIn("实际版本：UNVERIFIED", result["panel"])
        self.assertIn("调用方式：UNVERIFIED", result["panel"])
        self.assertNotIn("vUNVERIFIED", result["panel"])
        self.assertEqual(result["skill"]["status"], "UNVERIFIED")

    def test_non_engineering_discards_even_apparent_positive_evidence(self):
        payload = observations()
        payload["task_kind"] = "non_engineering"
        result = normalize(payload)
        self.assertIsNone(result["panel"])
        self.assertIsNone(result["summary"])
        self.assertEqual(result["evidence_refs"], [])
        self.assertEqual(result["run"], {})
        self.assertEqual(result["invocation"]["status"], "UNVERIFIED")
        self.assertNotIn("TOOL EXECUTED", json.dumps(result))

    def test_resource_role_or_conflicting_negative_cannot_claim_loaded(self):
        payload = observations()
        payload["skill"]["resources"][0]["path"] = "other-skill/SKILL.md"
        self.assertEqual(normalize(payload)["skill"]["status"], "UNVERIFIED")
        payload = observations()
        payload["skill"]["negative_evidence"] = {
            "run_id": "run-test-001", "observed": True, "current_turn": True,
            "event_type": "skill_not_loaded", "evidence_ref": "negative-001"}
        self.assertEqual(normalize(payload)["skill"]["status"], "UNVERIFIED")
        self.assertEqual(normalize(payload)["rule_application"]["status"], "UNVERIFIED")

    def test_secret_bearing_allowed_metadata_is_not_echoed(self):
        payload = observations(phase="end")
        secret = "ghp_" + ("T" * 36)
        payload["invocation"]["evidence_ref"] = secret
        payload["run"]["worktree"] = "https://workspace.invalid/?token=" + secret
        payload["skill"]["resources"][1]["path"] = "references/" + secret + ".md"
        payload["tools"][0]["execution"]["action"] = "scan --token=" + secret
        payload["raw_prompt"] = "DO_NOT_STORE"
        encoded = json.dumps(normalize(payload), ensure_ascii=False)
        self.assertNotIn(secret, encoded)
        self.assertNotIn("DO_NOT_STORE", encoded)

    def test_stale_observation_cannot_make_current_panel_positive(self):
        payload = observations()
        payload["invocation"]["run_id"] = "earlier"
        payload["skill"]["resources"][0]["run_id"] = "earlier"
        payload["rule_application"][0]["run_id"] = "earlier"
        payload["tools"][0]["execution"]["run_id"] = "earlier"
        result = normalize(payload)
        self.assertNotIn("AUTO", result["panel"])
        self.assertNotIn("LOADED", result["panel"])
        self.assertNotIn("APPLIED", result["panel"])
        self.assertNotIn("TOOL EXECUTED", result["panel"])

    def test_tool_states_and_version_probe_are_rendered_separately(self):
        payload = observations(phase="end")
        record = payload["tools"][0]
        record.pop("execution")
        record["no_execution_evidence"] = {
            "run_id": "run-test-001", "observed": True, "current_turn": True,
            "event_type": "no_task_execution", "evidence_ref": "no-execution-001"}
        missing = copy.deepcopy(record)
        missing.update(name="semgrep", availability="missing")
        missing["availability_evidence"].update(availability="missing", evidence_ref="missing-001")
        missing.pop("version_probe")
        missing["no_execution_evidence"]["evidence_ref"] = "semgrep-not-run"
        payload["tools"].append(missing)
        result = normalize(payload)
        self.assertIn("Gitleaks：AVAILABLE · NOT EXECUTED", result["panel"])
        self.assertIn("版本探测", result["panel"])
        self.assertIn("version-001", result["panel"])
        self.assertIn("Semgrep：BLOCKED", result["panel"])
        self.assertNotIn("TOOL EXECUTED", result["panel"])

    def test_status_rules_only_when_scope_confirms_current_platform(self):
        payload = observations()
        payload["invocation"]["platform"] = "chatgpt"
        payload["invocation"]["skill_name"] = "other-skill"
        self.assertEqual(normalize(payload)["invocation"]["status"], "UNVERIFIED")

    def test_required_tool_blocked_by_a_verified_prerequisite(self):
        payload = observations(phase="end")
        tool = payload["tools"][0]
        tool.pop("execution")
        tool["blocked_evidence"] = {
            "run_id": "run-test-001", "observed": True, "current_turn": True,
            "event_type": "prerequisite_blocked", "reason_id": "integrity-not-verified",
            "evidence_ref": "security-check-001",
        }
        output = normalize(payload)
        self.assertIn("Gitleaks：BLOCKED", output["panel"])
        self.assertIn("integrity-not-verified", output["panel"])
        tool["blocked_evidence"]["run_id"] = "old-run"
        self.assertIn("Gitleaks：UNVERIFIED", normalize(payload)["panel"])

    def test_blocked_or_conflicting_tool_does_not_claim_execution(self):
        payload = observations()
        tool = payload["tools"][0]
        tool["no_execution_evidence"] = {
            "run_id": "run-test-001", "observed": True, "current_turn": True,
            "event_type": "no_task_execution", "evidence_ref": "no-execution-001",
        }
        self.assertIn("Gitleaks：UNVERIFIED", normalize(payload)["panel"])

    def test_cli_rejects_duplicate_evidence_keys_without_echoing_input(self):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT)],
                                input='{"schema_version":2,"schema_version":1}',
                                capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_cli_panel_uses_utf8_and_no_panel_for_nonengineering(self):
        args = [sys.executable, "-B", str(SCRIPT), "--panel"]
        payload = observations("chatgpt")
        result = subprocess.run(args, input=json.dumps(payload), capture_output=True, encoding="utf-8", check=True)
        self.assertTrue(result.stdout.startswith("**MOSS-Engineering-skill 运行状态"))
        payload["task_kind"] = "non_engineering"
        result = subprocess.run(args, input=json.dumps(payload), capture_output=True, encoding="utf-8", check=True)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
