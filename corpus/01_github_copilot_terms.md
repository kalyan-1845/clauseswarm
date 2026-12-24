# GitHub Copilot — Official Legal Terms, Data Retention, ZDR & IP Indemnity Summary
Source Type: Vendor Terms & Official Documentation (Curated Primary Excerpts)
Vendor: GitHub, Inc. / Microsoft Corporation
Last Verified: December 2026
Official URLs:
- GitHub Customer Agreements: https://github.com/customer-terms
- GitHub Generative AI Services Terms (effective March 5, 2026): https://gh.io/terms
- Copilot Data Retention & Model Provider Docs: https://docs.github.com/en/copilot
- Microsoft Customer Copyright Commitment (CCC) Required Mitigations: https://aka.ms/AIfilters

## 1. Agreement Transition (Effective March 5, 2026)
Effective March 5, 2026, GitHub deprecated the standalone GitHub Copilot Product Specific Terms for new subscriptions and renewals. New agreements and renewals are governed by the broader GitHub Generative AI Services Terms (`gh.io/terms`), carrying over core commercial data protection commitments from the prior Copilot-specific terms.

## 2. Model Training Policy (Tier Split)
- **Copilot Business & Copilot Enterprise:** GitHub does not use customer prompts, suggestions (outputs), or code snippets (interaction data) to train foundational or underlying AI models. Protected under GitHub's Data Protection Agreement.
- **Copilot Individual / Free / Pro / Pro+:** Individual-tier plans operate under an opt-out model where prompts, completions, and telemetry may be used for product improvement and model training unless the user explicitly disables those settings.

## 3. Data Retention & Multi-Provider Zero Data Retention (ZDR) Gap
- **OpenAI / Azure-Hosted Models:** GitHub maintains a zero data retention (ZDR) agreement. Prompts and outputs are not stored for training or retained by OpenAI.
- **Anthropic Claude Models Routed Through Copilot:** Prompts and outputs sent to certain third-party model providers (specifically Anthropic Claude models inside Copilot) may be retained by default for safety classifiers, unless eligible Copilot Business or Enterprise customers separately apply for and receive ZDR approval.
- **Engagement & Telemetry Metadata:** IDE code completion prompts/suggestions are not retained for training on commercial tiers, but engagement metadata and operational logs may be retained for up to 2 years.

## 4. Intellectual Property (IP) Indemnification & Copyright Commitment
- **Scope:** Under the Microsoft Customer Copyright Commitment (CCC), GitHub/Microsoft provides IP defense and indemnification for eligible **Copilot Business and Enterprise** customers against third-party copyright infringement claims arising from Copilot Suggestions.
- **External Mitigation Dependency:** Eligibility requires complying with the *Microsoft Customer Copyright Commitment Required Mitigations*, referenced externally at `aka.ms/AIfilters` (including historical and ongoing rules around the duplication detection / "Suggestions matching public code" filter set to Block, content filters, and not feeding infringing inputs).
- **Risk Note:** Because mitigation rules live in an externally referenced document (`aka.ms/AIfilters`), compliance obligations can evolve outside the fixed master contract text. Disabling required filters or using Individual/Free tiers removes IP indemnity protection.

## 5. Subprocessor & Cross-Border Processing
GitHub Copilot routes requests across Microsoft/Azure infrastructure and underlying third-party LLM subprocessors (including OpenAI and Anthropic) depending on the model selected by the developer. Region residency and subprocessor retention vary by selected model and enterprise approval status.
