"""Public/private trust boundaries and local policy tests. No real host or API calls."""
import hashlib
import json
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import model_dispatch as dispatch
import package_plugin as package
import plugin_identity as identity
import runtime_evidence as runtime
from runtime_test_support import sample
from task_scan import DIMENSIONS, recommend, scan
from test_runtime_panel import observations


FAKE_ID = "plugins_" + "d" * 32
CATALOG = [
    dict(id="fast", tier="economical", efforts=["low", "medium"], family="first"),
    dict(id="coder", tier="general", efforts=["medium", "high"], family="first"),
    dict(id="reasoner", tier="strong", efforts=["high", "xhigh"], family="first"),
    dict(id="independent", tier="strong", efforts=["high", "xhigh"], family="second"),
]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def profile(**scores):
    return dict.fromkeys(DIMENSIONS, 0) | scores


class TaskRoutingTests(unittest.TestCase):
    def test_four_levels_and_risk_override(self):
        for facts, expected in (
            (profile(complexity=1), "LOW"),
            (profile(complexity=2, change_size=2), "MEDIUM"),
            (profile(security=2), "HIGH"),
            (profile(migration=3), "CRITICAL"),
            (dict.fromkeys(DIMENSIONS, 3), "CRITICAL"),
        ):
            with self.subTest(level=expected):
                self.assertEqual(scan(facts)["difficulty_level"], expected)

    def test_catalog_controls_model_and_effort(self):
        for facts, model, effort in (
            (profile(), "fast", "low"),
            (profile(complexity=2), "coder", "medium"),
            (profile(security=2), "reasoner", "high"),
        ):
            self.assertEqual((recommend(facts, CATALOG)["recommended_model"],
                              recommend(facts, CATALOG)["recommended_effort"]), (model, effort))

    def test_catalog_changes_and_unavailability(self):
        available = [e | {"available": e["id"] != "reasoner"} for e in CATALOG]
        self.assertEqual(recommend(profile(security=2), available)["recommended_model"], "independent")
        self.assertEqual(recommend(profile(security=2), available[:2])["status"], "BLOCKED")
        self.assertEqual(recommend(profile(), None)["status"], "UNVERIFIED")

    def test_critical_review_is_an_independent_recommendation(self):
        result = recommend(profile(architecture=3), CATALOG)
        self.assertEqual(result["reviewer_recommendation"],
                         dict(model="independent", effort="xhigh", different_family=True))
        self.assertEqual(result["review_execution"], "UNVERIFIED")

    def test_r1_exact_thresholds_remain_stable(self):
        low = profile(complexity=1, change_size=1, dependencies=1)
        mid = profile(complexity=2, change_size=2, dependencies=2, test_coverage=2, uncertainty=1)
        high = dict.fromkeys(DIMENSIONS, 2) | {"complexity": 3}
        for scores, expected, level in (
            (low, 3, "LOW"), (low | {"uncertainty": 1}, 4, "MEDIUM"),
            (mid, 9, "MEDIUM"), (mid | {"uncertainty": 2}, 10, "HIGH"),
            (high, 17, "HIGH"), (high | {"change_size": 3}, 18, "CRITICAL"),
        ):
            with self.subTest(score=expected):
                result = scan(scores)
                self.assertEqual((result["score"], result["difficulty_level"]), (expected, level))

    def test_r1_incomplete_invalid_and_inconsistent_facts(self):
        absent = profile()
        absent.pop("migration")
        for facts in (absent, profile(migration=-1), profile(security=4), profile(complexity=1.0),
                      profile(test_coverage="2"), profile() | {"difficulty_level": "CRITICAL"}):
            with self.subTest(facts=facts), self.assertRaises(ValueError):
                scan(facts)
        major = scan(profile(security=3))
        self.assertEqual((major["score"], major["difficulty_level"]), (3, "CRITICAL"))
        self.assertEqual(recommend(profile(security=3), None)["status"], "UNVERIFIED")

    def test_scores_and_catalog_validate_before_routing(self):
        with self.assertRaises(ValueError):
            scan(profile(migration=True))
        with self.assertRaises(ValueError):
            recommend(profile(), [CATALOG[0], CATALOG[0]])


