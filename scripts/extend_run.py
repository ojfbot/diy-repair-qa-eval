"""Append n items PER CATEGORY to an existing run (all 5 categories), persisting incrementally.
Lets a large run be built in small inline chunks that dodge long-job teardowns.

Run: PYTHONPATH=src .venv/bin/python scripts/extend_run.py <run_id> <n_per_category>
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.generate import try_generate_item  # noqa: E402
from diy_repair_qa.llm import generator_model  # noqa: E402
from diy_repair_qa.schema import Category, TraceRecord  # noqa: E402

RID, N = sys.argv[1], int(sys.argv[2])
traces = store.load_traces(RID)
variant = next((t.generator_prompt_variant for t in traces), "generator_baseline")
model = generator_model()
gi = len(traces)

for cat in Category:
    existing = [t for t in traces if t.category == cat]
    start = max((int(t.trace_id.rsplit("_", 1)[1]) for t in existing), default=0)
    for k in range(N):
        item = try_generate_item(cat, variant, model, scenario_index=gi)
        gi += 1
        idx = start + k + 1
        traces.append(TraceRecord(
            trace_id=f"{cat.value}_{idx:02d}", category=cat, generator_prompt_variant=variant,
            model=model, gate_passed=item is not None,
            gate_failures=[] if item else ["generation_failed_or_malformed"], item=item))
        store.save_traces(RID, traces)  # incremental
        print(f"  +{cat.value}_{idx:02d}  {'ok' if item else 'FAILED'}", flush=True)

store.refresh_meta(RID)
print(f"\nrun {RID} now has {len(traces)} items.")
