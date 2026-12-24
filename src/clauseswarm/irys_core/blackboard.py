"""Patched Blackboard state machine derived from dl1683/irys-stateful-swarms.

Upstream patches applied:
1. `_propagate_effects()` now calls `self._index_entry(staged)` when inserting
   synthesized contradiction entries, fixing the missing index entry gap in
   upstream `src/swarm/blackboard.py:219`.
2. Added `graph_metrics()` and `export_graph_dict()` for live graph inspection
   and Before/After cross-reference benchmarking.
"""

from __future__ import annotations

import json
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import (
    DocumentStatus,
    Entry,
    Signal,
    WorkerRecord,
    gen_entry_id,
    gen_signal_id,
)


def _priority_rank(priority: str) -> int:
    return {"low": 0, "medium": 1, "high": 2, "critical": 3}.get(priority, 1)


def signals_similar(signal_a: Signal, signal_b: Signal) -> bool:
    """Return True when two signals share type and >= 0.5 trigram Jaccard overlap."""
    if signal_a.type != signal_b.type:
        return False

    def trigrams(text: str) -> set[str]:
        words = re.sub(r"[^\w\s]", "", text.lower()).split()
        if len(words) < 3:
            return {text.lower().strip()}
        return {" ".join(words[idx : idx + 3]) for idx in range(len(words) - 2)}

    tri_a, tri_b = trigrams(signal_a.content), trigrams(signal_b.content)
    if not tri_a or not tri_b:
        return signal_a.content.strip().lower() == signal_b.content.strip().lower()
    return len(tri_a & tri_b) / len(tri_a | tri_b) >= 0.5