class DispatchTests(unittest.TestCase):
    def make(self, fail, **settings):
        calls = []

        def bad(request, timeout_s):
            calls.append(("main", timeout_s))
            raise fail

        def good(request, timeout_s):
            calls.append(("backup", timeout_s))
            return "local fixture result"

        router = dispatch.Dispatcher(
            [dispatch.Deployment("first", "main", "reasoner", bad),
             dispatch.Deployment("second", "backup", "independent", good)], **settings)
        return router, calls

    def test_transient_failures_use_approved_fallbacks(self):
        for error, category in ((TimeoutError("private context"), "timeout"),
                                (dispatch.DispatchError("rate_limit", 40), "rate_limit"),
                                (dispatch.DispatchError("provider_unavailable"), "provider_unavailable")):
            with self.subTest(category=category):
                router, calls = self.make(error, retries=0, timeout=3)
                result = router.dispatch("private request", primary_group="main", fallback_groups=["backup"],
                                         replay_safe=True)
                self.assertEqual([r[0] for r in calls], ["main", "backup"])
                self.assertEqual(result["status"], "PASS")
                self.assertTrue(result["api_fallback_used"])
                self.assertEqual(result["audit"][0]["category"], category)
                self.assertNotIn("private", json.dumps(result["audit"]))
                self.assertTrue(all(bound <= 3 for _, bound in calls))

    def test_terminal_errors_never_switch(self):
        for error in ("authentication", "task_error", "invalid_request"):
            router, calls = self.make(dispatch.DispatchError(error))
            result = router.dispatch(None, primary_group="main", fallback_groups=["backup"], replay_safe=True)
            self.assertEqual(result["reason"], error)
            self.assertEqual(len(calls), 1)

    def test_requires_explicit_replay_permission(self):
        router, calls = self.make(TimeoutError())
        result = router.dispatch(None, primary_group="main", fallback_groups=["backup"])
        self.assertEqual(result["reason"], "replay_not_authorized")
        self.assertEqual(len(calls), 1)

    def test_attempt_budget_caps_retries(self):
        router, calls = self.make(dispatch.DispatchError("provider_unavailable"),
                                  max_attempts=2, retries=6, failure_threshold=5)
        result = router.dispatch(None, primary_group="main", fallback_groups=["backup"], replay_safe=True)
        self.assertEqual(result["attempts"], 2)
        self.assertEqual([name for name, _ in calls], ["main", "main"])

    def test_open_circuit_and_cooldown(self):
        clock = [0]
        router, calls = self.make(dispatch.DispatchError("rate_limit", 40), now=lambda: clock[0])
        router.dispatch(None, primary_group="main")
        clock[0] = 39
        result = router.dispatch(None, primary_group="main", fallback_groups=["backup"], replay_safe=True)
        self.assertEqual(result["audit"][0]["event"], "circuit_open")
        self.assertEqual(calls[-1][0], "backup")
        clock[0] = 40
        again = router.dispatch(None, primary_group="main")
        self.assertEqual(again["attempts"], 1)

    def test_late_completion_does_not_repeat_request(self):
        clock = [0]

        def late(request, timeout_s):
            clock[0] += timeout_s + 1
            return "late"

        router = dispatch.Dispatcher([dispatch.Deployment("first", "main", "reasoner", late)],
                                     timeout=2, now=lambda: clock[0])
        result = router.dispatch(None, primary_group="main", replay_safe=True)
        self.assertEqual((result["reason"], result["attempts"]), ("adapter_deadline_exceeded", 1))

    def test_progress_preserves_failed_fixes_through_switch(self):
        initial = {"failed_fixes": 2}
        receipt = "a" * 64
        kwargs = dict(current_model="reasoner", evidence_before=receipt, evidence_after=receipt)
        first = dispatch.review_progress(initial, "diagnosis", CATALOG, **kwargs)
        next_step = dispatch.review_progress(first["progress"], "diagnosis", CATALOG, **kwargs)
        self.assertEqual(next_step["advice"]["action"], "manual_switch")
        self.assertEqual(next_step["advice"]["recommended_model"], "independent")
        self.assertFalse(next_step["host_switch_performed"])
        self.assertEqual(next_step["progress"]["failed_fixes"], 2)
        last = dispatch.review_progress(next_step["progress"], "fix_failed", CATALOG,
                                        current_model="independent")
        self.assertEqual(last["advice"]["action"], "stop")
        self.assertEqual(last["progress"]["failed_fixes"], 3)

    def test_switch_advice_excludes_unavailable_models_and_unsafe_labels(self):
        profile = {"failed_fixes": 1, "consecutive_stalls": 1}
        models = [entry | {"available": entry["id"] != "independent"} for entry in CATALOG]
        result = dispatch.review_progress(profile, "diagnosis_stalled", models, current_model="reasoner")
        self.assertEqual(result["advice"]["action"], "renew_context")
        self.assertNotEqual(result["advice"]["recommended_model"], "independent")
        unsafe = CATALOG + [dict(id="provider/" + "sk-" + "f" * 24, tier="strong", efforts=["high"])]
        with self.assertRaises(ValueError):
            dispatch.review_progress(profile, "diagnosis_stalled", unsafe, current_model="reasoner")

    def test_progress_without_new_evidence_does_not_reset_stalls(self):
        with self.assertRaises(ValueError):
            dispatch.review_progress({"consecutive_stalls": 2}, "diagnostic_progress", CATALOG)


