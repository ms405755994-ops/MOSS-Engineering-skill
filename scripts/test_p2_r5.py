"""Simulated model catalogs and package contracts for the R5 candidate."""
import json
import re
import unittest

import package_plugin as package


CATALOG = [
    {"id": "economical", "tier": "economical", "efforts": ["medium"]},
    {"id": "general", "tier": "general", "efforts": ["medium", "high"]},
    {"id": "reasoner-a", "tier": "strong", "efforts": ["high", "xhigh"]},
    {"id": "reasoner-b", "tier": "strong", "efforts": ["high"]},
]


class ModelPolicyTests(unittest.TestCase):
    def route(self, difficulty, **kwargs):
        from model_routing import route
        return route(difficulty, kwargs.pop("catalog", CATALOG), **kwargs)

    def test_simple_uses_medium_and_avoids_high_tier(self):
        selected = self.route("simple")
        self.assertEqual((selected["recommended_model"], selected["recommended_effort"]), ("economical", "medium"))
        for key in ("difficulty", "backup_model", "basis", "upgrade_condition", "switch_condition"):
            self.assertIn(key, selected)

    def test_regular_preferred_only_if_available_and_complex_uses_high(self):
        self.assertEqual(self.route("regular", preferred_model="general")["recommended_model"], "general")
        self.assertEqual(self.route("complex")["recommended_effort"], "high")

    def test_critical_needs_independent_backup_when_available(self):
        selected = self.route("critical")
        self.assertEqual(selected["recommended_model"], "reasoner-a")
        self.assertEqual(selected["backup_model"], "reasoner-b")

    def test_two_stalls_offer_different_reasoner_without_switching_it(self):
        from model_routing import record_outcome
        state = record_outcome({}, "fix_failed", "reinstall")
        state = record_outcome(state, "diagnosis_stalled")
        state = record_outcome(state, "diagnosis_stalled")
        picked = self.route("complex", current_model="reasoner-a", progress=state, can_switch=True)
        self.assertEqual((picked["action"], picked["recommended_model"]), ("recommend_switch", "reasoner-b"))
        self.assertEqual(picked["failed_fixes"], 1)

    def test_no_switch_capability_reports_manual_switch(self):
        picked = self.route("complex", current_model="reasoner-a", progress={"consecutive_stalls": 2})
        self.assertEqual(picked["action"], "manual_switch")

    def test_three_failed_fixes_stop_even_with_fresh_model(self):
        from model_routing import record_outcome
        state = {}
        for approach in ("route-a", "route-b", "route-c"):
            state = record_outcome(state, "fix_failed", approach)
        result = self.route("complex", current_model="reasoner-b", progress=state)
        self.assertEqual((result["status"], result["action"], result["failed_fixes"]), ("BLOCKED", "stop", 3))

    def test_progress_preserves_failed_fix_count_and_excised_approaches(self):
        from model_routing import record_outcome
        state = record_outcome({}, "fix_failed", "reinstall-deps")
        state = record_outcome(state, "diagnostic_progress", "collect error evidence")
        self.assertEqual(state["failed_fixes"], 1)
        self.assertEqual(state["consecutive_stalls"], 0)
        picked = self.route("regular", current_model="reasoner-b", progress=state, proposed_approach="reinstall-deps")
        self.assertEqual(picked["action"], "reject_repeat")

    def test_unavailable_model_falls_back_and_missing_catalog_unverified(self):
        self.assertEqual(self.route("regular", preferred_model="nonexistent")["recommended_model"], "general")
        missing = self.route("simple", catalog=None)
        self.assertEqual(missing["status"], "UNVERIFIED")
        self.assertIsNone(missing["recommended_model"])
        self.assertEqual(self.route("complex", catalog=CATALOG[:1])["status"], "BLOCKED")

    def test_no_alternate_strong_model_uses_fresh_context(self):
        route = self.route("architecture", catalog=CATALOG[2:3], current_model="reasoner-a",
                           progress={"consecutive_stalls": 2})
        self.assertEqual((route["action"], route["recommended_effort"]), ("renew_context", "xhigh"))


class BundleTests(unittest.TestCase):
    def test_tools_and_portable_lock_are_packaged_from_canonical_sources(self):
        bundle = package.read_bundle(package.PROJECT / "plugin")
        directory = package.SKILL.removesuffix("SKILL.md")
        for name in ("validate-toolchain.ps1", "run-security-scan.ps1", "model_routing.py"):
            self.assertEqual(bundle[directory + "scripts/" + name],
                             (package.PROJECT / "scripts" / name).read_bytes())
        lock = bundle[directory + "scripts/P2_TOOLCHAIN_LOCK.yaml"]
        self.assertEqual(lock, (package.PROJECT / "docs/P2_TOOLCHAIN_LOCK.yaml").read_bytes())
        self.assertIn(b"references/model-routing.md", bundle[package.SKILL])
        self.assertEqual(package.validate(bundle), json.loads(bundle["plugin.json"])["version"])

    def test_bundle_contains_no_development_identity_or_absolute_path(self):
        bundle = package.read_bundle(package.PROJECT / "plugin")
        forbidden_locations = (
            rb"(?i)(?<![a-z0-9])[a-z]:[/\\]+Users[/\\]+",
            rb"(?i)(?<![a-z0-9])[a-z]:[/\\]+(?:[^/\\\r\n]+[/\\]+)*moss-engineering-skill(?:[/\\]|[ \r\n\x60]|$)",
            rb"(?i)\bprofiles[/\\]+[^/\\\r\n]+[/\\]+codex(?:[/\\]|[ \r\n\x60]|$)",
        )
        for name, content in bundle.items():
            for pattern in forbidden_locations:
                self.assertIsNone(re.search(pattern, content), f"Machine-specific path in {name}")
