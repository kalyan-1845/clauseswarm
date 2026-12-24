"""Tests verifying cross-document contradiction linking and Before/After delta."""

from pathlib import Path

from clauseswarm.pipeline import load_corpus_documents, run_comparison

CORPUS_DIR = Path(__file__).resolve().parents[1] / "corpus"


def test_clauseswarm_fixes_dead_crossref_graph_on_real_corpus() -> None:
    docs = load_corpus_documents(CORPUS_DIR)
    assert len(docs) == 5

    result = run_comparison(docs)
    before = result["before_vanilla"]["metrics"]
    after = result["after_clauseswarm"]["metrics"]

    # Vanilla baseline reproduces upstream FAILURE_ANALYSIS §47 & §170.
    assert before["total_edges"] == 0
    assert before["disputed_entries"] == 0
    assert before["confidence_stdev"] == 0.0

    # ClauseSwarm populates real cross-doc edges, conflicts, and calibrated spread.
    assert after["total_edges"] > 0
    assert after["contradict_edges"] > 0
    assert after["disputed_entries"] > 0
    assert after["conflict_nodes"] == after["contradict_edges"]
    assert after["confidence_stdev"] > 0.08
    assert after["open_signals"] > 0
    assert "Compliance Inversion Trap" in result["findings_by_rule"]
    assert "One-Way Indemnity Illusion" in result["findings_by_rule"]
    assert "72-Hour Breach Blindspot" in result["findings_by_rule"]
    assert result["after_clauseswarm"]["cost_comparison"]["token_reduction_pct"] > 50.0


def test_all_conflict_nodes_present_in_edges_targets_exist() -> None:
    docs = load_corpus_documents(CORPUS_DIR)
    result = run_comparison(docs)
    entry_ids = {e["id"] for e in result["after_clauseswarm"]["entries"]}
    for edge in result["after_clauseswarm"]["edges"]:
        assert edge["source"] in entry_ids
        assert edge["target"] in entry_ids
        assert edge["relation"] in {"supports", "contradicts", "supersedes"}
