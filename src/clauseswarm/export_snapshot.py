"""CLI helper to regenerate docs/data/benchmark_snapshot.json from real corpus."""

from __future__ import annotations

import json
from pathlib import Path

from .pipeline import load_corpus_documents, run_comparison


def export_default_snapshot() -> Path:
    """Compute live comparison on corpus/ and write snapshot for GitHub Pages UI."""
    repo_root = Path(__file__).resolve().parents[2]
    corpus_dir = repo_root / "corpus"
    output_path = repo_root / "docs" / "data" / "benchmark_snapshot.json"
    docs = load_corpus_documents(corpus_dir)
    result = run_comparison(docs)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return output_path


if __name__ == "__main__":
    written = export_default_snapshot()
    print(f"Exported verified benchmark snapshot to {written}")
