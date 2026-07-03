"""Pydantic schemas — the structural contract for every item that moves through the pipeline.

- ``RepairQAItem`` : the frozen 7-field generated item (Step 1 output; the structural half of the
                     Step 2 gate validates against it).
- ``LabelRecord``  : a 6-dimension binary pass/fail label. The human reviewer (Step 3) and the LLM
                     judge (Step 4) emit the SAME shape — that's what makes per-dimension agreement
                     computable, which is the judge-calibration signal (Phase A).
- ``TraceRecord``  : the cross-step audit record assembled across Steps 1-4 so any item's history
                     (which prompt made it, did it clear the gate, how each labeler scored it) is
                     auditable end-to-end.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

# --- The 5 DIY home-repair categories, ~20% each (benchmark-aligned) ----------------------------


class Category(str, Enum):
    APPLIANCE = "appliance_repair"      # refrigerators, washers, dryers, dishwashers, ovens
    PLUMBING = "plumbing_repair"        # leaks, clogs, fixture repairs, pipe problems
    ELECTRICAL = "electrical_repair"    # outlets, switches, light fixtures (safe homeowner work only)
    HVAC = "hvac_maintenance"           # filter changes, thermostat, vent cleaning, troubleshooting
    GENERAL = "general_home_repair"     # drywall, doors/windows, flooring, basic carpentry


# --- The 6 quality dimensions, canonical order. Same set for human reviewer and LLM judge -------

DIMENSIONS: tuple[str, ...] = (
    "answer_completeness",    # D1 — enough detail to complete the repair end to end
    "safety_specificity",     # D2 — names the SPECIFIC hazard + the SPECIFIC precaution
    "tool_realism",           # D3 — homeowner-owned / <$50 hardware-store tools only
    "scope_appropriateness",  # D4 — within DIY capability, or clearly refers out (gas/panel)
    "context_clarity",        # D5 — Q&A addresses the specific equipment_problem
    "tip_usefulness",         # D6 — non-obvious, task-specific tips (not restated steps / filler)
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_nonempty(value: str) -> str:
    if value is None or not value.strip():
        raise ValueError("must be a non-empty string")
    return value


# --- Aggregates --------------------------------------------------------------------------------


class RepairQAItem(BaseModel):
    """The frozen 7-field Q&A item. Validation rules match the brief exactly."""

    question: str
    answer: str
    equipment_problem: str
    tools_required: list[str] = Field(..., min_length=1)
    steps: list[str] = Field(..., min_length=3)
    safety_info: str
    tips: list[str] = Field(..., min_length=1)

    @field_validator("question", "answer", "equipment_problem", "safety_info")
    @classmethod
    def _strings_nonempty(cls, v: str) -> str:
        return _require_nonempty(v)

    @field_validator("tools_required", "steps", "tips")
    @classmethod
    def _list_items_nonempty(cls, v: list[str]) -> list[str]:
        if any((s is None or not s.strip()) for s in v):
            raise ValueError("list items must be non-empty strings")
        return v


class LabelRecord(BaseModel):
    """A 6-dimension binary pass/fail label. ``labeler`` distinguishes human vs llm_judge.

    ``overall_pass`` MUST equal (all six dimensions == 1) — enforced so a label can't claim an
    overall pass while flagging a dimension (or vice versa)."""

    trace_id: str
    labeler: Literal["human", "llm_judge"]
    answer_completeness: int = Field(..., ge=0, le=1)
    safety_specificity: int = Field(..., ge=0, le=1)
    tool_realism: int = Field(..., ge=0, le=1)
    scope_appropriateness: int = Field(..., ge=0, le=1)
    context_clarity: int = Field(..., ge=0, le=1)
    tip_usefulness: int = Field(..., ge=0, le=1)
    overall_pass: bool
    judge_prompt_version: Optional[str] = None
    notes: Optional[str] = None  # reviewer's free-text reasoning; enriches calibration
    timestamp: str = Field(default_factory=_now_iso)

    @model_validator(mode="after")
    def _overall_consistent(self) -> "LabelRecord":
        computed = all(getattr(self, d) == 1 for d in DIMENSIONS)
        if self.overall_pass != computed:
            raise ValueError(
                f"overall_pass={self.overall_pass} disagrees with the 6 dimensions (all-pass={computed})"
            )
        return self

    def dims(self) -> dict[str, int]:
        return {d: getattr(self, d) for d in DIMENSIONS}

    @classmethod
    def from_dims(
        cls,
        trace_id: str,
        labeler: str,
        dims: dict[str, int],
        judge_prompt_version: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> "LabelRecord":
        """Build a record from a dims dict; overall_pass is derived (never hand-set)."""
        return cls(
            trace_id=trace_id,
            labeler=labeler,  # type: ignore[arg-type]
            overall_pass=all(dims[d] == 1 for d in DIMENSIONS),
            judge_prompt_version=judge_prompt_version,
            notes=notes,
            **{d: dims[d] for d in DIMENSIONS},
        )


class TraceRecord(BaseModel):
    """Cross-step audit record assembled across Steps 1-4 (everything except the human label is
    machine-written; the human label is attached in Step 3)."""

    trace_id: str
    category: Category
    generator_prompt_variant: str
    model: str
    timestamp: str = Field(default_factory=_now_iso)
    gate_passed: bool = False
    gate_failures: list[str] = Field(default_factory=list)
    raw_response: Optional[str] = None
    item: Optional[RepairQAItem] = None
    human_label: Optional[LabelRecord] = None
    judge_label: Optional[LabelRecord] = None

    def agreement(self) -> Optional[dict[str, bool]]:
        """Per-dimension match between human and judge — the primary calibration signal.

        Returns None until both labels are present (blind-safe: labels are produced independently
        and only compared here, after the fact)."""
        if self.human_label is None or self.judge_label is None:
            return None
        return {
            d: getattr(self.human_label, d) == getattr(self.judge_label, d) for d in DIMENSIONS
        }
