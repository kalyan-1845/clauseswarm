"""ClauseSwarm: Cross-document contradiction linker built on irys-stateful-swarms."""

from .pipeline import run_comparison, run_clauseswarm, load_corpus_documents

__all__ = ["run_comparison", "run_clauseswarm", "load_corpus_documents"]
__version__ = "0.1.0"
