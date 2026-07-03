"""Step 6 — package the deliverable. Assembles deliverable/ with a machine-readable results.json
(summary of every graded bar), the 5 charts, and the baseline + corrected datasets.

Run: PYTHONPATH=src .venv/bin/python scripts/build_bundle.py <baseline_run> <corrected_run>
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.schema import DIMENSIONS  # noqa: E402

BASE, CORR = sys.argv[1], sys.argv[2]
OUT = ROOT / "deliverable"
(OUT / "charts").mkdir(parents=True, exist_ok=True)


def _read(run_id, name):
    p = store.run_dir(run_id) / name
    return json.loads(p.read_text()) if p.exists() else None


def _dataset(run_id):
    return [t for t in store.load_traces(run_id) if t.item and t.gate_passed]


base_gate = _read(BASE, "gate_report.json")
base_metrics = _read(BASE, "segment_metrics.json")
corr_metrics = _read(CORR, "segment_metrics.json")
before_after = _read(CORR, "before_after.json")

results = {
    "project": "diy-repair-qa",
    "task": "synthetic DIY home-repair Q&A generation + data-quality gate + 6-dim human/LLM-judge "
            "labeling + two-phase prompt correction",
    "generator": {"model": "qwen2.5:14b", "note": "local, held FIXED across baseline/corrected"},
    "judge": {"model": "claude-haiku-4-5", "temperature": 0.0, "calibrated_prompt_version": "v6"},
    "dimensions": list(DIMENSIONS),
    "baseline_run": BASE,
    "corrected_run": CORR,
    "step2_gate": base_gate,
    "phase_a_calibration": {
        "agreement_per_dim_pct": base_metrics.get("agreement_pct") if base_metrics else None,
        "min_agreement_pct": base_metrics.get("min_agreement_pct") if base_metrics else None,
        "calibrated": base_metrics.get("phase_a_calibrated") if base_metrics else None,
        "target": 80.0,
    },
    "phase_b_before_after": before_after,
    "corrected_segment_metrics": corr_metrics,
}
(OUT / "results.json").write_text(json.dumps(results, indent=2, default=str))

# charts
for png in sorted((ROOT / "visualizations").glob("*.png")):
    shutil.copy(png, OUT / "charts" / png.name)

# datasets (gate-passed items, full trace)
for label, rid in (("baseline", BASE), ("corrected", CORR)):
    ds = _dataset(rid)
    (OUT / f"dataset_{label}.jsonl").write_text("".join(t.model_dump_json() + "\n" for t in ds))

print(f"wrote {OUT}/results.json  ·  {len(list((OUT/'charts').glob('*.png')))} charts  ·  "
      f"datasets baseline+corrected")
print(json.dumps({
    "phase_a_min_agreement": results["phase_a_calibration"]["min_agreement_pct"],
    "phase_a_calibrated": results["phase_a_calibration"]["calibrated"],
    "before_after": {k: v.get("improvement_ratio") for k, v in (before_after or {}).get("labelers", {}).items()}
        if before_after else None,
}, indent=2))
