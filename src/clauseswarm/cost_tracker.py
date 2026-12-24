"""Read-once stateful blackboard vs stateless multi-turn token/cost accounting.

Estimates input/output token consumption transparently using chars/4 heuristic
and published reference API rates so users can verify the math directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class CostComparison:
    """Side-by-side token and cost estimate for stateful vs stateless audits."""

    corpus_chars: int
    corpus_tokens: int
    num_audit_questions: int
    stateful_input_tokens: int
    stateful_output_tokens: int
    stateless_input_tokens: int
    stateless_output_tokens: int
    token_reduction_pct: float
    input_cost_per_mtok: float
    output_cost_per_mtok: float
    stateful_cost_usd: float
    stateless_cost_usd: float
    savings_multiplier: float

    def to_dict(self) -> dict[str, Any]:
        """Serialize cost comparison metrics."""
        return {
            "corpus_chars": self.corpus_chars,
            "corpus_tokens_est": self.corpus_tokens,
            "num_audit_questions": self.num_audit_questions,
            "stateful_input_tokens": self.stateful_input_tokens,
            "stateful_output_tokens": self.stateful_output_tokens,
            "stateless_input_tokens": self.stateless_input_tokens,
            "stateless_output_tokens": self.stateless_output_tokens,
            "token_reduction_pct": self.token_reduction_pct,
            "assumptions": {
                "chars_per_token": 4,
                "input_usd_per_mtok": self.input_cost_per_mtok,
                "output_usd_per_mtok": self.output_cost_per_mtok,
                "model_rate_note": "Reference frontier rate ($3/$15 per MTok); heuristic estimate.",
            },
            "stateful_cost_usd": self.stateful_cost_usd,
            "stateless_cost_usd": self.stateless_cost_usd,
            "savings_multiplier": self.savings_multiplier,
        }


def compute_cost_comparison(
    corpus_chars: int,
    claim_count: int,
    num_audit_questions: int = 10,
    input_cost_per_mtok: float = 3.0,
    output_cost_per_mtok: float = 15.0,
) -> CostComparison:
    """Compare read-once Blackboard traversal against stateless re-reading per query."""
    corpus_tokens = max(1, corpus_chars // 4)
    # Stateful: read corpus once + compact claim-registry slice (~120 tokens/claim * 30% relevant) per question
    registry_query_tokens = max(150, int(claim_count * 120 * 0.30))
    stateful_in = corpus_tokens + (num_audit_questions * registry_query_tokens)
    stateful_out = claim_count * 55 + num_audit_questions * 320

    # Stateless: re-ingest entire corpus on every single audit question + prior chat history growth
    history_growth = sum(idx * 350 for idx in range(num_audit_questions))
    stateless_in = (num_audit_questions * corpus_tokens) + history_growth
    stateless_out = num_audit_questions * 650

    reduction_pct = round(
        ((stateless_in - stateful_in) / max(stateless_in, 1)) * 100.0, 1
    )
    stateful_usd = round(
        (stateful_in / 1_000_000) * input_cost_per_mtok
        + (stateful_out / 1_000_000) * output_cost_per_mtok,
        4,
    )
    stateless_usd = round(
        (stateless_in / 1_000_000) * input_cost_per_mtok
        + (stateless_out / 1_000_000) * output_cost_per_mtok,
        4,
    )
    multiplier = round(stateless_usd / max(stateful_usd, 0.0001), 2)

    return CostComparison(
        corpus_chars=corpus_chars,
        corpus_tokens=corpus_tokens,
        num_audit_questions=num_audit_questions,
        stateful_input_tokens=stateful_in,
        stateful_output_tokens=stateful_out,
        stateless_input_tokens=stateless_in,
        stateless_output_tokens=stateless_out,
        token_reduction_pct=reduction_pct,
        input_cost_per_mtok=input_cost_per_mtok,
        output_cost_per_mtok=output_cost_per_mtok,
        stateful_cost_usd=stateful_usd,
        stateless_cost_usd=stateless_usd,
        savings_multiplier=multiplier,
    )
