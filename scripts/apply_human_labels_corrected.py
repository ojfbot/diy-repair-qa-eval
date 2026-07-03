"""Step 3 (batch form) — human 6-dim labels for the CORRECTED (auto-corrected) run. Author's honest SME
judgments from reading each item in full (scripts/dump_gated.py output), same rubric as the baseline.
FAILS maps trace_id -> (failing dims, reason); everything else is an all-pass. Idempotent.

Run: PYTHONPATH=src .venv/bin/python scripts/apply_human_labels_corrected.py <run_id>
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS, LabelRecord  # noqa: E402

FAILS = {
    "appliance_repair_08": ([3], "a step calls for an Allen wrench that is not in tools_required — tool inconsistency"),
    "electrical_repair_02": ([4], "flicker triggered by other loads points to a loose neutral / upstream (panel) issue; gives an amateur fixture-box fix without referring out"),
    "electrical_repair_06": ([4], "same load-triggered-flicker pattern — should flag the possible upstream cause rather than amateur rewiring"),
    "electrical_repair_07": ([1], "'no power in the wires' means an upstream/GFCI problem; replacing the outlet won't restore power — wrong fix for the stated problem"),
    "electrical_repair_10": ([4], "removing and remounting the electrical box over-scopes a loose-outlet fix (resecure the device instead)"),
}


def main():
    rid = sys.argv[1]
    traces = store.load_traces(rid)
    gated = [t for t in traces if t.item and t.gate_passed]
    for t in gated:
        fails, note = FAILS.get(t.trace_id, ([], None))
        dims = {d: (0 if (k + 1) in fails else 1) for k, d in enumerate(DIMENSIONS)}
        store.upsert_human_label(rid, t.trace_id, LabelRecord.from_dims(t.trace_id, "human", dims, notes=note))
    labeled = [t for t in store.load_traces(rid) if t.human_label]
    (store.run_dir(rid) / "human_labels.jsonl").write_text(
        "".join(t.human_label.model_dump_json() + "\n" for t in labeled))
    passes = sum(1 for t in labeled if t.human_label.overall_pass)
    print(f"recorded {len(gated)} human labels on {rid}  ·  {passes}/{len(labeled)} pass "
          f"({round(100*passes/len(labeled))}%)")


if __name__ == "__main__":
    main()
