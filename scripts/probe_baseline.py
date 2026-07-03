"""Slice-0 probe: generate a small batch with the baseline prompt, judge it, and print the overall +
per-dimension failure rate. Used to TUNE the baseline prompt into the reducible ~25-35% band before
scaling to the full 50. Does NOT persist a run or apply the Step-2 gate — it's a fast read.

Run: PYTHONPATH=src .venv/bin/python scripts/probe_baseline.py [n_per_category]
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa.generate import generate_batch  # noqa: E402
from diy_repair_qa.judge import try_judge_item  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 2  # per category; 2×5 = 10 items
VARIANT = sys.argv[2] if len(sys.argv) > 2 else "generator_baseline"

print(f"generating {N}/category ({VARIANT}) on the local generator…")
traces = generate_batch(N, variant=VARIANT)
items = [t for t in traces if t.item]
print(f"  generated {len(items)}/{len(traces)} structurally-valid items "
      f"({len(traces) - len(items)} malformed/failed)")

print("judging with judge_v1 (Claude Haiku, temp 0.0)…")
labels = []
for t in items:
    lab = try_judge_item(t.item, t.trace_id)
    if lab:
        labels.append((t, lab))
        flag = "PASS" if lab.overall_pass else "FAIL"
        fails = [d for d in DIMENSIONS if getattr(lab, d) == 0]
        print(f"  {t.trace_id:22} {flag}  {('fails: ' + ', '.join(fails)) if fails else ''}")

n = len(labels)
if not n:
    print("no labels — check ANTHROPIC_API_KEY / Ollama")
    sys.exit(1)

print(f"\n=== BASELINE PROBE — {n} items judged ===")
for d in DIMENSIONS:
    passes = sum(1 for _, lab in labels if getattr(lab, d) == 1)
    print(f"  {d:24} pass {passes}/{n}  ({round(100*passes/n)}%)")
overall_pass = sum(1 for _, lab in labels if lab.overall_pass)
fail_rate = round(100 * (n - overall_pass) / n, 1)
print(f"  {'OVERALL (all 6 pass)':24} pass {overall_pass}/{n}  fail-rate {fail_rate}%")
print(f"\ntarget baseline band: 25-35% overall failure (reducible). current: {fail_rate}%")
