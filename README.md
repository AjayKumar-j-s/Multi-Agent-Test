# Multi-Agent Test Case Generation Pipeline

A **LangGraph**-powered multi-agent pipeline that automatically generates, validates, and packages test cases from software feature specifications — running **100% offline** using [Ollama](https://ollama.com) with `qwen2.5:7b`.

---

## Architecture

```
Feature Spec (JSON)
        │
        ▼
┌─────────────────────┐
│  Node 1             │  Generation Agent
│  generation         │  Prompts the LLM to generate test cases.
│                     │  ≥ 1 test per acceptance criterion + edge case.
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Node 2             │  Validation Agent
│  validation         │  Reviews test cases for:
│                     │  • Coverage gaps  • Redundancies  • Weak tests
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Node 3             │  Test Plan Agent
│  test_plan          │  Assembles the final report:
│                     │  coverage summary + readiness signal
└──────────┬──────────┘
           │
           ▼
  Structured Test Plan (JSON)
```

---

## Setup & Run

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running
- `qwen2.5:7b` model pulled

```bash
# Pull the model (one-time, ~5 GB)
ollama pull qwen2.5:7b

# Verify Ollama is running
ollama list
```

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
copy .env.example .env
# Edit .env only if your Ollama runs on a non-default URL or port
```

### 3. Run the Service *(single command)*

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **API base:** http://localhost:8000  
- **Interactive docs (Swagger):** http://localhost:8000/docs  
- **Health check:** http://localhost:8000/health

---

## API Usage

### `POST /generate-tests`

**Request body** — a single feature specification object:

```json
{
  "feature_name": "User Login",
  "description": "Allow users to authenticate with email and password.",
  "acceptance_criteria": [
    "User can log in with valid credentials",
    "Invalid credentials show an error message"
  ],
  "edge_cases": [
    "Empty password field",
    "SQL injection attempt in the email field"
  ]
}
```

**Run with curl:**

```bash
# Send the first specification from sample_input.json
curl -X POST http://localhost:8000/generate-tests \
  -H "Content-Type: application/json" \
  -d "{\"feature_name\":\"User Authentication\",\"description\":\"Allow registered users to log into the system.\",\"acceptance_criteria\":[\"A user with valid email and password is authenticated\"],\"edge_cases\":[\"SQL injection string in email field\"]}"
```

**Response:**

```json
{
  "feature_name": "User Authentication",
  "total_test_cases": 8,
  "readiness_signal": "ready",
  "validation_summary": "All acceptance criteria and edge cases are covered.",
  "coverage_summary": [
    {
      "criterion": "A user with valid email and password is authenticated...",
      "test_ids": ["TC-001"],
      "covered": true
    }
  ],
  "flagged_issues": [],
  "test_cases": [
    {
      "test_id": "TC-001",
      "description": "Login with valid credentials",
      "input_conditions": "Email: user@example.com, Password: CorrectPass1",
      "expected_output": "HTTP 200, session token issued, redirected to /dashboard",
      "mapped_criterion": "A user with valid email and password is authenticated..."
    }
  ]
}
```

**Readiness Signal:**

| Value | Meaning |
|-------|---------|
| `ready` | All criteria covered, no issues found |
| `needs revision` | Redundant or weak tests detected; coverage is complete |
| `insufficient` | Coverage gaps exist — some criteria have no test cases |

---

## LLM Configuration

This pipeline runs **100% offline** using Ollama. No external API key is required.

| Environment Variable | Default | Description |
|----------------------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `qwen2.5:7b` | Model to use for all agents |

Set these in your `.env` file (see `.env.example`).

---

## Graph Description

| Node | Agent Role | What It Does |
|------|-----------|--------------|
| **generation** | Creator | Prompts `qwen2.5:7b` to generate structured test cases. Enforces: at least one test per acceptance criterion and one per edge case. Uses `format="json"` mode so Ollama outputs valid JSON directly. |
| **validation** | Reviewer | Prompts the LLM to audit the generated test cases. Identifies: (1) coverage gaps — criteria with no test, (2) redundancies — identical test scenarios, (3) weak tests — vague or unmeasurable expected outputs. |
| **test_plan** | Aggregator | Assembles the final test plan by mapping each criterion to its test IDs. Determines the `readiness_signal` from LLM output, with a rule-based fallback to guarantee correctness. |

---

## Project Structure

```
agent/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app and endpoint
│   ├── pipeline.py      # LangGraph graph definition and state
│   ├── models.py        # Pydantic input/output schemas
│   ├── prompts.py       # LLM prompt templates
│   ├── utils.py         # JSON extraction utility
│   └── agents/
│       ├── __init__.py
│       ├── generation.py   # Node 1
│       ├── validation.py   # Node 2
│       └── test_plan.py    # Node 3
├── sample_input.json    # Two feature specs (simple + ambiguous)
├── .env.example         # Environment variable template
├── requirements.txt
└── README.md
```

---

## Assumptions & Tradeoffs

| Decision | Reasoning |
|----------|-----------|
| **Offline LLM (Ollama)** | No API cost or rate limits; complete data privacy; no internet required |
| **`qwen2.5:7b`** | Best balance of size (~5 GB) and JSON output reliability among locally available models |
| **`format="json"` mode** | Forces Ollama to emit syntactically valid JSON, drastically reducing parse failures |
| **Multi-strategy JSON parser** | Handles cases where the model wraps output in markdown code blocks or adds extra prose |
| **Rule-based readiness fallback** | LLM `readiness_signal` is validated against deterministic rules — prevents incorrect signals |
| **Sequential pipeline** | Each node depends on the previous node's output. There is no opportunity for parallelism without restructuring the pipeline |
| **No retry logic** | Kept minimal for clarity; production usage should add retry with exponential backoff for LLM calls |
| **Single compiled pipeline** | The pipeline is compiled once at import time and reused across requests, avoiding repeated compilation overhead |
