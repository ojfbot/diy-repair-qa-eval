# Roadmap — proposed extensions & improvements

This dataset + pipeline hit the graded bars it could hit honestly (Phase-A calibration ✓, ≥80% overall
pass ✓) and documented the one it missed (>80% failure reduction: 0.75 judge / 0.70 human). The items
below are ordered by how directly they attack that residual gap and how much they'd strengthen the
dataset as a reusable eval asset.

## 1. Close the reduction gap with a stronger *held-fixed* generator  — highest leverage

The residual ~7 failures are genuine `qwen2.5:14b` lapses (amateur instructions for a sealed pump,
upstream panel wiring) that the calibrated judge *correctly* fails — not a metric artifact. The pipeline
is model-agnostic (`GENERATOR_MODEL=qwen2.5:32b`).

- **Do:** re-run baseline↔corrected on `qwen2.5:32b` (or a comparable mid-tier local model), held fixed,
  and test whether >80% reduction is reachable once the generator reliably produces the refer-out pattern.
- **Blocker seen here:** 32b ran at ~154 s/item on a contended box (~4 h/iteration) — needs a GPU host or
  an overnight batch. Deferred, not abandoned. See `docs/model-comparison.md`.
- **Success:** `improvement ≥ 0.80` on **both** human and judge labels, with the calibration gate re-cleared
  for the new generator's output.

## 2. Graded (not binary) scoring on the two subjective dimensions

`safety_specificity` and `tip_usefulness` are the dimensions where human↔judge agreement is hardest to
hold and where a frontier judge (Sonnet) could not be fully calibrated (see finding 3 in the matrix). A
binary pass/fail structurally caps agreement on a spectrum quality.

- **Do:** add a 0–3 rubric for these two dims, keep binary for the four objective ones, and re-measure
  human↔judge agreement (e.g. weighted-κ / adjacent-agreement).
- **Success:** the subjective-dim agreement ceiling lifts above the binary cap without inflating the pass
  rate — i.e. the judge disagrees with the human *less*, for the right reasons.

## 3. Grow n and add confidence bands

n = 53 per run: directional, wide bands. The generator + gate are cheap to run.

- **Do:** scale to ≥150 items/run (5 categories × ≥30), report bootstrap CIs on pass rate and reduction,
  and re-verify category balance against the benchmark.
- **Success:** every headline number carries a CI; the 0.75 reduction is shown to be stable, not noise.

## 4. Second independent human labeler → inter-annotator agreement

Ground truth here is a single reviewer. A second labeler on a ≥30-item overlap turns "human agreement"
into a real IAA number and exposes where the *human* rubric is itself ambiguous (usually the same two
subjective dims).

- **Do:** double-label a stratified overlap; report Cohen's κ per dimension; reconcile the rubric where
  the two humans disagree *before* re-judging.
- **Success:** the human-vs-human κ floor is established, so "judge ≥80% vs human" is interpreted against
  the human ceiling, not against a single opinion.

## 5. Judge-swap as a first-class calibration job

The matrix shows a judge swap (Haiku → Sonnet) changes the verdict and needs its own calibration — Sonnet
was *not* fully calibratable to the human on the subjective dims across three tries. This is a finding,
and a hook.

- **Do:** treat "calibrate judge X to the human" as a reusable sub-pipeline; capture the per-dim rubric
  deltas each judge needs; publish the calibrated prompt per judge alongside the dataset.
- **Success:** any new judge model can be dropped in and calibrated with a documented, repeatable loop
  rather than ad-hoc prompt fiddling.

## 6. Dataset hygiene for reuse

- Publish `data/` to the Hugging Face Hub under `ojfbot/diy-repair-qa-eval` (the card in `data/README.md`
  is already Hub-shaped; update the `configs` paths if the layout changes).
- Add a `datasets`-library `load_dataset(...).map(...)` example that recomputes the 6-dim gate from the
  raw item, so a consumer can re-derive `overall_pass` and audit the labels.
- Freeze a versioned tag (`v1.0`) at first Hub push so downstream references are reproducible.

---

### Explicitly out of scope (for this deliverable)

RAG grounding, multi-source scraping, and the dictation studio from the sibling scuba prototype are *not*
part of this pipeline — this is a clean, spec-faithful synthetic-eval loop. Those live in the broader
buddy-check track and would be a different project, not an extension of this one.
