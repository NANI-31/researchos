# ResearchOS — AI Research & Evidence Intelligence Platform

A multi-tenant **AI Research & Evidence Intelligence Platform** built with **FastAPI**, **LangGraph**, **Pydantic v2 / Instructor**, **MongoDB Atlas Vector Search**, **Cloudflare R2**, and **React 19 + Vite 8 + Tailwind CSS v4**.

> **Core Engineering Principle**: **No ungrounded citations.** ResearchOS retrieves diverse cross-source evidence via MMR, flags cross-source contradictions, and runs a deterministic Python quote/chunk verifier (`verifier.py`) that strips unsupported assertions before persisting any report version.

---

## Architecture Overview

- **`client/`** (Vercel): React 19 + Vite 8 + Tailwind CSS v4 + Redux Toolkit + Radix UI + Axios + SSE live research progress & citation proof studio.
- **`server/`** (Render): Unified FastAPI backend with `PyJWT` + `bcrypt` RBAC (`admin`, `researcher`, `reviewer`), `Motor` (MongoDB Atlas), arXiv/Crossref/OpenAlex connectors, SSRF-safe web ingestion, HF `BAAI/bge-small-en-v1.5` embeddings, cross-source MMR retrieval, and 6-stage `LangGraph` synthesis.
- **Documentation**:
  - [Architecture & Evidence Verification](file:///d:/Data/Github/portfolio/projects/4.researchos/docs/architecture.md)
  - [Evaluation & Benchmark Results](file:///d:/Data/Github/portfolio/projects/4.researchos/docs/evaluation.md)
  - [Server Code Reading Guide](file:///d:/Data/Github/portfolio/projects/4.researchos/server/README.md)
  - [Implementation Blueprint](file:///d:/Data/Github/portfolio/projects/4.researchos/plan.md)

---

## Key Capabilities

1. **Multi-Source Ingestion & Credibility Scoring**: Upload PDFs (`<= 15 MB` to Cloudflare R2 / local fallback), ingest public web articles behind DNS/redirect SSRF guards, or search & import papers directly from **arXiv**, **Crossref**, and **OpenAlex** with automatic reliability tiers and freshness status.
2. **Cross-Source MMR Semantic Retrieval**: Pre-filtered MongoDB Atlas `$vectorSearch` (`organizationId` + `workspaceId`, with automatic local cosine fallback) paired with Maximal Marginal Relevance (`max_per_source=3`) so one long paper cannot crowd out other sources.
3. **6-Stage LangGraph Synthesis & SSE Trace**: Streams live progress (`decomposing -> retrieving -> extracting -> comparing -> synthesizing -> validating -> completed`) into `ResearchRunPage`.
4. **Contradiction Detection & Coverage Matrix**: Compares claims across distinct sources to highlight `conclusion_conflict` and `numeric_mismatch` pairs alongside uncovered subtopic research gaps.
5. **Deterministic Citation Guard & Versioned Export**: Clickable `[Source · Page]` citation chips open verbatim supporting quotes; reviewers can verify/dispute claims, conflicts, and reports, and export verified versions as `.md` or `.json`.

---

## Local Development & Cloud Deployment

### 1. Backend (`server/`)

Configure `server/.env` (`MONGODB_URI`, `JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET`, `LLM_API_KEY`, optional `HF_API_TOKEN` and `R2_*`), create the `vector_index` (`384`-d cosine + `organizationId` & `workspaceId` filters) on `researchos.sourceChunks` in MongoDB Atlas, and start FastAPI:

```rust
cd server
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (`client/`)

```rust
cd client
pnpm install
pnpm dev
```

Open `http://localhost:5173/register` to create an organization and starter research workspace, or inspect OpenAPI docs at `http://127.0.0.1:8000/docs`.

---

## Verification & Evaluation Summary

| Check | Scope | Result |
| :--- | :--- | :--- |
| **`pnpm --dir client run lint`** | `oxlint` across `51` files (`104` rules) | **0 warnings, 0 errors** |
| **`pnpm --dir client run build`** | `vite v8.4.3` Rolldown production chunks | **Passed** (`333ms`) |
| **`ruff check app evaluation`** | All backend & evaluation Python modules | **All checks passed!** |
| **`python -m evaluation.verify_flow`** | Auth, Import, SSRF Guard, MMR, LangGraph, SSE, Verify, Export | **Passed (`29` routes)** |
| **`python -m evaluation.run_eval --mode offline`** | `5` multi-source RAG & verification scenarios | **`5/5` passed (`1.0` pass rate, `1.0` Recall@K, `1.0` Contradiction F1)** |
