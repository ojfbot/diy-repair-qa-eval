"""Step 5 — the 5 required visualizations → visualizations/*.png.

  1  per-dimension pass rate (judge), baseline vs corrected
  2  segment heatmap (category × dimension, baseline failure %)
  3  human vs judge agreement per dimension (before vs after Phase A), with 80% line
  4  category distribution of the generated set vs the uniform-20% benchmark
  5  before/after: overall + per-dimension failure, baseline vs corrected

Run: PYTHONPATH=src .venv/bin/python scripts/make_charts.py [baseline_run] [corrected_run]
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS, Category, LabelRecord  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "visualizations"
OUT.mkdir(exist_ok=True)
RED, INK, GREY, BLUE = "#e5481f", "#1a1a1a", "#c9c9c9", "#3b6ea5"
SHORT = ["D1 Compl", "D2 Safety", "D3 Tools", "D4 Scope", "D5 Ctx", "D6 Tips"]
plt.rcParams.update({"font.family": "monospace", "axes.spines.top": False, "axes.spines.right": False})

BASE = sys.argv[1] if len(sys.argv) > 1 else store.latest_run("baseline")
CORR = sys.argv[2] if len(sys.argv) > 2 else store.latest_run("corrected")


def judged(rid):
    return [t for t in store.load_traces(rid) if t.item and t.gate_passed and t.judge_label] if rid else []


def pass_rate(traces, d):
    return sum(1 for t in traces if getattr(t.judge_label, d) == 1) / len(traces) * 100 if traces else 0


def fail_rate(traces, d):
    return sum(1 for t in traces if getattr(t.judge_label, d) == 0) / len(traces) * 100 if traces else 0


b, c = judged(BASE), judged(CORR)
print(f"charts from baseline={BASE} (n={len(b)})  corrected={CORR} (n={len(c)})")

# 1 — per-dimension PASS rate: baseline vs corrected (judge)
fig, ax = plt.subplots(figsize=(9, 5))
x = range(len(DIMENSIONS))
ax.bar([i - 0.2 for i in x], [pass_rate(b, d) for d in DIMENSIONS], 0.4, label="baseline", color=GREY)
if c:
    ax.bar([i + 0.2 for i in x], [pass_rate(c, d) for d in DIMENSIONS], 0.4, label="corrected", color=RED)
ax.set_xticks(list(x)); ax.set_xticklabels(SHORT); ax.set_ylabel("pass rate %"); ax.set_ylim(0, 100)
ax.set_title("Per-dimension PASS rate: baseline vs corrected (judge=Haiku)", weight="bold")
ax.legend(); fig.tight_layout(); fig.savefig(OUT / "1_per_dimension_pass_rate.png", dpi=130); plt.close(fig)

# 2 — segment heatmap (category × dimension, baseline failure %)
cats = [cat for cat in Category if any(t.category == cat for t in b)]
M = [[fail_rate([t for t in b if t.category == cat], d) for d in DIMENSIONS] for cat in cats]
fig, ax = plt.subplots(figsize=(9, 5.5))
im = ax.imshow(M or [[0]], cmap="Reds", aspect="auto", vmin=0, vmax=100)
ax.set_xticks(range(len(DIMENSIONS))); ax.set_xticklabels(SHORT)
ax.set_yticks(range(len(cats))); ax.set_yticklabels([c.value for c in cats])
for i in range(len(cats)):
    for j in range(len(DIMENSIONS)):
        ax.text(j, i, f"{M[i][j]:.0f}", ha="center", va="center",
                color="white" if M[i][j] > 55 else INK, fontsize=8)
ax.set_title("Baseline failure rate % by category × dimension", weight="bold")
fig.colorbar(im, label="failure %"); fig.tight_layout(); fig.savefig(OUT / "2_segment_heatmap.png", dpi=130); plt.close(fig)


# 3 — human vs judge agreement per dimension, before (judge_v1) vs after (final) Phase A
def agreement_for_snapshot(rid, snap_name):
    """agreement per dim between human labels and a snapshotted judge version, on items with both."""
    snap = store.run_dir(rid) / snap_name
    if not snap.exists():
        return None
    jl = {LabelRecord.model_validate_json(l).trace_id: LabelRecord.model_validate_json(l)
          for l in snap.read_text().splitlines() if l.strip()}
    hl = {t.trace_id: t.human_label for t in store.load_traces(rid) if t.human_label}
    common = [tid for tid in jl if tid in hl]
    if not common:
        return None
    return [sum(1 for tid in common if getattr(hl[tid], d) == getattr(jl[tid], d)) / len(common) * 100 for d in DIMENSIONS]


snaps = sorted((store.run_dir(BASE)).glob("judge_v*.jsonl")) if BASE else []
before = agreement_for_snapshot(BASE, snaps[0].name) if snaps else None
after = agreement_for_snapshot(BASE, snaps[-1].name) if snaps else None
fig, ax = plt.subplots(figsize=(9, 5))
x = range(len(DIMENSIONS))
if before:
    ax.bar([i - 0.2 for i in x], before, 0.4, label=f"before ({snaps[0].stem})", color=GREY)
if after:
    ax.bar([i + 0.2 for i in x], after, 0.4, label=f"after ({snaps[-1].stem})", color=BLUE)
ax.axhline(80, ls="--", color=INK, lw=1); ax.text(len(DIMENSIONS) - 1.2, 81, "80% target", fontsize=8)
ax.set_xticks(list(x)); ax.set_xticklabels(SHORT); ax.set_ylabel("agreement %"); ax.set_ylim(0, 100)
ax.set_title("Human vs Judge agreement per dimension — Phase A", weight="bold")
if before or after:
    ax.legend()
fig.tight_layout(); fig.savefig(OUT / "3_judge_agreement.png", dpi=130); plt.close(fig)

# 4 — category distribution of generated set vs uniform-20% benchmark (side-by-side)
bench_path = Path(__file__).resolve().parents[1] / "data" / "benchmark_dist.json"
gen = Counter(t.category.value for t in store.load_traces(BASE) if t.item) if BASE else Counter()
total = sum(gen.values()) or 1
cats_all = [c.value for c in Category]
gen_pct = [gen.get(cv, 0) / total * 100 for cv in cats_all]
if bench_path.exists():
    bench = json.loads(bench_path.read_text())
    bt = sum(bench.values()) or 1
    bench_pct = [bench.get(cv, 0) / bt * 100 for cv in cats_all]
else:
    bench_pct = [20.0] * len(cats_all)  # benchmark is uniform 20% per category
fig, ax = plt.subplots(figsize=(9, 5))
x = range(len(cats_all))
ax.bar([i - 0.2 for i in x], gen_pct, 0.4, label="generated", color=RED)
ax.bar([i + 0.2 for i in x], bench_pct, 0.4, label="benchmark", color=GREY)
ax.axhline(20, ls="--", color=INK, lw=1)
ax.set_xticks(list(x)); ax.set_xticklabels(cats_all, rotation=20, ha="right"); ax.set_ylabel("% of dataset")
ax.set_title("Category distribution: generated vs benchmark (uniform 20%)", weight="bold")
ax.legend(); fig.tight_layout(); fig.savefig(OUT / "4_category_distribution.png", dpi=130); plt.close(fig)

# 5 — before/after: overall + per-dimension failure paired bars
fig, ax = plt.subplots(figsize=(10, 5))
labels5 = ["overall"] + SHORT
bvals = [sum(1 for t in b if not t.judge_label.overall_pass) / len(b) * 100 if b else 0] + [fail_rate(b, d) for d in DIMENSIONS]
cvals = [sum(1 for t in c if not t.judge_label.overall_pass) / len(c) * 100 if c else 0] + [fail_rate(c, d) for d in DIMENSIONS]
x = range(len(labels5))
ax.bar([i - 0.2 for i in x], bvals, 0.4, label="baseline", color=GREY)
if c:
    ax.bar([i + 0.2 for i in x], cvals, 0.4, label="corrected", color=RED)
ax.set_xticks(list(x)); ax.set_xticklabels(labels5, rotation=20, ha="right"); ax.set_ylabel("failure rate %")
bo = bvals[0]; co = cvals[0]
ax.set_title(f"Before/after failure: overall {bo:.0f}% → {co:.0f}%", weight="bold")
ax.legend(); fig.tight_layout(); fig.savefig(OUT / "5_before_after.png", dpi=130); plt.close(fig)

print("wrote:", *(p.name for p in sorted(OUT.glob("*.png"))))
