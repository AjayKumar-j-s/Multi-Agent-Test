"""
LLM prompt templates for all three pipeline agents.
Each prompt is carefully structured to elicit consistent, well-formed JSON output
from qwen2.5:7b via Ollama.
"""

# ---------------------------------------------------------------------------
# Node 1 — Generation Agent
# ---------------------------------------------------------------------------
GENERATION_PROMPT = """You are an expert QA engineer. Generate comprehensive test cases for the feature specification below.

FEATURE SPECIFICATION:
- Feature Name: {feature_name}
- Description: {description}
- Acceptance Criteria:
{acceptance_criteria}
- Edge Cases:
{edge_cases}

STRICT RULES:
1. Generate at least ONE test case for EACH acceptance criterion listed above.
2. Generate at least ONE test case for EACH edge case listed above.
3. Every expected_output must be specific and measurable — never vague like "works correctly" or "no error".
4. Test IDs must be unique: TC-001, TC-002, TC-003, ...
5. mapped_criterion must be the EXACT text of the acceptance criterion or edge case it covers.

Respond with ONLY this JSON structure (no explanation, no markdown, no extra text):
{{
  "test_cases": [
    {{
      "test_id": "TC-001",
      "description": "Clear one-line description of what is being tested",
      "input_conditions": "Specific input data or pre-condition state",
      "expected_output": "Specific, measurable expected result",
      "mapped_criterion": "Exact text of the acceptance criterion or edge case"
    }}
  ]
}}"""

# ---------------------------------------------------------------------------
# Node 2 — Validation Agent
# ---------------------------------------------------------------------------
VALIDATION_PROMPT = """You are a senior QA lead reviewing a set of test cases for quality and completeness.

FEATURE SPECIFICATION:
- Feature: {feature_name}
- Acceptance Criteria:
{acceptance_criteria}
- Edge Cases:
{edge_cases}

GENERATED TEST CASES:
{test_cases}

YOUR TASK — identify ALL of the following issues (if any):
1. COVERAGE GAP: Any acceptance criterion or edge case from the spec that has NO test case mapped to it.
2. REDUNDANCY: Two or more test cases that test the exact same scenario (same inputs, same expected result).
3. WEAK TEST: A test case where expected_output is vague, unmeasurable, or not concretely verifiable (e.g., "it works", "no error occurs", "system responds correctly").

For each issue found: list the affected test_id(s) and write a one-line explanation.
If coverage_complete is true, it means every acceptance criterion and edge case has at least one test.

Respond with ONLY this JSON structure (no explanation, no markdown, no extra text):
{{
  "issues": [
    {{
      "issue_type": "coverage_gap",
      "affected_test_ids": ["TC-001"],
      "explanation": "One-line explanation of the issue"
    }}
  ],
  "coverage_complete": true,
  "summary": "Brief overall assessment of the test suite"
}}

If there are no issues, respond with:
{{"issues": [], "coverage_complete": true, "summary": "All acceptance criteria and edge cases are fully covered with no redundancies or weak tests detected."}}"""

# ---------------------------------------------------------------------------
# Node 3 — Test Plan Agent
# ---------------------------------------------------------------------------
TEST_PLAN_PROMPT = """You are a QA manager assembling a final test plan report.

FEATURE: {feature_name}

ACCEPTANCE CRITERIA:
{acceptance_criteria}

TEST CASES:
{test_cases}

VALIDATION ISSUES FOUND:
{validation_issues}

COVERAGE COMPLETE: {coverage_complete}

YOUR TASK:
1. For each acceptance criterion, list the test IDs that cover it and mark covered as true or false.
2. Choose the correct readiness_signal using these exact rules:
   - "ready"          → No issues at all AND coverage_complete is true
   - "needs revision" → Issues exist (redundancy or weak_test) BUT no coverage_gap issues
   - "insufficient"   → At least one coverage_gap issue exists OR coverage_complete is false

Respond with ONLY this JSON structure (no explanation, no markdown, no extra text):
{{
  "coverage_summary": [
    {{
      "criterion": "Exact acceptance criterion text from the spec",
      "test_ids": ["TC-001", "TC-002"],
      "covered": true
    }}
  ],
  "readiness_signal": "ready"
}}"""
