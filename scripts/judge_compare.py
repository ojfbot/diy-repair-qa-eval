"""Judge-model comparison — score a run's gated items with N different judge models (same prompt
version, temp 0) and report, per model: per-dimension pass rate, overall pass rate, and per-dimension
agreement with the stored HUMAN labels. Non-destructive (does NOT overwrite the canonical judge_label).

Run: PYTHONPATH=src .venv/bin/python scripts/judge_compare.py <run_id> <prompt_version> <model1,model2,...>
"""

from __future__ import annotations

import sys
from pathlib import Path

import instructor
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

import anthropic  # noqa: E402

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.judge import JudgeScores, load_judge_prompt  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS  # noqa: E402

RID = sys.argv[1]
PV = sys.argv[2] if len(sys.argv) > 2 else "v7"
MODELS = sys.argv[3].split(",") if len(sys.argv) > 3 else ["claude-haiku-4-5-20251001", "claude-sonnet-4-6"]

client = instructor.from_anthropic(anthropic.Anthropic())
gated = [t for t in store.load_traces(RID) if t.item and t.gate_passed]
have_human = [t for t in gated if t.human_label]
sys_prompt = load_judge_prompt(PV)


def judge(item, model):
    s = client.chat.completions.create(
        model=model, response_model=JudgeScores, temperature=0.0, max_tokens=1024, max_retries=2,
        messages=[{"role": "system", "content": sys_prompt},
                  {"role": "user", "content": (
                      f"question: {item.question}\nequipment_problem: {item.equipment_problem}\n"
                      f"answer: {item.answer}\ntools_required: {item.tools_required}\n"
                      f"steps: {item.steps}\nsafety_info: {item.safety_info}\ntips: {item.tips}")}])
    return {d: int(getattr(s, d)) for d in DIMENSIONS}


print(f"run {RID}  ·  judge prompt {PV}  ·  {len(gated)} gated ({len(have_human)} with human labels)\n")
results = {}
for model in MODELS:
    labels = {t.trace_id: judge(t.item, model) for t in gated}
    results[model] = labels
    n = len(labels)
    op = sum(1 for tid in labels if all(labels[tid][d] == 1 for d in DIMENSIONS))
    print(f"=== {model} ===  overall pass {op}/{n} ({round(100*op/n)}%)  fail {round(100*(n-op)/n,1)}%")
    for d in DIMENSIONS:
        p = sum(1 for tid in labels if labels[tid][d] == 1)
        agr = None
        if have_human:
            agr = round(100 * sum(1 for t in have_human if getattr(t.human_label, d) == labels[t.trace_id][d]) / len(have_human), 1)
        print(f"   {d:24} pass {round(100*p/n):3}%   human-agreement {agr}%")
    print()

# judge-vs-judge agreement (do the two judges even agree with each other?)
if len(MODELS) == 2:
    a, b = results[MODELS[0]], results[MODELS[1]]
    print("=== judge-vs-judge per-dim agreement ===")
    for d in DIMENSIONS:
        agr = round(100 * sum(1 for tid in a if a[tid][d] == b[tid][d]) / len(a), 1)
        print(f"   {d:24} {agr}%")
    both_overall = round(100 * sum(1 for tid in a if all(a[tid][d] == 1 for d in DIMENSIONS) == all(b[tid][d] == 1 for d in DIMENSIONS)) / len(a), 1)
    print(f"   {'overall_pass agreement':24} {both_overall}%")
