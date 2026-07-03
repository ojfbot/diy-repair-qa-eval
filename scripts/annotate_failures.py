"""Annotate the residual FAILURES of a judged run — re-judge each gate-passed item that failed, capture
the judge's rationale, and print the failing dims + rationale grouped so a systematic failure mode is
visible. This is the data-driven Phase-B diagnosis (which specific fix to make next).

Run: PYTHONPATH=src .venv/bin/python scripts/annotate_failures.py <run_id> [judge_version]
"""

import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.judge import JudgeScores, _client_and_model, judge_prompt_version, load_judge_prompt  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS  # noqa: E402

RID = sys.argv[1]
PV = sys.argv[2] if len(sys.argv) > 2 else judge_prompt_version()
_p, client, model = _client_and_model()


def judge_full(item):
    return client.chat.completions.create(
        model=model, response_model=JudgeScores, temperature=0.0, max_tokens=1024, max_retries=2,
        messages=[{"role": "system", "content": load_judge_prompt(PV)},
                  {"role": "user", "content": (
                      f"question: {item.question}\nequipment_problem: {item.equipment_problem}\n"
                      f"answer: {item.answer}\ntools_required: {item.tools_required}\n"
                      f"steps: {item.steps}\nsafety_info: {item.safety_info}\ntips: {item.tips}")}])


fails = [t for t in store.load_traces(RID) if t.item and t.gate_passed and t.judge_label and not t.judge_label.overall_pass]
dim_counter: Counter = Counter()
print(f"annotating {len(fails)} failing items in {RID} (judge {PV})\n")
for t in fails:
    s = judge_full(t.item)
    fd = [d for d in DIMENSIONS if getattr(s, d) == 0]
    for d in fd:
        dim_counter[d] += 1
    print(f"[{t.trace_id}]  fails: {', '.join(fd)}")
    print(f"   problem: {t.item.equipment_problem}")
    print(f"   rationale: {s.rationale}\n")

print("=== failing-dimension frequency (which dim drives the residual failures) ===")
for d, c in dim_counter.most_common():
    print(f"  {d:24} {c}")
