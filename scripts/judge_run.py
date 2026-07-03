"""Step 4 — LLM-as-Judge. Scores every GATE-PASSED item in a run on the 6 dimensions (Claude Haiku,
temp 0.0), attaches the judge_label to each TraceRecord, and writes a judge_<version>.jsonl snapshot
so Phase A can compare judge versions. Re-runnable: pass a prompt version to re-judge with a revised
rubric without regenerating data.

Run: PYTHONPATH=src .venv/bin/python scripts/judge_run.py [run_id] [judge_version]
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.judge import judge_prompt_version, try_judge_item  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS  # noqa: E402

RID = sys.argv[1] if len(sys.argv) > 1 else store.latest_run()
PV = sys.argv[2] if len(sys.argv) > 2 else judge_prompt_version()
if not RID:
    print("no run found"); sys.exit(1)

traces = store.load_traces(RID)
gated = [t for t in traces if t.item and t.gate_passed]
print(f"judging {len(gated)} gate-passed items in {RID} with judge {PV} (Claude Haiku, temp 0.0)…")

labels = {}
for i, t in enumerate(gated, 1):
    lab = try_judge_item(t.item, t.trace_id, prompt_version=PV)
    if lab:
        t.judge_label = lab
        labels[t.trace_id] = lab
        fails = [d for d in DIMENSIONS if getattr(lab, d) == 0]
        print(f"  [{i:2}/{len(gated)}] {t.trace_id:24} {'PASS' if lab.overall_pass else 'FAIL: ' + ','.join(fails)}", flush=True)
    else:
        print(f"  [{i:2}/{len(gated)}] {t.trace_id:24} JUDGE-FAILED (malformed)", flush=True)

store.save_traces(RID, traces)
# snapshot this judge version's labels (Phase A compares versions)
snap = store.run_dir(RID) / f"judge_{PV}.jsonl"
snap.write_text("".join(lab.model_dump_json() + "\n" for lab in labels.values()))

n = len(labels)
print(f"\n=== JUDGE {PV} — {RID} ({n} judged) ===")
for d in DIMENSIONS:
    p = sum(1 for lab in labels.values() if getattr(lab, d) == 1)
    print(f"  {d:24} pass {p}/{n}  ({round(100*p/n) if n else 0}%)")
op = sum(1 for lab in labels.values() if lab.overall_pass)
print(f"  {'OVERALL (all 6)':24} pass {op}/{n}  fail-rate {round(100*(n-op)/n,1) if n else 0}%")
print(f"\nwrote {snap}")
