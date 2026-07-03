"""Step 2 — data-quality gate. Runs the full first-pass gate on a generated run and DROPS items that
fail (updates each TraceRecord's gate_passed / gate_failures and re-saves items.jsonl, so only gated
items advance to Steps 3-4). Writes a gate_report.json and prints a summary.

Per-item checks (drop on fail): structural (Pydantic 7-field) + per-dimension pre-checks (precheck.py).
Batch checks: near-duplicate dedup (drop later dupe) + category distribution vs the uniform-20%
benchmark (each category >= 20%, tolerance >= 18%).

Run: PYTHONPATH=src .venv/bin/python scripts/gate_report.py [run_id]
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.precheck import precheck_item  # noqa: E402
from diy_repair_qa.schema import Category  # noqa: E402

DUP_THRESHOLD = 0.85
DIST_MIN_PCT = 20.0      # benchmark uniform target
DIST_TOLERANCE_PCT = 18.0  # acceptable floor (within tolerance)


def _structural_failures(item) -> list[str]:
    """Re-assert the structural contract for the report (Pydantic already enforced it at generation)."""
    f = []
    if len(item.steps) < 3:
        f.append("structural_steps<3")
    if len(item.tools_required) < 1:
        f.append("structural_tools<1")
    if len(item.tips) < 1:
        f.append("structural_tips<1")
    if not item.safety_info.strip():
        f.append("structural_safety_empty")
    return f


def run_gate(run_id: str) -> dict:
    traces = store.load_traces(run_id)
    have_item = [t for t in traces if t.item is not None]
    n_generated = len(traces)
    n_items = len(have_item)

    # --- per-item checks: structural + per-dim pre-checks ---
    drop_counts: Counter = Counter()
    for t in traces:
        if t.item is None:
            t.gate_passed = False
            if "generation_failed_or_malformed" not in t.gate_failures:
                t.gate_failures = ["generation_failed_or_malformed"]
            drop_counts["generation_failed_or_malformed"] += 1
            continue
        fails = _structural_failures(t.item) + precheck_item(t.item)
        t.gate_failures = fails
        t.gate_passed = not fails
        for f in fails:
            drop_counts[f] += 1

    # --- batch check: near-duplicate questions (drop the LATER item of each dup pair) ---
    survivors = [t for t in traces if t.gate_passed]
    dup_pairs = []
    dropped_dup_ids: set[str] = set()
    for i in range(len(survivors)):
        if survivors[i].trace_id in dropped_dup_ids:
            continue
        for j in range(i + 1, len(survivors)):
            if survivors[j].trace_id in dropped_dup_ids:
                continue
            if SequenceMatcher(None, survivors[i].item.question, survivors[j].item.question).ratio() > DUP_THRESHOLD:
                dup_pairs.append((survivors[i].trace_id, survivors[j].trace_id))
                dropped_dup_ids.add(survivors[j].trace_id)
    for t in traces:
        if t.trace_id in dropped_dup_ids:
            t.gate_passed = False
            t.gate_failures = t.gate_failures + ["dedup_near_duplicate"]
            drop_counts["dedup_near_duplicate"] += 1

    # --- batch check: category distribution among GATE-PASSED items ---
    passed = [t for t in traces if t.gate_passed]
    n_passed = len(passed)
    dist = Counter(t.category.value for t in passed)
    dist_report = {}
    distribution_ok = True
    for c in Category:
        cnt = dist.get(c.value, 0)
        pct = round(100 * cnt / n_passed, 1) if n_passed else 0.0
        ok = pct >= DIST_TOLERANCE_PCT
        distribution_ok = distribution_ok and ok
        dist_report[c.value] = {"n": cnt, "pct": pct, "meets_threshold": ok}

    # structural validity rate (brief target >= 95%): items that pass structural / generated
    structural_valid = sum(1 for t in have_item if not _structural_failures(t.item))
    schema_valid_pct = round(100 * structural_valid / n_generated, 1) if n_generated else 0.0

    report = {
        "run": run_id,
        "n_generated": n_generated,
        "n_structurally_valid_items": n_items,
        "schema_valid_pct": schema_valid_pct,
        "n_gate_passed": n_passed,
        "gate_pass_rate_pct": round(100 * n_passed / n_generated, 1) if n_generated else 0.0,
        "drops_by_check": dict(drop_counts),
        "near_duplicate_pairs": len(dup_pairs),
        "category_distribution": dist_report,
        "distribution_meets_benchmark": distribution_ok,
        "thresholds": {"dup_ratio": DUP_THRESHOLD, "dist_min_pct": DIST_MIN_PCT, "dist_tolerance_pct": DIST_TOLERANCE_PCT},
    }
    store.save_traces(run_id, traces)  # persist gate decisions so Steps 3-4 filter on gate_passed
    store.refresh_meta(run_id)
    store.run_dir(run_id).joinpath("gate_report.json").write_text(json.dumps(report, indent=2))
    return report


def _print(report: dict) -> None:
    print(f"=== STEP-2 DATA-QUALITY GATE — {report['run']} ===")
    print(f"  generated: {report['n_generated']}   structurally-valid: {report['n_structurally_valid_items']}"
          f"   schema-valid: {report['schema_valid_pct']}% (target >=95%)")
    print(f"  gate-passed: {report['n_gate_passed']}/{report['n_generated']} ({report['gate_pass_rate_pct']}%)")
    print("  drops by check:")
    for k, v in sorted(report["drops_by_check"].items(), key=lambda kv: -kv[1]):
        print(f"     {k:30} {v}")
    print(f"  near-duplicate pairs (>{report['thresholds']['dup_ratio']}): {report['near_duplicate_pairs']}")
    print("  category distribution among gate-passed (target >=20%, tol >=18%):")
    for c, d in report["category_distribution"].items():
        flag = "" if d["meets_threshold"] else "  <-- UNDER threshold"
        print(f"     {c:22} {d['n']:3}  {d['pct']:5}%{flag}")
    print(f"  distribution meets benchmark: {report['distribution_meets_benchmark']}")
    print(f"\nwrote {store.run_dir(report['run']) / 'gate_report.json'}")


if __name__ == "__main__":
    rid = sys.argv[1] if len(sys.argv) > 1 else store.latest_run("baseline")
    if not rid:
        print("no run found — generate a baseline run first")
        sys.exit(1)
    _print(run_gate(rid))
