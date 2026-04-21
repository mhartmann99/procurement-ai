# Procurement AI Workflow Assistant — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a working Python CLI tool that sends procurement text to the Anthropic API and returns a validated structured JSON analysis.

**Architecture:** Three focused files — `models.py` owns the output schema, `analyzer.py` owns all LLM logic, and `main.py` is a thin CLI wrapper. Input validation lives in `main.py`; all Anthropic-specific concerns are contained in `analyzer.py`.

**Tech Stack:** Python 3.9+, `anthropic` SDK, `pydantic` v2, `python-dotenv`

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `requirements.txt` | Create | Python dependencies |
| `.gitignore` | Create | Exclude `.env` and caches |
| `.env.example` | Create | Safe API key template |
| `models.py` | Create | `SeverityLevel` enum + `ProcurementAnalysis` schema |
| `analyzer.py` | Create | `AnalysisError`, `MODEL` constant, system prompt, `analyze_text()` |
| `main.py` | Create | CLI entry point — input validation, output printing |

---

### Task 1: Project Scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `.gitignore`
- Create: `.env.example`

- [ ] **Step 1: Create `requirements.txt`**

```
anthropic>=0.25.0
pydantic>=2.0.0
python-dotenv>=1.0.0
```

- [ ] **Step 2: Create `.gitignore`**

```
.env
__pycache__/
*.pyc
*.pyo
.pytest_cache/
*.egg-info/
dist/
build/
```

- [ ] **Step 3: Create `.env.example`**

```
# Copy this file to .env and fill in your key
ANTHROPIC_API_KEY=your_api_key_here

# Optional: override the default model
# ANTHROPIC_MODEL=claude-sonnet-4-6
```

- [ ] **Step 4: Create your own `.env` file**

```bash
cp .env.example .env
# Then open .env and set your real ANTHROPIC_API_KEY
```

- [ ] **Step 5: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: All three packages install without errors.

- [ ] **Step 6: Commit**

```bash
git add requirements.txt .gitignore .env.example
git commit -m "Add project scaffolding"
```

---

### Task 2: Output Schema (`models.py`)

**Files:**
- Create: `models.py`

- [ ] **Step 1: Create `models.py`**

```python
from enum import Enum
from pydantic import BaseModel


class SeverityLevel(str, Enum):
    """Severity levels for procurement issues."""
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class ProcurementAnalysis(BaseModel):
    """Structured output contract for a single procurement analysis."""
    issue: str
    severity: SeverityLevel
    recommended_action: str
```

- [ ] **Step 2: Verify the schema loads cleanly**

Open a Python REPL in the project directory:

```bash
python -c "from models import ProcurementAnalysis, SeverityLevel; print(ProcurementAnalysis(issue='test', severity=SeverityLevel.high, recommended_action='do something').model_dump_json(indent=2))"
```

Expected output:
```json
{
  "issue": "test",
  "severity": "high",
  "recommended_action": "do something"
}
```

- [ ] **Step 3: Commit**

```bash
git add models.py
git commit -m "Add ProcurementAnalysis schema"
```

---

### Task 3: LLM Analyzer (`analyzer.py`)

**Files:**
- Create: `analyzer.py`

- [ ] **Step 1: Create `analyzer.py`**

```python
import json
import os

import anthropic
from dotenv import load_dotenv
from pydantic import ValidationError

from models import ProcurementAnalysis

load_dotenv()

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

SYSTEM_PROMPT = """You are a procurement risk analyst. Your job is to review procurement-related text and identify the single most notable issue present.

Procurement concerns include but are not limited to:
- Approval issues (missing sign-off, unauthorized spend, budget overruns)
- Vendor/supplier risk (compliance failures, poor performance, concentration risk)
- Billing anomalies (duplicate charges, invoice discrepancies, pricing errors)
- Compliance concerns (policy violations, regulatory breaches, contract terms)
- Delays (delivery failures, processing backlogs, escalation triggers)
- General policy violations

Respond with ONLY a valid JSON object and nothing else. No explanation, no prose, no markdown code fences. The JSON must have exactly these three keys:
- "issue": a concise description of the most notable problem found (string)
- "severity": one of exactly "low", "medium", "high", or "critical" (string)
- "recommended_action": a clear, specific next step to address the issue (string)

Example:
{"issue": "Invoice submitted without manager approval", "severity": "high", "recommended_action": "Escalate to department head for retroactive approval and update spend controls."}"""


class AnalysisError(Exception):
    """Raised when analysis fails due to API or schema errors."""


def analyze_text(raw_text: str) -> ProcurementAnalysis:
    """Send procurement text to the LLM and return a validated analysis.

    Args:
        raw_text: Non-empty procurement text to analyze. Caller is responsible
                  for validating and stripping the input before calling this.

    Returns:
        A fully validated ProcurementAnalysis object.

    Raises:
        AnalysisError: If the API call fails or the response cannot be parsed
                       and validated against the ProcurementAnalysis schema.
    """
    client = anthropic.Anthropic()

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=[
                {
                    "type": "text",
                    "text": SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": raw_text}],
        )
    except anthropic.APIError as e:
        raise AnalysisError(f"API call failed: {e}") from e

    raw_response = response.content[0].text

    try:
        data = json.loads(raw_response)
    except json.JSONDecodeError as e:
        raise AnalysisError(
            f"Model returned invalid JSON: {e}\nRaw response: {raw_response}"
        ) from e

    try:
        return ProcurementAnalysis(**data)
    except ValidationError as e:
        raise AnalysisError(
            f"Response did not match expected schema: {e}\nRaw data: {data}"
        ) from e
```

