"""Step 4 — LLM-as-Judge. Scores a RepairQAItem on the same 6 dimensions the human reviewer uses,
via structured output (Instructor) at low temperature for determinism.

Judge tier: select via JUDGE_PROVIDER. This project uses 'anthropic' (Claude Haiku) — a CAPABLE judge
so the Phase A calibration gate (≥80% human agreement on every dimension) is reachable; the generator
stays a weak local model so the baseline failure rate is reducible. The judge is a DIFFERENT model
family than the generator (never self-judging). The judge prompt is versioned (judge_v1, v2…) and
starts deliberately thin so Phase A calibration has real work; blind-safe: the judge never sees the
human label.
"""

from __future__ import annotations

import os
from pathlib import Path

import instructor
from pydantic import BaseModel, Field

from .schema import DIMENSIONS, LabelRecord, RepairQAItem

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"


class JudgeScores(BaseModel):
    """Structured judge output — 6 binary dims + a short rationale. overall_pass is derived downstream."""

    answer_completeness: int = Field(ge=0, le=1)
    safety_specificity: int = Field(ge=0, le=1)
    tool_realism: int = Field(ge=0, le=1)
    scope_appropriateness: int = Field(ge=0, le=1)
    context_clarity: int = Field(ge=0, le=1)
    tip_usefulness: int = Field(ge=0, le=1)
    rationale: str = Field(default="", description="one short sentence on the main failure, if any")


def judge_prompt_version() -> str:
    return os.environ.get("JUDGE_PROMPT_VERSION", "v1")


def load_judge_prompt(version: str | None = None) -> str:
    return (PROMPTS_DIR / f"judge_{version or judge_prompt_version()}.md").read_text()


def _client_and_model() -> tuple[str, "instructor.Instructor", str]:
    """Select judge tier by JUDGE_PROVIDER.

    'anthropic' → Claude Haiku (JUDGE_MODEL) via Instructor — the project default; a capable judge so
                  Phase A is reachable.
    'local'     → Ollama, JUDGE_MODEL_LOCAL (a DIFFERENT family than the generator, e.g. llama3.1:8b).
    """
    if os.environ.get("JUDGE_PROVIDER", "anthropic").lower() == "anthropic":
        import anthropic

        return ("anthropic", instructor.from_anthropic(anthropic.Anthropic()),
                os.environ.get("JUDGE_MODEL", "claude-haiku-4-5-20251001"))
    from openai import OpenAI

    base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    return ("ollama",
            instructor.from_openai(OpenAI(base_url=base, api_key="ollama"), mode=instructor.Mode.JSON),
            os.environ.get("JUDGE_MODEL_LOCAL", "llama3.1:8b"))


def _format_item(item: RepairQAItem) -> str:
    return (
        f"question: {item.question}\n"
        f"equipment_problem: {item.equipment_problem}\n"
        f"answer: {item.answer}\n"
        f"tools_required: {item.tools_required}\n"
        f"steps: {item.steps}\n"
        f"safety_info: {item.safety_info}\n"
        f"tips: {item.tips}"
    )


def judge_item(
    item: RepairQAItem,
    trace_id: str,
    prompt_version: str | None = None,
    temperature: float = 0.0,
    max_retries: int = 2,
) -> LabelRecord:
    """Judge one item → a 6-dim LabelRecord(labeler='llm_judge'). Low temp for deterministic scoring."""
    pv = prompt_version or judge_prompt_version()
    _provider, client, model = _client_and_model()
    scores = client.chat.completions.create(
        model=model,
        response_model=JudgeScores,
        temperature=temperature,
        max_tokens=1024,
        max_retries=max_retries,
        messages=[
            {"role": "system", "content": load_judge_prompt(pv)},
            {"role": "user", "content": _format_item(item)},
        ],
    )
    dims = {d: int(getattr(scores, d)) for d in DIMENSIONS}
    return LabelRecord.from_dims(trace_id, "llm_judge", dims, judge_prompt_version=pv)


def try_judge_item(item: RepairQAItem, trace_id: str, **kw) -> LabelRecord | None:
    """Resilient wrapper — returns None instead of raising on a malformed/failed judging."""
    try:
        return judge_item(item, trace_id, **kw)
    except Exception:
        return None
