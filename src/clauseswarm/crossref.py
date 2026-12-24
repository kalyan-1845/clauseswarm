"""Cross-document claim registry and contradiction linker.

Fixes FAILURE_ANALYSIS.md §47 & §136 ("0/27,549 entries have supports or
contradicts references; workers cannot reference entries they have never seen").
As each document enters the Blackboard, its normalized claims are checked
against the ClaimRegistry populated by earlier companion documents, emitting
typed `supports`, `contradicts`, and `supersedes` links.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .claims import CanonicalClaim


@dataclass
class CrossRefLink:
    """Directed typed edge discovered between two blackboard claims."""

    source_entry_id: str
    target_entry_id: str
    relation: str  # supports | contradicts | supersedes
    rule_name: str
    severity: str  # critical | high | medium | info
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize link metadata for API and UI side-by-side inspection."""
        return {
            "source_entry_id": self.source_entry_id,
            "target_entry_id": self.target_entry_id,
            "relation": self.relation,
            "rule_name": self.rule_name,
            "severity": self.severity,
            "explanation": self.explanation,
        }


@dataclass
class ClaimRegistry:
    """Indexed registry of canonical claims across companion documents."""

    claims_by_attribute: dict[str, list[CanonicalClaim]] = field(default_factory=dict)
    all_claims: list[CanonicalClaim] = field(default_factory=list)
    discovered_links: list[CrossRefLink] = field(default_factory=list)

    def _compare_pair(self, incoming: CanonicalClaim, prior: CanonicalClaim) -> CrossRefLink | None:
        if incoming.source_doc == prior.source_doc and incoming.section == prior.section:
            return None

        # Rule 1: Compliance Inversion Trap — ZDR (0d) vs Statutory Minimum Retention (>=365d)
        if incoming.attribute == "data_retention" and prior.attribute == "data_retention":
            inc_days = incoming.retention_days
            pri_days = prior.retention_days
            is_statute_pair = (incoming.source_type == "statute") != (prior.source_type == "statute")
            if is_statute_pair and inc_days is not None and pri_days is not None:
                if abs(inc_days - pri_days) >= 300:
                    return CrossRefLink(
                        source_entry_id=incoming.entry_id,
                        target_entry_id=prior.entry_id,
                        relation="contradicts",
                        rule_name="Compliance Inversion Trap",
                        severity="critical",
                        explanation=(
                            f"DPDP Rule 8(3) mandates >=365-day retention incl. Data Processors, "
                            f"colliding directly with vendor ZDR ({min(inc_days, pri_days):.0f}d) "
                            f"or shorter retention window ({max(inc_days, pri_days):.0f}d)."
                        ),
                    )
            # Rule 2: Two-Clock Retention Gap — same vendor advertises 0d ZDR AND retains carve-out logs
            if (
                incoming.entity == prior.entity
                and incoming.source_doc == prior.source_doc
                and inc_days is not None
                and pri_days is not None
                and ((inc_days == 0.0 and pri_days > 0.0) or (pri_days == 0.0 and inc_days > 0.0))
            ):
                return CrossRefLink(
                    source_entry_id=incoming.entry_id,
                    target_entry_id=prior.entry_id,
                    relation="contradicts",
                    rule_name="Two-Clock Retention Gap",
                    severity="high",
                    explanation=(
                        f"{incoming.entity} advertises ZDR (0d) while another clause retains "
                        f"data/logs (~{max(inc_days, pri_days):.0f}d) for defaults or safety classifiers."
                    ),
                )
            # Cross-vendor same-direction ZDR alignment (avoid noisy duplicate pairs)
            if (
                incoming.entity != prior.entity
                and inc_days == 0.0
                and pri_days == 0.0
                and incoming.source_type != "statute"
                and prior.source_type != "statute"
                and incoming.tier_scope == "zdr_mode"
                and prior.tier_scope == "zdr_mode"
            ):
                return CrossRefLink(
                    source_entry_id=incoming.entry_id,
                    target_entry_id=prior.entry_id,
                    relation="supports",
                    rule_name="Shared ZDR Pattern",
                    severity="info",
                    explanation=(
                        f"{incoming.entity} and {prior.entity} both expose conditional ZDR "
                        f"postures across companion agreements."
                    ),
                )

        # Rule 3: Model training posture mismatch across tiers / vendors
        if incoming.attribute == "model_training" and prior.attribute == "model_training":
            if incoming.entity == prior.entity and incoming.polarity != prior.polarity:
                return CrossRefLink(
                    source_entry_id=incoming.entry_id,
                    target_entry_id=prior.entry_id,
                    relation="contradicts",
                    rule_name="Tier Training Split",
                    severity="high",
                    explanation=(
                        f"{incoming.entity} enforces conflicting training defaults between "
                        f"{prior.tier_scope} and {incoming.tier_scope} tiers."
                    ),
                )
            if (
                incoming.entity != prior.entity
                and incoming.polarity == "positive"
                and prior.polarity == "positive"
            ):
                return CrossRefLink(
                    source_entry_id=incoming.entry_id,
                    target_entry_id=prior.entry_id,
                    relation="supports",
                    rule_name="Enterprise No-Training Alignment",
                    severity="info",
                    explanation=(
                        f"{incoming.entity} corroborates {prior.entity}'s commercial "
                        f"no-training commitment."
                    ),
                )

        # Rule 4: One-Way Indemnity Illusion — vendor defense vs customer/free-tier exclusion
        if incoming.attribute == "ip_indemnity" and prior.attribute == "ip_indemnity":
            if incoming.polarity == "negative" and prior.polarity in ("positive", "conditional"):
                return CrossRefLink(
                    source_entry_id=incoming.entry_id,
                    target_entry_id=prior.entry_id,
                    relation="contradicts",
                    rule_name="One-Way Indemnity Illusion",
                    severity="critical",
                    explanation=(
                        f"{incoming.entity} ({incoming.tier_scope}) excludes vendor IP indemnity "
                        f"or flips indemnity onto the customer, contrasting with {prior.entity}."
                    ),
                )
            if prior.polarity == "negative" and incoming.polarity in ("positive", "conditional"):
                return CrossRefLink(
                    source_entry_id=incoming.entry_id,
                    target_entry_id=prior.entry_id,
                    relation="contradicts",
                    rule_name="One-Way Indemnity Illusion",
                    severity="critical",
                    explanation=(
                        f"{incoming.entity} offers conditional vendor IP defense, contradicting "
                        f"{prior.entity}'s excluded/one-way clause."
                    ),
                )

        # Rule 5: 72-Hour Breach Blindspot — DPDP Rule 7(2)(b) vs missing SCIM/audit logs
        if incoming.attribute == "breach_auditability" and prior.attribute == "breach_auditability":
            if incoming.polarity != prior.polarity:
                return CrossRefLink(
                    source_entry_id=incoming.entry_id,
                    target_entry_id=prior.entry_id,
                    relation="contradicts",
                    rule_name="72-Hour Breach Blindspot",
                    severity="critical",
                    explanation=(
                        "DPDP Rule 7(2)(b) demands root-cause & actor reporting within 72h, "
                        "but lower-tier AI coding tools lack centralized SCIM and audit logs."
                    ),
                )

        # Rule 6: Agreement supersession — contract transition replaces prior terms
        if incoming.attribute == "agreement_version" and incoming.superseded_hint:
            if (
                prior.entity == incoming.entity
                and prior.attribute in ("ip_indemnity", "data_retention")
                and prior.source_doc == incoming.source_doc
                and incoming.entry_id != prior.entry_id
            ):
                return CrossRefLink(
                    source_entry_id=incoming.entry_id,
                    target_entry_id=prior.entry_id,
                    relation="supersedes",
                    rule_name="Umbrella Agreement Transition",
                    severity="medium",
                    explanation=(
                        f"{incoming.entity} migrated terms into an updated umbrella agreement "
                        f"({incoming.effective_date or 'updated date'}), requiring re-verification "
                        f"of legacy clause anchors."
                    ),
                )

        return None

    def register_and_link(
        self,
        claim: CanonicalClaim,
        max_links_per_claim: int = 4,
    ) -> list[CrossRefLink]:
        """Link a new claim against prior registered claims and index it."""
        candidates = self.claims_by_attribute.get(claim.attribute, [])
        if claim.attribute == "agreement_version":
            candidates = list(self.all_claims)

        links: list[CrossRefLink] = []
        seen_targets: set[str] = set()
        # Track one representative claim per (doc, entity, attribute, tier_scope) to avoid duplicate edges.
        dedup_key = (claim.source_doc, claim.entity, claim.attribute, claim.tier_scope, claim.polarity)
        seen_keys: set[tuple[str, str, str, str, str]] = set()
        for prior in candidates:
            if len(links) >= max_links_per_claim:
                break
            if prior.entry_id == claim.entry_id or prior.entry_id in seen_targets:
                continue
            prior_key = (prior.source_doc, prior.entity, prior.attribute, prior.tier_scope, prior.polarity)
            if prior_key == dedup_key or prior_key in seen_keys:
                continue
            link = self._compare_pair(claim, prior)
            if link is not None:
                links.append(link)
                seen_targets.add(prior.entry_id)
                seen_keys.add(prior_key)

        self.all_claims.append(claim)
        self.claims_by_attribute.setdefault(claim.attribute, []).append(claim)
        self.discovered_links.extend(links)
        return links

    def run_retroactive_supersession_pass(self) -> list[CrossRefLink]:
        """Resolve agreement_version supersession edges regardless of section order."""
        extra_links: list[CrossRefLink] = []
        existing_pairs = {
            (lk.source_entry_id, lk.target_entry_id, lk.relation)
            for lk in self.discovered_links
        }
        version_claims = [c for c in self.all_claims if c.attribute == "agreement_version" and c.superseded_hint]
        for ver_claim in version_claims:
            for target in self.all_claims:
                if (
                    target.entity != ver_claim.entity
                    or target.source_doc != ver_claim.source_doc
                    or target.entry_id == ver_claim.entry_id
                    or target.attribute not in ("ip_indemnity", "data_retention")
                ):
                    continue
                pair = (ver_claim.entry_id, target.entry_id, "supersedes")
                if pair in existing_pairs:
                    continue
                link = CrossRefLink(
                    source_entry_id=ver_claim.entry_id,
                    target_entry_id=target.entry_id,
                    relation="supersedes",
                    rule_name="Umbrella Agreement Transition",
                    severity="medium",
                    explanation=(
                        f"{ver_claim.entity} migrated terms into an updated umbrella agreement "
                        f"({ver_claim.effective_date or 'updated date'}), requiring re-verification "
                        f"of legacy clause anchor in '{target.section}'."
                    ),
                )
                extra_links.append(link)
                existing_pairs.add(pair)
                break
        self.discovered_links.extend(extra_links)
        return extra_links


