# ResearchOS — Multi-Source RAG & Verification Evaluation

## 1. Benchmark Design

The evaluation suite inside `server/evaluation/` tests ResearchOS end-to-end against a curated 6-document corpus ([research_papers.json](file:///d:/Data/Github/portfolio/projects/4.researchos/server/evaluation/corpus/research_papers.json)) and 5 golden scenarios ([scenarios.jsonl](file:///d:/Data/Github/portfolio/projects/4.researchos/server/evaluation/scenarios.jsonl)):

| Scenario ID | Category | What It Evaluates |
| :--- | :--- | :--- |
| **`eval_mmr_diversity`** | `retrieval_diversity` | Multi-source MMR retrieval (`Recall@K`, `>= 2` unique sources) + cross-source conflict detection |
| **`eval_citation_guard`** | `citation_faithfulness` | Grounded claim extraction + `1.0` citation precision with zero false conflict flags |
| **`eval_judge_conflict`** | `contradiction_detection` | Detecting opposing empirical findings on LLM-as-judge reliability across papers |
| **`eval_stale_warning`** | `freshness_uncertainty` | Surfacing `stale` source warnings in `reportVersions.uncertaintyNotes` for 2019 content |
| **`eval_hallucination_drop`** | `verifier_rejection` | Deterministic `verify_claims_and_report` pruning fabricated `source_id`/quote assertions |

---

## 2. Measured Offline Results (`python -m evaluation.run_eval --mode offline`)

| Metric | Measured Score | Notes |
| :--- | :---: | :--- |
| **Overall Pass Rate** | **1.0000 (`5 / 5`)** | All 5 scenario assertions passed |
| **Avg Retrieval `Recall@K`** | **1.0000** | Retrieved all expected relevant sources |
| **Avg Source Diversity** | **2.00** | Unique sources retrieved per query |
| **Avg Citation Precision** | **0.9000** | `1.0` across all 4 synthesis runs; `0.5` on `eval_hallucination_drop` where `1` injected fake assertion was stripped |
| **Avg Claim Faithfulness** | **1.0000** | `100%` of persisted claims verified against source chunks |
| **Contradiction Detection F1** | **1.0000** | Zero false positives and zero missed conflicts |
| **Avg Scenario Latency** | **10.2 ms** | Deterministic offline execution |

---

## 3. Running Evaluations

```rust
cd server

# 1. End-to-end FastAPI API, SSRF, MMR, LangGraph, SSE & Export smoke test
.\.venv\Scripts\python.exe -m evaluation.verify_flow

# 2. Offline deterministic golden benchmark (used in GitHub Actions CI)
.\.venv\Scripts\python.exe -m evaluation.run_eval --mode offline

# 3. Live LLM benchmark (uses LLM_API_KEY and HF_API_TOKEN / embeddings from server/.env)
.\.venv\Scripts\python.exe -m evaluation.run_eval --mode live
```
