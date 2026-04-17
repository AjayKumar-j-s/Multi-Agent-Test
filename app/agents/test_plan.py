"""
Node 3 — Test Plan Agent

Aggregates generated test cases and validation results into a final
structured test plan with:
  - Coverage summary per acceptance criterion
  - Flagged issues from the validation agent
  - A readiness signal: ready / needs revision / insufficient
"""

import json
import logging
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama

from app.prompts import TEST_PLAN_PROMPT
from app.utils import extract_json

load_dotenv()

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def _rule_based_readiness(validation_result: dict) -> str:
    """
    Derive the readiness signal using deterministic rule logic.

    This acts as a safety net in case the LLM's readiness signal is incorrect.
    Rules (in priority order):
      - "insufficient"   → Any coverage_gap issue OR coverage_complete is False
      - "needs revision" → Other issues (redundancy / weak_test) exist
      - "ready"          → No issues at all
    """
    issues = validation_result.get("issues", [])
    coverage_complete = validation_result.get("coverage_complete", True)

    has_gap = any(i.get("issue_type") == "coverage_gap" for i in issues)
    has_other = any(
        i.get("issue_type") in ("redundancy", "weak_test") for i in issues
    )

    if has_gap or not coverage_complete:
        return "insufficient"
    if has_other:
        return "needs revision"
    return "ready"


def test_plan_node(state: dict) -> dict:
    """
    LangGraph node — Test Plan Agent.

    Reads test cases and validation results from state.
    Prompts the LLM to build the coverage summary, then overlays a
    rule-based readiness signal to guarantee correctness.
    Returns an updated state with `test_plan` populated.
    """
    logger.info("Test Plan Agent ▶ Assembling final test plan...")

    spec = state["specification"]
    test_cases = state["test_cases"]
    validation_result = state["validation_result"]

    criteria_str = "\n".join(
        f"  {i + 1}. {c}" for i, c in enumerate(spec["acceptance_criteria"])
    )

    prompt = TEST_PLAN_PROMPT.format(
        feature_name=spec["feature_name"],
        acceptance_criteria=criteria_str,
        test_cases=json.dumps(test_cases, indent=2),
        validation_issues=json.dumps(validation_result.get("issues", []), indent=2),
        coverage_complete=str(validation_result.get("coverage_complete", False)),
    )

    llm = ChatOllama(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        temperature=0,
        format="json",
    )

    response = llm.invoke([HumanMessage(content=prompt)])
    result = extract_json(response.content)

    # Validate the LLM's readiness signal against rule-based logic
    valid_signals = {"ready", "needs revision", "insufficient"}
    llm_signal = result.get("readiness_signal", "")
    readiness_signal = (
        llm_signal if llm_signal in valid_signals
        else _rule_based_readiness(validation_result)
    )

    test_plan = {
        "feature_name": spec["feature_name"],
        "total_test_cases": len(test_cases),
        "test_cases": test_cases,
        "coverage_summary": result.get("coverage_summary", []),
        "flagged_issues": validation_result.get("issues", []),
        "readiness_signal": readiness_signal,
        "validation_summary": validation_result.get("summary", ""),
    }

    logger.info(
        f"Test Plan Agent ✔ Plan complete — "
        f"{len(test_cases)} test(s), readiness: '{readiness_signal}'"
    )

    return {"test_plan": test_plan}