def detect_custom_text_contradictions(doc_a_name: str, doc_a: str, doc_b_name: str, doc_b: str) -> list[dict[str, str]]:
    """Lightweight generic conflict detector for arbitrary user-supplied documents."""
    findings: list[dict[str, str]] = []
    lower_a, lower_b = doc_a.lower(), doc_b.lower()
    checks = [
        (
            "Data Retention",
            ("zero data retention", "zdr", "no data is retained", "not retain"),
            ("30 days", "1 year", "one year", "retain", "stored for"),
        ),
        (
            "Model Training",
            ("not use", "never train", "no training", "excluded from training"),
            ("may use", "for training", "train our models", "product improvement"),
        ),
        (
            "IP Indemnification",
            ("we will indemnify", "indemnification provided", "defend you"),
            ("you will indemnify", "no indemnification", "disclaim", "without indemnity"),
        ),
    ]
    for topic, pos_terms, neg_terms in checks:
        a_pos = any(t in lower_a for t in pos_terms)
        a_neg = any(t in lower_a for t in neg_terms)
        b_pos = any(t in lower_b for t in pos_terms)
        b_neg = any(t in lower_b for t in neg_terms)
        if (a_pos and b_neg) or (a_neg and b_pos):
            findings.append(
                {
                    "topic": topic,
                    "relation": "contradicts",
                    "detail": f"Potential {topic.lower()} conflict detected between {doc_a_name} and {doc_b_name}.",
                }
            )
    return findings
