"""End-to-end ClauseSwarm pipeline and Vanilla vs Patched comparison runner."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .calibration import calibrate_confidence
from .claims import CanonicalClaim, extract_claims_from_document
from .cost_tracker import compute_cost_comparison
from .crossref import ClaimRegistry, CrossRefLink
from .irys_core import (
    Blackboard,
    Document,
    DocumentStatus,
    Entry,
    EntrySource,
    EpistemicStatus,
    WorkerRecord,
    gen_entry_id,
    reset_id_counters,
)


def load_corpus_documents(corpus_dir: Path) -> list[Document]:
    """Load Markdown and plain-text legal documents from a directory sorted by name."""
    if not corpus_dir.exists():
        raise FileNotFoundError(f"Corpus directory not found: {corpus_dir}")
    docs: list[Document] = []
    for idx, file_path in enumerate(sorted(corpus_dir.iterdir()), start=1):
        if file_path.suffix.lower() not in {".md", ".txt"}:
            continue
        text = file_path.read_text(encoding="utf-8")
        docs.append(
            Document(
                id=f"doc_{idx}",
                name=file_path.name,
                text=text,
                metadata={"path": str(file_path)},
            )
        )
    if not docs:
        raise ValueError(f"No .md or .txt documents found in {corpus_dir}")
    return docs


def _build_doc_status(doc: Document, claims: list[CanonicalClaim]) -> DocumentStatus:
    headings = list(dict.fromkeys(c.section for c in claims if c.section))
    status = DocumentStatus(
        id=doc.id,
        name=doc.name,
        size_bytes=doc.size_bytes,
        source_path=str(doc.metadata.get("path", "")),
        headings=headings,
        sections_unread=list(headings),
        text=doc.text,
    )
    for heading in headings:
        status.mark_section_read(heading)
    return status


def _make_entry(
    claim: CanonicalClaim,
    iteration: int,
    confidence: float,
    rationale: str,
    worker_id: str,
    links: list[CrossRefLink] | None = None,
) -> Entry:
    supports = [lk.target_entry_id for lk in (links or []) if lk.relation == "supports"]
    contradicts = [lk.target_entry_id for lk in (links or []) if lk.relation == "contradicts"]
    supersedes = [lk.target_entry_id for lk in (links or []) if lk.relation == "supersedes"]
    return Entry(
        id=claim.entry_id or gen_entry_id(),
        type="observation",
        content=f"[{claim.entity} | {claim.attribute} | {claim.tier_scope}] {claim.value}",
        source=EntrySource(
            document=claim.source_doc,
            section=claim.section,
            evidence=claim.evidence,
        ),
        epistemic=EpistemicStatus(
            classification="statutory_text" if claim.source_type == "statute" else "contract_clause",
            source_credibility=claim.source_type,
            motivation=rationale,
        ),
        created_by=WorkerRecord(worker_id=worker_id, description="claim_extractor", iteration=iteration),
        confidence=confidence,
        verified=claim.source_type == "statute",
        tags=list(claim.tags),
        status="active",
        supports_entries=supports,
        contradicts_entries=contradicts,
        supersedes_entries=supersedes,
    )


def run_vanilla_baseline(docs: list[Document], task_instruction: str) -> dict[str, Any]:
    """Simulate vanilla irys-stateful-swarms extraction without ClaimRegistry or calibrator.

    Reproduces FAILURE_ANALYSIS.md §47 (0 cross-ref edges) and §170 (flat 0.95 confidence).
    """
    reset_id_counters()
    board = Blackboard(task_instruction=task_instruction)
    for iteration, doc in enumerate(docs, start=1):
        board.iteration = iteration
        claims = extract_claims_from_document(doc.name, doc.text)
        board.documents.append(_build_doc_status(doc, claims))
        for claim in claims:
            claim.entry_id = gen_entry_id()
            entry = _make_entry(
                claim=claim,
                iteration=iteration,
                confidence=0.95,
                rationale="uncalibrated vanilla default",
                worker_id="vanilla_reader",
                links=None,
            )
            board.add_entry(entry)
    return board.export_graph_dict()


def run_clauseswarm(docs: list[Document], task_instruction: str) -> dict[str, Any]:
    """Run ClauseSwarm with calibrated confidence and live cross-document linking."""
    reset_id_counters()
    board = Blackboard(task_instruction=task_instruction)
    registry = ClaimRegistry()
    serialized_claims: list[dict[str, Any]] = []

    for iteration, doc in enumerate(docs, start=1):
        board.iteration = iteration
        claims = extract_claims_from_document(doc.name, doc.text)
        board.documents.append(_build_doc_status(doc, claims))
        for claim in claims:
            claim.entry_id = gen_entry_id()
            confidence, rationale = calibrate_confidence(claim)
            links = registry.register_and_link(claim)
            entry = _make_entry(
                claim=claim,
                iteration=iteration,
                confidence=confidence,
                rationale=rationale,
                worker_id="clauseswarm_crossref_worker",
                links=links,
            )
            board.add_entry(entry)
            serialized_claims.append(claim.to_dict())

    # Second pass: resolve order-independent agreement supersession edges cleanly.
    retro_links = registry.run_retroactive_supersession_pass()
    for link in retro_links:
        src_entry = board.find_entry(link.source_entry_id)
        if src_entry and link.target_entry_id not in src_entry.supersedes_entries:
            src_entry.supersedes_entries.append(link.target_entry_id)
            board._propagate_supersession(src_entry)

    payload = board.export_graph_dict()
    payload["claims"] = serialized_claims
    payload["crossref_links"] = [link.to_dict() for link in registry.discovered_links]
    corpus_chars = sum(len(doc.text) for doc in docs)
    payload["cost_comparison"] = compute_cost_comparison(
        corpus_chars=corpus_chars,
        claim_count=len(serialized_claims),
        num_audit_questions=10,
    ).to_dict()
    return payload


def run_comparison(
    docs: list[Document],
    task_instruction: str = (
        "Audit AI coding agent legal terms (GitHub Copilot, Cursor, Windsurf, "
        "Claude Code) against India DPDP Act 2023 & Rules 2025."
    ),
) -> dict[str, Any]:
    """Run Vanilla Baseline vs ClauseSwarm side by side on identical documents."""
    baseline = run_vanilla_baseline(docs, task_instruction)
    clauseswarm = run_clauseswarm(docs, task_instruction)

    rule_counts: dict[str, int] = {}
    for link in clauseswarm["crossref_links"]:
        name = link["rule_name"]
        rule_counts[name] = rule_counts.get(name, 0) + 1

    return {
        "benchmark_title": "ClauseSwarm vs Vanilla Stateful Swarm — Cross-Document Legal Audit",
        "upstream_reference": "https://github.com/dl1683/irys-stateful-swarms",
        "upstream_failures_targeted": [
            "FAILURE_ANALYSIS.md §47 & §136: 0/27,549 cross-reference graph edges",
            "FAILURE_ANALYSIS.md §170: Flat 0.9-1.0 confidence disables disputed detection",
            "blackboard.py:219: Staged contradiction entries omitted from _entry_index",
            "models.py:181 / mcp_redesign.md: Signal.to_dict() omitted iteration_created",
        ],
        "before_vanilla": {
            "metrics": baseline["metrics"],
            "entries": baseline["entries"],
        },
        "after_clauseswarm": clauseswarm,
        "findings_by_rule": rule_counts,
        "delta": {
            "edges_added": clauseswarm["metrics"]["total_edges"] - baseline["metrics"]["total_edges"],
            "contradict_edges_added": (
                clauseswarm["metrics"]["contradict_edges"] - baseline["metrics"]["contradict_edges"]
            ),
            "support_edges_added": (
                clauseswarm["metrics"]["support_edges"] - baseline["metrics"]["support_edges"]
            ),
            "supersede_edges_added": (
                clauseswarm["metrics"]["supersede_edges"] - baseline["metrics"]["supersede_edges"]
            ),
            "disputed_entries_added": (
                clauseswarm["metrics"]["disputed_entries"] - baseline["metrics"]["disputed_entries"]
            ),
            "confidence_stdev_gain": round(
                clauseswarm["metrics"]["confidence_stdev"] - baseline["metrics"]["confidence_stdev"], 3
            ),
        },
    }
