"""The 5 DIY home-repair categories with light guidance + a hand-list of realistic homeowner tools.

The hand-list is the grounding source for D3 (tool realism): tools a typical homeowner already owns
or could buy at a general hardware store for under $50. It is grounding ONLY — it seeds the generator
prompt; it never becomes answer text. (Scraper/RAG grounding from buddy-check is out of scope here.)
"""

from __future__ import annotations

from .schema import Category

CATEGORY_GUIDE: dict[Category, dict] = {
    Category.APPLIANCE: {
        "blurb": "fixing a common household appliance (refrigerator, washer, dryer, dishwasher, oven)",
        "examples": [
            "a refrigerator that isn't cooling but the freezer works",
            "a washing machine that won't drain",
            "a dryer that runs but doesn't heat",
            "a dishwasher leaving dishes gritty",
        ],
    },
    Category.PLUMBING: {
        "blurb": "fixing a common plumbing problem (leaks, clogs, fixture repairs, pipe problems)",
        "examples": [
            "a faucet that drips steadily after being shut off",
            "a slow-draining bathroom sink",
            "a toilet that keeps running after flushing",
            "a showerhead with weak water pressure",
        ],
    },
    Category.ELECTRICAL: {
        "blurb": "safe homeowner-level electrical work (outlet replacement, switch repair, light fixtures)",
        "examples": [
            "replacing a worn-out wall outlet",
            "a light switch that has to be jiggled to work",
            "installing a new ceiling light fixture",
            "a wall outlet that suddenly stopped working",
        ],
    },
    Category.HVAC: {
        "blurb": "basic HVAC maintenance and troubleshooting (filters, thermostat, vents)",
        "examples": [
            "replacing a dirty furnace filter",
            "a thermostat that won't reach the set temperature",
            "cleaning dusty supply and return vents",
            "an AC unit that runs but doesn't cool well",
        ],
    },
    Category.GENERAL: {
        "blurb": "general home repair (drywall, doors and windows, flooring, basic carpentry)",
        "examples": [
            "patching a fist-sized hole in drywall",
            "a door that sticks and won't latch",
            "a squeaky hardwood floorboard",
            "a window that won't stay open",
        ],
    },
}

# Realistic homeowner-owned / sub-$50 hardware-store tools (D3 realism grounding seed). NOT
# professional, specialty, or trade-only tools (no manifold gauges, pipe threaders, multimeters
# beyond a basic one, refrigerant scales, etc.).
HAND_LIST_TOOLS: list[str] = [
    "screwdriver set (Phillips and flathead)", "adjustable wrench", "pliers", "needle-nose pliers",
    "channel-lock pliers", "utility knife", "tape measure", "level", "hammer", "cordless drill",
    "drill bit set", "stud finder", "voltage tester", "flashlight", "plunger", "drain snake",
    "plumber's tape (PTFE)", "bucket", "putty knife", "caulk gun", "painter's tape", "sandpaper",
    "safety glasses", "work gloves", "shop vacuum", "replacement furnace filter", "wire stripper",
    "wire nuts", "allen wrench set", "pipe wrench", "rags", "flashlight or headlamp",
]


def category_context(category: Category) -> dict:
    g = CATEGORY_GUIDE[category]
    return {
        "category": category.value,
        "blurb": g["blurb"],
        "examples": "; ".join(g["examples"]),
        "tools": ", ".join(HAND_LIST_TOOLS),
    }
