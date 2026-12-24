"""Canonical claim schema and deterministic extractor for policy/legal documents.

Transforms unstructured Markdown/text clauses into structured Claim records
normalized around (entity, attribute, tier_scope, polarity, numeric_duration)
so companion documents can be compared deterministically before LLM escalation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CanonicalClaim:
    """Normalized legal/compliance assertion linked to a source excerpt."""

    entry_id: str = ""
    entity: str = "generic"
    attribute: str = "general"
    tier_scope: str = "unspecified"
    value: str = ""
    polarity: str = "neutral"  # positive | negative | conditional | mandatory
    retention_days: float | None = None
    source_doc: str = ""
    section: str = ""
    evidence: str = ""
    source_type: str = "vendor_terms"  # statute | contract_terms | security_docs | blog
    effective_date: str | None = None
    has_carveout: bool = False
    is_external_ref: bool = False
    superseded_hint: bool = False
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize claim attributes for API and snapshot output."""
        return {
            "entry_id": self.entry_id,
            "entity": self.entity,
            "attribute": self.attribute,
            "tier_scope": self.tier_scope,
            "value": self.value,
            "polarity": self.polarity,
            "retention_days": self.retention_days,
            "source_doc": self.source_doc,
            "section": self.section,
            "evidence": self.evidence,
            "source_type": self.source_type,
            "effective_date": self.effective_date,
            "has_carveout": self.has_carveout,
            "is_external_ref": self.is_external_ref,
            "tags": list(self.tags),
        }


_ENTITY_PATTERNS: list[tuple[str, str]] = [
    (r"github\s*copilot|microsoft\s*customer\s*copyright", "GitHub Copilot"),
    (r"cursor|anysphere", "Cursor"),
    (r"windsurf|cognition|codeium", "Windsurf (Cognition)"),
    (r"claude\s*code|anthropic", "Anthropic Claude Code"),
    (r"dpdp|data\s*fiduciary|data\s*protection\s*board|meity", "India DPDP 2025"),
]

_DURATION_PATTERNS: list[tuple[str, float]] = [
    (r"zero\s+data\s+retention|\bzdr\b", 0.0),
    (r"(\d+)\s*-?\s*year", 365.0),
    (r"\bone\s+year\b", 365.0),
    (r"(\d+)\s*-?\s*day", 1.0),
    (r"\bseventy[- ]two\s+hours\b", 3.0),
    (r"(\d+)\s*-?\s*hour", 1.0 / 24.0),
]


def _detect_source_type(doc_name: str, text: str) -> str:
    combined = f"{doc_name} {text[:600]}".lower()
    if "statutory" in combined or "gazette" in combined or "dpdp" in combined:
        return "statute"
    if "terms of service" in combined or "platform terms" in combined or "commercial terms" in combined:
        return "contract_terms"
    if "security" in combined or "privacy" in combined or "documentation" in combined:
        return "security_docs"
    return "blog"


def _detect_entity(doc_name: str, block_text: str) -> str:
    doc_lower = doc_name.lower()
    for pattern, label in _ENTITY_PATTERNS:
        if re.search(pattern, doc_lower):
            return label
    block_lower = block_text.lower()
    for pattern, label in _ENTITY_PATTERNS:
        if re.search(pattern, block_lower):
            return label
    return "Custom Vendor"


def _detect_tier_scope(text: str) -> str:
    lower = text.lower()
    if re.search(r"free\s*/?\s*(?:individual|hobby)|free[- ]tier|non-paying", lower):
        return "free"
    if re.search(r"business\s+and\s+(?:copilot\s+)?enterprise|enterprise\s+plan", lower):
        return "enterprise"
    if re.search(r"teams?\s+service\s+tier|teams?\s+plan|commercial\s+terms", lower):
        return "paid_commercial"
    if re.search(r"privacy\s+mode\s+enabled|following\s+an\s+opt-out|zdr\s+is\s+approved", lower):
        return "zdr_opt_in"
    if re.search(r"data\s+fiduciary|data\s+processor|seventh\s+schedule", lower):
        return "statutory_mandate"
    return "default"


def _detect_retention_days(text: str) -> float | None:
    lower = text.lower()
    for pattern, multiplier in _DURATION_PATTERNS:
        match = re.search(pattern, lower)
        if not match:
            continue
        if match.groups():
            return float(match.group(1)) * multiplier
        return multiplier
    return None


