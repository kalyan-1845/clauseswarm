"""Tests verifying ClauseSwarm FastAPI endpoints."""

from fastapi.testclient import TestClient

from api.server import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["corpus_documents"] == 5


def test_benchmark_endpoint() -> None:
    response = client.get("/api/benchmark")
    assert response.status_code == 200
    body = response.json()
    assert body["before_vanilla"]["metrics"]["total_edges"] == 0
    assert body["after_clauseswarm"]["metrics"]["contradict_edges"] > 0


def test_analyze_custom_documents_endpoint() -> None:
    payload = {
        "documents": [
            {
                "name": "vendor_terms.md",
                "text": "## Privacy\nWe promise zero data retention (ZDR) for all enterprise prompts and never train our models on customer code.",
            },
            {
                "name": "dpdp_policy.md",
                "text": "## Rule 8(3)\nA Data Fiduciary shall retain personal data and logs for a minimum period of one year from the date of processing.",
            },
        ],
        "task_instruction": "Detect ZDR vs statutory retention conflict.",
        "use_llm": False,
    }
    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert len(body["generic_pairwise_checks"]) >= 1
    assert body["after_clauseswarm"]["metrics"]["total_edges"] >= 1