- [ ] **Step 2: Verify the module imports cleanly (does not call the API)**

```bash
python -c "from analyzer import analyze_text, AnalysisError, MODEL; print('MODEL:', MODEL)"
```

Expected output:
```
MODEL: claude-sonnet-4-6
```

If `ANTHROPIC_API_KEY` is missing from `.env` you will still get the print — the key is only read when `analyze_text()` is called.

- [ ] **Step 3: Commit**

```bash
git add analyzer.py
git commit -m "Add analyzer with Anthropic API integration"
```

---

### Task 4: CLI Entry Point (`main.py`)

**Files:**
- Create: `main.py`

- [ ] **Step 1: Create `main.py`**

```python
import sys

from analyzer import AnalysisError, analyze_text


def main() -> None:
    """Run the procurement analysis CLI."""
    if len(sys.argv) < 2 or not sys.argv[1].strip():
        print(
            "Usage: python main.py \"<procurement text>\"",
            file=sys.stderr,
        )
        sys.exit(1)

    raw_text = sys.argv[1].strip()

    try:
        result = analyze_text(raw_text)
        print(result.model_dump_json(indent=2))
    except AnalysisError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify missing-argument handling (no API call)**

```bash
python main.py
```

Expected output on stderr:
```
Usage: python main.py "<procurement text>"
```

Expected exit code: 1

```bash
echo $?   # Unix/Mac
# or
echo %ERRORLEVEL%   # Windows
```

- [ ] **Step 3: Run a live end-to-end test**

Make sure `.env` contains a valid `ANTHROPIC_API_KEY`, then run:

```bash
python main.py "Vendor invoice #4821 for $47,000 was submitted without a purchase order and has no manager approval on file. Payment terms require sign-off within 10 days and the deadline is tomorrow."
```

Expected: valid JSON printed to stdout, shaped like:
```json
{
  "issue": "...",
  "severity": "high",
  "recommended_action": "..."
}
```

- [ ] **Step 4: Verify invalid API key returns a clean error**

Temporarily break the key:

```bash
ANTHROPIC_API_KEY=invalid python main.py "test input"
```

Expected: error message on stderr, exit code 1. No traceback or raw exception.

- [ ] **Step 5: Commit**

```bash
git add main.py
git commit -m "Add CLI entry point"
```

---

### Task 5: Final Verification

- [ ] **Step 1: Confirm `.env` is not tracked by git**

```bash
git status
```

`.env` must not appear in tracked or staged files.

```bash
git ls-files .env
```

Expected: no output (file is ignored).

- [ ] **Step 2: Run a second sample input to confirm output stability**

```bash
python main.py "We have been using the same sole-source supplier for critical components for 8 years with no competitive bidding. Our procurement policy requires re-bidding contracts over $50,000 annually."
```

Expected: valid JSON with `issue`, `severity`, and `recommended_action` fields. `severity` must be one of `low`, `medium`, `high`, `critical`.

- [ ] **Step 3: Confirm stdout is clean JSON**

Pipe the output to verify it is valid JSON:

```bash
python main.py "Invoice received with no PO number and vendor is not on the approved list." | python -m json.tool
```

Expected: pretty-printed JSON with no errors from `json.tool`.

- [ ] **Step 4: Final commit**

```bash
git add .
git commit -m "Complete v1 procurement AI CLI"
```
