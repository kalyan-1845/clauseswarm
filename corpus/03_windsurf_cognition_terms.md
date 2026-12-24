# Windsurf (Cognition AI / formerly Codeium) — Platform Terms, Training, ZDR & Indemnity
Source Type: Vendor Platform Terms & Security Documentation (Curated Primary Excerpts)
Vendor: Cognition AI (Windsurf ecosystem, formerly Codeium)
Last Verified: December 2026
Official URLs:
- Cognition Platform Terms: https://cognition.com (Platform Terms)
- Windsurf Security & Trust: https://windsurf.com/security

## 1. Corporate Transition & Default Model Training Shift (§3.3.1)
Following the acquisition of Codeium's Windsurf IDE ecosystem by Cognition AI, updated Platform Terms (Section 3.3.1 — *Use of Customer Data*) explicitly shifted the default posture to allow model training unless an eligible customer actively opts out:

> "Cognition may use Customer Data for model training purposes and to improve and enhance the Services. If you subscribe to a paid Service Tier, you may opt out of this use ('Opt-Out'). Following an Opt-Out election: (A) Customer Data will not be used for any other purpose, including training language models; and (B) Zero Data Retention will be enabled with our model providers. For the Teams Service Tier, only an administrator may exercise the Opt-Out."

## 2. Critical Tier & Governance Traps
- **Free Tier Has No Opt-Out:** Free-tier users have no documented opt-out under Section 3.3.1; data processing defaults permit model training.
- **Paid Tier Requires Active Election:** Simply upgrading to a paid individual or Teams plan does NOT automatically stop model training under Section 3.3.1. An Opt-Out election must be actively exercised — and on Teams plans, **only an administrator** can exercise it.
- **Individual Shadow-IT Trap:** Individual developers cannot guarantee Zero Data Retention on behalf of a Teams workspace, and developers using personal Free accounts expose proprietary codebases to training defaults.

## 3. Zero Data Retention (ZDR) Carve-Outs
Even after an eligible customer exercises the Opt-Out to enable Zero Data Retention with underlying model providers, platform terms carve out temporary retention or disclosure for:
- Abuse detection and safety enforcement
- Acceptable Use Policy (AUP) violation reviews
- Legally compelled disclosures

## 4. Intellectual Property (IP) Indemnification (§9.1)
- **Free Tier Exclusion:** Section 9.1 excludes free-tier users — **zero IP infringement indemnification** is provided on non-paying plans.
- **Paid Tiers:** Paid tiers retain Cognition's IP infringement indemnification, subject to standard SaaS limitations and contractual conditions. Compared to hyperscaler commitments (Microsoft/GitHub CCC, AWS Bedrock, GCP Vertex), standalone IDE indemnification relies on custom negotiation for large regulated enterprises.

## 5. Security Posture
Windsurf/Cognition aligns with SOC 2 Type II security frameworks and commercial Master Services Agreements (MSAs) / Data Processing Addendums (DPAs) for enterprise buyers.
