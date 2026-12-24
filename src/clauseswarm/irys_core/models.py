"""Core data models derived from dl1683/irys-stateful-swarms (MIT License).

Upstream patch applied:
- Signal.to_dict() now serializes `iteration_created` (fixing the omission
  documented in upstream mcp_redesign.md).
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any

_id_lock = threading.Lock()
_entry_counter = 0
_signal_counter = 0


def gen_entry_id() -> str:
    """Return the next sequential, thread-safe entry ID."""
    global _entry_counter
    with _id_lock:
        _entry_counter += 1
        return f"e{ _entry_counter }"


def gen_signal_id() -> str:
    """Return the next sequential, thread-safe signal ID."""
    global _signal_counter
    with _id_lock:
        _signal_counter += 1
        return f"s{ _signal_counter }"


def reset_id_counters() -> None:
    """Reset entry and signal ID counters for deterministic benchmark runs."""
    global _entry_counter, _signal_counter
    with _id_lock:
        _entry_counter = 0
        _signal_counter = 0


@dataclass
class Document:
    """Source document loaded into a blackboard analysis."""

    id: str
    name: str
    text: str = ""
    size_bytes: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.size_bytes and self.text:
            self.size_bytes = len(self.text.encode("utf-8"))


@dataclass
class EpistemicStatus:
    """Epistemic classification attached to a blackboard entry."""

    classification: str = "inference"
    source_credibility: str = "unknown"
    motivation: str = ""
    neutral_restatement: str | None = None


@dataclass
class EntrySource:
    """Document provenance link for a blackboard entry."""

    document: str | None = None
    section: str | None = None
    evidence: str = ""


@dataclass
class WorkerRecord:
    """Identifies the worker agent and iteration that authored an entry."""

    worker_id: str = ""
    description: str = ""
    iteration: int = 0


@dataclass
class Entry:
    """Typed blackboard entry with cross-reference adjacency lists."""

    id: str = ""
    type: str = "observation"
    content: str = ""
    source: EntrySource | None = None
    epistemic: EpistemicStatus | None = None
    created_by: WorkerRecord = field(default_factory=WorkerRecord)
    confidence: float = 0.5
    verified: bool | None = None
    tags: list[str] = field(default_factory=list)
    status: str = "active"
    opens_questions: list[str] = field(default_factory=list)
    supports_entries: list[str] = field(default_factory=list)
    contradicts_entries: list[str] = field(default_factory=list)
    supersedes_entries: list[str] = field(default_factory=list)
    addresses_signals: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize entry into a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "type": self.type,
            "content": self.content,
            "source": (
                {
                    "document": self.source.document,
                    "section": self.source.section,
                    "evidence": self.source.evidence,
                }
                if self.source
                else None
            ),
            "epistemic": (
                {
                    "classification": self.epistemic.classification,
                    "credibility": self.epistemic.source_credibility,
                    "motivation": self.epistemic.motivation,
                }
                if self.epistemic
                else None
            ),
            "created_by": {
                "worker_id": self.created_by.worker_id,
                "description": self.created_by.description,
                "iteration": self.created_by.iteration,
            },
            "confidence": round(float(self.confidence), 4),
            "verified": self.verified,
            "tags": list(self.tags),
            "status": self.status,
            "supports": list(self.supports_entries),
            "contradicts": list(self.contradicts_entries),
            "supersedes": list(self.supersedes_entries),
            "addresses_signals": list(self.addresses_signals),
        }


@dataclass
class Signal:
    """Coordination signal representing an open question or conflict."""

    id: str = ""
    type: str = "question"
    content: str = ""
    origin_entry: str = ""
    priority: str = "medium"
    status: str = "open"
    addressed_by: str | None = None
    iteration_created: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize signal including iteration_created (upstream fix)."""
        return {
            "id": self.id,
            "type": self.type,
            "content": self.content,
            "origin_entry": self.origin_entry,
            "priority": self.priority,
            "status": self.status,
            "addressed_by": self.addressed_by,
            "iteration_created": self.iteration_created,
        }


@dataclass
class DocumentStatus:
    """Runtime read-progress tracking for each corpus document."""

    id: str = ""
    name: str = ""
    size_bytes: int = 0
    source_path: str = ""
    headings: list[str] = field(default_factory=list)
    read_status: str = "unread"
    sections_read: list[str] = field(default_factory=list)
    sections_unread: list[str] = field(default_factory=list)
    text: str = field(default="", repr=False)

    def mark_section_read(self, section: str) -> None:
        """Mark a section as ingested and refresh document read_status."""
        if section not in self.sections_read:
            self.sections_read.append(section)
        if section in self.sections_unread:
            self.sections_unread.remove(section)
        self.read_status = "fully_read" if not self.sections_unread else "partially_read"

    def to_dict(self) -> dict[str, Any]:
        """Serialize document read status metadata."""
        return {
            "id": self.id,
            "name": self.name,
            "size_bytes": self.size_bytes,
            "source_path": self.source_path,
            "headings": list(self.headings),
            "read_status": self.read_status,
            "sections_read": list(self.sections_read),
            "sections_unread": list(self.sections_unread),
        }
