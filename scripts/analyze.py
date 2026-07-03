"""Step 5 — analysis. Aggregates judge labels, human labels, and the Step-2 gate into segment-level
metrics for one run: per-dimension pass rate (judge + human), per-dimension human↔judge agreement,
overall pass rate, and the per-category (segment) breakdown. Writes segment_metrics.json.

The per-dimension agreement table is the Phase A calibration signal: every dimension must reach
>= 80% human↔judge agreement before Phase B.

Run: PYTHONPATH=src .venv/bin/python scripts/analyze.py [run_id]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS, Category  # noqa: E402

AGREEMENT_TARGET = 80.0


def _rate(traces, label_attr, dim, value=1):
    have = [t for t in traces if getattr(t, label_attr)]
    if not have:
        return None
    return round(100 * sum(1 for t in have if getattr(getattr(t, label_attr), dim) == value) / len(have), 1)


def analyze(run_id: str) -> dict:
    traces = [t for t in store.load_traces(run_id) if t.item and t.gate_passed]
    judged = [t for t in traces if t.judge_label]
    humaned = [t for t in traces if t.human_label]
    both = [t for t in traces if t.judge_label and t.human_label]

    # per-dimension pass rate (judge) + overall
    judge_dim = {d: _rate(judged, "judge_label", d) for d in DIMENSIONS}
    judge_overall_pass = round(100 * sum(1 for t in judged if t.judge_label.overall_pass) / len(judged), 1) if judged else None
    judge_overall_fail = round(100 - judge_overall_pass, 1) if judge_overall_pass is not None else None

    # per-dimension pass rate (human) + overall
    human_dim = {d: _rate(humaned, "human_label", d) for d in DIMENSIONS}
    human_overall_pass = round(100 * sum(1 for t in humaned if t.human_label.overall_pass) / len(humaned), 1) if humaned else None

    # per-dimension human<->judge agreement (only items with BOTH labels)
    agreement = {}
    for d in DIMENSIONS:
        if both:
            agreement[d] = round(100 * sum(1 for t in both if getattr(t.human_label, d) == getattr(t.judge_label, d)) / len(both), 1)
        else:
            agreement[d] = None
    min_agreement = min([a for a in agreement.values() if a is not None], default=None)
    worst_dim = min(agreement, key=lambda d: agreement[d]) if both else None

    # segment breakdown by category (judge labels)
    segments = {}
    for cat in Category:
        seg = [t for t in judged if t.category == cat]
        if not seg:
            continue
        segments[cat.value] = {
            "n": len(seg),
            "overall_pass_pct": round(100 * sum(1 for t in seg if t.judge_label.overall_pass) / len(seg), 1),
            "per_dim_pass_pct": {d: _rate(seg, "judge_label", d) for d in DIMENSIONS},
        }

    report = {
        "run": run_id,
        "n_gated": len(traces),
        "n_judged": len(judged),
        "n_human_labeled": len(humaned),
        "n_both": len(both),
        "judge": {"overall_pass_pct": judge_overall_pass, "overall_fail_pct": judge_overall_fail, "per_dim_pass_pct": judge_dim},
        "human": {"overall_pass_pct": human_overall_pass, "per_dim_pass_pct": human_dim},
        "agreement_pct": agreement,
        "min_agreement_pct": min_agreement,
        "worst_agreement_dim": worst_dim,
        "agreement_target": AGREEMENT_TARGET,
        "phase_a_calibrated": (min_agreement is not None and min_agreement >= AGREEMENT_TARGET),
        "segments_by_category": segments,
    }
    store.run_dir(run_id).joinpath("segment_metrics.json").write_text(json.dumps(report, indent=2))
    return report


def _print(r: dict) -> None:
    print(f"=== STEP-5 ANALYSIS — {r['run']} ===")
    print(f"  gated={r['n_gated']}  judged={r['n_judged']}  human={r['n_human_labeled']}  both={r['n_both']}")
    print(f"  judge overall: {r['judge']['overall_pass_pct']}% pass / {r['judge']['overall_fail_pct']}% fail")
    print("  per-dim pass (judge | human):")
    for d in DIMENSIONS:
        print(f"     {d:24} {str(r['judge']['per_dim_pass_pct'][d]):>6} | {str(r['human']['per_dim_pass_pct'][d]):>6}")
    if r["n_both"]:
        print(f"  per-dim human↔judge agreement (target ≥{r['agreement_target']}%):")
        for d in DIMENSIONS:
            a = r["agreement_pct"][d]
            print(f"     {d:24} {a:5}%{'' if a >= r['agreement_target'] else '  <-- below'}")
        print(f"  min agreement: {r['min_agreement_pct']}% (worst: {r['worst_agreement_dim']})  →  "
              f"Phase A {'CALIBRATED ✓' if r['phase_a_calibrated'] else 'NOT yet calibrated'}")
    print("  segments by category (judge overall pass %):")
    for c, s in r["segments_by_category"].items():
        print(f"     {c:22} {s['overall_pass_pct']:5}% pass  (n={s['n']})")
    print(f"\nwrote {store.run_dir(r['run']) / 'segment_metrics.json'}")


if __name__ == "__main__":
    rid = sys.argv[1] if len(sys.argv) > 1 else store.latest_run()
    if not rid:
        print("no run found"); sys.exit(1)
    _print(analyze(rid))
