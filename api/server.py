"""FastAPI server exposing ClauseSwarm cross-document legal auditing API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from clauseswarm.crossref import detect_custom_text_contradictions
from clauseswarm.irys_core import Document
from clauseswarm.llm_adapter import synthesize_with_llm
from clauseswarm.pipeline import load_corpus_documents, run_comparison

REPO_ROOT = Path(__file__).resolve().parents[1]
CORPUS_DIR = REPO_ROOT / "corpus"
DOCS_DIR = REPO_ROOT / "docs"

app = FastAPI(
    title="ClauseSwarm API",
    version="0.1.0",
    description="Stateful blackboard cross-document contradiction engine built on irys-stateful-swarms.",
)

allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class CustomDocPayload(BaseModel):
    """Document item submitted to /api/analyze."""

    name: str = Field(..., min_length=1, max_length=120)
    text: str = Field(..., min_length=10, max_length=200_000)


class AnalyzeRequest(BaseModel):
    """Request payload for running live ClauseSwarm analysis on custom documents."""

    documents: list[CustomDocPayload] = Field(..., min_length=2, max_length=12)
    task_instruction: str = Field(
        default="Cross-document policy and compliance contradiction audit.",
        max_length=500,
    )
    use_llm: bool = Field(default=False)
    llm_provider: str = Field(default="auto")


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Return service health and corpus availability."""
    corpus_files = sorted(p.name for p in CORPUS_DIR.glob("*.md")) if CORPUS_DIR.exists() else []
    return {
        "status": "ok",
        "service": "clauseswarm",
        "corpus_documents": len(corpus_files),
        "corpus_files": corpus_files,
    }


@app.get("/api/benchmark")
def get_benchmark() -> dict[str, Any]:
    """Run live Vanilla vs ClauseSwarm benchmark across the bundled 2026 legal corpus."""
    try:
        docs = load_corpus_documents(CORPUS_DIR)
        return run_comparison(docs)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Benchmark execution failed: {exc}") from exc


@app.post("/api/analyze")
def analyze_custom_documents(request: AnalyzeRequest) -> dict[str, Any]:
    """Audit user-supplied documents and return live Blackboard cross-reference graph."""
    try:
        docs = [
            Document(id=f"user_doc_{idx}", name=item.name, text=item.text)
            for idx, item in enumerate(request.documents, start=1)
        ]
        result = run_comparison(docs, task_instruction=request.task_instruction)

        pairwise_generic: list[dict[str, str]] = []
        for idx in range(len(docs)):
            for jdx in range(idx + 1, len(docs)):
                pairwise_generic.extend(
                    detect_custom_text_contradictions(
                        docs[idx].name, docs[idx].text, docs[jdx].name, docs[jdx].text
                    )
                )
        result["generic_pairwise_checks"] = pairwise_generic

        if request.use_llm:
            links_preview = "\n".join(
                f"- {lk['rule_name']}: {lk['explanation']}"
                for lk in result["after_clauseswarm"]["crossref_links"][:10]
            )
            prompt = (
                f"Summarize these cross-document legal conflicts concisely with actionable DPA advice:\n"
                f"{links_preview or 'No structured conflicts detected.'}"
            )
            result["llm_synthesis"] = synthesize_with_llm(prompt, provider=request.llm_provider)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}") from exc


if DOCS_DIR.exists():
    app.mount("/", StaticFiles(directory=str(DOCS_DIR), html=True), name="static")
