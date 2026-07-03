"""The core deliverable — before/after comparison. Computes the overall failure-rate improvement
ratio between the baseline run and the corrected run, for BOTH the LLM judge and the human labels,
plus the per-dimension failure before/after. Writes before_after.json.

  improvement = (baseline_failure_rate - corrected_failure_rate) / baseline_failure_rate
  pass threshold: improvement >= 0.80

Run: PYTHONPATH=src .venv/bin/python scripts/compare.py <baseline_run> <corrected_run>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS  # noqa: E402


def _fail_rates(run_id: str, label_attr: str) -> dict | None:
    traces = [t for t in store.load_traces(run_id) if t.item and t.gate_passed and getattr(t, label_attr)]
    if not traces:
        return None
    n = len(traces)
    overall_fail = sum(1 for t in traces if not getattr(t, label_attr).overall_pass) / n
    per_dim_fail = {d: sum(1 for t in traces if getattr(getattr(t, label_attr), d) == 0) / n for d in DIMENSIONS}
    return {"n": n, "overall_fail": overall_fail, "per_dim_fail": per_dim_fail}


def _improvement(base: dict | None, corr: dict | None) -> float | None:
    if not base or not corr or base["overall_fail"] == 0:
        return None
    return round((base["overall_fail"] - corr["overall_fail"]) / base["overall_fail"], 3)


def compare(base_run: str, corr_run: str) -> dict:
    out = {"baseline_run": base_run, "corrected_run": corr_run, "labelers": {}}
    for labeler, attr in (("judge", "judge_label"), ("human", "human_label")):
        b, c = _fail_rates(base_run, attr), _fail_rates(corr_run, attr)
        imp = _improvement(b, c)
        out["labelers"][labeler] = {
            "baseline": b, "corrected": c, "improvement_ratio": imp,
            "meets_80pct_reduction": (imp is not None and imp >= 0.80),
            "corrected_overall_pass_pct": round(100 * (1 - c["overall_fail"]), 1) if c else None,
        }
    return out


def _print(o: dict) -> None:
    print(f"=== BEFORE/AFTER — baseline={o['baseline_run']}  corrected={o['corrected_run']} ===")
    for labeler, r in o["labelers"].items():
        b, c, imp = r["baseline"], r["corrected"], r["improvement_ratio"]
        if not b or not c:
            print(f"\n[{labeler}] insufficient labels (baseline={bool(b)}, corrected={bool(c)})")
            continue
        print(f"\n[{labeler}]  (baseline n={b['n']}, corrected n={c['n']})")
        print(f"  overall failure: {b['overall_fail']*100:.1f}%  →  {c['overall_fail']*100:.1f}%")
        print(f"  corrected overall PASS: {r['corrected_overall_pass_pct']}%  (target ≥80%)")
        print(f"  improvement ratio: {imp}  (target ≥0.80)  →  {'PASS ✓' if r['meets_80pct_reduction'] else 'not yet'}")
        print("  per-dim failure (baseline → corrected):")
        for d in DIMENSIONS:
            print(f"     {d:24} {b['per_dim_fail'][d]*100:5.1f}% → {c['per_dim_fail'][d]*100:5.1f}%")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: compare.py <baseline_run> <corrected_run>"); sys.exit(1)
    o = compare(sys.argv[1], sys.argv[2])
    _print(o)
    p = store.run_dir(sys.argv[2]) / "before_after.json"
    p.write_text(json.dumps(o, indent=2))
    print(f"\nwrote {p}")
