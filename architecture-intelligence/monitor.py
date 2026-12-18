"""Generate MOSS Skill Intelligence Monitor reports without changing the repository."""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4

import benchmark
import health
import watch


SHANGHAI = timezone(timedelta(hours=8))


def previous_periods(now, months):
    month = now.replace(day=1)
    periods = []
    for _ in range(months):
        month = (month - timedelta(days=1)).replace(day=1)
        periods.append(month.strftime("%Y-%m"))
    return sorted(periods)


def cell(value):
    raw = "UNVERIFIED" if value is None else str(value)
    return raw.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(
        "|", "&#124;").replace("\n", " ").replace("\r", " ").replace("[", "&#91;").replace("]", "&#93;")


def table(columns, rows):
    return ["| " + " | ".join(row) + " |" for row in [
        list(columns), ["---"] * len(columns), *([cell(value) for value in row] for row in rows),
    ]]


def health_report(rows):
    return table(("检查", "状态", "证据"), ((r["check"], r["status"], r["detail"]) for r in rows))


def watch_report(data):
    lines = ["## 开源情报", "",
             "元数据来自 GitHub 公共接口。Fork 和 Star 是采用线索，成熟度还需维护、许可、测试和实际集成证据。", ""]
    for candidate in [*data["tracked"], *data["discovered"]]:
        repo = candidate["repo"]
        lines.extend([
            f"### [{repo}](https://github.com/{repo})", "",
            f"- 分类与审查状态 · {cell(candidate['scope'])} / {candidate['review']}",
            f"- 许可 · {cell(candidate['license'])}。最近推送 · {cell(candidate['pushed_at'])}。"
            f"归档 · {cell(candidate['archived'])}。元数据 · {cell(candidate['metadata_status'])}。",
            f"- 正式 GitHub Release · {cell(candidate['release'])} / {cell(candidate['published_at'])}"
            f"（{cell(candidate['release_status'])}）。",
            f"- 采用线索 · {cell(candidate['adoption'])}；Fork {cell(candidate['forks'])}，"
            f"Star {cell(candidate['stars'])}。",
            f"- 成熟度 · {cell(candidate['maturity'])}。",
            f"- 重叠 · {cell(candidate['overlap'])}。集成收益 · {cell(candidate['benefit'])}。",
            f"- 迁移成本与风险 · {cell(candidate['cost_risk'])}。",
        ])
        if candidate.get("pinned_version"):
            lines.append(f"- MOSS 批准锁定 · {candidate['pinned_version']} / {candidate['pin_status']}。")
        lines.extend([f"- [元数据]({candidate['metadata_source']}) · "
                      f"[正式发布端点]({candidate['release_source']})", ""])
    lines.extend(["### 候选发现请求", ""] + table(
        ("范围", "状态", "来源"), ((q["category"], q["status"], q["source"]) for q in data["discovery_queries"])))
    return lines


def benchmark_report(data):
    lines = ["## Claude Code 差距证据", "",
             f"覆盖月份 · {', '.join(data['periods'])}｜状态 **{data['status']}**",
             "", "PASS 表示存在通过记录校验的成对样本。成功率限列出的任务、层次和配置。",
             "", f"记录 {len(data['records'])}，未配对 {data['unpaired']}，"
             f"无效记录 {data['invalid']}，重复登记组 {data['duplicate_groups']}。", ""]
    rows = [(c["task"], c["layer"], arm + " / " + r["harness"], r["samples"], f"{r['success_rate']:.0%}",
             f"{r['mean_quality_100']:.1f}")
            for c in data["cohorts"] for arm, r in c["arms"].items()]
    paired_tasks = {row[0] for row in rows}
    rows.extend((task["id"], "UNVERIFIED", arm, 0, None, None)
                for task in data["tasks"] if task["id"] not in paired_tasks for arm in benchmark.ARMS)
    lines.extend(table(("任务", "层次", "产品", "成对样本", "完成成功率", "质量均分 / 100"), rows))
    if data["records"]:
        lines.extend(["", "### 单次记录", ""] + table(
            ("任务", "层次 / 产品", "宿主与模型版本", "预算 ms / µUSD", "用时 ms / µUSD",
             "验收", "人工干预", "质量", "结果"),
            ((r["task"], r["layer"] + " / " + r["arm"],
              f"{r['harness']} / " + ", ".join(f"{k}={v}" for k, v in sorted(r["models"].items())),
              f"{r['budget']['time_ms']} / {r['budget']['cost_microusd']}",
              f"{r['elapsed_ms']} / {r['billed_microusd']}",
              ", ".join(f"{key}={value}" for key, value in sorted(r["checks"].items())),
              r["interventions"], r["quality_100"], r["status"])
             for r in data["records"])))
    return lines


