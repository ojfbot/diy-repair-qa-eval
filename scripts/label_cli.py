"""Step 3 — human labeling via CLI (the brief's mandated form). Blind to the LLM judge.

Quick-mode: every dimension defaults to PASS; you flag only the misses. Captures the 6 binary
dimensions + an optional free-text note. Resumes (skips already-labeled items). Only items that
cleared the Step-2 gate (gate_passed) are presented.

Run: PYTHONPATH=src .venv/bin/python scripts/label_cli.py [run_id] [--limit N]
"""

import argparse
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS, LabelRecord  # noqa: E402

DIM_LABELS = {
    "answer_completeness": "D1 Completeness", "safety_specificity": "D2 Safety", "tool_realism": "D3 Tools",
    "scope_appropriateness": "D4 Scope", "context_clarity": "D5 Context", "tip_usefulness": "D6 Tips",
}
DIM_HINTS = {
    "answer_completeness": "enough to finish the repair end to end?",
    "safety_specificity": "names the SPECIFIC hazard + precaution (not 'be careful')?",
    "tool_realism": "only homeowner / <$50 hardware-store tools?",
    "scope_appropriateness": "DIY-doable, or clearly refers out (gas/panel)?",
    "context_clarity": "addresses the specific equipment_problem?",
    "tip_usefulness": "non-obvious, task-specific tip (not a restated step)?",
}


def show(t, i, n):
    m = t.item
    print("=" * 72)
    print(f"[{i}/{n}]  {t.trace_id}  ·  {t.category.value}")
    print("-" * 72)
    print(f"Q: {m.question}\n\nA: {m.answer}\n")
    print(f"problem: {m.equipment_problem}")
    print(f"tools:   {', '.join(m.tools_required)}")
    print("steps:   " + " | ".join(m.steps))
    print(f"safety:  {m.safety_info}")
    print("tips:    " + " | ".join(m.tips))
    print("-" * 72)
    for j, d in enumerate(DIMENSIONS, 1):
        print(f"  {j}={DIM_LABELS[d]:18} {DIM_HINTS[d]}")


def main():
    ap = argparse.ArgumentParser(description="Blind human labeler (6 dimensions, default-pass).")
    ap.add_argument("run", nargs="?", default=None, help="run id (default: latest)")
    ap.add_argument("--limit", type=int, default=None, help="stop after N labels")
    args = ap.parse_args()

    run = args.run or store.latest_run()
    if not run:
        print("no runs found — generate a batch first.")
        return
    traces = [t for t in store.load_traces(run) if t.item and t.gate_passed]
    todo = [t for t in traces if t.human_label is None]
    print(f"\nrun {run}: {len(todo)} unlabeled / {len(traces)} gate-passed items.")
    print("default = all PASS; type the numbers of the dims that FAIL.\n")

    done = 0
    for i, t in enumerate(todo, 1):
        if args.limit and done >= args.limit:
            break
        show(t, i, len(todo))
        raw = input("FAIL which dims? (1-6 space-sep · Enter=all pass · s=skip · q=quit): ").strip().lower()
        if raw == "q":
            break
        if raw == "s":
            continue
        fails = {int(x) for x in raw.split() if x.isdigit() and 1 <= int(x) <= 6}
        dims = {d: (0 if (k + 1) in fails else 1) for k, d in enumerate(DIMENSIONS)}
        note = input("Note (optional, Enter to skip): ").strip() or None
        rec = LabelRecord.from_dims(t.trace_id, "human", dims, notes=note)
        store.upsert_human_label(run, t.trace_id, rec)
        done += 1
        print(f"  ✓ saved — {'PASS' if rec.overall_pass else 'FAIL'}\n")

    labeled = sum(1 for t in store.load_traces(run) if t.human_label)
    print(f"\nlabeled {done} this session · {labeled}/{len(traces)} total for run {run}.")


if __name__ == "__main__":
    main()
