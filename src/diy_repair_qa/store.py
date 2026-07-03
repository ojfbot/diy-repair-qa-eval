"""Run persistence. A *run* is one generation pass (baseline or corrected). Each run is a directory
under data/runs/<run_id>/ with meta.json + items.jsonl (one TraceRecord per line — the per-item
audit record that accumulates the gate result and both labels across steps)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .schema import LabelRecord, TraceRecord

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RUNS_DIR = DATA_DIR / "runs"


def _ts_id(prefix: str) -> str:
    return f"{prefix}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"


def run_dir(run_id: str) -> Path:
    return RUNS_DIR / run_id


def save_traces(run_id: str, traces: list[TraceRecord]) -> None:
    p = run_dir(run_id) / "items.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(t.model_dump_json() + "\n" for t in traces))


def load_traces(run_id: str) -> list[TraceRecord]:
    p = run_dir(run_id) / "items.jsonl"
    if not p.exists():
        return []
    return [
        TraceRecord.model_validate_json(line)
        for line in p.read_text().splitlines()
        if line.strip()
    ]


def create_run(traces: list[TraceRecord], variant: str, model: str, prefix: str = "baseline") -> str:
    run_id = _ts_id(prefix)
    d = run_dir(run_id)
    d.mkdir(parents=True, exist_ok=True)
    save_traces(run_id, traces)
    (d / "meta.json").write_text(
        json.dumps(
            {
                "run_id": run_id,
                "variant": variant,
                "model": model,
                "created": datetime.now(timezone.utc).isoformat(),
                "count": len(traces),
                "gate_passed": sum(1 for t in traces if t.gate_passed),
            },
            indent=2,
        )
    )
    return run_id


def refresh_meta(run_id: str) -> None:
    """Recompute count + gate_passed in meta.json from items.jsonl (after a top-up or gate run)."""
    d = run_dir(run_id)
    meta_path = d / "meta.json"
    if not meta_path.exists():
        return
    traces = load_traces(run_id)
    meta = json.loads(meta_path.read_text())
    meta["count"] = len(traces)
    meta["gate_passed"] = sum(1 for t in traces if t.gate_passed)
    meta_path.write_text(json.dumps(meta, indent=2))


def latest_run(prefix: str | None = None) -> str | None:
    if not RUNS_DIR.exists():
        return None
    for d in sorted(RUNS_DIR.iterdir(), reverse=True):
        if (d / "meta.json").exists() and (prefix is None or d.name.startswith(prefix)):
            return d.name
    return None


def list_runs() -> list[dict]:
    if not RUNS_DIR.exists():
        return []
    runs = []
    for d in sorted(RUNS_DIR.iterdir(), reverse=True):
        meta = d / "meta.json"
        if meta.exists():
            runs.append(json.loads(meta.read_text()))
    return runs


def upsert_human_label(run_id: str, trace_id: str, label: LabelRecord) -> bool:
    traces = load_traces(run_id)
    for t in traces:
        if t.trace_id == trace_id:
            t.human_label = label
            save_traces(run_id, traces)
            return True
    return False
