# Procurement AI

A Python CLI tool that analyzes unstructured procurement text and returns a schema-validated JSON risk assessment using the Anthropic API.

## What it does

Submit any procurement-related text — invoice anomalies, vendor concerns, policy violations, approval gaps — and the tool returns a machine-readable analysis validated against a strict Pydantic schema. Designed for single-input, one-shot analysis from the command line.

## Key Features

- **Structured output** — always returns `issue`, `severity`, and `recommended_action`; never free-form prose
- **Schema validation** — Pydantic rejects any response that doesn't match the contract before it reaches the caller
- **Clean error handling** — all failures surface as readable messages on stderr with exit code 1; no tracebacks
- **Prompt caching** — sends the system prompt with `cache_control: ephemeral` to reduce cost on repeated calls when supported by the API

## Requirements

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)

## Quick Start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
.venv\Scripts\activate           # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure your API key
cp .env.example .env             # macOS/Linux
copy .env.example .env           # Windows
# Open .env and set ANTHROPIC_API_KEY=<your key>

# 4. Run
python main.py "Vendor invoice submitted without a purchase order."
```

## Example

```bash
python main.py "Invoice received with no PO number and vendor is not on the approved list."
```

```json
{
  "issue": "Invoice received from unapproved vendor with no purchase order reference",
  "severity": "critical",
  "recommended_action": "Hold payment immediately, verify vendor legitimacy, confirm PO existence, and route through procurement for vendor approval and compliance verification before processing."
}
# Output truncated for brevity
```

`severity` is always one of: `low`, `medium`, `high`, `critical`.

## Architecture

| File | Responsibility |
|---|---|
| `main.py` | CLI entry point — argument validation, output printing, exit codes |
| `analyzer.py` | All LLM logic — system prompt, API call, JSON parsing, schema validation |
| `models.py` | Output schema — `SeverityLevel` enum and `ProcurementAnalysis` Pydantic model |

- **`main.py`** is a thin wrapper. It validates input and delegates everything else to `analyzer.py`. It never imports Anthropic directly.
- **`analyzer.py`** owns all Anthropic-specific concerns. It raises `AnalysisError` on any failure and never prints.
- **`models.py`** is a pure data contract — no dependencies on the other two files.

## Model Configuration

The default model is `claude-sonnet-4-6`. To override it, add the following to `.env`:

```
ANTHROPIC_MODEL=<model-id>
```

Any model ID supported by the Anthropic Messages API can be used.

## Usage

```bash
python main.py "<procurement text>"
```

**stdout/stderr contract:**

| Stream | Content |
|---|---|
| stdout | Valid JSON on success — `issue`, `severity`, `recommended_action` |
| stderr | Human-readable error message on failure |
| Exit code | `0` on success, `1` on any failure |

Input must be a non-empty string. Wrap multi-word input in quotes.

## Error handling

| Scenario | Behaviour |
|---|---|
| Missing or empty argument | Usage hint on stderr, exit 1 |
| Invalid or missing API key | `Error: API call failed: 401 ...` on stderr, exit 1 |
| Model returns malformed JSON | `Error: Model returned invalid JSON` on stderr, exit 1 |
| Response fails schema validation | `Error: Response did not match expected schema` on stderr, exit 1 |

No tracebacks are exposed to the caller.

## Limitations

- Analyses a single input per invocation — no batch mode.
- Identifies the **single most notable issue** only; multi-issue summarisation is out of scope.
- Output quality depends on the clarity and length of the input text.
- The tool makes one synchronous API call per run; no retries on transient errors.
- LLM output is non-deterministic — severity ratings and recommended actions may vary between runs on identical input.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Error: API call failed: 401` | Check that `ANTHROPIC_API_KEY` is set correctly in `.env` |
| `Error: API call failed: model not found` | Set `ANTHROPIC_MODEL` in `.env` to a valid, supported model ID |
| `Error: Model returned invalid JSON` | Ensure you are running the latest code — fenced JSON responses are handled in `analyzer.py` |
