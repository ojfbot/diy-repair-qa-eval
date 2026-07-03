# diy-repair-qa — one-pager

**A synthetic-Q&A + LLM-as-judge + prompt-correction pipeline for a DIY home-repair assistant.** Newline
AI Accelerator Miniproject 1, built to the brief exactly (6 steps, 7-field schema, 6 quality dimensions,
two-phase Step-6 loop). This is the in-scope, spec-faithful run — the engine was lifted from a prior
scuba-domain attempt and the *domain* was swapped to home repair.

## Thesis

The graded core of this project is a **before/after failure-reduction proven by an LLM judge that has
first been calibrated against a human**. The single hardest, most-skippable step is the calibration
gate: *you do not trust the judge's scores until it agrees with a human on every dimension.* The prior
scuba attempt never cleared that gate and rationalized the plateau. **This run cleared it** — all 6
dimensions reach ≥80% human agreement — which is the result I am most confident in.

## The loop

`generate (weak local model) → data-quality gate → label on 6 dims by BOTH a human and an LLM judge →
calibrate the judge to the human (Phase A) → diagnose worst segment×dim → correct the generator (Phase
B) → re-measure`. Generator held FIXED across baseline↔corrected so improvement is attributable to the
prompt, not a model swap. Judge runs at temperature 0 for determinism.

## The model decision (the load-bearing choice)

The >80%-reduction / ≥80%-pass bars require ~96% pass on *every* dimension, because `overall_pass` is
**conjunctive** (all 6 must pass). That collides with "use a weak model so there's something to fix":
- **qwen2.5:7b** → 0% overall pass on both baseline *and* a strong corrected prompt (un-reducible).
- **A frontier model** → ~0% failure (nothing to reduce).
- **qwen2.5:14b (chosen), held fixed** → a weak baseline prompt still fails a lot; a strong corrected
  prompt + a *capable* Claude-Haiku judge is where the loop actually moves.

## Results (baseline 53 gated · corrected 46 gated · generator `qwen2.5:14b` fixed · judge `claude-haiku-4-5`)

- **Gate:** 100% schema-valid, all 5 categories ≥18–24% (benchmark-aligned), 0 near-dupes; per-dimension
  pre-checks drop ~10–14% of items (all on generic/short safety) before any labeling.
- **Phase A — CALIBRATED ✅:** human↔judge agreement driven from **min 39.6% → min 83.0%** across
  documented judge-prompt iterations (v1→v7). Every dimension ≥80%; on the *corrected* set agreement is
  **min 92.5%**. *This is the gate the prior run failed.*
- **Phase B — ≥80% overall-pass MET ✅, >80% reduction NOT met ⚠️:** overall failure **52.8% → 13.2%
  (judge) / 43.4% → 13.2% (human)**; corrected overall pass **86.8% on both labelers**. Reduction
  **0.75 (judge) / 0.70 (human)** — short of 0.80. D2 safety and D6 tips failures ~eliminated.
- **Refer-out robustness (Iteration 11):** fixed the judge to *credit a well-formed referral* (safe
  checks + specific pro referral, with an anti-dodge guardrail) and taught the generator that two-part
  pattern — **keeping every hard case** rather than curating them out. Lifted reduction 0.67 → 0.75.
- **Bonus — auto-correction:** regenerating only the failed field(s) of failed items (~42% fix rate) is
  part of what lifts the corrected set past 80% pass.

## The findings (where the learning is)

1. **The conjunctive gate is the real adversary.** With `overall_pass = all(6 dims)`, ≥80% overall
   demands ~96% per dimension. A local 14B tops out ~70% via prompt iteration alone; auto-correction
   (per-item field repair) + the refer-out fix close most of the gap to 86.8% pass / 0.75 reduction. The
   final ~7 residual failures are **genuine 14B generator lapses** (amateur instructions for a sealed
   pump / upstream wiring, a couple of weak safety regenerations) that the calibrated judge **correctly**
   fails — not a metric artifact. That honest ceiling is what caps reduction at 0.75.
2. **Calibration is a rubric-engineering problem, not a capacity problem — and it's winnable.** The judge
   started 40+ points too strict on completeness (it failed short prose answers even when the `steps`
   field completed the repair). Five targeted rubric edits — read the whole item, "completeness ≠
   thoroughness," then *worked few-shot examples* — moved D1 agreement 39.6→81.1. Few-shot broke the
   prior that prose rules couldn't.
3. **Data-driven beats intuition.** The decisive Phase-B move came from *annotating the judge's
   rationales* on the residual failures, which exposed three systematic modes (electrical scope tension,
   inherently-non-DIY problems, missing-reassembly) — and drove the auto-correction targeting.

## What I practiced

Structured generation (Instructor + Pydantic), LLM-as-judge + temperature discipline, **judge
calibration against a human to ≥80%/dim**, data-quality gating with per-dimension pre-checks,
eval-driven traceable prompt iteration (10 logged iterations), rationale-annotation diagnosis,
per-item auto-correction, diagnostic visualization, retry/never-crash resilience.

## Honest limitations

The literal **>80% failure-reduction** bar is not met (**0.75 judge / 0.70 human**), and per-dim **D4
scope (90.6 vs 95)** falls short — tracing to genuine qwen2.5:14b generator lapses on hard cases (a
sealed pump, upstream wiring) that the judge correctly fails. A design note I'm proud of: rather than
curate those hard cases out to game the number, the judge was fixed to *reward the correct refer-out
answer* and the cases were kept. The documented path to the literal bar is a stronger local generator
(qwen2.5:32b) held fixed. See `results.json` and `../deliverable-checklist.md` for the line-by-line
evaluation.
