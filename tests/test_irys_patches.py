"""Tests verifying upstream patches ported from dl1683/irys-stateful-swarms."""

from clauseswarm.irys_core import (
    Blackboard,
    Entry,
    EntrySource,
    Signal,
    WorkerRecord,
    gen_entry_id,
    reset_id_counters,
)


def test_staged_contradiction_entry_is_indexed() -> None:
    """Upstream fix: blackboard.py:219 must index synthesized CONFLICT entries."""
    reset_id_counters()
    board = Blackboard(task_instruction="Check index fix")
    first = Entry(
        id=gen_entry_id(),
        type="observation",
        content="Vendor advertises zero data retention (0d).",
        source=EntrySource("a.md", "ZDR", "Zero data retention"),
        created_by=WorkerRecord("w1", "reader", 1),
        confidence=0.80,
    )
    second = Entry(
        id=gen_entry_id(),
        type="observation",
        content="Statute mandates 365-day log retention.",
        source=EntrySource("b.md", "Rule 8(3)", "minimum period of one year"),
        created_by=WorkerRecord("w2", "reader", 2),
        confidence=0.92,
        contradicts_entries=[first.id],
    )
    board.add_entry(first)
    board.add_entry(second)

    conflict_entries = [e for e in board.entries if e.type == "contradiction"]
    assert len(conflict_entries) == 1
    assert board.is_indexed(conflict_entries[0].id) is True
    assert board.find_entry(conflict_entries[0].id) is conflict_entries[0]
    assert first.status == "disputed"
    assert second.status == "disputed"


def test_signal_to_dict_includes_iteration_created() -> None:
    """Upstream fix: models.py / mcp_redesign.md requires iteration_created in JSON."""
    sig = Signal(
        id="s1",
        type="contradiction_resolution",
        content="Resolve ZDR vs Rule 8(3)",
        origin_entry="e2",
        priority="critical",
        status="open",
        iteration_created=4,
    )
    payload = sig.to_dict()
    assert "iteration_created" in payload
    assert payload["iteration_created"] == 4
