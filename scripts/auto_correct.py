"""Bonus — per-item auto-correction. For each gate-passed item the calibrated judge FAILED, regenerate
ONLY the field(s) tied to the failing dimension(s) (not the whole item), rebuild the item, and re-judge.
Reports the per-item correction success rate and the run's overall pass rate before vs after.

Writes the corrected items to a NEW run (<orig>_autocorrected) so the original is preserved for the
before/after. Persists incrementally (resumable through interruptions).

Run: PYTHONPATH=src .venv/bin/python scripts/auto_correct.py <run_id> [judge_version]
"""

from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.judge import try_judge_item  # noqa: E402
from diy_repair_qa.llm import generator_client, generator_model  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS, RepairQAItem  # noqa: E402

RID = sys.argv[1]
PV = sys.argv[2] if len(sys.argv) > 2 else "v6"

# which fields to regenerate for each failing dimension
DIM_FIELDS = {
    "answer_completeness": ["answer", "steps"],
    "safety_specificity": ["safety_info"],
    "tool_realism": ["tools_required"],
    "scope_appropriateness": ["answer", "steps"],
    "context_clarity": ["answer"],
    "tip_usefulness": ["tips"],
}
DIM_FIX = {
    "answer_completeness": "the steps stop short — rewrite them as a COMPLETE ordered procedure that carries the repair to a finished result: include the actual fix (replace/install/secure the part) AND a final reassembly/verification step",
    "safety_specificity": "rewrite safety_info to name the SPECIFIC hazard of THIS repair and the SPECIFIC precaution (never 'be careful'/'stay safe')",
    "tool_realism": "rewrite tools_required to list ONLY common homeowner tools (<$50) that the steps actually use; drop any specialty/pro tool and add any tool the steps require",
    "scope_appropriateness": "if the core fix needs a pro (gas/refrigerant/service panel/sealed internals) say clearly to call a licensed professional and keep steps to safe homeowner checks; otherwise ensure power/water is turned off first and the steps stay within safe DIY work",
    "context_clarity": "rewrite the answer to directly address the specific equipment_problem",
    "tip_usefulness": "rewrite tips so at least one is a NON-OBVIOUS, task-specific tip (a gotcha, sizing/product trick, or common-mistake avoidance) — no generic maintenance or 'consult a professional'",
}


def _field_model(fields: list[str]):
    ann = {}
    for f in fields:
        if f in ("tools_required", "steps", "tips"):
            ann[f] = (list[str], Field(..., min_length=(3 if f == "steps" else 1)))
        else:
            ann[f] = (str, Field(...))
    return type("FieldPatch", (BaseModel,), {"__annotations__": {k: v[0] for k, v in ann.items()},
                                             **{k: v[1] for k, v in ann.items()}})


def correct(item: RepairQAItem, fails: list[str]) -> RepairQAItem | None:
    fields, fixes = [], []
    for d in fails:
        for f in DIM_FIELDS[d]:
            if f not in fields:
                fields.append(f)
        fixes.append(f"- {DIM_FIX[d]}")
    Model = _field_model(fields)
    client = generator_client()
    sys_p = (
        "You are repairing ONE field-set of a DIY home-repair Q&A item that failed quality review. "
        "Keep the same question and problem; fix ONLY the requested fields. Requirements:\n" + "\n".join(fixes))
    user_p = (
        f"question: {item.question}\nequipment_problem: {item.equipment_problem}\n"
        f"answer: {item.answer}\ntools_required: {item.tools_required}\nsteps: {item.steps}\n"
        f"safety_info: {item.safety_info}\ntips: {item.tips}\n\n"
        f"Return corrected values for ONLY these fields: {', '.join(fields)}.")
    try:
        patch = client.chat.completions.create(
            model=generator_model(), response_model=Model, temperature=0.4, max_retries=2, max_tokens=1200,
            messages=[{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}])
    except Exception:
        return None
    data = item.model_dump()
    for f in fields:
        data[f] = getattr(patch, f)
    try:
        return RepairQAItem(**data)
    except Exception:
        return None


traces = store.load_traces(RID)
new_run = f"{RID}_autocorrected"
store.run_dir(new_run).mkdir(parents=True, exist_ok=True)
import json  # noqa: E402
(store.run_dir(new_run) / "meta.json").write_text(json.dumps(
    {"run_id": new_run, "variant": "auto_corrected", "model": generator_model(), "count": 0, "gate_passed": 0}, indent=2))

out, fixed, attempted = [], 0, 0
for t in traces:
    nt = t.model_copy(deep=True)
    if t.item and t.gate_passed and t.judge_label and not t.judge_label.overall_pass:
        attempted += 1
        fails = [d for d in DIMENSIONS if getattr(t.judge_label, d) == 0]
        new_item = correct(t.item, fails)
        if new_item is not None:
            nt.item = new_item
            lab = try_judge_item(new_item, t.trace_id, prompt_version=PV)
            nt.judge_label = lab
            if lab and lab.overall_pass:
                fixed += 1
            print(f"  {t.trace_id:24} fixed[{','.join(d[:4] for d in fails)}] -> {'PASS' if lab and lab.overall_pass else 'still fail'}", flush=True)
    out.append(nt)
    store.save_traces(new_run, out)

store.refresh_meta(new_run)
passed = sum(1 for t in out if t.item and t.gate_passed and t.judge_label and t.judge_label.overall_pass)
n = sum(1 for t in out if t.item and t.gate_passed and t.judge_label)
print(f"\nauto-correction: {fixed}/{attempted} failed items now pass "
      f"({round(100*fixed/attempted) if attempted else 0}% correction success)")
print(f"run {new_run} overall pass: {passed}/{n} ({round(100*passed/n) if n else 0}%)  ·  fail {round(100*(n-passed)/n,1) if n else 0}%")
