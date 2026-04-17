import json
import re
import logging

logger = logging.getLogger(__name__)


def extract_json(text: str) -> dict:
    """
    Robustly extract a JSON object from an LLM response.

    Handles:
    - Plain JSON responses
    - Markdown code blocks (```json ... ```)
    - JSON embedded in surrounding text
    """
    if not text or not text.strip():
        raise ValueError("LLM returned an empty response.")

    # Attempt 1: direct parse
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # Attempt 2: extract from ```json ... ``` block
    match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Attempt 3: extract from ``` ... ``` block
    match = re.search(r"```\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Attempt 4: find the outermost { ... } in the text
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(
        f"Could not extract valid JSON from LLM response. "
        f"First 400 chars: {text[:400]}"
    )
