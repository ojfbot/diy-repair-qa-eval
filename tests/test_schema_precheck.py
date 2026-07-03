"""Unit tests for the structural contract (schema) and the Step-2 per-dimension pre-checks.
No LLM calls — pure logic. Run: PYTHONPATH=src .venv/bin/python -m pytest -q"""

import pytest
from pydantic import ValidationError

from diy_repair_qa.precheck import precheck_item
from diy_repair_qa.schema import DIMENSIONS, LabelRecord, RepairQAItem


def _good_item(**overrides):
    base = dict(
        question="My kitchen faucet drips steadily even when fully closed. How do I fix it?",
        answer="Shut off the supply valves under the sink, then replace the worn cartridge…",
        equipment_problem="Dripping kitchen faucet",
        tools_required=["adjustable wrench", "screwdriver set", "replacement cartridge"],
        steps=["Turn off the hot and cold supply valves under the sink.",
               "Remove the handle and unscrew the retaining nut.",
               "Pull the old cartridge, insert the new one, and reassemble."],
        safety_info="Close both supply valves and open the faucet to release line pressure before "
                    "removing the cartridge, so you don't get sprayed with pressurized water.",
        tips=["Take a photo of the cartridge orientation before removing it — many fit two ways "
              "and only one seals correctly."],
    )
    base.update(overrides)
    return RepairQAItem(**base)


# --- schema invariants ---

def test_good_item_validates():
    _good_item()


def test_steps_min_3():
    with pytest.raises(ValidationError):
        _good_item(steps=["only", "two"])


def test_tools_min_1():
    with pytest.raises(ValidationError):
        _good_item(tools_required=[])


def test_tips_min_1():
    with pytest.raises(ValidationError):
        _good_item(tips=[])


def test_empty_safety_rejected():
    with pytest.raises(ValidationError):
        _good_item(safety_info="   ")


# --- LabelRecord: overall_pass is derived and enforced ---

def test_overall_pass_derived_true():
    rec = LabelRecord.from_dims("t1", "human", {d: 1 for d in DIMENSIONS})
    assert rec.overall_pass is True


def test_overall_pass_derived_false_on_any_fail():
    dims = {d: 1 for d in DIMENSIONS}
    dims["safety_specificity"] = 0
    rec = LabelRecord.from_dims("t1", "llm_judge", dims)
    assert rec.overall_pass is False


def test_overall_pass_inconsistency_rejected():
    with pytest.raises(ValidationError):
        LabelRecord(trace_id="t1", labeler="human", overall_pass=True,
                    **{d: (0 if d == "tool_realism" else 1) for d in DIMENSIONS})


# --- per-dimension pre-checks ---

def test_precheck_passes_good_item():
    assert precheck_item(_good_item()) == []


def test_precheck_flags_short_safety():
    fails = precheck_item(_good_item(safety_info="Be careful."))
    assert "D2_safety_too_short" in fails


def test_precheck_flags_generic_safety():
    # >=80 chars (clears the length pre-check) but dominated by generic boilerplate
    fails = precheck_item(_good_item(
        safety_info="Be careful while doing this repair and always stay safe and use caution "
                    "around the work area at all times."))
    assert "D2_safety_generic_phrase" in fails


def test_precheck_flags_pro_tool():
    fails = precheck_item(_good_item(
        tools_required=["adjustable wrench", "professional-grade refrigerant manifold gauge"]))
    assert "D3_pro_tool" in fails


def test_precheck_flags_short_tips():
    fails = precheck_item(_good_item(tips=["good luck"]))
    assert "D6_tips_too_short" in fails


def test_precheck_flags_generic_tip():
    fails = precheck_item(_good_item(tips=["Take your time.", "Be patient with this repair process."]))
    assert "D6_tip_generic" in fails
