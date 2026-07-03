"""Idempotently fill a run so EVERY category has `target` items, generating only the per-category
deficit and persisting after each item. Safe to call repeatedly — converges to target/category even if
interrupted (re-run picks up the remaining deficit). Dodges long-job teardowns via incremental saves.

Run: PYTHONPATH=src .venv/bin/python scripts/fill_run.py <run_id> <target_per_category>
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.generate import try_generate_item  # noqa: E402
from diy_repair_qa.llm import generator_model  # noqa: E402
from diy_repair_qa.schema import Category, TraceRecord  # noqa: E402

RID, TARGET = sys.argv[1], int(sys.argv[2])
traces = store.load_traces(RID)
variant = next((t.generator_prompt_variant for t in traces), "generator_corrected")
model = generator_model()
gi = len(traces)

for cat in Category:
    existing = [t for t in traces if t.category == cat]
    have = len(existing)
    start = max((int(t.trace_id.rsplit("_", 1)[1]) for t in existing), default=0)
    need = max(0, TARGET - have)
    for k in range(need):
        item = try_generate_item(cat, variant, model, scenario_index=gi)
        gi += 1
        idx = start + k + 1
        traces.append(TraceRecord(
            trace_id=f"{cat.value}_{idx:02d}", category=cat, generator_prompt_variant=variant,
            model=model, gate_passed=item is not None,
            gate_failures=[] if item else ["generation_failed_or_malformed"], item=item))
        store.save_traces(RID, traces)
        print(f"  +{cat.value}_{idx:02d}  {'ok' if item else 'FAILED'}", flush=True)

store.refresh_meta(RID)
from collections import Counter  # noqa: E402
print(f"\nrun {RID}: {len(traces)} items  ·  per-cat {dict(Counter(t.category.value for t in traces))}")
