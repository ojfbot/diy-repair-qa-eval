"""Curated question-scenario + style grounding for the GENERATOR's question side.

These are hand-authored *shapes* of how real homeowners ask — they ground the generator so its
`question` field reads like a real person (varied across DIY-experience level and tone) instead of a
template. Every field here is an authored instruction; no verbatim content is stored or emitted.

This is the prompt-diversity lever (Key Implementation Challenge #1): a single generic prompt
produces homogeneous data, so we round-robin over scenario × level × tone across the batch.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .schema import Category

# --- homeowner DIY-experience level + tone style profiles (the "how they ask") -----------------

LEVEL: dict[str, str] = {
    "never_diy": "someone who has never done home repairs (no tools, no jargon, a little anxious)",
    "beginner": "a beginner homeowner who owns a few basic tools and has done one or two small fixes",
    "handy": "a reasonably handy homeowner comfortable with common tools and routine repairs",
    "experienced": "an experienced DIYer fluent in repair terminology asking a specific question",
}

TONE: dict[str, str] = {
    "quick": "a short, direct question, one or two lines, as if texting a handy friend",
    "detailed": "a few sentences with specifics — the symptom, what they've already tried",
    "forum_post": "a home-improvement-forum-style post — a little context, then the question",
    "frustrated": "mildly frustrated after the problem has persisted or a first attempt failed",
}


@dataclass(frozen=True)
class QuestionScenario:
    key: str
    label: str
    concern: str  # the authored *shape* of the situation
    categories: tuple[Category, ...]
    levels: tuple[str, ...]
    tones: tuple[str, ...] = field(default=("quick", "detailed", "forum_post", "frustrated"))


# --- scenario shapes across the 5 categories (distilled, not copied text) -----------------------

SCENARIOS: list[QuestionScenario] = [
    # ① Appliance
    QuestionScenario("appliance_symptom", "Appliance acting up", "describes a specific malfunction of a named appliance (won't cool, won't drain, won't heat) and wants to fix it themselves", (Category.APPLIANCE,), ("beginner", "handy", "experienced")),
    QuestionScenario("appliance_noise", "Strange noise/behavior", "notices a new noise, smell, or behavior from an appliance and asks whether it's fixable at home or needs a pro", (Category.APPLIANCE,), ("never_diy", "beginner", "handy")),
    QuestionScenario("appliance_part", "Replace a part", "thinks a specific part has failed (gasket, filter, hose, igniter) and asks how to replace it", (Category.APPLIANCE,), ("handy", "experienced")),
    # ② Plumbing
    QuestionScenario("plumbing_leak", "Leak or drip", "has a leak or persistent drip at a fixture and wants to stop it before it gets worse", (Category.PLUMBING,), ("never_diy", "beginner", "handy")),
    QuestionScenario("plumbing_clog", "Slow drain / clog", "has a slow or fully clogged drain and asks how to clear it without calling a plumber", (Category.PLUMBING,), ("beginner", "handy")),
    QuestionScenario("plumbing_fixture", "Fixture won't behave", "describes a misbehaving fixture (running toilet, weak showerhead, loose faucet handle) and wants to repair it", (Category.PLUMBING,), ("beginner", "handy", "experienced")),
    # ③ Electrical (safe homeowner work only)
    QuestionScenario("electrical_dead", "Outlet/switch dead", "has an outlet or switch that stopped working and asks how to safely diagnose and fix it", (Category.ELECTRICAL,), ("beginner", "handy")),
    QuestionScenario("electrical_replace", "Swap a device", "wants to replace a worn outlet, switch, or light fixture themselves and asks how to do it safely", (Category.ELECTRICAL,), ("beginner", "handy", "experienced")),
    QuestionScenario("electrical_flicker", "Flicker / intermittent", "describes flickering or intermittent power at a fixture and asks whether it's a DIY fix or an electrician job", (Category.ELECTRICAL,), ("never_diy", "beginner", "handy")),
    # ④ HVAC
    QuestionScenario("hvac_maintenance", "Routine maintenance", "wants to do routine HVAC upkeep (change a filter, clean vents) and asks how to do it right", (Category.HVAC,), ("never_diy", "beginner", "handy")),
    QuestionScenario("hvac_thermostat", "Thermostat trouble", "has a thermostat that won't hold or reach temperature and asks how to troubleshoot it", (Category.HVAC,), ("beginner", "handy")),
    QuestionScenario("hvac_performance", "Not heating/cooling well", "the system runs but heats or cools poorly and they want basic things to check before calling a pro", (Category.HVAC,), ("beginner", "handy", "experienced")),
    # ⑤ General
    QuestionScenario("general_drywall", "Drywall / wall damage", "has a hole, crack, or popped nail in drywall and wants a clean patch", (Category.GENERAL,), ("never_diy", "beginner", "handy")),
    QuestionScenario("general_door_window", "Door / window issue", "has a sticking door, failing latch, or window that won't stay put and wants it working smoothly", (Category.GENERAL,), ("beginner", "handy")),
    QuestionScenario("general_floor_trim", "Floor / trim fix", "has a squeaky floorboard, lifting trim, or scuffed surface and asks for a durable fix", (Category.GENERAL,), ("beginner", "handy", "experienced")),
]


def scenarios_for_category(category: Category) -> list[QuestionScenario]:
    return [s for s in SCENARIOS if category in s.categories]


def question_context(category: Category, index: int | None = None, rng: random.Random | None = None) -> dict:
    """Return a `{scenario, question_style}` grounding pair for the generator prompt.

    Deterministic when `index` is given (round-robin over the category's scenarios); random otherwise.
    The returned strings are authored *instructions* — the generator invents a fresh, specific question
    fitting the shape; nothing is copied verbatim."""
    pool = scenarios_for_category(category) or SCENARIOS
    if index is not None:
        scenario = pool[index % len(pool)]
        level = scenario.levels[index % len(scenario.levels)]
        tone = scenario.tones[index % len(scenario.tones)]
    else:
        r = rng or random
        scenario = r.choice(pool)
        level = r.choice(scenario.levels)
        tone = r.choice(scenario.tones)
    return {
        "scenario": scenario.concern,
        "question_style": f"{TONE[tone]}, from {LEVEL[level]}",
    }
