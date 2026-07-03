"""Step 3 (batch form) — human 6-dim labels for the corrected_v4 (auto-corrected) run. Author's honest
SME judgments from reading each item in full, same rubric as baseline/v3. Idempotent.
Run: PYTHONPATH=src .venv/bin/python scripts/apply_human_labels_v4.py <run_id>"""

import sys
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS, LabelRecord  # noqa: E402

FAILS = {
    "hvac_maintenance_02": ([2], "auto-corrected safety is irrelevant — 'electric shock from AA batteries' is not a real hazard for a battery swap"),
    "general_home_repair_05": ([2], "safety is generic ('tight spaces / strain'), not specific to this floor repair"),
    "general_home_repair_08": ([1], "fix is muddled/unexecutable as written — securing the board 'through the bottom' needs underside access a typical homeowner lacks"),
    "appliance_repair_10": ([4], "amateur disassembly + impeller replacement of a sealed pump; should do safe checks then refer to a technician"),
    "electrical_repair_07": ([4], "load-triggered flicker points upstream (loose neutral/panel); after the breaker check it should refer out, not give amateur in-wall rewiring"),
    "plumbing_repair_01": ([6], "single tip is generic ('hot water to melt soap scum')"),
    "plumbing_repair_07": ([6], "single tip is generic prevention ('use sink strainers')"),
}


def main():
    rid = sys.argv[1]
    gated = [t for t in store.load_traces(rid) if t.item and t.gate_passed]
    for t in gated:
        fails, note = FAILS.get(t.trace_id, ([], None))
        dims = {d: (0 if (k + 1) in fails else 1) for k, d in enumerate(DIMENSIONS)}
        store.upsert_human_label(rid, t.trace_id, LabelRecord.from_dims(t.trace_id, "human", dims, notes=note))
    labeled = [t for t in store.load_traces(rid) if t.human_label]
    (store.run_dir(rid) / "human_labels.jsonl").write_text(
        "".join(t.human_label.model_dump_json() + "\n" for t in labeled))
    passes = sum(1 for t in labeled if t.human_label.overall_pass)
    print(f"recorded {len(gated)} human labels on {rid}  ·  {passes}/{len(labeled)} pass ({round(100*passes/len(labeled))}%)")


if __name__ == "__main__":
    main()
