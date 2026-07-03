"""Step 2 follow-up — when the gate's distribution check flags an under-represented category, generate
additional items for THAT category and append them to the run (continuing trace ids), then re-gate.
Keeps the generator + variant identical to the run (no model/prompt swap mid-run).

Run: PYTHONPATH=src .venv/bin/python scripts/topup_category.py <run_id> <category_value> <n>
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from diy_repair_qa import store  # noqa: E402
from diy_repair_qa.generate import try_generate_item  # noqa: E402
from diy_repair_qa.llm import generator_model  # noqa: E402
from diy_repair_qa.schema import Category, TraceRecord  # noqa: E402

RID, CAT_VALUE, N = sys.argv[1], sys.argv[2], int(sys.argv[3])
cat = Category(CAT_VALUE)
traces = store.load_traces(RID)
variant = next((t.generator_prompt_variant for t in traces), "generator_baseline")
model = generator_model()

existing = [t for t in traces if t.category == cat]
start_idx = max((int(t.trace_id.rsplit("_", 1)[1]) for t in existing), default=0)
gi = sum(1 for t in traces)  # continue the scenario round-robin

print(f"topping up {N} × {CAT_VALUE} on {RID}  ·  variant={variant}  ·  model={model}")
for k in range(N):
    item = try_generate_item(cat, variant, model, scenario_index=gi + k)
    idx = start_idx + k + 1
    traces.append(TraceRecord(
        trace_id=f"{cat.value}_{idx:02d}", category=cat, generator_prompt_variant=variant,
        model=model, gate_passed=item is not None,
        gate_failures=[] if item else ["generation_failed_or_malformed"], item=item))
    print(f"  +{cat.value}_{idx:02d}  {'ok' if item else 'FAILED'}", flush=True)

store.save_traces(RID, traces)
store.refresh_meta(RID)
print(f"\nrun {RID} now has {len(traces)} items. re-run: scripts/gate_report.py {RID}")