def _split_sections(markdown_text: str) -> list[tuple[str, str]]:
    """Split Markdown document into (heading, body) tuples."""
    sections: list[tuple[str, str]] = []
    current_heading = "Overview"
    buffer: list[str] = []
    for line in markdown_text.splitlines():
        heading_match = re.match(r"^(#{1,3})\s+(.+?)\s*$", line)
        if heading_match:
            if buffer:
                sections.append((current_heading, "\n".join(buffer).strip()))
                buffer = []
            current_heading = heading_match.group(2).strip()
        else:
            buffer.append(line)
    if buffer:
        sections.append((current_heading, "\n".join(buffer).strip()))
    return [(h, b) for h, b in sections if b]


def _extract_effective_date(text: str) -> str | None:
    match = re.search(r"(March\s+5,\s+2026|November\s+13,\s+2025|May\s+13,\s+2027|\b20\d{2}-\d{2}-\d{2}\b)", text)
    return match.group(1) if match else None


def _build_claim_if_matched(
    doc_name: str,
    section: str,
    text: str,
    source_type: str,
    entity: str,
) -> list[CanonicalClaim]:
    """Emit typed CanonicalClaim objects matching legal/compliance dimensions."""
    lower = text.lower()
    claims: list[CanonicalClaim] = []
    tier_scope = _detect_tier_scope(text)
    retention_days = _detect_retention_days(text)
    effective_date = _extract_effective_date(text)
    has_carveout = bool(re.search(r"carve[- ]out|except|flagged|safety\s+classifier|abuse\s+detection|aup|unless", lower))
    is_external_ref = bool(re.search(r"aka\.ms|gh\.io|external(?:ly)?\s+referenced", lower))
    evidence = re.sub(r"\s+", " ", text).strip()[:280]

    # 1. Data retention / ZDR claims
    if re.search(r"zero\s+data\s+retention|\bzdr\b|retain.{0,40}(?:30\s*days|one\s+year|2\s*years)|minimum\s+period\s+of\s+one\s+year", lower):
        if "minimum period of one year" in lower:
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="data_retention",
                    tier_scope="statutory_mandate",
                    value="Mandatory minimum 365-day log retention (incl. Data Processors)",
                    polarity="mandatory",
                    retention_days=365.0,
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    has_carveout=False,
                    tags=["dpdp", "retention", "rule-8-3", "statutory"],
                )
            )
        elif re.search(r"30\s*days|may\s+be\s+retained\s+by\s+default|up\s+to\s+2\s*years|temporarily\s+stored", lower):
            days = retention_days if (retention_days and retention_days > 0) else 30.0
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="data_retention",
                    tier_scope="default_or_carveout",
                    value=f"Retains data/logs (~{int(days)}d) via default window or classifier carve-out",
                    polarity="conditional",
                    retention_days=days,
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    has_carveout=has_carveout,
                    tags=["retention", "carve-out", "two-clock"],
                )
            )
        elif re.search(r"zero\s+data\s+retention|\bzdr\b", lower):
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="data_retention",
                    tier_scope="zdr_mode",
                    value="Zero Data Retention (0d) advertised under ZDR / Opt-Out",
                    polarity="positive",
                    retention_days=0.0,
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    has_carveout=has_carveout,
                    tags=["zdr", "retention"],
                )
            )

    # 2. Model training policy claims
    if re.search(r"model\s+training|train(?:ing)?\s+(?:our\s+|language\s+|foundational\s+|underlying\s+)?(?:ai\s+)?models", lower):
        if re.search(r"does\s+not\s+use|will\s+not\s+be\s+used|excluded\s+from\s+training|no-training\s+guarantee", lower):
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="model_training",
                    tier_scope=tier_scope if tier_scope != "default" else "paid_commercial",
                    value="No training on customer prompts/code",
                    polarity="positive",
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    has_carveout=has_carveout,
                    tags=["training", "privacy"],
                )
            )
        if re.search(r"may\s+use\s+customer\s+data\s+for\s+model\s+training|no\s+documented\s+opt-out|opt-out\s+model", lower):
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="model_training",
                    tier_scope="default_or_free",
                    value="Default allows training unless eligible tier explicitly opts out",
                    polarity="negative",
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    has_carveout=has_carveout,
                    tags=["training", "opt-out-trap"],
                )
            )

    # 3. IP Indemnification claims
    if re.search(r"indemnif|copyright\s+commitment", lower):
        if re.search(r"you\s+will\s+defend\s+and\s+indemnify|zero\s+ip\s+infringement\s+indemnification|excludes\s+free-tier", lower):
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="ip_indemnity",
                    tier_scope="customer_or_free_excluded",
                    value="One-way customer indemnity OR zero vendor indemnity on free/self-serve tier",
                    polarity="negative",
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    has_carveout=has_carveout,
                    is_external_ref=is_external_ref,
                    tags=["indemnity", "liability-trap"],
                )
            )
        elif re.search(r"provides?\s+ip\s+defense|include\s+ip\s+indemnification|retain\s+cognition's\s+ip\s+infringement|inherit\s+hyperscaler\s+ip\s+indemnity", lower):
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="ip_indemnity",
                    tier_scope="enterprise_or_paid",
                    value="Vendor provides IP infringement defense (subject to external/tier conditions)",
                    polarity="conditional" if (is_external_ref or has_carveout) else "positive",
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    has_carveout=has_carveout,
                    is_external_ref=is_external_ref,
                    tags=["indemnity", "enterprise"],
                )
            )

    # 4. Breach notification / auditability claims
    if re.search(r"seventy-two\s+hours|72[- ]hour|audit\s+logs|scim", lower):
        if "seventy-two hours" in lower:
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="breach_auditability",
                    tier_scope="statutory_mandate",
                    value="Mandatory 72-hour breach report with root cause & actor attribution",
                    polarity="mandatory",
                    retention_days=3.0,
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    tags=["dpdp", "rule-7-2", "breach-72h", "statutory"],
                )
            )
        elif re.search(r"lack\s+centralized\s+scim|shadow-it|incident-reconstruction\s+risk", lower):
            claims.append(
                CanonicalClaim(
                    entity=entity,
                    attribute="breach_auditability",
                    tier_scope="lower_tier_gap",
                    value="Lacks centralized SCIM/audit logs required for fast incident attribution",
                    polarity="negative",
                    source_doc=doc_name,
                    section=section,
                    evidence=evidence,
                    source_type=source_type,
                    effective_date=effective_date,
                    tags=["audit-log-gap", "breach-72h"],
                )
            )

    # 5. Agreement supersession claims
    if re.search(r"deprecated\s+the\s+standalone|effective\s+march\s+5,\s+2026|updated\s+platform\s+terms", lower):
        claims.append(
            CanonicalClaim(
                entity=entity,
                attribute="agreement_version",
                tier_scope="transition",
                value="Terms superseded/migrated into updated umbrella agreement",
                polarity="conditional",
                source_doc=doc_name,
                section=section,
                evidence=evidence,
                source_type=source_type,
                effective_date=effective_date,
                is_external_ref=is_external_ref,
                superseded_hint=True,
                tags=["supersession", "contract-transition"],
            )
        )

    # 6. Cross-border transfer claims
    if re.search(r"cross-border|outside\s+the\s+territory\s+of\s+india|blacklist", lower):
        claims.append(
            CanonicalClaim(
                entity=entity,
                attribute="cross_border_transfer",
                tier_scope="statutory_mandate",
                value="Permitted unless restricted by Central Govt blacklist/foreign-state order",
                polarity="conditional",
                source_doc=doc_name,
                section=section,
                evidence=evidence,
                source_type=source_type,
                effective_date=effective_date,
                tags=["dpdp", "rule-15", "cross-border"],
            )
        )

    return claims


