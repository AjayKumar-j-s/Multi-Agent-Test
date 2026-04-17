"""
FastAPI application — Multi-Agent Test Case Generation Pipeline

Exposes a single endpoint:
  POST /generate-tests — accepts a feature specification, runs the LangGraph
  pipeline, and returns a fully structured test plan.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app.models import FeatureSpecification
from app.pipeline import pipeline

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 60)
    logger.info("Multi-Agent Test Pipeline — Service Starting")
    logger.info("Model : qwen2.5:7b (Ollama, offline)")
    logger.info("Nodes : generation → validation → test_plan")
    logger.info("=" * 60)
    yield
    logger.info("Service shutting down.")


app = FastAPI(
    title="Multi-Agent Test Case Generator",
    description=(
        "A **LangGraph**-powered multi-agent pipeline that automatically:\n\n"
        "1. **Generates** test cases from a feature specification (Node 1)\n"
        "2. **Validates** them for coverage, redundancy, and quality (Node 2)\n"
        "3. **Assembles** a structured test plan with a readiness signal (Node 3)\n\n"
        "Runs 100% offline using **Ollama + qwen2.5:7b**. No API key required."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.post(
    "/generate-tests",
    summary="Generate a structured test plan from a feature specification",
    response_description="A complete test plan with coverage summary and readiness signal",
)
async def generate_tests(specification: FeatureSpecification):
    """
    Run the full multi-agent pipeline on a feature specification.

    **Pipeline flow:**
    - **Node 1 (Generation Agent):** Generates test cases — at least one per
      acceptance criterion and one per edge case.
    - **Node 2 (Validation Agent):** Identifies coverage gaps, redundant tests,
      and weak/vague expected outputs.
    - **Node 3 (Test Plan Agent):** Aggregates everything into a final plan with
      a readiness signal (`ready` / `needs revision` / `insufficient`).

    Returns a meaningful error if the specification is malformed or missing
    required fields.
    """
    logger.info(f"Incoming request — feature: '{specification.feature_name}'")

    # Extra validation beyond Pydantic
    if not specification.acceptance_criteria:
        raise HTTPException(
            status_code=422,
            detail="'acceptance_criteria' must contain at least one item.",
        )
    if not specification.edge_cases:
        raise HTTPException(
            status_code=422,
            detail="'edge_cases' must contain at least one item.",
        )

    try:
        initial_state = {
            "specification": specification.model_dump(),
            "test_cases": [],
            "validation_result": {},
            "test_plan": {},
        }

        result = pipeline.invoke(initial_state)
        test_plan = result["test_plan"]

        logger.info(
            f"Pipeline complete — {test_plan['total_test_cases']} test(s), "
            f"readiness: '{test_plan['readiness_signal']}'"
        )
        return JSONResponse(content=test_plan)

    except ValueError as exc:
        logger.error(f"Value error during pipeline: {exc}")
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception as exc:
        logger.error(f"Pipeline error: {exc}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline execution failed: {str(exc)}",
        )


@app.get("/health", summary="Health check")
async def health():
    """Returns service status and model configuration."""
    return {
        "status": "ok",
        "model": "qwen2.5:7b",
        "backend": "ollama",
        "framework": "langgraph",
        "pipeline_nodes": ["generation", "validation", "test_plan"],
    }
