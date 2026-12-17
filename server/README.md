# ResearchOS Server — Code Reading Guide

This guide walks through `server/` in execution order so every module is easy to inspect and explain.

## 1. Configuration, Security & Persistence (`app/core/`)

| File | Responsibility |
| :--- | :--- |
| [config.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/core/config.py) | `Pydantic BaseSettings` loading MongoDB, JWT, R2, Hugging Face, LLM, and connector settings from `.env`. |
| [constants.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/core/constants.py) | `StrEnum` definitions for `Role`, `SourceType`, `ReliabilityTier`, `FreshnessStatus`, `RunStage`, and `VerificationStatus`. |
| [db.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/core/db.py) | `Motor` async MongoDB client lifecycle and startup indexes across all 12 tenant-scoped collections. |
| [security.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/core/security.py) | `bcrypt` password hashing, SHA-256 refresh-token digests, and `PyJWT` access/refresh token creation/validation. |
| [storage.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/core/storage.py) | Cloudflare R2 `boto3` storage adapter with automatic fallback to `server/storage/` in local dev. |
| [llm_client.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/core/llm_client.py) | `Instructor` + `AsyncOpenAI` structured extraction/synthesis helpers paired with deterministic offline fallbacks. |

## 2. External Connectors & Multi-Source Ingestion (`app/connectors/`, `app/ingestion/`, `app/retrieval/`)

| File | Responsibility |
| :--- | :--- |
| [arxiv_client.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/connectors/arxiv_client.py) | Async arXiv Atom XML search and entry lookup. |
| [crossref_client.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/connectors/crossref_client.py) | Async Crossref `/works` search, DOI lookup, and JATS XML abstract cleaning. |
| [openalex_client.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/connectors/openalex_client.py) | Async OpenAlex works search and `abstract_inverted_index` text reconstruction. |
| [web_fetcher.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/connectors/web_fetcher.py) | SSRF-safe HTTP fetcher validating hostnames, DNS-resolved IPs, and redirect hops before HTML/PDF extraction. |
| [pdf_parser.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/ingestion/pdf_parser.py) & [chunker.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/ingestion/chunker.py) | Page-numbered PDF extraction (`pypdf`) and overlapping `RecursiveCharacterTextSplitter` chunks. |
| [credibility.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/ingestion/credibility.py) | Source reliability tiering and date-based freshness classification (`current`, `aging`, `stale`). |
| [pipeline.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/ingestion/pipeline.py) | Background ingestion worker updating `sources`, `sourceChunks`, `ingestionTasks`, and `auditLogs`. |
| [embeddings.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/retrieval/embeddings.py) & [vector_store.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/retrieval/vector_store.py) | 384-d embeddings (HF / OpenAI-compatible / local fallback), Atlas `$vectorSearch` + local cosine fallback, and diverse MMR reranking. |

## 3. LangGraph Synthesis, Services & API Routers (`app/workflows/`, `app/services/`, `app/api/`)

| File | Responsibility |
| :--- | :--- |
| [state.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/workflows/state.py), [nodes.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/workflows/nodes.py), [research_graph.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/workflows/research_graph.py) | Compiles and executes the 6-stage `StateGraph` (`decompose -> retrieve -> extract -> compare -> synthesize -> verify`). |
| [verifier.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/workflows/verifier.py) | Deterministic citation/quote verifier pruning unsupported report assertions before saving. |
| [research_runner.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/services/research_runner.py) | Runs LangGraph in `BackgroundTasks` and persists `evidenceClaims`, `contradictions`, `researchReports`, and `reportVersions`. |
| [deps.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/api/deps.py) & `routes_*.py` | JWT/RBAC guards, `organizationId` isolation, and REST/SSE endpoints mounted in [main.py](file:///d:/Data/Github/portfolio/projects/4.researchos/server/app/main.py). |
