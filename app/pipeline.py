"""
LangGraph Pipeline — Multi-Agent Test Case Generation

Graph structure (linear):
  generation → validation → test_plan → END

State flows through each node; each node returns partial state updates.
"""

from typing import Any, Dict, List, Optional, TypedDict

from langgraph.graph import END, StateGraph

from app.agents.generation import generation_node
from app.agents.validation import validation_node
from app.agents.test_plan import test_plan_node


class PipelineState(TypedDict):
    """
    Shared state object passed between all pipeline nodes.

    Fields are populated progressively as the pipeline executes:
      - specification    → set at pipeline entry (from API request)
      - test_cases       → populated by Node 1 (Generation Agent)
      - validation_result → populated by Node 2 (Validation Agent)
      - test_plan        → populated by Node 3 (Test Plan Agent)
    """

    specification: Dict[str, Any]
    test_cases: List[Dict[str, Any]]
    validation_result: Dict[str, Any]
    test_plan: Dict[str, Any]


def build_pipeline():
    """
    Build and compile the LangGraph multi-agent pipeline.

    Nodes:
      1. generation  — Generates test cases from the feature spec
      2. validation  — Reviews test cases for coverage and quality
      3. test_plan   — Assembles the final structured test plan

    Edges:
      START → generation → validation → test_plan → END
    """
    graph = StateGraph(PipelineState)

    # Register the three agent nodes
    graph.add_node("generation", generation_node)
    graph.add_node("validation", validation_node)
    graph.add_node("test_plan", test_plan_node)

    # Define the sequential flow
    graph.set_entry_point("generation")
    graph.add_edge("generation", "validation")
    graph.add_edge("validation", "test_plan")
    graph.add_edge("test_plan", END)

    return graph.compile()


# Compiled once at import time — reused across all API requests
pipeline = build_pipeline()
