"""Tests verifying confidence calibration eliminates flat 0.9-1.0 clustering."""

from clauseswarm.calibration import calibrate_confidence
from clauseswarm.claims import CanonicalClaim


def test_statute_scores_higher_than_conditional_external_ref_vendor_claim() -> None:
    statute = CanonicalClaim(
        entity="India DPDP 2025",
        attribute="data_retention",
        source_type="statute",
        section="Rule 8(3)",
        evidence="A Data Fiduciary shall retain personal data and logs for a minimum period of one year from processing.",
        retention_days=365.0,
    )
    carveout_vendor = CanonicalClaim(
        entity="GitHub Copilot",
        attribute="ip_indemnity",
        source_type="contract_terms",
        section="IP Indemnity",
        evidence="Depends on external mitigations at aka.ms/AIfilters unless disabled.",
        polarity="conditional",
        has_carveout=True,
        is_external_ref=True,
    )
    s_score, s_reason = calibrate_confidence(statute)
    v_score, v_reason = calibrate_confidence(carveout_vendor)

    assert s_score > v_score
    assert s_score >= 0.88
    assert v_score <= 0.55
    assert "statute" in s_reason
    assert "mutable_external_url" in v_reason
