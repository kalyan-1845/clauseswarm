# Anthropic Claude Code — Commercial Terms, Default 30-Day Retention, ZDR & Indemnity
Source Type: Vendor Commercial Terms & Official Documentation (Curated Primary Excerpts)
Vendor: Anthropic, PBC
Last Verified: December 2026
Official URLs:
- Legal & Commercial Terms: https://www.anthropic.com/legal/commercial-terms
- Claude Code Privacy & Data Handling: https://docs.anthropic.com / https://claude.com (Zero Data Retention docs)

## 1. Applicable Agreement Scope
Use of Claude Code under business, Team, Enterprise, or commercial API access is governed by Anthropic's **Commercial Terms of Service** (distinct from Consumer Terms). Deployments via Amazon Bedrock or Google Cloud Vertex AI are governed by the respective hyperscaler's commercial and DPA agreements.

## 2. Model Training Policy
- **Commercial / API / Team / Enterprise / Bedrock / Vertex:** Strict no-training guarantee — customer code, prompts, and outputs are excluded from training Anthropic foundation models.
- **Consumer Free/Pro Plans:** Governed by Consumer Terms rather than Commercial Terms; enterprises should prohibit connecting personal consumer Claude accounts to proprietary codebases.

## 3. Data Retention — Default 30 Days vs. Approved ZDR
- **Standard Commercial Default:** Commercial Claude Code and API deployments operate under standard commercial retention (30 days) by default — **not** Zero Data Retention.
- **Zero Data Retention (ZDR) Requires Separate Approval:** ZDR is NOT enabled by default when you sign up for a commercial API key or Claude Code. Eligible organizations must separately request and receive ZDR approval from Anthropic sales/account teams (or deploy via approved Enterprise / cloud hyperscaler agreements).
- **Explicit ZDR Carve-Outs:** Even when ZDR is approved and configured, Anthropic does not store inputs/outputs at rest after returning the response *except* where required:
  1. To comply with applicable law
  2. To investigate or combat misuse, safety violations, or harm
  3. Safety classifier results necessary to enforce the Usage Policy may still be retained under ZDR.

## 4. Intellectual Property (IP) Indemnification
- **Commercial Terms:** Anthropic's Commercial Terms include IP indemnification protections for paid/commercial users covering eligible third-party infringement claims arising from authorized use of services and generated outputs, subject to prompt notice, control of defense, compliance with usage policies, and standard exclusions (Section K / survival clauses).
- **Hyperscaler Channel Advantage:** Accessing Claude models via **AWS Bedrock** or **GCP Vertex AI** allows enterprise legal teams to inherit hyperscaler IP indemnity, unified subprocessor DPAs, regional hosting controls, and cloud-native audit logs (e.g., CloudTrail / Cloud Audit Logs).

## 5. Agentic Execution & Log Risk
Because Claude Code operates as a terminal-first autonomous agent executing local shell commands, reading multi-file repositories, and consuming high token volumes, legal and security teams must pair commercial API governance with local execution sandboxing and audit-trail retention controls.
