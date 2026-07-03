"""Show items where the judge and human disagree on a given dimension (for calibration review).
Run: PYTHONPATH=src .venv/bin/python scripts/disagreements.py <run_id> <dim_name> [judge_version]"""

import sys
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import LabelRecord  # noqa: E402

RID, DIM = sys.argv[1], sys.argv[2]
PV = sys.argv[3] if len(sys.argv) > 3 else None

traces = {t.trace_id: t for t in store.load_traces(RID) if t.item and t.human_label}
# use a judge snapshot if a version is given, else the attached judge_label
jl = {}
if PV:
    snap = store.run_dir(RID) / f"judge_{PV}.jsonl"
    jl = {LabelRecord.model_validate_json(l).trace_id: LabelRecord.model_validate_json(l)
          for l in snap.read_text().splitlines() if l.strip()}
else:
    jl = {tid: t.judge_label for tid, t in traces.items() if t.judge_label}

for tid, t in traces.items():
    if tid not in jl:
        continue
    h, j = getattr(t.human_label, DIM), getattr(jl[tid], DIM)
    if h != j:
        m = t.item
        print(f"--- {tid}  human={h} judge={j}")
        print(f"    Q: {m.question}")
        print(f"    A: {m.answer}")
        print(f"    steps: " + " | ".join(m.steps))
        print(f"    safety: {m.safety_info}")
        print(f"    tips: {m.tips}")
