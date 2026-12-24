# ClauseSwarm — Live Cross-Document Contradiction Engine for `irys-stateful-swarms`

[![Tests](https://img.shields.io/badge/pytest-8%20passed-34d399?style=flat-square)](#run-locally--verify)
[![License: MIT](https://img.shields.io/badge/License-MIT-38bdf8?style=flat-square)](LICENSE)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-a78bfa?style=flat-square)](https://kalyan-1845.github.io/clauseswarm/)
[![Upstream](https://img.shields.io/badge/Extends-dl1683%2Firys--stateful--swarms-fb7185?style=flat-square)](https://github.com/dl1683/irys-stateful-swarms)
[![Upstream PR #58](https://img.shields.io/badge/Upstream%20PR-%2358%20Open-fbbf24?style=flat-square)](https://github.com/dl1683/irys-stateful-swarms/pull/58)

**ClauseSwarm** fixes the #1 documented failure mode in [`dl1683/irys-stateful-swarms`](https://github.com/dl1683/irys-stateful-swarms) — turning its empty cross-reference graph (`0 / 27,549` linked entries in `FAILURE_ANALYSIS.md` §47 & §136) and flat confidence distribution (`0.9–1.0` in §170) into a **live, calibrated, cross-document contradiction auditor** with an interactive Blackboard Graph visualizer.

> **Live Interactive Demo:** https://kalyan-1845.github.io/clauseswarm/  
> *(Zero cold start, zero API key required — inspect every cross-document conflict, verbatim excerpt, confidence breakdown, and test your own policies in the Live Sandbox.)*

---

## Upstream Gaps Directly Solved

| Upstream Reference | What Was Broken | ClauseSwarm Fix |
|---|---|---|
| `FAILURE_ANALYSIS.md` §47 & §136 | Cross-reference graph is empty (`0 / 27,549` entries have `supports` / `contradicts` edges); workers cannot reference entries they have never seen. | **`ClaimRegistry` (`src/clauseswarm/crossref.py`)** indexes canonical claims `(entity, attribute, tier_scope, retention_days, polarity)` and links companion documents on ingest + retroactive supersession pass. |
| `FAILURE_ANALYSIS.md` §170 | 98.1% of entries cluster at `0.9–1.0` confidence; disputed threshold (`< 0.4`) never fires. | **`calibrate_confidence()` (`src/clauseswarm/calibration.py`)** scores source authority (`statute` > `contract_terms` > `security_docs` > `blog`), verbatim quote depth, carve-out ambiguity, and mutable external URL risk. |
| `src/swarm/blackboard.py:219` | Synthesized `CONFLICT:` entries were appended without `self._index_entry(staged)`, bypassing the O(1) index cache. | Patched in `src/clauseswarm/irys_core/blackboard.py` and locked with `test_staged_contradiction_entry_is_indexed`. |
| `src/swarm/models.py:181` & `mcp_redesign.md` | `Signal.to_dict()` omitted `iteration_created`, breaking full-fidelity JSON serialization. | Restored in `src/clauseswarm/irys_core/models.py` and verified by `test_signal_to_dict_includes_iteration_created`. |

---

## Architecture

```mermaid
flowchart LR
    D["Companion Docs (ToS, Privacy, DPAs, Statutes)"] --> E["claims.py — CanonicalClaim Extractor"]
    E --> C["calibration.py — Epistemic Confidence Calibrator"]
    E --> R["crossref.py — ClaimRegistry (supports / contradicts / supersedes)"]
    C --> B["irys_core/blackboard.py — Patched Blackboard + O(1) Index"]
    R --> B
    B --> S["CONFLICT Nodes + Disputed Status + Critical Signals"]
    B --> K["cost_tracker.py — Read-Once vs Stateless Token Audit"]
    B --> U["Interactive Web Graph & FastAPI (/api/benchmark, /api/analyze)"]
```

---

## Verified Benchmark — Real 2026 Legal Corpus

Evaluated on 5 curated primary-source documents in `corpus/` covering **GitHub Copilot** (`gh.io/terms`, March 5, 2026 transition), **Cursor (Anysphere)**, **Windsurf (Cognition §3.3.1 / §9.1)**, **Anthropic Claude Code**, and **India DPDP Act 2023 & Rules 2025** (MeitY notification Nov 13, 2025; core deadline May 13, 2027).

| Metric | Vanilla Baseline | ClauseSwarm | Delta |
|---|---:|---:|---:|
| Claim Entries | 30 | 30 | — |
| **Total Cross-Ref Edges** | **0** | **33** | **+33** |
| **Cross-Ref Coverage** | **0.0%** | **66.7%** | **+66.7 pp** |
| `supports` Edges | 0 | 17 | +17 |
| `contradicts` Edges | 0 | 13 | +13 |
| `supersedes` Edges | 0 | 3 | +3 |
| **Disputed Entries Triggered** | **0** | **16** | **+16** |
| Auto-Synthesized `CONFLICT:` Nodes | 0 | 13 | +13 |
| Superseded Entries | 0 | 2 | +2 |
| **Confidence Mean / StdDev (σ)** | **0.950 / 0.000** | **0.682 / 0.125** | **+0.125 σ** |
| Confidence Range | `[0.95, 0.95]` | **`[0.38, 0.89]`** | calibrated |
| Critical Open Signals | 0 | 9 | +9 |
| Est. Input Tokens (10 audit queries)* | 62,540 | 15,479 | **-75.2% (2.39×)** |

*Token/cost comparison is a transparent heuristic estimate (`chars ÷ 4`, `$3/$15` per MTok reference rate). Regenerate exact numbers anytime via `python -m clauseswarm.export_snapshot`.*

### Named Legal Findings Discovered Automatically
1. **Compliance Inversion Trap (`5` links):** India DPDP Rules 2025 **Rule 8(3)** requires retaining processing/traffic logs (incl. Data Processors) for **≥365 days**, colliding directly with vendor **ZDR (`0d`)**.
2. **One-Way Indemnity Illusion (`5` links):** Cursor **ToS §13** requires the *customer* to indemnify Anysphere; Windsurf/Cognition **§9.1** excludes free tiers; Copilot CCC depends on external mutable `aka.ms/AIfilters`.
3. **Umbrella Agreement Transition (`3` supersedes):** GitHub Copilot's **March 5, 2026** migration and Cognition platform updates invalidate static legacy clause anchors.
4. **Tier Training Split & Two-Clock Retention Gap (`2` links):** Headline ZDR vs. safety-classifier retention carve-outs (e.g., Anthropic route inside Copilot, Cursor flagged prompts, Claude Code 30-day default).
5. **72-Hour Breach Blindspot (`1` link):** India DPDP **Rule 7(2)(b)** demands root-cause & actor attribution within **72 hours**, clashing with lower-tier tools lacking SCIM/centralized audit logs.

---

## Run Locally & Verify

```bash
git clone https://github.com/kalyan-1845/clauseswarm.git
cd clauseswarm
pip install -r requirements.txt

# 1. Run full test suite (verifies upstream patches, calibration, graph integrity, FastAPI)
PYTHONPATH=src:. pytest -v

# 2. Regenerate docs/data/benchmark_snapshot.json from corpus/
PYTHONPATH=src python -m clauseswarm.export_snapshot

# 3. Launch live FastAPI server + interactive dashboard at http://localhost:8000
PYTHONPATH=src:. uvicorn api.server:app --reload --port 8000
```

### Optional BYO Free-Tier LLM Synthesis
Copy `.env.example` → `.env` and add any single key (`GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY`) to enable narrative synthesis via `POST /api/analyze` with `use_llm: true`. No key is ever required to run the deterministic `ClaimRegistry` graph or tests.

---

## Repository Structure

```text
clauseswarm/
├── corpus/                        # 5 verified 2026 primary-source legal excerpts (with official URLs)
├── src/clauseswarm/
│   ├── irys_core/                 # Patched models.py & blackboard.py from dl1683/irys-stateful-swarms
│   ├── claims.py                  # CanonicalClaim schema & section-aware extractor
│   ├── calibration.py             # Epistemic confidence calibrator (fixes §170)
│   ├── crossref.py                # ClaimRegistry & cross-document linker (fixes §47 & §136)
│   ├── cost_tracker.py            # Read-once vs stateless multi-turn token/cost model
│   ├── llm_adapter.py             # Optional Gemini / Groq / OpenRouter adapter with retry & fallback
│   ├── pipeline.py                # Vanilla vs ClauseSwarm runner
│   └── export_snapshot.py         # Snapshot exporter for GitHub Pages
├── api/server.py                  # FastAPI backend (/api/health, /api/benchmark, /api/analyze)
├── docs/                          # Zero-cold-start interactive web app (GitHub Pages)
├── tests/                         # 8 pytest tests (patches, calibration, graph, API)
├── LICENSE                        # MIT License
└── NOTICE                         # Attribution to dl1683/irys-stateful-swarms
```

---

## Disclaimer & Attribution
- Extends [`dl1683/irys-stateful-swarms`](https://github.com/dl1683/irys-stateful-swarms) (MIT License, Copyright © 2026 Devansh). See [`NOTICE`](NOTICE).
- Legal excerpts are curated from official public terms/rules for **technical benchmarking and research** — not legal advice.

Built by **Bhoompally Kalyan Reddy** ([`@kalyan-1845`](https://github.com/kalyan-1845)) for **IRYS Presents Prove & Build**.
