# diy-repair-qa-eval

**A synthetic-data + LLM-as-judge pipeline for a DIY home-repair assistant — and an honest study of what
a judge you can trust actually costs.**

> newline AI Accelerator · Miniproject 1 · [jim.software](https://jim.software) · James Green

A weak, **held-fixed** local generator writes DIY-repair Q&A; an independent LLM judge grades it on 6
quality dimensions; the judge is **calibrated to a human on every dimension before** the generator is
touched; then the generator *prompt* (not the model) is corrected to drive the failure rate down. The
thesis: **you cannot trust an automated judge until it agrees with a human — so calibrate it first, then
correct the generator.**

## Headline result

| metric | target | result |
|---|---|---|
| Baseline overall failure (reducible) | ≥15% | **52.8%** (judge) / 43.4% (human) |
| Phase A — human↔judge agreement, **every** dim | ≥80% | **83% min** (baseline) / 92.5% (corrected) ✓ |
| Structural validity (Step-2 gate) | ≥95% | **100%** ✓ |
| Corrected overall pass (all 6 dims) | ≥80% | **86.8%** — agreed by *both* labelers ✓ |
| Failure reduction | >80% | **0.75** (judge) / 0.70 (human) — short of the bar, honestly ⚠️ |

- **Generator:** `qwen2.5:14b` (local, via Ollama), **held fixed** across baseline↔corrected — improvement
  comes from the prompt, not a model swap.
- **Judge:** `claude-haiku-4-5` (temp 0), a different model family than the generator (never self-judging).

The **>80% reduction bar is not met** (0.75 / 0.70). The residual is ~7 items that are genuine
`qwen2.5:14b` lapses the calibrated judge *correctly* fails — the honest miss is documented, not smoothed
over. See [`docs/one-pager.md`](docs/one-pager.md) and [`ROADMAP.md`](ROADMAP.md).

## The dataset

Two runs — **`baseline`** (53 items) and **`corrected`** (53 items) — of synthetic DIY-repair Q&A, each
item scored on 6 dimensions **twice**: once by a blind human reviewer (`human_label`) and once by the LLM
judge (`judge_label`), assembled into one per-item **trace record**. The before/after between the two
configs is the core result.

`data/` is a **drop-in Hugging Face dataset** — see [`data/README.md`](data/README.md) for the dataset card
and schema. Load it directly:

```python
from datasets import load_dataset
base = load_dataset("ojfbot/diy-repair-qa-eval", "baseline")     # before correction
corr = load_dataset("ojfbot/diy-repair-qa-eval", "corrected")    # after correction
corr["train"][0]["human_label"], corr["train"][0]["judge_label"] # compare the two verdicts
```

## Repo map

| path | what |
|---|---|
| `data/` | the shareable dataset — 2 JSONL configs + `results.json` + HF dataset card (`data/README.md`) |
| `charts/` | the 5 evaluation visualizations (PNG) |
| `docs/one-pager.md` | the thesis + narrative, one page |
| `docs/iteration-log.md` | the 11 documented iterations (change → hypothesis → result → decision → next) |
| `docs/model-comparison.md` | the **generator × judge matrix** (14b vs Haiku generators × Haiku vs Sonnet judges) + its run data |
| `docs/deliverable-checklist.md` | line-by-line map to the miniproject brief (✅/🟡/❌ with evidence) |
| `src/diy_repair_qa/` | the pipeline package (schema · generate · precheck gate · judge · store) |
| `scripts/` | one runnable script per step (generate · gate · label · judge · analyze · charts · matrix) |
| `prompts/` | every generator + judge prompt version (baseline → corrected_v4; judge v1 → v9) |
| `tests/` | schema + pre-check unit tests |
| `ROADMAP.md` | proposed extensions & improvements |

## The 6-step loop

```
generate → data-quality gate → label on 6 dims (human ∥ LLM judge) → calibrate the judge to the human
        → correct the generator prompt → re-measure
```

**Invariants that make it honest:** the generator model is held fixed; the human labels are blind to the
judge; the judge runs at temperature 0; a per-item trace record ties every label back to the item that
produced it. The 6 dimensions (an item passes only if **all six** pass — a conjunctive gate):
`answer_completeness` · `safety_specificity` · `tool_realism` · `scope_appropriateness` ·
`context_clarity` · `tip_usefulness`.

## Reproduce

```bash
# Python 3.12
pip install -e .                     # installs the diy_repair_qa package + deps
ollama pull qwen2.5:14b              # the local generator
cp .env.example .env                 # then add your ANTHROPIC_API_KEY

# run the pipeline (each step is independent; scripts read/write data/runs/)
python scripts/generate_run.py 12 generator_baseline baseline     # Step 1 — generate
python scripts/gate_report.py <run>                                # Step 2 — data-quality gate
python scripts/judge_run.py <run>                                  # Step 4 — LLM-judge labels
python scripts/label_cli.py <run>                                  # Step 3 — human labels
python scripts/analyze.py <base> <corr>                            # Step 5 — metrics
python scripts/make_charts.py                                      # Step 5 — the 5 charts
python scripts/matrix_report.py                                    # generator × judge matrix
```

If you prefer not to install the package, prefix any script with `PYTHONPATH=src`.

## Model choice matters (the second experiment)

Holding everything fixed except the **generator** and the **judge** shows *why* a mid-capability generator
is the right choice — a capable generator (Haiku) fails only 2–4% even on the weak prompt, so there is
nothing to reduce and the metric degenerates. And the **judge changes the verdict, but only in the
reducible middle**. Full matrix + run data in [`docs/model-comparison.md`](docs/model-comparison.md).

## License

MIT — see [`LICENSE`](LICENSE).
