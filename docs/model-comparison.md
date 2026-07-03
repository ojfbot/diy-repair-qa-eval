# Model comparison — generator × judge matrix

**Question:** how much does the *generator model* matter, and does the *judge model* change the verdict?
Apples-to-apples: everything held fixed (same `generator_baseline` + `generator_corrected_v4` prompts,
same Step-2 gate, same 6-dim rubric) except the two variables — **generator** ∈ {qwen2.5:14b (local),
claude-haiku (cloud)} and **judge** ∈ {Haiku-v7, Sonnet-v9}. Runs use the **raw corrected_v4 generation
(no auto-correction)** so the matrix isolates the generator, not the repair layer. Run data:
`model-comparison/matrix.json` + `model-comparison/datasets/` (per-cell judged JSONL) +
`model-comparison/judge-prompts/` (the Haiku-v7 and Sonnet-v9 rubrics), all alongside this file.

> Note on the third model: **qwen2.5:32b** (the intended "bigger local" point) was pulled but runs at
> ~154 s/item on this contended box — a full baseline+corrected iteration is ~4 h, impractical here. It
> is deferred; the pipeline is model-agnostic (`GENERATOR_MODEL=qwen2.5:32b`).

## The matrix

| Generator | Judge | Baseline fail | Corrected fail | Reduction | Corrected pass |
|---|---|---|---|---|---|
| qwen2.5:14b (local) | Haiku-v7  | 54.7% | 22.6% | **0.59** | 77.4% |
| qwen2.5:14b (local) | Sonnet-v9 | 67.9% | 50.9% | **0.25** | 49.1% |
| claude-haiku (cloud)| Haiku-v7  |  2.0% |  0.0% | 1.0\*    | 100%  |
| claude-haiku (cloud)| Sonnet-v9 |  4.0% |  0.0% | 1.0\*    | 100%  |

\* degenerate — see finding 1.

**Corrected per-dimension pass rate:**

| Generator | Judge | D1 | D2 | D3 | D4 | D5 | D6 |
|---|---|---|---|---|---|---|---|
| 14b | Haiku-v7  | 89 | 96 | 96 | 91 | 100 | 92 |
| 14b | Sonnet-v9 | 100| 87 | 100| 96 | 100 | **64** |
| haiku | Haiku-v7 | 100| 100| 100| 100| 100 | 100 |
| haiku | Sonnet-v9| 100| 100| 100| 100| 100 | 100 |

## Findings

1. **A capable generator makes the reduction metric degenerate.** claude-haiku, even on the deliberately
   *under-specified baseline* prompt, fails only **2–4%** — it writes safe, specific, complete DIY answers
   almost regardless of prompt. Corrected → **0% fail / 100% pass** under both judges. The "1.0 reduction"
   is meaningless because there was nothing to fix. This is the empirical proof of the project's founding
   model-selection call: *don't use a frontier generator for this task — it leaves no reducible failure to
   demonstrate the correction loop on.*

2. **14b is the reducible sweet spot.** It fails substantially at baseline (55–68%), and the corrected
   prompt produces a real, measurable drop (0.25–0.59). This is the band where "generate → evaluate →
   correct" is actually exercised — which is exactly why 14b was chosen over both a 7B (un-reducibly bad:
   ~96% fail) and a frontier model (un-reducibly good).

3. **The judge changes the verdict — but only in the reducible middle.** For 14b, the reduction is **0.59
   under Haiku but 0.25 under Sonnet**, and corrected pass is 77% vs 49% — a different story depending on
   the judge. For claude-haiku's near-perfect output, both judges agree (100%). Judge disagreement bites
   hardest where the data is *borderline* (mid-quality 14b output); at the quality extremes the judges
   converge. Corollary: "which judge you pick" is a real experimental variable, not a detail — and it
   matters most exactly when you most need a trustworthy verdict.

4. **Sonnet is the stricter judge, and the gap is concentrated in the subjective dimensions.** On 14b
   corrected, Sonnet passes D6 (tip usefulness) at just **64%** vs Haiku's 92%, and D2 safety 87% vs 96%.
   Sonnet holds a higher "non-obvious / specific" bar on tips and safety. This is not noise — it is
   consistent and it survived three calibration attempts (below).

## The judge-calibration finding (why Sonnet is "v9, best-effort")

Sonnet could **not be cleanly calibrated** to the human on the two subjective dimensions, across three
iterations of its rubric:

| Sonnet rubric | D1 agreement (baseline) | D6 agreement (baseline / corrected) |
|---|---|---|
| v7 (Haiku-tuned, dropped in) | 79.2% | 75.5% / — |
| v8 (D6 tightened) | 79.2% | 83.0% / **66.0%** (overshoot) |
| v9 (D6 balanced, PASS+FAIL examples) | **77.4%** | 86.8% / **66.0%** |

The Haiku-tuned rubric did **not transfer** to Sonnet; tightening D6 fixed the baseline but broke the
corrected set; a balanced version still leaves D1 (completeness, ~77%) and D6-corrected (~66%) below 80%.
The disagreement is a **genuine judgment difference** (Sonnet is intrinsically stricter on completeness
and tip-specificity than the human), not a rubric bug — so further tuning would be overfitting 53 items.
This reproduces, with a *frontier* judge, the classic result that **binary calibration is brittle on
subjective/"spectrum" dimensions** — and it means a judge model swap is its own multi-round Phase A, not
a drop-in. For the *relative* 14b-vs-Haiku comparison a consistent judge still suffices; the absolute
Sonnet numbers carry that D1/D6 caveat.

## Takeaways

- **Model choice sets the ceiling; the prompt loop only matters in the reducible band.** The correction
  pipeline is valuable precisely for mid-capability generators (like 14b) — the regime where you'd
  actually deploy synthetic-data generation to save cost over a frontier model.
- **Report the judge, not just the number.** The same 14b corrected data is "77% pass / 0.59 reduction"
  or "49% / 0.25" depending on the judge. A calibrated, *disclosed* judge is part of the result.
- **Calibration is model-specific and doesn't fully generalize on subjective dims** — the deepest finding,
  and a caution against "just use a stronger judge."
