"""Dataset loading for Conic-Solver experiments.

Records are dicts with ``id``, ``split``, ``fact_expressions``,
``query_expressions``, ``answer_expressions`` and, for v3 training records,
``models`` (weak labels, read-only).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONIC10K = ROOT / "Conic10K" / "conic10k"
V3 = ROOT / "data" / "train_with_models_v3.json"
ERRATA = ROOT / "data" / "answer_errata.json"


def load_split(split: str):
    """Official Conic10K split; ``id`` is the 1-based index (matches v3 ids for train)."""
    data = json.loads((CONIC10K / f"{split}.json").read_text(encoding="utf-8"))
    return [dict(r, id=i + 1, split=split) for i, r in enumerate(data)]


def load_v3():
    data = json.loads(V3.read_text(encoding="utf-8"))
    return [dict(r, split="train") for r in data]


def load_all():
    return {s: load_split(s) for s in ("train", "dev", "test")}


def load_errata():
    """Reviewed reference-answer corrections for v3 records: id -> erratum entry."""
    if not ERRATA.exists():
        return {}
    data = json.loads(ERRATA.read_text(encoding="utf-8"))
    return {e["id"]: e for e in data.get("errata", []) if e.get("split", "train") == "train"}


def reference_answer(record, use_errata=False, errata=None):
    """The answer a search result is checked against.

    Only trajectory construction and diagnosis pass ``use_errata=True``; dev/test
    evaluation always uses the official answer.
    """
    if use_errata and record.get("split", "train") == "train":
        entry = (errata if errata is not None else load_errata()).get(record["id"])
        if entry and entry.get("corrected_answer"):
            return entry["corrected_answer"]
    return record["answer_expressions"]

