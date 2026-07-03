"""Generator × Judge matrix. Judges each (generator, phase) run with each judge (model+prompt), caches
per-cell labels (resumable through interruptions), and reports a 2x2 before/after: for each generator,
under each judge, the baseline→corrected overall failure and the reduction ratio + corrected pass + per-dim.

Runs use the RAW corrected_v4 generation (no auto-correction) so the matrix isolates generator capability.

Run: PYTHONPATH=src .venv/bin/python scripts/matrix_report.py
"""

from __future__ import annotations

import json
from pathlib import Path

import instructor
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

import anthropic  # noqa: E402

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.judge import JudgeScores, load_judge_prompt  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS  # noqa: E402

# (baseline_run, corrected_run) per generator — raw corrected_v4 (pre auto-correction)
RUNS = {
    "qwen2.5:14b (local)": ("baseline_20260630_190031", "corrected_20260701_155227"),
    "claude-haiku (cloud)": ("baseHaiku_20260701_194027", "corrHaiku_20260701_194047"),
}
# judge key -> (model, prompt_version)  — each judge uses its own calibrated prompt
JUDGES = {
    "Haiku-v7": ("claude-haiku-4-5-20251001", "v7"),
    "Sonnet-v9": ("claude-sonnet-4-6", "v9"),
}

client = instructor.from_anthropic(anthropic.Anthropic())


def judge_run_cached(run_id: str, judge_key: str) -> dict:
    """Return {trace_id: dims-dict}. Cache to run_dir/mjudge_<key>.jsonl (resumable)."""
    model, pv = JUDGES[judge_key]
    cache = store.run_dir(run_id) / f"mjudge_{judge_key}.jsonl"
    if cache.exists():
        return {json.loads(l)["trace_id"]: json.loads(l)["dims"] for l in cache.read_text().splitlines() if l.strip()}
    sys_p = load_judge_prompt(pv)
    gated = [t for t in store.load_traces(run_id) if t.item and t.gate_passed]
    out = {}
    lines = []
    for t in gated:
        it = t.item
        s = client.chat.completions.create(
            model=model, response_model=JudgeScores, temperature=0.0, max_tokens=1024, max_retries=2,
            messages=[{"role": "system", "content": sys_p},
                      {"role": "user", "content": (
                          f"question: {it.question}\nequipment_problem: {it.equipment_problem}\n"
                          f"answer: {it.answer}\ntools_required: {it.tools_required}\n"
                          f"steps: {it.steps}\nsafety_info: {it.safety_info}\ntips: {it.tips}")}])
        dims = {d: int(getattr(s, d)) for d in DIMENSIONS}
        out[t.trace_id] = dims
        lines.append(json.dumps({"trace_id": t.trace_id, "dims": dims}))
        cache.write_text("\n".join(lines) + "\n")  # incremental
    return out


def fail_rate(labels: dict) -> float:
    n = len(labels)
    return round(100 * sum(1 for tid in labels if not all(labels[tid][d] == 1 for d in DIMENSIONS)) / n, 1) if n else 0.0


matrix = {}
for gen, (base_id, corr_id) in RUNS.items():
    matrix[gen] = {}
    for jk in JUDGES:
        b = judge_run_cached(base_id, jk)
        c = judge_run_cached(corr_id, jk)
        bf, cf = fail_rate(b), fail_rate(c)
        red = round((bf - cf) / bf, 3) if bf else None
        per_dim_corr = {d: round(100 * sum(1 for tid in c if c[tid][d] == 1) / len(c)) for d in DIMENSIONS}
        matrix[gen][jk] = {"baseline_fail": bf, "corrected_fail": cf, "reduction": red,
                           "corrected_pass": round(100 - cf, 1), "n_base": len(b), "n_corr": len(c),
                           "corrected_per_dim_pass": per_dim_corr}
        print(f"[{gen:22}] judge {jk:10}  base {bf:5}% -> corr {cf:5}% fail  ·  reduction {red}  ·  corr pass {round(100-cf,1)}%")

(Path(__file__).resolve().parents[1] / "data" / "matrix.json").write_text(json.dumps(matrix, indent=2))
print("\n=== corrected per-dim pass (generator × judge) ===")
for gen in RUNS:
    for jk in JUDGES:
        pd = matrix[gen][jk]["corrected_per_dim_pass"]
        print(f"  {gen:22} {jk:10} " + " ".join(f"{d[:4]}:{pd[d]}" for d in DIMENSIONS))
print("\nwrote data/matrix.json")
