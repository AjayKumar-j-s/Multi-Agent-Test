"""
Node 2 — Validation Agent

Reviews the generated test cases and identifies:
  - Coverage gaps  (acceptance criteria / edge cases with no test)
  - Redundancies   (functionally identical test cases)
  - Weak tests     (vague or untestable expected outputs)
"""

import json
import logging
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama

from app.prompts import VALIDATION_PROMPT
from app.utils import extract_json

load_dotenv()

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def validation_node(state: dict) -> dict:
    """
    LangGraph node — Validation Agent.

    Reads the feature specification and generated test cases from state.
    Prompts the LLM to identify quality issues and coverage gaps.
    Returns an updated state with `validation_result` populated.
    """
    logger.info("Validation Agent ▶ Reviewing test cases for quality and coverage...")

    spec = state["specification"]
    test_cases = state["test_cases"]

    criteria_str = "\n".join(
        f"  {i + 1}. {c}" for i, c in enumerate(spec["acceptance_criteria"])
    )
    edge_cases_str = "\n".join(
        f"  {i + 1}. {e}" for i, e in enumerate(spec["edge_cases"])
    )

    prompt = VALIDATION_PROMPT.format(
        feature_name=spec["feature_name"],
        acceptance_criteria=criteria_str,
        edge_cases=edge_cases_str,
        test_cases=json.dumps(test_cases, indent=2),
    )

    llm = ChatOllama(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        temperature=0,
        format="json",
    )

    response = llm.invoke([HumanMessage(content=prompt)])
    result = extract_json(response.content)

    issues = result.get("issues", [])
    coverage_complete = result.get("coverage_complete", False)

    logger.info(
        f"Validation Agent ✔ Found {len(issues)} issue(s). "
        f"Coverage complete: {coverage_complete}"
    )

    return {"validation_result": result}
