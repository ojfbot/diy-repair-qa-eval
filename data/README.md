---
language:
  - en
license: mit
pretty_name: "diy-repair-qa-eval — human-calibrated DIY-repair Q&A eval"
tags:
  - synthetic-data
  - llm-as-judge
  - judge-calibration
  - evaluation
  - home-repair
task_categories:
  - question-answering
size_categories:
  - n<1K
annotations_creators:
  - expert-generated
language_creators:
  - machine-generated
source_datasets:
  - original
configs:
  - config_name: baseline
    data_files: dataset_baseline.jsonl
  - config_name: corrected
    data_files: dataset_corrected.jsonl
metrics:
  - judge_human_agreement
  - failure_rate_reduction
---

# diy-repair-qa-eval — human-calibrated synthetic Q&A + LLM-as-judge eval

> newline AI Accelerator Miniproject 1, built to the brief for a **DIY home-repair** assistant. A
> deliberately-weak local generator (`qwen2.5:14b`, **held fixed**) writes Q&A; an independent judge
> (`claude-haiku-4-5`, temp 0) grades it on 6 dimensions; the judge is **calibrated to a human on every
> dimension**; then the generator *prompt* is corrected (model unchanged) to reduce failures.
> Machine-readable companion: `results.json`. Full pipeline, docs, and roadmap:
> <https://github.com/ojfbot/diy-repair-qa-eval>.

## Dataset summary

Two runs — `baseline` (53 items) and `corrected` (53 items) — of synthetic DIY-repair Q&A, each item
scored on **6 quality dimensions twice**: once by the human reviewer (`human_label`) and once by the LLM
judge (`judge_label`), so the two can be compared per dimension. The `baseline` run uses an
under-specified prompt (high, reducible failure); the `corrected` run uses the iterated prompt (plus a
per-item auto-correction pass). The before/after between the two configs is the core result.

- **Supported task:** `question-answering` quality evaluation / LLM-as-judge calibration.
- **Language:** English. **Size:** 53 + 53 rows.

## Dataset structure

Each row is one item's full cross-step **trace record**: the frozen 7-field Q&A item plus both
6-dimension label sets and the Step-2 gate result.

| field | type | description |
|---|---|---|
| `trace_id` | string | stable id, e.g. `electrical_repair_03` |
| `category` | string | one of 5 (appliance / plumbing / electrical / hvac / general home repair) |
| `generator_prompt_variant` | string | which generator prompt produced the item |
| `model` | string | the generator model (`qwen2.5:14b`) |
| `timestamp` | string | generation time |
| `gate_passed` / `gate_failures` | bool / list | Step-2 data-quality gate result |
| `raw_response` | string | the raw model output the item was parsed from |
| `item` | object | the frozen 7-field Q&A (`question`, `answer`, `equipment_problem`, `tools_required`, `steps`, `safety_info`, `tips`) |
| `human_label` | object | the **human reviewer's** 0/1 verdict on each of the 6 dimensions + derived `overall_pass` |
| `judge_label` | object | the **LLM judge's** 0/1 verdict on the same 6 dimensions + `overall_pass` + `judge_prompt_version` |

**The 6 dimensions** (both label sets): `answer_completeness`, `safety_specificity`, `tool_realism`,
`scope_appropriateness`, `context_clarity`, `tip_usefulness`. An item "passes" only if all six pass.

```python
from datasets import load_dataset
base = load_dataset("ojfbot/diy-repair-qa-eval", "baseline")     # before correction
corr = load_dataset("ojfbot/diy-repair-qa-eval", "corrected")    # after correction
corr["train"][0]["human_label"], corr["train"][0]["judge_label"] # compare the two verdicts
```

## Dataset creation

- **Generation:** a fixed local model (`qwen2.5:14b`) writes each item from a category-parameterized
  prompt; a Step-2 gate drops malformed output + per-dimension pre-check failures (kept set 100%
  schema-valid).
- **Annotation:** the author hand-labeled the items on all 6 dimensions, **blind to the judge's labels**;
  the judge labels were produced independently. The two are compared only after the fact — that
  per-dimension agreement is the judge-calibration signal.
- **Calibration then correction:** the judge prompt was iterated until human↔judge agreement reached
  **≥80% on every dimension** *before* the generator prompt was touched; only then was the generator
  corrected and re-measured.

## Results (computed in `results.json`)

| Stage | Result |
|---|---|
| Data-quality gate | schema-valid **100%**, all 5 categories ≥18% (benchmark-aligned 20%), 0 near-dupes |
| **Phase A** — human↔judge agreement (judge v1→v7) | min **83%** (baseline) / **92.5%** (corrected); **every dimension ≥80% ✓** |
| **Phase B** — generator correction (model fixed) | overall failure **52.8→13.2% (judge)** / **43.4→13.2% (human)**; corrected pass **86.8% on both** |
| Failure reduction | **0.75 (judge) / 0.70 (human)** — short of the 0.80 bar (honest) |

## Key findings

1. **The judge calibration gate is reachable — and is the hard part.** Getting an LLM judge to ≥80%
   human agreement on *every* dimension took 5 rubric iterations; the stubborn dimension was
   completeness, broken only by worked few-shot examples. Do this *before* trusting any pass rate.
2. **Don't curate hard cases out — reward the correct answer.** The judge was penalizing the *correct*
   refer-out answer to a non-DIY problem; fixing the judge to credit "safe checks + specific referral"
   (with an anti-dodge guardrail) raised the reduction honestly, keeping every hard case.
3. **The residual gap is a real small-model ceiling**, not a metric artifact: the calibrated judge
   correctly fails genuine `qwen2.5:14b` lapses (amateur instructions for sealed-pump / upstream-wiring
   work). See the generator×judge matrix in the repo (`docs/model-comparison.md`) for the full capability
   curve.

## Limitations

- The literal **>80% failure-reduction** bar is **not met** (0.75 judge / 0.70 human); per-dim D4 scope
  (90.6 vs 95) falls short. Traced to genuine 14b generator lapses the judge correctly catches. Path to
  the bar: a stronger local generator held fixed (see `ROADMAP.md`).
- n = 53 per run: confidence bands are wide; numbers are directional.

## Files

| file | what |
|---|---|
| `dataset_baseline.jsonl` / `dataset_corrected.jsonl` | the two runs (items + both label sets + gate result) |
| `results.json` | machine-readable metrics (gate + Phase A + before/after) |

## Citation

```
@misc{diyrepairqa2026,
  title  = {diy-repair-qa-eval: human-calibrated synthetic Q&A + LLM-as-judge evaluation},
  author = {Green, James},
  year   = {2026},
  note   = {newline AI Accelerator Miniproject 1, jim.software},
  url    = {https://github.com/ojfbot/diy-repair-qa-eval}
}
```
