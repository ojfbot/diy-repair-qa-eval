"""Inspect a few generated items in full alongside the judge's per-dim scores + rationale, so a
HUMAN can assess whether the judge's failures are real or whether the judge (v1, thin rubric) is
over-strict. This is the calibration-feasibility read, not a pipeline step.

Run: PYTHONPATH=src .venv/bin/python scripts/inspect_items.py [n_per_category] [variant]
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa.generate import generate_batch  # noqa: E402
from diy_repair_qa.judge import _client_and_model, load_judge_prompt, JudgeScores  # noqa: E402
from diy_repair_qa.judge import judge_prompt_version  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 1
VARIANT = sys.argv[2] if len(sys.argv) > 2 else "generator_corrected"


def judge_with_rationale(item, trace_id):
    _p, client, model = _client_and_model()
    return client.chat.completions.create(
        model=model, response_model=JudgeScores, temperature=0.0, max_tokens=1024, max_retries=2,
        messages=[{"role": "system", "content": load_judge_prompt(judge_prompt_version())},
                  {"role": "user", "content": (
                      f"question: {item.question}\nequipment_problem: {item.equipment_problem}\n"
                      f"answer: {item.answer}\ntools_required: {item.tools_required}\n"
                      f"steps: {item.steps}\nsafety_info: {item.safety_info}\ntips: {item.tips}")}],
    )


traces = generate_batch(N, variant=VARIANT)
for t in [t for t in traces if t.item]:
    it = t.item
    s = judge_with_rationale(it, t.trace_id)
    fails = [d for d in DIMENSIONS if getattr(s, d) == 0]
    print("=" * 100)
    print(f"[{t.trace_id}]  {'PASS' if not fails else 'FAIL → ' + ', '.join(fails)}")
    print(f"  Q: {it.question}")
    print(f"  problem: {it.equipment_problem}")
    print(f"  ANSWER: {it.answer}")
    print(f"  tools: {it.tools_required}")
    print(f"  steps:")
    for i, step in enumerate(it.steps, 1):
        print(f"     {i}. {step}")
    print(f"  safety_info: {it.safety_info}")
    print(f"  tips: {it.tips}")
    print(f"  --- judge dims: " + "  ".join(f"{d.split('_')[0][:4]}:{getattr(s,d)}" for d in DIMENSIONS))
    print(f"  --- judge rationale: {s.rationale}")
