"""Dump gate-passed items in full WITHOUT any judge label (blind-safe), for the human reviewer to
read and label. Run: PYTHONPATH=src .venv/bin/python scripts/dump_gated.py <run_id> [n] [offset]"""

import sys
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from diy_repair_qa import store  # noqa: E402

RID = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 100
OFF = int(sys.argv[3]) if len(sys.argv) > 3 else 0
gated = [t for t in store.load_traces(RID) if t.item and t.gate_passed][OFF:OFF + N]
for t in gated:
    m = t.item
    print("=" * 96)
    print(f"{t.trace_id}  ·  {t.category.value}")
    print(f"Q: {m.question}")
    print(f"problem: {m.equipment_problem}")
    print(f"A: {m.answer}")
    print(f"tools: {m.tools_required}")
    print("steps: " + " | ".join(m.steps))
    print(f"safety: {m.safety_info}")
    print(f"tips: {m.tips}")
