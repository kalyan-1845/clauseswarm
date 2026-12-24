# India Digital Personal Data Protection (DPDP) Act 2023 & DPDP Rules 2025
Source Type: Statutory & Regulatory Text (Curated Official Provisions)
Jurisdiction: Republic of India (Ministry of Electronics and Information Technology — MeitY)
Notification Date: November 13, 2025 (Phased enforcement; core compliance deadline May 13, 2027)
Official Reference: MeitY Gazette Notification — Digital Personal Data Protection Rules, 2025

## 1. Rule 8(3) — Mandatory Minimum 1-Year Retention of Processing Logs (Verbatim)
> "(3) Without prejudice to sub-rules (1) and (2), a Data Fiduciary shall retain, in respect of any processing of personal data undertaken by it or on its behalf by a Data Processor, such personal data, associated traffic data and other logs of the processing for a minimum period of one year from the date of such processing, for the purposes as specified in the Seventh Schedule, after which the Data Fiduciary shall cause such personal data and logs to be erased, unless further retention is required for compliance with any other law for the time being in force or notified by the Government."

**Compliance Impact on AI Coding Agents:**
- Notice the phrase **"or on its behalf by a Data Processor"**.
- Whenever developer prompts, test fixtures, incident logs, or customer payloads containing personal data pass through a third-party AI coding agent covered by Seventh Schedule purposes, the Data Fiduciary bears a **1-year minimum retention duty** for processing/traffic logs — followed by mandatory erasure after expiry unless another law requires longer retention.
- **Direct Conflict With Vendor ZDR:** Vendors promising strict Zero Data Retention erase inputs/outputs immediately after inference. That creates a **Compliance Inversion Trap**: turning ON vendor ZDR can leave an Indian Data Fiduciary without the 1-year processing logs required under Rule 8(3) (unless the fiduciary independently logs all prompts/traffic locally!), while turning ZDR OFF exposes code and personal data to vendor 30-day retention, safety-classifier storage, or model-training pipelines.

## 2. Rule 8(1) — Purpose-Limited Erasure
Under Rule 8(1), a Data Fiduciary specified in the Third Schedule shall erase personal data when the specified purpose is deemed no longer served (or corresponding Third Schedule time period elapses without Data Principal contact/rights exercise), unless retention is legally mandated.

## 3. Rule 7(2) — Mandatory 72-Hour Personal Data Breach Notification (Verbatim)
> "(2) On becoming aware of any personal data breach, the Data Fiduciary shall intimate to the Board, —
> (a) without delay, a description of the breach, including its nature, extent, timing and location of occurrence and the likely impact;
> (b) within seventy-two hours of becoming aware of the breach, or within such longer period as the Board may allow on a request made in writing in this behalf, —
> (i) updated and detailed information in respect of such description;
> (ii) the broad facts related to the events, circumstances and reasons leading to the breach;
> (iii) measures implemented or proposed, if any, to mitigate risk;
> (iv) any findings regarding the person who caused the breach;
> (v) remedial measures taken to prevent recurrence of such breach; and
> (vi) a report regarding the intimations given to affected Data Principals."

**Compliance Impact on AI Coding Agents:**
- A Data Fiduciary must reconstruct **nature, extent, timing, location, root cause, and the person who caused the breach within 72 hours**.
- Multi-subprocessor AI coding tools with opaque routing (e.g., Azure OpenAI vs. Anthropic Claude safety classifiers vs. ephemeral caching) create a **72-Hour Breach Blindspot** when lower tiers lack centralized audit logs and SCIM identity tracking.

## 4. Rule 15 & Section 16 — Cross-Border Data Transfers (Blacklist Approach)
> "15. Transfer of personal data outside the territory of India.— Any personal data processed by a Data Fiduciary under the Act may be transferred outside the territory of India subject to the restriction that the Data Fiduciary shall meet such requirements as the Central Government may, by general or special order, specify in respect of making such personal data available to any foreign State, or to any person or entity under the control of or any agency of such a State."

**Compliance Impact:** Unlike EU GDPR adequacy/SCCs, India uses a negative-list (blacklist) approach — cross-border transfer to US-hosted AI coding agents is permitted *unless* restricted by Central Government order, and subject to foreign-government-access restrictions plus stricter sectoral mandates (such as RBI localization rules for payment/financial data).

## 5. Rule 13 — Significant Data Fiduciaries (SDFs) & Algorithmic Due Diligence
Entities designated as Significant Data Fiduciaries face mandatory Data Protection Impact Assessments (DPIAs), independent audits, and algorithmic due diligence ensuring third-party AI tools do not pose systemic risks to Data Principals' rights.
