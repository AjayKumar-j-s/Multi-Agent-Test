from pydantic import BaseModel, Field
from typing import List, Literal


class FeatureSpecification(BaseModel):
    """Input schema — the software feature specification submitted by the user."""

    feature_name: str = Field(..., min_length=1, description="Name of the feature")
    description: str = Field(..., min_length=1, description="Functional description")
    acceptance_criteria: List[str] = Field(
        ..., min_length=1, description="List of acceptance criteria (at least one)"
    )
    edge_cases: List[str] = Field(
        ..., min_length=1, description="List of edge cases (at least one)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "feature_name": "User Login",
                "description": "Allow users to authenticate with email and password.",
                "acceptance_criteria": [
                    "User can log in with valid credentials",
                    "Invalid credentials show an error message",
                ],
                "edge_cases": [
                    "Empty password field",
                    "SQL injection attempt in email field",
                ],
            }
        }
    }


class TestCase(BaseModel):
    """A single generated test case."""

    test_id: str = Field(..., description="Unique identifier, e.g. TC-001")
    description: str = Field(..., description="What this test case verifies")
    input_conditions: str = Field(..., description="Specific input data or system state")
    expected_output: str = Field(..., description="Concrete, measurable expected result")
    mapped_criterion: str = Field(
        ..., description="The acceptance criterion or edge case this test covers"
    )


class ValidationIssue(BaseModel):
    """A single issue found during validation."""

    issue_type: Literal["coverage_gap", "redundancy", "weak_test"]
    affected_test_ids: List[str]
    explanation: str = Field(..., description="One-line explanation of the issue")


class CoverageSummary(BaseModel):
    """Coverage status for one acceptance criterion."""

    criterion: str
    test_ids: List[str]
    covered: bool


class TestPlan(BaseModel):
    """Final output — the complete structured test plan."""

    feature_name: str
    total_test_cases: int
    test_cases: List[TestCase]
    coverage_summary: List[CoverageSummary]
    flagged_issues: List[ValidationIssue]
    readiness_signal: Literal["ready", "needs revision", "insufficient"]
    validation_summary: str
