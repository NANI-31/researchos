def compute_research_eval_metrics(results: list[dict]) -> dict:
    """Aggregate Retrieval Recall@K, Diversity, Citation Precision, Contradiction F1 & Latency."""
    total = len(results)
    if total == 0:
        return {"total_scenarios": 0, "overall_pass_rate": 0.0}

    passed = sum(1 for r in results if r["passed"])
    avg_recall = sum(r["recall_at_k"] for r in results) / total
    avg_diversity = sum(r["unique_sources_retrieved"] for r in results) / total
    avg_cit_precision = sum(r["citation_precision"] for r in results) / total
    avg_faithfulness = sum(r["claim_faithfulness"] for r in results) / total

    tp = sum(
        1
        for r in results
        if r["expect_contradiction"] is True and r["contradictions_detected"] > 0
    )
    fp = sum(
        1
        for r in results
        if r["expect_contradiction"] is False and r["contradictions_detected"] > 0
    )
    fn = sum(
        1
        for r in results
        if r["expect_contradiction"] is True and r["contradictions_detected"] == 0
    )
    precision_c = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    recall_c = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    contradiction_f1 = (
        (2 * precision_c * recall_c) / (precision_c + recall_c)
        if (precision_c + recall_c) > 0
        else 0.0
    )

    avg_latency_ms = round(sum(r["latency_ms"] for r in results) / total, 2)

    return {
        "total_scenarios": total,
        "passed_scenarios": passed,
        "overall_pass_rate": round(passed / total, 4),
        "avg_recall_at_k": round(avg_recall, 4),
        "avg_source_diversity": round(avg_diversity, 2),
        "avg_citation_precision": round(avg_cit_precision, 4),
        "avg_claim_faithfulness": round(avg_faithfulness, 4),
        "contradiction_f1": round(contradiction_f1, 4),
        "avg_latency_ms": avg_latency_ms,
    }
