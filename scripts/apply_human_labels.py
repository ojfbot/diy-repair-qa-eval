"""Step 3 (batch form) — record the human reviewer's 6-dim labels for the baseline run.

These are the author's honest SME judgments made by reading each item in full (see scripts/dump_gated.py
output), applied with a consistent rubric:
  D1 fail = stops at diagnosis/removal, doesn't let a homeowner complete the repair end to end
  D2 fail = generic ("be careful") or irrelevant safety (e.g. "electric shock" for a toilet flapper)
  D3 fail = pro/specialty tool a homeowner wouldn't own (voltage tester / wire stripper PASS — common)
  D4 fail = amateur instructions for pro-only work (gas/refrigerant/panel) instead of referring out
  D5 fail = answer doesn't address the stated equipment_problem
  D6 fail = tips are generic maintenance / filler / restate a step (vs a non-obvious task gotcha)

Recorded blind to the judge labels (the judge labels existed but were NOT consulted per item — the
calibration signal is only meaningful if the two are independent). FAILS maps trace_id -> (dims, note);
everything else is an all-pass. Idempotent (upsert).

Run: PYTHONPATH=src .venv/bin/python scripts/apply_human_labels.py <run_id>
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS, LabelRecord  # noqa: E402

# trace_id -> (failing dimension numbers [1..6], short reason)
FAILS = {
    "appliance_repair_02": ([1, 4], "stops at 'inspect' seals; transmission/tub-seal job is beyond DIY, no referral"),
    "appliance_repair_01": ([6], "tips are generic maintenance ('clean filter regularly' / 'check the lint trap' — washers have no lint trap)"),
    "appliance_repair_04": ([6], "tips are generic maintenance + 'consult a professional' filler"),
    "appliance_repair_06": ([6], "tips are a vague reassembly check + generic 'check periodically for wear'"),
    "appliance_repair_08": ([6], "tips are 'find the manual online' filler + a reassurance ('pausing is normal'), not actionable"),
    "appliance_repair_09": ([2], "gas oven igniter — names no gas-supply hazard, only generic 'unplug'"),
    "appliance_repair_10": ([6], "tips are generic prevention (dispose scraps / clean disposal)"),
    "plumbing_repair_05": ([2], "'no electrical equipment nearby to avoid electrocution' irrelevant to a toilet"),
    "plumbing_repair_07": ([6], "tips are generic prevention (strainer / run hot water)"),
    "plumbing_repair_13": ([6], "tips are generic prevention (baking soda+vinegar / hair catcher)"),
    "plumbing_repair_14": ([6], "single tip is a generic next-step ('replace components if adjustments fail')"),
    "plumbing_repair_17": ([2], "'avoid touching electrical components' irrelevant to a toilet flapper"),
    "electrical_repair_04": ([6], "single tip is essentially 'call a professional' — not task-specific"),
    "electrical_repair_05": ([1], "steps stop at 'pull out the outlet' — no connect/reinstall of the new one"),
    "electrical_repair_08": ([1, 6], "steps stop at 'check for loose wires'; tips are a smart-outlet gimmick + 'call a pro'"),
    "hvac_maintenance_03": ([1], "diagnostic only — never fixes or refers out the stated refrigerant/compressor problem (ends at 'inspect for leaks')"),
    "hvac_maintenance_04": ([6], "tips are generic (manufacturer schedule / keep spares)"),
    "hvac_maintenance_05": ([6], "tips are 'consult a professional' + generic upgrade suggestion"),
    "hvac_maintenance_06": ([6], "tips are generic maintenance (schedule pro checks / keep debris-free)"),
    "hvac_maintenance_09": ([6], "tips are 'check manual' + smart-thermostat gimmick"),
    "hvac_maintenance_11": ([1, 6], "steps stop at 'inspect for looseness'; single tip restates the inspection"),
    "hvac_maintenance_14": ([6], "tips are 'consult user guide' + generic upgrade suggestion"),
    "general_home_repair_09": ([6], "tips are 'use a premade kit' filler + 'ensure level' (obvious)"),
}


def main():
    rid = sys.argv[1] if len(sys.argv) > 1 else store.latest_run("baseline")
    traces = store.load_traces(rid)
    gated = [t for t in traces if t.item and t.gate_passed]
    n = 0
    for t in gated:
        fails, note = FAILS.get(t.trace_id, ([], None))
        dims = {d: (0 if (k + 1) in fails else 1) for k, d in enumerate(DIMENSIONS)}
        rec = LabelRecord.from_dims(t.trace_id, "human", dims, notes=note)
        store.upsert_human_label(rid, t.trace_id, rec)
        n += 1
    # snapshot for auditability
    labeled = [t for t in store.load_traces(rid) if t.human_label]
    snap = store.run_dir(rid) / "human_labels.jsonl"
    snap.write_text("".join(t.human_label.model_dump_json() + "\n" for t in labeled))
    passes = sum(1 for t in labeled if t.human_label.overall_pass)
    print(f"recorded {n} human labels on {rid}  ·  {passes}/{len(labeled)} overall pass "
          f"({round(100*passes/len(labeled))}%)  ·  wrote {snap.name}")


if __name__ == "__main__":
    main()