def run_id(now):
    run = os.environ.get("GITHUB_RUN_ID", "")
    attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "")
    if re.fullmatch(r"\d{1,20}", run) and re.fullmatch(r"\d{1,8}", attempt):
        return f"{run}-{attempt}"
    return now.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:12]


def draft(data):
    lines = ["# MOSS Skill Intelligence Monitor 审批草案", "",
             "先复核本次报告及输入摘要，再提交用户审批。", ""]
    rows = data.get("health", []) + data.get("security", [])
    failures = [r for r in rows if r["status"] == "FAIL"]
    if failures:
        lines.extend(["## Issue 草案", "", "范围 · 受监控提交上发现的中断或回归。", "",
                      *[f"- {r['check']} · {r['detail']}" for r in failures],
                      "", "验收 · 复现并修复审批范围内的问题，保留同一检查的前后证据。", ""])
    needs_review = [c for c in data["watch"]["tracked"] if c.get("pin_status") == "REVIEW"]
    unverified = [r["check"] for r in rows if r["status"] == "UNVERIFIED"]
    lines.extend(["## Pull Request 提案", "",
                  "- 范围 · 经批准后为一个缺口添加证据或小范围实验。",
                  "- 现有缺口 · " + ("、".join(unverified) or "无待核实的健康项"),
                  "- 版本差异待核 · " + ("、".join(c["repo"] for c in needs_review) or "本次无已观测差异"),
                  "- 验收 · 固定实验范围，保留前后数据、权限清单、回滚步骤及 21 项载荷检查。", ""])
    return lines


