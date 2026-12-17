from langgraph.graph import END, START, StateGraph

from app.workflows.nodes import make_research_nodes
from app.workflows.state import ResearchState


def build_research_graph(db):
    """Compile the 6-stage ResearchOS LangGraph synthesis and verification workflow."""
    nodes = make_research_nodes(db)
    builder = StateGraph(ResearchState)

    builder.add_node("decompose_question", nodes["decompose_question"])
    builder.add_node("retrieve_evidence", nodes["retrieve_evidence"])
    builder.add_node("extract_claims", nodes["extract_claims"])
    builder.add_node("detect_contradictions", nodes["detect_contradictions"])
    builder.add_node("synthesize_report", nodes["synthesize_report"])
    builder.add_node("verify_citations", nodes["verify_citations"])

    builder.add_edge(START, "decompose_question")
    builder.add_edge("decompose_question", "retrieve_evidence")
    builder.add_edge("retrieve_evidence", "extract_claims")
    builder.add_edge("extract_claims", "detect_contradictions")
    builder.add_edge("detect_contradictions", "synthesize_report")
    builder.add_edge("synthesize_report", "verify_citations")
    builder.add_edge("verify_citations", END)

    return builder.compile()
