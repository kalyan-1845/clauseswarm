# Cursor (Anysphere, Inc.) — Terms of Service, Privacy Mode, ZDR & Indemnity Summary
Source Type: Vendor Terms & Official Security/Data Use Documentation (Curated Primary Excerpts)
Vendor: Anysphere, Inc. (Cursor)
Last Verified: December 2026
Official URLs:
- Terms of Service: https://www.cursor.com/terms-of-service
- Data Use & Privacy Policy: https://www.cursor.com/privacy
- Security Documentation: https://www.cursor.com/security

## 1. Model Training Policy (Privacy Mode Toggle)
- **With Privacy Mode Enabled (Enforced by Default on Teams & Enterprise):** Customer Data, code, and prompts will not be used for training by Cursor or its underlying AI model providers.
- **With Privacy Mode Disabled (General / Free / Individual Policy):** Official data-use terms state: "We do not use Inputs or Suggestions to train our models, or permit third parties to use them for training, unless: (1) they are flagged for security review (in which case we may analyze them to improve our ability to detect and enforce our Terms of Service), (2) you explicitly report them to us (for example, as Feedback), or (3) you've explicitly agreed to their use for such."
- **Free / Hobby Tier Risk:** Developers using personal accounts outside Team/Enterprise admin enforcement can accidentally disable Privacy Mode or submit feedback/flagged inputs used for model improvement.

## 2. Zero Data Retention (ZDR) & Hidden Retention Carve-Outs
- **Headline Commitment:** Cursor states that when Privacy Mode is enabled, it maintains Zero Data Retention (ZDR) agreements with AI model inference providers so providers do not permanently store or train on customer prompts and completions.
- **Carve-Out #1 — Abuse & Safety Classifiers:** Automated risk and abuse classifiers run by Cursor or model providers may flag prompts for Terms of Service / safety violations. Flagged prompts and conversations may be temporarily stored for investigation and deleted under the provider's standard retention policy — creating a secondary retention clock outside strict zero retention.
- **Carve-Out #2 — Transient Encrypted Caching:** Even with Privacy Mode enabled, requests pass through Cursor's backend to construct prompts. Cursor may temporarily cache file contents to reduce latency, encrypted with unique client-generated keys that exist only for the duration of the request.
- **Carve-Out #3 — Non-ZDR Model Opt-In:** Certain non-ZDR models may be selectable via explicit opt-in, bypassing ZDR protections if not restricted by org admin policy.

## 3. Intellectual Property (IP) Indemnification — One-Way Clause (§13)
- **Terms of Service Section 13 (Indemnity):** Cursor's standard Terms place indemnification **on the customer**, not Anysphere:
  "To the fullest extent permitted by law, you are responsible for your use of the Service, and you will defend and indemnify Anysphere, its affiliates and each of their respective shareholders, directors, managers, members, officers, employees, consultants, and agents (together, the 'Anysphere Entities') from and against any and all liabilities, claims, damages, expenses (including reasonable attorneys' fees), and other losses arising out of or relating to: (1) your unauthorized use of, or misuse of, the Service; (2) your violation of any portion of these Terms, any representation, warranty, or agreement referenced in these Terms, or any applicable law or regulation; and (3) any claim that your Input violates any third-party intellectual property, publicity, confidentiality, privacy, or other rights."
- **Vendor IP Indemnity Gap:** Standard self-serve/non-Enterprise plans disclaim broad vendor-side IP infringement indemnity. Enterprise protection requires custom negotiated agreements and careful verification of pass-through rights from underlying model providers.

## 4. Governance & Auditability
Lower tiers lack centralized SCIM provisioning and comprehensive enterprise audit logs, increasing shadow-IT and incident-reconstruction risk during regulatory breach notifications.