def write_reports(output, provenance, data):
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": 1, "provenance": provenance, **data}
    heading = ["# MOSS Skill Intelligence Monitor", "", f"模式 · {provenance['mode']}",
               f"运行 · {provenance['run_id']}，{provenance['observed_at']}",
               f"Git HEAD · {provenance['head']}", f"输入摘要 · {provenance['source_sha256']}",
               f"采集前后输入一致 · {provenance['source_consistent']}", ""]
    lines = heading
    if "health" in data:
        lines.extend(["## 架构健康", "", *health_report(data["health"]), ""])
    if "security" in data:
        lines.extend(["## 安全扫描", "", *health_report(data["security"]), ""])
    if "watch" in data:
        lines.extend(watch_report(data["watch"]))
    if "benchmark" in data:
        lines.extend(benchmark_report(data["benchmark"]))
    outputs = {
        "report.md": "\n".join(lines).rstrip() + "\n",
        "report.json": json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
    }
    if "watch" in data:
        outputs["review-drafts.md"] = "\n".join(draft(data)).rstrip() + "\n"
    digests = []
    for name, content in outputs.items():
        raw = content.encode("utf-8")
        (output / name).write_bytes(raw)
        digests.append(f"{hashlib.sha256(raw).hexdigest()}  {name}")
    (output / "SHA256SUMS").write_bytes(("\n".join(digests) + "\n").encode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("basic", "weekly", "benchmark", "quarterly"))
    parser.add_argument("--output", required=True, type=Path, help="Output parent outside the checkout")
    parser.add_argument("--run-tests", action="store_true")
    parser.add_argument("--tool-root", type=Path)
    parser.add_argument("--semgrep-rules", type=Path)
    parser.add_argument("--semgrep-runtime-sha256")
    parser.add_argument("--require-gitleaks", action="store_true")
    parser.add_argument("--period", metavar="YYYY-MM", help="Override the benchmark period for a replay")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(health.ROOT):
        parser.error("Choose an output parent outside the repository.")
    if args.period and not re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", args.period):
        parser.error("Expected a YYYY-MM period.")
    if args.semgrep_runtime_sha256 and not re.fullmatch(r"[0-9a-fA-F]{64}", args.semgrep_runtime_sha256):
        parser.error("Expected a Semgrep SHA-256 digest.")
    now = datetime.now(timezone.utc)
    watch_token = os.environ.pop("MOSS_WATCH_TOKEN", None)
    identity = run_id(now)
    destination = output / identity
    if destination.exists():
        parser.error("This run already has a report. Use a new run attempt.")
    try:
        head = health.git("rev-parse", "HEAD").decode().strip()
        fingerprint = health.source_digest()
        data = {}
        if args.mode != "benchmark":
            data["health"] = health.audit(args.run_tests)
        if args.mode in {"weekly", "quarterly"}:
            data["security"] = health.scan(args.tool_root, args.semgrep_rules, args.semgrep_runtime_sha256)
            lookup = {row["check"]: row["status"] for row in data["security"]}
            if args.require_gitleaks and any(lookup.get("Gitleaks / " + scope) != "PASS"
                                             for scope in ("directory", "git-history")):
                data["security"].append(health.finding("Gitleaks CI coverage", "FAIL",
                                                       "Required Gitleaks scopes did not pass."))
            try:
                data["watch"] = watch.collect(now.astimezone(SHANGHAI), watch.PublicGitHub(watch_token))
            except (ValueError, KeyError, TypeError, OSError):
                data["health"].append(health.finding("开源情报", "FAIL", "监测配置或工具锁无法读取。"))
        if args.mode in {"quarterly", "benchmark"}:
            periods = ([args.period] if args.period else previous_periods(
                now.astimezone(SHANGHAI), 3 if args.mode == "quarterly" else 1))
            data["benchmark"] = benchmark.collect(periods)
        consistent = (fingerprint == health.source_digest()
                      and head == health.git("rev-parse", "HEAD").decode().strip())
        if not consistent:
            data.setdefault("health", []).append(health.finding(
                "审计输入", "FAIL", "运行期间 HEAD 或输入内容改变；请在固定检出重跑。"))
        provenance = {"head": head, "approved_baseline": health.BASELINE, "source_sha256": fingerprint,
                      "source_consistent": consistent, "observed_at": now.isoformat(timespec="seconds"),
                      "run_id": identity, "mode": args.mode}
        repo = os.environ.get("GITHUB_REPOSITORY", "")
        if re.fullmatch(watch.REPO, repo) and re.fullmatch(r"\d+-\d+", identity):
            run, attempt = identity.split("-")
            provenance["actions_run"] = f"https://github.com/{repo}/actions/runs/{run}/attempts/{attempt}"
        write_reports(destination, provenance, data)
    except (KeyError, ValueError, TypeError, OSError, subprocess.TimeoutExpired):
        print("FAIL: Monitor could not complete report generation. Verify checkout and output directory.")
        return 1

    print(f"Report written for run {identity}.")
    if any(row["status"] == "FAIL" for key in ("health", "security") for row in data.get(key, [])):
        return 1
    if data.get("benchmark", {}).get("invalid") or data.get("benchmark", {}).get("duplicate_groups"):
        return 1
    if args.mode in {"weekly", "quarterly"} and (any(
        candidate["metadata_status"] != "observed"
        or candidate["release_status"] not in {"observed", "no-stable-github-release"}
        for candidate in data.get("watch", {}).get("tracked", []) + data.get("watch", {}).get("discovered", [])
    ) or any(q["status"] != "observed" for q in data.get("watch", {}).get("discovery_queries", []))):
        print("UNVERIFIED: One or more upstream observations were unavailable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