class FallbackAuditR1Tests(unittest.TestCase):
    @staticmethod
    def adapter(calls, label, outcome):
        def invoke(request, timeout_s):
            calls.append((label, timeout_s))
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        return dispatch.Deployment(label, label, "model-" + label, invoke)

    def test_attempt_and_success_matrix(self):
        for primary, backups, attempted, succeeded in (
            ("ok", ("ok",), False, False),
            (TimeoutError(), ("ok",), True, True),
            (TimeoutError(), (dispatch.DispatchError("task_error"),), True, False),
            (TimeoutError(), (TimeoutError(),), True, False),
            (TimeoutError(), (), False, False),
            (TimeoutError(), (TimeoutError(), "ok"), True, True),
            (TimeoutError(), (TimeoutError(), TimeoutError()), True, False),
        ):
            with self.subTest(succeeded=succeeded, count=len(backups)):
                calls = []
                entries = [self.adapter(calls, "main", primary)]
                groups = ["backup" + str(i) for i in range(len(backups))]
                entries.extend(self.adapter(calls, name, outcome) for name, outcome in zip(groups, backups))
                router = dispatch.Dispatcher(entries, retries=0)
                result = router.dispatch("private input", primary_group="main",
                                         fallback_groups=groups or ["unavailable"], replay_safe=True)
                self.assertEqual(result["api_fallback_used"], succeeded)
                self.assertEqual((result["fallback_attempted"], result["fallback_succeeded"]),
                                 (attempted, succeeded))
                self.assertEqual(attempted, any(label != "main" for label, _ in calls))
                self.assertEqual(result["attempts"], len(calls))
                self.assertNotIn("private input", json.dumps(result["audit"]))

    def test_cooled_backup_is_not_an_attempt(self):
        calls = []
        router = dispatch.Dispatcher(
            [self.adapter(calls, "main", TimeoutError()),
             self.adapter(calls, "backup", dispatch.DispatchError("rate_limit", 50))],
            retries=0, now=lambda: 0)
        router.dispatch(None, primary_group="backup")
        calls.clear()
        result = router.dispatch(None, primary_group="main", fallback_groups=["backup"], replay_safe=True)
        self.assertEqual([name for name, _ in calls], ["main"])
        self.assertEqual((result["fallback_attempted"], result["fallback_succeeded"]), (False, False))
        self.assertEqual(result["audit"][-1]["event"], "circuit_open")

    def test_backup_returning_at_total_deadline_is_audited_as_failed(self):
        clock = [0]

        def late(request, timeout_s):
            clock[0] += timeout_s
            return "late response"

        router = dispatch.Dispatcher(
            [self.adapter([], "main", TimeoutError()), dispatch.Deployment("backup", "backup", "model-backup", late)],
            retries=0, timeout=2, total_timeout=2, now=lambda: clock[0])
        result = router.dispatch(None, primary_group="main", fallback_groups=["backup"], replay_safe=True)
        self.assertEqual(result["reason"], "adapter_deadline_exceeded")
        self.assertEqual((result["fallback_attempted"], result["fallback_succeeded"]), (True, False))
        self.assertEqual(result["audit"][-1]["event"], "failed")
        self.assertIsNone(result["result"])

    def test_replay_denial_and_attempt_limit_preserve_audit(self):
        calls = []
        entries = [self.adapter(calls, "main", TimeoutError()), self.adapter(calls, "backup", "ok")]
        for limits, replay in (({}, False), ({"max_attempts": 1}, True)):
            with self.subTest(replay=replay):
                router = dispatch.Dispatcher(entries, retries=0, **limits)
                result = router.dispatch(None, primary_group="main", fallback_groups=["backup"], replay_safe=replay)
                self.assertEqual(result["attempts"], 1)
                self.assertFalse(result["fallback_attempted"])
                self.assertFalse(result["fallback_succeeded"])


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(folder) / "binding.json"
        self.data = dict(identity.PUBLIC_IDENTITY, schema_version=1, host_plugin_ids={"codex": FAKE_ID})
        raw = json.dumps(self.data).encode()
        self.path.write_bytes(raw)
        self.binding = identity.load_binding(self.path, sha(raw))

    def host_fixture(self, model_events=True):
        claim, fixture = sample(observations())
        fixture["package"]["plugin_id"] = FAKE_ID
        for event in [claim["invocation"], *claim["skill"]["resources"], *claim["rule_application"]]:
            event["plugin_id"] = FAKE_ID
        for record in fixture["records"].values():
            record["source"] = "codex"
            if "plugin_id" in record["event"]:
                record["event"]["plugin_id"] = FAKE_ID
        if model_events:
            now = next(iter(fixture["records"].values()))["observed_at"]
            model = dict(run_id=claim["run"]["run_id"], observed=True, current_turn=True, source="host_event",
                         event_type="host_model_observed", evidence_ref="model-observed", model_id="reasoner", effort="high")
            switch = dict(model, evidence_ref="switch-observed", event_type="host_model_switch",
                          previous_model_id="coder", next_model_id="reasoner")
            for key, field, event in (("model", "model_observation", model), ("model_switch", "model_switch", switch)):
                claim[field] = event
                fixture["records"][event["evidence_ref"]] = dict(
                    kind=key, event=event, scope=claim["run"], source="codex", observed_at=now, expires_at=now+600)
        records = {k: json.dumps(v).encode() for k, v in fixture["records"].items()}
        return claim, runtime.EvidenceSource("codex", fixture["scope"], fixture["package"],
                                             {k: sha(v) for k, v in records.items()}, records.get, self.binding)

    def test_binding_pin_and_parser_fail_closed(self):
        with self.assertRaises(ValueError):
            identity.load_binding(self.path, "0" * 64)
        raw = self.path.read_bytes().replace(b'"schema_version": 1', b'"schema_version": 1, "schema_version": 1')
        self.path.write_bytes(raw)
        with self.assertRaises(ValueError):
            identity.load_binding(self.path, sha(raw))

    def test_private_binding_does_not_enter_public_bundle(self):
        data = package.read_bundle(package.PROJECT / "plugin")
        self.assertFalse(any(identity.PRIVATE_ID.search(raw.decode("utf-8")) for raw in data.values()))
        data["skills/moss-engineering-skill/scripts/private.binding.local.json"] = self.path.read_bytes()
        with self.assertRaises(ValueError):
            package.validate(data)
        self.assertNotIn(FAKE_ID, repr(self.binding))
        data = package.read_bundle(package.PROJECT / "plugin")
        resource = "references/local-identity.json"
        member = package.SKILL.removesuffix("SKILL.md") + resource
        data[member] = self.path.read_bytes().replace(b"plugins_", rb"\u0070lugins_")
        data[package.SKILL] += ("\n[binding](" + resource + ")\n").encode()
        with self.assertRaises(ValueError):
            package.validate(data)

    def test_public_source_contains_no_fixed_private_identifier(self):
        for directory in ("plugin", "scripts", "docs"):
            for item in (package.PROJECT / directory).rglob("*"):
                if item.is_file() and item.suffix in (".json", ".py", ".ps1", ".yaml", ".md"):
                    self.assertIsNone(identity.PRIVATE_ID.search(item.read_text(encoding="utf-8")), item.name)

    def test_approved_binding_with_independent_host_shaped_records(self):
        claim, source = self.host_fixture()
        panel = runtime.normalize(claim, source=source)
        self.assertEqual(panel["skill"]["status"], "LOADED")
        self.assertEqual(panel["evidence_state"], "TRACEABLE")
        self.assertEqual(panel["model_routing"]["actual_model"], "reasoner")
        self.assertEqual(panel["model_routing"]["switch_status"], "SWITCHED")
        self.assertNotIn(FAKE_ID, json.dumps(panel))
        self.assertNotIn(FAKE_ID, repr(source))

    def test_missing_binding_rejects_complete_forgery_in_claim_and_catalog(self):
        claim, source = self.host_fixture()
        for candidate in (None, replace(source, binding=None), replace(source, binding="environment-variable")):
            panel = runtime.normalize(claim, source=candidate)
            self.assertEqual(panel["skill"]["status"], "UNVERIFIED")
            self.assertIsNone(panel["model_routing"]["actual_model"])
            self.assertNotEqual(panel["evidence_state"], "TRACEABLE")

    def test_wrong_binding_tamper_and_cross_session_are_rejected(self):
        claim, source = self.host_fixture()
        wrong = identity.DeploymentBinding((("codex", "plugins_" + "f" * 32),))
        tampered = replace(source, fetch=lambda ref: b"modified" if ref == "model-observed" else source.fetch(ref))
        changed = dict(claim, run=claim["run"] | {"session_id": "different-session"})
        for a, b in ((claim, replace(source, binding=wrong)), (claim, tampered), (changed, source)):
            report = runtime.normalize(a, source=b)
            self.assertNotEqual(report["evidence_state"], "TRACEABLE")
            self.assertIsNone(report["model_routing"]["actual_model"])

    def test_omitted_model_record_prevents_switch_credit(self):
        claim, source = self.host_fixture()
        claim.pop("model_observation")
        report = runtime.normalize(claim, source=source)
        self.assertIsNone(report["model_routing"]["actual_model"])
        self.assertEqual(report["model_routing"]["switch_status"], "UNVERIFIED")

    def test_panel_recommendation_and_unverified_actual_are_separate(self):
        payload = observations()
        payload["run"]["actual_model"] = "invented"
        output = runtime.normalize(payload, task_profile=profile(security=2), catalog=CATALOG)
        self.assertEqual(output["model_routing"]["recommended_model"], "reasoner")
        self.assertIsNone(output["model_routing"]["actual_model"])
        self.assertIn("v0.1.5", output["panel"])

    def test_embedded_private_ids_and_opaque_references_do_not_leak(self):
        wrapped = "account_" + FAKE_ID
        payload = observations()
        payload["run"]["project_id"] = wrapped
        payload["run"]["worktree"] = "Q:/cache/" + wrapped
        payload["invocation"]["evidence_ref"] = wrapped
        output = runtime.normalize(payload)
        self.assertNotIn(FAKE_ID, json.dumps(output))
        self.assertFalse(__import__("task_scan").model_name(wrapped))
        bundle = package.read_bundle(package.PROJECT / "plugin")
        bundle[package.SKILL] += wrapped.encode()
        with self.assertRaisesRegex(ValueError, "private plugin identity"):
            package.validate(bundle)

    def test_explicit_model_identity_conflict_fails_even_with_record_pin(self):
        claim, source = self.host_fixture()
        event = claim["model_observation"]
        event["version"] = "0.0.0"
        ref = event["evidence_ref"]
        row = json.loads(source.fetch(ref))
        row["event"] = event
        record = json.dumps(row).encode()
        conflict = replace(source, pins=source.pins | {ref: sha(record)},
                           fetch=lambda key: record if key == ref else source.fetch(key))
        result = runtime.normalize(claim, source=conflict)
        self.assertIsNone(result["model_routing"]["actual_model"])
        self.assertNotEqual(result["evidence_state"], "TRACEABLE")

    def test_r1_adapter_fallback_panel_preserves_attempt_and_success(self):
        claim, source = self.host_fixture()
        now = json.loads(source.fetch("model-observed"))["observed_at"]
        for attempted, succeeded, expected in (
            (False, False, (False, False)), (True, False, (True, False)),
            (True, True, (True, True)), (False, True, (None, None)),
        ):
            with self.subTest(attempted=attempted, succeeded=succeeded):
                event = dict(run_id=claim["run"]["run_id"], observed=True, current_turn=True,
                             source="api_adapter", event_type="api_dispatch_outcome", evidence_ref="fallback-event",
                             fallback_attempted=attempted, fallback_succeeded=succeeded)
                row = dict(source="codex", kind="api_dispatch", scope=claim["run"], event=event,
                           observed_at=now, expires_at=now+600)
                original = json.dumps(row).encode()
                adapter_source = replace(source, pins=source.pins | {"fallback-event": sha(original)},
                                         fetch=lambda key: original if key == "fallback-event" else source.fetch(key))
                payload = claim | {"api_dispatch": event}
                result = runtime.normalize(payload, source=adapter_source)["model_routing"]
                self.assertEqual((result["fallback_attempted"], result["fallback_succeeded"]), expected)
                self.assertEqual(result["actual_model"], "reasoner")
                untrusted = runtime.normalize(payload)["model_routing"]
                self.assertIsNone(untrusted["fallback_attempted"])
                self.assertIsNone(untrusted["fallback_succeeded"])

    def test_binding_requires_the_correct_platform(self):
        claim, source = self.host_fixture()
        profile_binding = identity.DeploymentBinding((("chatgpt", FAKE_ID),))
        report = runtime.normalize(claim, source=replace(source, binding=profile_binding))
        self.assertEqual(report["skill"]["status"], "UNVERIFIED")
