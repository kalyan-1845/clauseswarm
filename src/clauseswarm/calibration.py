"""Epistemic confidence calibration engine.

Fixes FAILURE_ANALYSIS.md §170: in vanilla irys-stateful-swarms runs, 98.1% of
entries clustered at 0.9-1.0 confidence so disputed-entry detection (< 0.4)
never triggered. This calibrator scores every claim using source authority,
direct verbatim provenance, scope clarity, carve-out ambiguity, and external
mutable-URL risk.
"""

from __future__ import annotations

from .claims import CanonicalClaim

_SOURCE_AUTHORITY_BASE: dict[str, float] = {
    "statute": 0.91,
    "contract_terms": 0.80,
    "security_docs": 0.72,
    "blog": 0.56,
}


def calibrate_confidence(claim: CanonicalClaim) -> tuple[float, str]:
    """Compute a calibrated [0.15, 0.95] confidence score and rationale string."""
    score = _SOURCE_AUTHORITY_BASE.get(claim.source_type, 0.62)
    factors: list[str] = [f"base({claim.source_type})={score:.2f}"]

    if claim.evidence and len(claim.evidence) >= 90:
        score += 0.03
        factors.append("+0.03 verbatim_excerpt")
    else:
        score -= 0.08
        factors.append("-0.08 thin_excerpt")

    if claim.section and claim.section != "Overview":
        score += 0.02
        factors.append("+0.02 anchored_section")

    if claim.has_carveout:
        score -= 0.14
        factors.append("-0.14 carveout_ambiguity")

    if claim.is_external_ref:
        score -= 0.10
        factors.append("-0.10 mutable_external_url")

    if claim.polarity == "conditional":
        score -= 0.07
        factors.append("-0.07 conditional_scope")

    if claim.retention_days is not None and claim.source_type == "statute":
        score += 0.02
        factors.append("+0.02 numeric_mandate")

    if claim.tier_scope in ("default_or_free", "default_or_carveout", "lower_tier_gap"):
        score -= 0.06
        factors.append("-0.06 non_uniform_tier")

    clamped = round(max(0.15, min(0.95, score)), 3)
    return clamped, "; ".join(factors)
