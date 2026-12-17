# ResearchOS — Architecture & Evidence Verification Design

## 1. System Topology (Vercel + Render + MongoDB Atlas + Cloudflare R2)

```rust
React 19 Studio on Vercel (client/)
   │  Bearer JWT + Axios Auto-Refresh + GET SSE (/api/v1/runs/{id}/stream)
   ▼
Unified FastAPI + LangGraph Backend on Render (server/)
   ├── Auth & RBAC (PyJWT Access/Refresh · bcrypt · roles: admin, researcher, reviewer)
   ├── Connectors (arXiv Atom · Crossref Works · OpenAlex Works · SSRF-Safe Web Fetcher)
   ├── Ingestion (PyPDF Page Chunker · Credibility & Freshness Scorer · HF BGE Embeddings)
   ├── Retrieval (Atlas $vectorSearch + Local Cosine Fallback · Cross-Source MMR Reranker)
   └── LangGraph 6-Stage Synthesis (decompose -> retrieve -> extract -> compare -> synthesize -> verify)
          │
          ├──► MongoDB Atlas (12 organizationId + workspaceId scoped collections + vector_index)
          └──► Cloudflare R2 / server/storage/ fallback (Uploaded & fetched PDFs)
```

---

## 2. Multi-Source Ingestion & Security Boundaries

1. **SSRF Defense (`app/connectors/web_fetcher.py`)**:
   - Enforces `http`/`https` schemes only.
   - Blocks `localhost`, `.local`, `.internal`, and any private, loopback, link-local, or reserved IPv4/IPv6 ranges across both hostname parsing and DNS resolution (`socket.getaddrinfo`).
   - Follows up to 4 redirects manually (`follow_redirects=False`), re-validating every redirect target before fetching, and caps downloads at `2 MB`.
2. **Source Credibility & Freshness (`app/ingestion/credibility.py`)**:
   - Assigns deterministic `reliabilityTier` and numeric score (`peer_reviewed`: `0.95`, `official_report`: `0.90`, `preprint`/`internal_pdf`: `0.75`, `web_article`: `0.60`).
   - Computes `freshnessStatus` (`current`, `aging`, `stale`) against each workspace's `freshnessWindowDays` (`default=365`).
3. **Deduplication**:
   - Sources carry `externalId` (e.g., `arxiv:...`, `doi:...`, `openalex:...`, or canonical URL) and return `409 Conflict` if already imported into the same workspace.

---

## 3. Cross-Source MMR Retrieval (`app/retrieval/vector_store.py`)

- Queries `sourceChunks` via MongoDB Atlas `$vectorSearch` pre-filtered by `$and: [organizationId, workspaceId]` on `384`-d embeddings (`BAAI/bge-small-en-v1.5` via Hugging Face Inference Router, OpenAI-compatible fallback, or `384`-d local deterministic fallback).
- Seamlessly falls back to `local_cosine_fallback` when Atlas `$vectorSearch` is unavailable or unindexed.
- Applies Maximal Marginal Relevance (`lambda_mult=0.65`) with a per-source cap (`max_per_source=3`) so multi-document synthesis pulls evidence across distinct sources rather than saturating from a single PDF.

---

## 4. 6-Stage LangGraph Pipeline & Deterministic Citation Verifier

1. **`decompose_question`**: Breaks the research question into 2–5 subtopics and focused search queries (`SubtopicPlan`).
2. **`retrieve_evidence`**: Merges MMR-reranked chunks across subtopic queries (`<= 18` top chunks).
3. **`extract_claims`**: Wraps chunk text in `<evidence ...>` untrusted data delimiters and extracts `ExtractedClaim` objects (`source_id`, `chunk_id`, `page_or_section`, `verbatim_quote`, `polarity`).
4. **`detect_contradictions`**: Compares claims across **different** `source_id`s to flag `conclusion_conflict`, `numeric_mismatch`, `methodology`, or `temporal_drift`.
5. **`synthesize_report`**: Generates `StructuredResearchReport` referencing 0-based `supporting_claim_indices`, `research_gaps`, and `uncertainty_notes`.
6. **`verify_citations` (`app/workflows/verifier.py`)**:
   - Deterministically checks every claim's `(source_id, chunk_id)` exists in `retrieved_chunks` and `verbatim_quote` matches the chunk text (normalized substring or `>= 0.75` token overlap).
   - Strips any `ReportAssertion` whose citations fail verification, computes `citation_precision` and `coverage_score`, and logs `citation.rejected` in `auditLogs` whenever unsupported assertions are dropped.
