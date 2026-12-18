"""Monitor contract tests. Benchmark records used here are synthetic."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import benchmark
import health
import monitor
import watch


class HealthTests(unittest.TestCase):
    def test_marketplace_baseline(self):
        self.assertEqual(health.validate_marketplace()["status"], "PASS")

    def test_unknown_host_evidence_without_receipts(self):
        with TemporaryDirectory() as directory, patch.object(health, "MONITOR", Path(directory)):
            (Path(directory) / "host-evidence.json").write_text(
                '{"xmjy":null,"handoff":null,"activation":null}', encoding="utf-8")
            self.assertEqual([row["status"] for row in health.host_evidence()], ["UNVERIFIED"] * 3)

    def test_failure_archives_summary_and_sets_nonzero(self):
        with TemporaryDirectory() as temp, patch.object(
                health, "audit", return_value=[health.finding("Marketplace", "FAIL", "Fixture failure")]), patch.object(
                sys, "argv", ["monitor.py", "basic", "--output", temp]):
            self.assertEqual(monitor.main(), 1)
            report, = Path(temp).glob("*/report.json")
            data = json.loads(report.read_bytes())
            self.assertEqual(data["health"][0]["status"], "FAIL")
            self.assertTrue(data["provenance"]["source_consistent"])


class WatchTests(unittest.TestCase):
    def test_rejected_read_token_falls_back_to_the_public_endpoint(self):
        client = watch.PublicGitHub("synthetic")
        rejected = HTTPError(watch.API, 401, "rejected", {}, None)
        limited = HTTPError(watch.API, 429, "limited", {}, None)
        with patch.object(client.opener, "open", side_effect=(rejected, limited)) as request:
            self.assertEqual(client.get("/repos/example/project"), (None, "http-429"))
            first, second = (call.args[0] for call in request.call_args_list)
            self.assertEqual(first.get_header("Authorization"), "Bearer synthetic")
            self.assertIsNone(second.get_header("Authorization"))
        with self.assertRaises(ValueError):
            client.get("//example.org/project")

    def test_metadata_payload_is_projected_and_stable_release_is_checked(self):
        class Client:
            def get(self, path):
                if path.endswith("/latest"):
                    return {"tag_name": "<script>ignored</script>", "draft": False,
                            "prerelease": False, "published_at": "2026-12-18T01:00:00Z"}, "observed"
                return {"full_name": "example/project", "private": False,
                        "description": "unsafe external prose", "stargazers_count": 20,
                        "license": {"spdx_id": "MIT"}}, "observed"

        result = watch.metadata(Client(), "example/project")
        self.assertEqual(result["license"], "MIT")
        self.assertEqual(result["release_status"], "invalid-response")
        self.assertNotIn("unsafe external prose", json.dumps(result))
        self.assertIsNone(watch.repository("example/.."))

    def test_rate_limit_preserves_rows_and_pins(self):
        class Client:
            def get(self, path):
                return None, "rate-limit"

        report = watch.collect(datetime.now(timezone.utc), Client())
        self.assertGreater(len(report["tracked"]), 10)
        self.assertEqual(report["discovered"], [])
        self.assertTrue(all(item["metadata_status"] == "rate-limit" for item in report["tracked"]))
        self.assertEqual({item["pin_status"] for item in report["tracked"] if item.get("lock")}, {"UNVERIFIED"})

    def test_discovery_discards_nonpublic_items_even_with_a_token(self):
        class Client:
            def get(self, path):
                if "is%3Apublic" not in path:
                    raise AssertionError("Missing public search filter.")
                return {"items": [
                    {"full_name": "example/private", "fork": False, "private": True},
                    {"full_name": "example/unknown", "fork": False},
                    {"full_name": "example/public", "fork": False, "private": False},
                ]}, "observed"

        additions, _ = watch.discover(Client(), set(), datetime.now(timezone.utc))
        self.assertEqual([item["repo"] for item in additions], ["example/public"])


class BenchmarkTests(unittest.TestCase):
    def fixture(self, arm):
        catalog, digest = benchmark.task_catalog()
        task = catalog["tasks"][0]
        return {
            "schema": 1, "day": "2026-11-10", "trial": 1, "task": task["id"],
            "spec_sha256": digest, "repository": benchmark.REPOSITORY, "commit": health.BASELINE,
            "layer": "end-to-end", "arm": arm, "authorization": "synthetic", "harness": "synthetic-v1",
            "models": {"main": "synthetic-model-v1"}, "profile_sha256": "a" * 64,
            "permissions": task["permissions"], "acceptance": "b" * 64,
            "budget": {"time_ms": 5000, "cost_microusd": 1_000_000},
            "elapsed_ms": 4500, "billed_microusd": 900_000, "interventions": 0,
            "checks": {name: "PASS" for name in task["checks"]},
            "quality": dict.fromkeys(benchmark.QUALITY, 4),
            "evidence": {"receipt_sha256": "c" * 64, "acceptance_sha256": "d" * 64, "review_sha256": "e" * 64},
        }

    def save(self, directory, name, record):
        (directory / (name + ".json")).write_text(json.dumps(record), encoding="utf-8")

    def test_pair_matches_and_budget_overrun_counts_as_failure(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            a, b = [self.fixture(arm) for arm in benchmark.ARMS]
            b["elapsed_ms"] = 5001
            self.save(directory, "a", a)
            self.save(directory, "b", b)
            report = benchmark.collect(["2026-11"], directory)
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["cohorts"][0]["arms"][benchmark.ARMS[0]]["success_rate"], 1)
            self.assertEqual(report["cohorts"][0]["arms"][benchmark.ARMS[1]]["success_rate"], 0)

    def test_mismatched_budget_and_duplicate_cannot_score(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            a, b = [self.fixture(arm) for arm in benchmark.ARMS]
            b["budget"]["time_ms"] = 9000
            self.save(directory, "a", a)
            self.save(directory, "b", b)
            report = benchmark.collect(["2026-11"], directory)
            self.assertEqual(report["status"], "UNVERIFIED")
            self.assertEqual(report["unpaired"], 2)
            self.save(directory, "duplicate", a)
            self.assertEqual(benchmark.collect(["2026-11"], directory)["duplicate_groups"], 1)

    def test_bad_records_are_counted_without_echoing_content(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            record = self.fixture(benchmark.ARMS[0])
            record["quality"]["evidence"] = True
            self.save(directory, "invalid", record)
            report = benchmark.collect(["2026-11"], directory)
            self.assertEqual(report["invalid"], 1)
            self.assertEqual(report["records"], [])
            self.assertEqual(report["status"], "UNVERIFIED")


class ReportTests(unittest.TestCase):
    def test_no_credentials_and_two_attempts_produce_immutable_reports(self):
        env = {k: v for k, v in os.environ.items() if "TOKEN" not in k and "API_KEY" not in k}
        with TemporaryDirectory() as temp:
            env.update(GITHUB_RUN_ID="123", GITHUB_RUN_ATTEMPT="1")
            args = [sys.executable, "-B", "architecture-intelligence/monitor.py", "benchmark",
                    "--period", "2026-11", "--output", temp]
            first = subprocess.run(args, cwd=health.ROOT, env=env, capture_output=True, timeout=30)
            self.assertEqual(first.returncode, 0, first.stdout)
            path = Path(temp) / "123-1"
            original = (path / "report.json").read_bytes()
            self.assertEqual(json.loads(original)["benchmark"]["status"], "UNVERIFIED")
            self.assertEqual(json.loads(original)["benchmark"]["cohorts"], [])
            again = subprocess.run(args, cwd=health.ROOT, env=env, capture_output=True, timeout=30)
            self.assertNotEqual(again.returncode, 0)
            env["GITHUB_RUN_ATTEMPT"] = "2"
            second = subprocess.run(args, cwd=health.ROOT, env=env, capture_output=True, timeout=30)
            self.assertEqual(second.returncode, 0)
            self.assertEqual((path / "report.json").read_bytes(), original)
            self.assertTrue((Path(temp) / "123-2/report.json").is_file())
            digest = hashlib.sha256(original).hexdigest()
            self.assertIn(digest + "  report.json", (path / "SHA256SUMS").read_text())

    def test_prior_months_cross_year(self):
        self.assertEqual(monitor.previous_periods(datetime(2027, 1, 5), 3),
                         ["2026-10", "2026-11", "2026-12"])


if __name__ == "__main__":
    unittest.main()