def extract_claims_from_document(doc_name: str, text: str) -> list[CanonicalClaim]:
    """Extract normalized CanonicalClaim objects from a Markdown/plain-text document."""
    if not text or not text.strip():
        return []
    source_type = _detect_source_type(doc_name, text)
    doc_entity = _detect_entity(doc_name, text[:400])
    extracted: list[CanonicalClaim] = []

    for section, body in _split_sections(text):
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n|(?=^- \*\*)", body, flags=re.MULTILINE) if p.strip()]
        for para in paragraphs:
            if len(para) < 35:
                continue
            section_entity = doc_entity if doc_entity != "Custom Vendor" else _detect_entity(doc_name, para)
            matched = _build_claim_if_matched(doc_name, section, para, source_type, section_entity)
            extracted.extend(matched)

    # Fallback: emit one general claim if an arbitrary user document had no keyword matches.
    if not extracted:
        snippet = re.sub(r"\s+", " ", text).strip()[:280]
        extracted.append(
            CanonicalClaim(
                entity=doc_entity,
                attribute="general_statement",
                tier_scope="default",
                value=snippet[:120],
                polarity="neutral",
                source_doc=doc_name,
                section="Overview",
                evidence=snippet,
                source_type=source_type,
                tags=["general"],
            )
        )

    return extracted