@dataclass
class Blackboard:
    """Persistent structured analytical state shared by swarm workers."""

    task_instruction: str = ""
    documents: list[DocumentStatus] = field(default_factory=list)
    entries: list[Entry] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    iteration: int = 0
    total_tokens_used: int = 0
    tokens_input: int = 0
    tokens_output: int = 0
    token_budget: int = 3_000_000
    output_dir: str = ""

    def _index_entry(self, entry: Entry) -> None:
        if not hasattr(self, "_entry_index"):
            self._entry_index: dict[str, Entry] = {}
        if entry.id:
            self._entry_index[entry.id] = entry

    def _ensure_unique_id(self, entry: Entry) -> None:
        if not hasattr(self, "_entry_index"):
            self._entry_index = {}
        if entry.id and entry.id in self._entry_index:
            for _ in range(100):
                entry.id = gen_entry_id()
                if entry.id not in self._entry_index:
                    break

    def add_entry(self, entry: Entry) -> None:
        """Append one entry, index it, extract signals, and propagate graph effects."""
        self._ensure_unique_id(entry)
        self.entries.append(entry)
        self._index_entry(entry)
        self._extract_signals(entry)
        self._propagate_effects(entry)

    def add_entries_batch(self, entries: list[Entry]) -> None:
        """Append a batch of entries before extracting signals and propagating effects."""
        for entry in entries:
            self._ensure_unique_id(entry)
            self.entries.append(entry)
            self._index_entry(entry)
        for entry in entries:
            self._extract_signals(entry)
        for entry in entries:
            self._propagate_effects(entry)

    def find_entry(self, entry_id: str) -> Entry | None:
        """Find an entry by ID using the O(1) index cache."""
        if hasattr(self, "_entry_index"):
            found = self._entry_index.get(entry_id)
            if found is not None:
                return found
        for entry in self.entries:
            if entry.id == entry_id:
                self._index_entry(entry)
                return entry
        return None

    def is_indexed(self, entry_id: str) -> bool:
        """Return True if entry_id exists in the O(1) entry index."""
        return hasattr(self, "_entry_index") and entry_id in self._entry_index

    def add_signal(self, signal: Signal) -> None:
        """Register a signal while deduplicating similar open signals."""
        for existing in self.signals:
            if existing.status == "open" and signals_similar(existing, signal):
                if _priority_rank(signal.priority) > _priority_rank(existing.priority):
                    existing.priority = signal.priority
                return
        self.signals.append(signal)

    def _extract_signals(self, entry: Entry) -> None:
        for question in entry.opens_questions[:5]:
            if isinstance(question, str) and question.strip():
                self.add_signal(
                    Signal(
                        id=gen_signal_id(),
                        type="question",
                        content=question.strip(),
                        origin_entry=entry.id,
                        priority="medium",
                        status="open",
                        iteration_created=self.iteration,
                    )
                )
        for sig_id in entry.addresses_signals:
            for signal in self.signals:
                if signal.id == sig_id and signal.status == "open":
                    signal.status = "addressed"
                    signal.addressed_by = entry.id

    def _propagate_support(self, entry: Entry) -> None:
        for target_id in entry.supports_entries:
            target = self.find_entry(target_id)
            if not target:
                continue
            same_source_count = sum(
                1
                for other in self.entries
                if target_id in other.supports_entries
                and other.source
                and target.source
                and other.source.document == target.source.document
            )
            boost = 0.02 if same_source_count > 2 else 0.05
            target.confidence = round(min(0.98, target.confidence + boost), 4)

    def _propagate_contradictions(self, entry: Entry) -> None:
        staged_entries: list[Entry] = []
        contradiction_penalized = False
        for target_id in entry.contradicts_entries:
            target = self.find_entry(target_id)
            if not target:
                continue
            target.confidence = round(max(0.1, target.confidence - 0.12), 4)
            if not contradiction_penalized:
                entry.confidence = round(max(0.1, entry.confidence - 0.12), 4)
                contradiction_penalized = True
            target.status = "disputed"
            entry.status = "disputed"
            conflict_entry = Entry(
                id=gen_entry_id(),
                type="contradiction",
                content=(
                    f"CONFLICT: [{entry.id}] {entry.content[:150]} "
                    f"vs [{target_id}] {target.content[:150]}"
                ),
                created_by=WorkerRecord("system", "contradiction_detection", self.iteration),
                confidence=1.0,
                status="active",
                tags=["auto-conflict", "cross-doc"],
            )
            staged_entries.append(conflict_entry)
            self.add_signal(
                Signal(
                    id=gen_signal_id(),
                    type="contradiction_resolution",
                    content=f"Resolve conflict between {entry.id} and {target_id}",
                    origin_entry=entry.id,
                    priority="critical",
                    status="open",
                    iteration_created=self.iteration,
                )
            )
            for other in list(self.entries):
                if target_id in other.supports_entries:
                    other.confidence = round(max(0.1, other.confidence - 0.05), 4)

        # Upstream patch: index staged contradiction entries so find_entry() stays O(1).
        for staged in staged_entries:
            self.entries.append(staged)
            self._index_entry(staged)

    def _propagate_supersession(self, entry: Entry) -> None:
        for target_id in entry.supersedes_entries:
            target = self.find_entry(target_id)
            if not target:
                continue
            target.status = "superseded"
            for signal in self.signals:
                if signal.addressed_by == target_id:
                    signal.status = "open"
                    signal.addressed_by = None
                    signal.iteration_created = self.iteration

    def _propagate_effects(self, entry: Entry) -> None:
        self._propagate_support(entry)
        self._propagate_contradictions(entry)
        self._propagate_supersession(entry)

    def graph_metrics(self) -> dict[str, Any]:
        """Compute quantitative cross-reference and calibration health metrics."""
        non_system = [e for e in self.entries if e.created_by.worker_id != "system"]
        total_entries = len(self.entries)
        linked_entries = sum(
            1
            for e in non_system
            if e.supports_entries or e.contradicts_entries or e.supersedes_entries
        )
        support_edges = sum(len(e.supports_entries) for e in self.entries)
        contradict_edges = sum(len(e.contradicts_entries) for e in self.entries)
        supersede_edges = sum(len(e.supersedes_entries) for e in self.entries)
        total_edges = support_edges + contradict_edges + supersede_edges
        disputed_entries = sum(
            1 for e in self.entries if e.status == "disputed" or e.confidence < 0.4
        )
        conflict_nodes = sum(1 for e in self.entries if e.type == "contradiction")
        superseded_entries = sum(1 for e in self.entries if e.status == "superseded")
        confidences = [e.confidence for e in non_system]
        open_signals = sum(1 for s in self.signals if s.status == "open")
        addressed_signals = sum(1 for s in self.signals if s.status == "addressed")
        total_signals = len(self.signals)

        return {
            "total_entries": total_entries,
            "claim_entries": len(non_system),
            "linked_entries": linked_entries,
            "crossref_coverage_pct": round(
                (linked_entries / max(len(non_system), 1)) * 100, 1
            ),
            "support_edges": support_edges,
            "contradict_edges": contradict_edges,
            "supersede_edges": supersede_edges,
            "total_edges": total_edges,
            "disputed_entries": disputed_entries,
            "conflict_nodes": conflict_nodes,
            "superseded_entries": superseded_entries,
            "confidence_mean": round(statistics.mean(confidences), 3) if confidences else 0.0,
            "confidence_stdev": round(statistics.pstdev(confidences), 3) if len(confidences) > 1 else 0.0,
            "confidence_min": round(min(confidences), 3) if confidences else 0.0,
            "confidence_max": round(max(confidences), 3) if confidences else 0.0,
            "open_signals": open_signals,
            "addressed_signals": addressed_signals,
            "signal_closure_pct": round(
                (addressed_signals / max(total_signals, 1)) * 100, 1
            ),
        }

    def export_graph_dict(self) -> dict[str, Any]:
        """Export full-fidelity graph payload suitable for UI visualization and archival."""
        edges: list[dict[str, str]] = []
        for entry in self.entries:
            for target_id in entry.supports_entries:
                edges.append({"source": entry.id, "target": target_id, "relation": "supports"})
            for target_id in entry.contradicts_entries:
                edges.append({"source": entry.id, "target": target_id, "relation": "contradicts"})
            for target_id in entry.supersedes_entries:
                edges.append({"source": entry.id, "target": target_id, "relation": "supersedes"})

        return {
            "task_instruction": self.task_instruction,
            "iteration": self.iteration,
            "documents": [doc.to_dict() for doc in self.documents],
            "entries": [entry.to_dict() for entry in self.entries],
            "signals": [signal.to_dict() for signal in self.signals],
            "edges": edges,
            "metrics": self.graph_metrics(),
        }

    def save_snapshot(self, output_path: Path) -> None:
        """Persist full-fidelity blackboard graph state to disk as JSON."""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(self.export_graph_dict(), indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            raise RuntimeError(f"Failed to save blackboard snapshot to {output_path}: {exc}") from exc
