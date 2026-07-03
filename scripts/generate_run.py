"""Step 1 — generate a batch and persist it as a run (baseline or corrected).

Persists INCREMENTALLY (re-saves items.jsonl after every item) so that if the process is interrupted,
partial progress survives and the run can be topped up to full size with topup_category.py.

Run: PYTHONPATH=src .venv/bin/python scripts/generate_run.py [n_per_category] [variant] [prefix]
  e.g. scripts/generate_run.py 10 generator_baseline baseline
"""

import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.generate import generate_batch  # noqa: E402
from diy_repair_qa.llm import generator_model  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10           # per category; 10×5 = 50
VARIANT = sys.argv[2] if len(sys.argv) > 2 else "generator_baseline"
PREFIX = sys.argv[3] if len(sys.argv) > 3 else "baseline"

model = generator_model()
run_id = store._ts_id(PREFIX)
store.run_dir(run_id).mkdir(parents=True, exist_ok=True)
import json  # noqa: E402
(store.run_dir(run_id) / "meta.json").write_text(json.dumps(
    {"run_id": run_id, "variant": VARIANT, "model": model, "count": 0, "gate_passed": 0}, indent=2))

t0 = time.time()
print(f"run {run_id}: generating {N}/category × 5 = {N*5} items  ·  variant={VARIANT}  ·  model={model}")
acc = []


def _tick(trace):
    acc.append(trace)
    store.save_traces(run_id, acc)  # incremental persist — survives interruption
    print(f"  [{len(acc):2}/{N*5}] {trace.trace_id:24} {'ok' if trace.item else 'FAILED'}", flush=True)


generate_batch(N, variant=VARIANT, model=model, on_item=_tick)
store.refresh_meta(run_id)
valid = sum(1 for t in acc if t.item)
print(f"\nrun {run_id}: {valid}/{len(acc)} structurally valid  ·  {round(time.time()-t0)}s")
print(f"next: PYTHONPATH=src .venv/bin/python scripts/gate_report.py {run_id}")
