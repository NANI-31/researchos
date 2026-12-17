import json

from fastapi.testclient import TestClient

from app.api.deps import get_database
from app.core.config import settings
from app.main import app
from evaluation.in_memory_db import InMemoryDatabase


def main():
    """Run an end-to-end API, MMR search, LangGraph synthesis, SSE & export smoke test."""
    fake_db = InMemoryDatabase()

    async def override_get_database():
        return fake_db

    settings.jwt_access_secret = "smoke-access-secret-32-chars-minimum"
    settings.jwt_refresh_secret = "smoke-refresh-secret-32-chars-minimum"
    settings.embedding_provider = "local"
    app.dependency_overrides[get_database] = override_get_database

    client = TestClient(app)

    # 1. Register org + workspace
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Smoke Admin",
            "email": "smoke@researchos.ai",
            "password": "Password123!",
            "organization_name": "Smoke Labs",
        },
    )
    assert reg.status_code == 201, reg.text
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}
    ws_id = client.get("/api/v1/workspaces", headers=headers).json()[0]["id"]

    # 2. Import 2 contrasting academic papers
    p1 = client.post(
        f"/api/v1/workspaces/{ws_id}/sources/import",
        headers=headers,
        json={
            "provider": "crossref",
            "external_id": "doi:10.1000/smoke-1",
            "title": "MMR Improves Multi-Source Recall",
            "authors": ["Elena Vance"],
            "abstract": "MMR retrieval improves cross-document recall by 28% across multi-hop queries.",
            "venue": "ACL",
            "published_at": "2026-04-10",
        },
    )
    assert p1.status_code == 202, p1.text

    p2 = client.post(
        f"/api/v1/workspaces/{ws_id}/sources/import",
        headers=headers,
        json={
            "provider": "arxiv",
            "external_id": "arxiv:2602.99999",
            "title": "MMR Precision Tradeoffs",
            "authors": ["Rohan Patel"],
            "abstract": "However, aggressive MMR diversity lowers top-1 precision by 12% on narrow queries.",
            "venue": "arXiv Preprint",
            "published_at": "2026-05-01",
        },
    )
    assert p2.status_code == 202, p2.text

    # 3. SSRF guard on URL endpoint
    ssrf = client.post(
        f"/api/v1/workspaces/{ws_id}/sources/url",
        headers=headers,
        json={"url": "http://127.0.0.1:8000/api/v1/health"},
    )
    assert ssrf.status_code == 400, ssrf.text

    # 4. MMR Semantic Search
    search_res = client.post(
        f"/api/v1/workspaces/{ws_id}/search",
        headers=headers,
        json={"query": "MMR recall precision tradeoffs", "top_k": 4, "max_per_source": 2},
    )
    assert search_res.status_code == 200, search_res.text
    assert search_res.json()["unique_source_count"] == 2

    # 5. Launch 6-stage synthesis (offline deterministic mode) & check SSE + detail + verify + export
    run_res = client.post(
        f"/api/v1/workspaces/{ws_id}/runs",
        headers=headers,
        json={"question": "How does MMR impact recall and precision?", "use_llm": False},
    )
    assert run_res.status_code == 202, run_res.text
    run_id = run_res.json()["id"]

    detail = client.get(f"/api/v1/runs/{run_id}", headers=headers).json()
    assert detail["status"] == "completed"
    assert len(detail["claims"]) >= 2
    assert len(detail["contradictions"]) >= 1
    report_id = detail["report_id"]
    assert report_id

    sse_res = client.get(f"/api/v1/runs/{run_id}/stream", headers=headers)
    assert sse_res.status_code == 200 and "event: done" in sse_res.text

    verify_res = client.post(
        f"/api/v1/reports/{report_id}/verify",
        headers=headers,
        json={"status": "verified", "note": "Verified in smoke flow."},
    )
    assert verify_res.status_code == 200

    export_md = client.get(f"/api/v1/reports/{report_id}/export?format=markdown", headers=headers)
    assert export_md.status_code == 200 and "# Research Brief:" in export_md.text

    audit_res = client.get("/api/v1/audit-logs", headers=headers)
    assert audit_res.status_code == 200 and len(audit_res.json()) >= 5

    print(
        json.dumps(
            {
                "status": "ok",
                "routes_checked": len(app.openapi()["paths"]),
                "claims_extracted": len(detail["claims"]),
                "contradictions_detected": len(detail["contradictions"]),
                "coverage_score": detail["coverage_score"],
                "audit_events": len(audit_res.json()),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
