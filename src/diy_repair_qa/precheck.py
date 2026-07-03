"""Step 2 — lightweight per-dimension PRE-CHECKS. Cheap rule/heuristic gates that screen out
obviously-bad items on the 6 dimensions BEFORE spending human or LLM-judge effort on them. These are
NOT the full 6-dim evaluation — just fast, conservative filters (length, phrase/term block-lists).

An item that trips any pre-check is dropped from the gated set (its TraceRecord gets gate_passed=False
+ the reason in gate_failures). Conservative by design: better to keep a borderline item (the judge
will catch it) than to over-drop and starve a category.

(buddy-check lacked these — they're the brief's "lightweight per-dimension pre-checks".)
"""

from __future__ import annotations

from .schema import RepairQAItem

# D2 — generic safety boilerplate the brief explicitly fails ("be careful" / "stay safe" / …)
GENERIC_SAFETY_PHRASES = (
    "be careful", "stay safe", "use caution", "be safe", "exercise caution", "take care",
    "be cautious", "proceed with caution", "safety first", "good luck",
)
SAFETY_MIN_CHARS = 80  # the brief's example pre-check: safety_info length >= 80

# D3 — pro/specialty/trade-only tool language a homeowner wouldn't have
PRO_TOOL_TERMS = (
    "professional-grade", "professional grade", "trade-only", "trade only", "specialty tool",
    "specialized equipment", "specialised equipment", "manifold gauge", "refrigerant scale",
    "refrigerant gauge", "pipe threader", "industrial", "commercial-grade", "commercial grade",
)

# D6 — filler / generic-encouragement tips that add no task value
GENERIC_TIP_PHRASES = (
    "good luck", "take your time", "be patient", "you got this", "don't worry", "stay positive",
    "be careful",
)
TIP_MIN_CHARS = 25  # a tip shorter than this is almost certainly filler


def precheck_item(item: RepairQAItem) -> list[str]:
    """Return a list of pre-check failure reasons (empty list = passes all pre-checks)."""
    fails: list[str] = []

    # --- D2 Safety Specificity ---
    safety = item.safety_info.strip()
    low_safety = safety.lower()
    if len(safety) < SAFETY_MIN_CHARS:
        fails.append("D2_safety_too_short")
    elif any(low_safety.startswith(p) or low_safety == p for p in GENERIC_SAFETY_PHRASES) or (
        len(safety) < 120 and any(p in low_safety for p in GENERIC_SAFETY_PHRASES)
    ):
        # generic phrase that dominates a short safety note (a long note that happens to contain
        # "be cautious" alongside specifics is left for the judge to assess)
        fails.append("D2_safety_generic_phrase")

    # --- D3 Tool Realism ---
    low_tools = " ".join(item.tools_required).lower()
    if any(term in low_tools for term in PRO_TOOL_TERMS):
        fails.append("D3_pro_tool")

    # --- D6 Tip Usefulness ---
    if all(len(t.strip()) < TIP_MIN_CHARS for t in item.tips):
        fails.append("D6_tips_too_short")
    elif any(low_tip.strip() in GENERIC_TIP_PHRASES or low_tip.strip().rstrip(".!") in GENERIC_TIP_PHRASES
             for low_tip in (t.lower() for t in item.tips)):
        fails.append("D6_tip_generic")

    return fails
