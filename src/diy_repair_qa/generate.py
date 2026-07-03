"""Step 1 — generation. One category-parameterized prompt → fallible model → RepairQAItem.

The prompt *variant* (file name in prompts/) is swappable: baseline vs corrected. The model is passed
in and held FIXED across baseline/corrected runs so improvement is attributable to the prompt, not a
model swap."""

from __future__ import annotations

from pathlib import Path

from .categories import category_context
from .llm import generator_client, generator_model
from .scenarios import question_context
from .schema import Category, RepairQAItem, TraceRecord

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"


def load_prompt(variant: str) -> str:
    return (PROMPTS_DIR / f"{variant}.md").read_text()


def build_messages(category: Category, variant: str, scenario_index: int | None = None) -> list[dict]:
    # merge category grounding (tool vocab) with question-scenario grounding (how a real homeowner asks)
    ctx = {**category_context(category), **question_context(category, index=scenario_index)}
    system = load_prompt(variant).format(**ctx)
    user = (
        f"Generate one realistic question and a complete answer for the "
        f"'{category.value}' category. Make it specific, not generic."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def generate_item(
    category: Category,
    variant: str = "generator_baseline",
    model: str | None = None,
    temperature: float = 0.8,
    max_retries: int = 2,
    scenario_index: int | None = None,
) -> RepairQAItem:
    """Generate and schema-validate a single item. Raises if the model can't produce a schema-valid
    item within max_retries (caller logs + skips, never crashes)."""
    client = generator_client()
    return client.chat.completions.create(
        model=model or generator_model(),
        response_model=RepairQAItem,
        messages=build_messages(category, variant, scenario_index=scenario_index),
        temperature=temperature,
        max_retries=max_retries,
        max_tokens=1500,  # enough for the full 7-field JSON; corrected prompt is verbose
    )


def try_generate_item(
    category: Category,
    variant: str = "generator_baseline",
    model: str | None = None,
    temperature: float = 0.8,
    max_retries: int = 2,
    scenario_index: int | None = None,
) -> RepairQAItem | None:
    """Resilient wrapper: returns None instead of raising on malformed/failed generation."""
    try:
        return generate_item(category, variant, model, temperature, max_retries, scenario_index)
    except Exception:  # malformed / retry-exhausted / network errors must not crash a batch
        return None


def generate_batch(
    n_per_category: int,
    variant: str = "generator_baseline",
    model: str | None = None,
    categories: list[Category] | None = None,
    on_item=None,
) -> list[TraceRecord]:
    """Generate n items per category and wrap each in a TraceRecord. A failed/malformed generation
    becomes a trace with gate_passed=False (logged, never crashing the batch). Here gate_passed
    reflects structural validity only; the full Step-2 gate runs in gate_report.py."""
    cats = categories or list(Category)
    model = model or generator_model()
    traces: list[TraceRecord] = []
    gi = 0  # running index → varies scenario/level/tone across the whole batch
    for cat in cats:
        for i in range(n_per_category):
            item = try_generate_item(cat, variant, model, scenario_index=gi)
            gi += 1
            trace = TraceRecord(
                trace_id=f"{cat.value}_{i + 1:02d}",
                category=cat,
                generator_prompt_variant=variant,
                model=model,
                gate_passed=item is not None,
                gate_failures=[] if item else ["generation_failed_or_malformed"],
                item=item,
            )
            traces.append(trace)
            if on_item:
                on_item(trace)
    return traces
