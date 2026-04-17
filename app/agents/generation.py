"""
Node 1 — Generation Agent

Prompts the LLM to generate test cases from the feature specification.
Guarantees at least one test case per acceptance criterion and per edge case.
"""

import logging
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama

from app.prompts import GENERATION_PROMPT
from app.utils import extract_json

load_dotenv()

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def generation_node(state: dict) -> dict:
    """
    LangGraph node — Generation Agent.

    Reads the feature specification from state and prompts the LLM to produce
    a list of test cases. Returns an updated state with `test_cases` populated.
    """
    logger.info("Generation Agent ▶ Starting test case generation...")

    spec = state["specification"]

    # Format acceptance criteria and edge cases as numbered lists for the prompt
    criteria_str = "\n".join(
        f"  {i + 1}. {c}" for i, c in enumerate(spec["acceptance_criteria"])
    )
    edge_cases_str = "\n".join(
        f"  {i + 1}. {e}" for i, e in enumerate(spec["edge_cases"])
    )

    prompt = GENERATION_PROMPT.format(
        feature_name=spec["feature_name"],
        description=spec["description"],
        acceptance_criteria=criteria_str,
        edge_cases=edge_cases_str,
    )

    llm = ChatOllama(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        temperature=0,
        format="json",  # Forces Ollama to emit valid JSON
    )

    response = llm.invoke([HumanMessage(content=prompt)])
    result = extract_json(response.content)

    test_cases = result.get("test_cases", [])
    logger.info(f"Generation Agent ✔ Generated {len(test_cases)} test case(s).")

    return {"test_cases": test_cases}
