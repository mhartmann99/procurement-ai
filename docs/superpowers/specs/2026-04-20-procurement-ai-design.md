# Procurement AI Workflow Assistant — Design Spec

**Date:** 2026-04-20  
**Status:** Approved  
**Scope:** v1 — CLI tool, flat module structure, Anthropic API

---

## Overview

A Python CLI tool that accepts raw procurement-related text, sends it to the Anthropic Claude API, and returns a structured JSON analysis identifying the most notable issue, its severity, and a recommended action.

The tool is designed as a clean v1 foundation that can later be extended to support CSV batch processing, a REST API layer, logging, and tests — without requiring major rewrites.

---

## Folder Structure

```
procurement-ai/
├── .env                          # API key — never committed
├── .gitignore
├── requirements.txt
├── main.py                       # CLI entry point
├── analyzer.py                   # LLM call + prompt logic
└── models.py                     # Pydantic output schema
```

No `src/` package layout in v1. The flat structure is intentional and appropriate for this scope.

---

## Components

### `models.py`

Single source of truth for the output contract.

- `SeverityLevel`: a `str` enum with values `low`, `medium`, `high`, `critical`
- `ProcurementAnalysis`: a Pydantic `BaseModel` with:
  - `issue: str` — a concise description of the identified problem
  - `severity: SeverityLevel` — constrained to the enum above
  - `recommended_action: str` — a clear, actionable next step

Both other files import from `models.py`. The schema must not be defined anywhere else.

### `analyzer.py`

All AI-specific logic lives here. No printing. No CLI behavior. No input validation — `analyze_text` assumes it receives a valid, non-empty string (validation is `main.py`'s responsibility).

**Public interface:**
```python
def analyze_text(raw_text: str) -> ProcurementAnalysis:
    ...
```

**Implementation details:**
- `MODEL` module-level constant (default: `"claude-sonnet-4-6"`), overridable via `ANTHROPIC_MODEL` environment variable — defined in one place, read at import time; no other file defines or reads the model name
- System prompt defined as a module-level constant — stable, long-lived, describes the procurement analysis task broadly (approval issues, vendor risk, billing anomalies, compliance concerns, delays, policy violations). The system prompt explicitly instructs the model to return a JSON object with exactly three fields: `issue` (string), `severity` (one of `low`, `medium`, `high`, `critical`), and `recommended_action` (string). No other keys. No prose outside the JSON object.
- Pydantic is the enforcement layer: the model response text is parsed with `json.loads()` first, then validated with `ProcurementAnalysis(**data)`. The implementation does not assume the response is perfectly formatted — if either step fails, a clean `AnalysisError` is raised with the failure reason.
- Prompt caching: `cache_control: {"type": "ephemeral"}` applied to the system prompt content block, using Anthropic's documented explicit breakpoint mechanism — reduces cost on repeated calls where the system prompt is stable. Caching is a cost optimization, not a core dependency.
- API call wrapped in `try/except` — API failures and Pydantic validation failures are caught separately and re-raised as `AnalysisError` with a descriptive message
- `AnalysisError`: a custom exception defined in this file so Anthropic-specific exceptions do not leak into `main.py`

**Type hints and docstrings** on all public functions.

### `main.py`

Thin CLI layer only. No business logic, no prompt construction, no Anthropic imports.

- Reads `sys.argv[1]` as raw input text
- Validates input: prints usage message to stderr and exits with code 1 if no argument is provided or the argument is empty/whitespace-only
- Strips whitespace from input before passing it to `analyze_text()`
- Calls `analyze_text(raw_text)`
- Prints `result.model_dump_json(indent=2)` to stdout — always valid JSON, suitable for shell pipelines
- Catches `AnalysisError`, prints message to stderr, exits with code 1

---

## Data Flow

```
User (terminal)
    │  sys.argv[1]
    ▼
main.py          validates input is non-empty, calls analyze_text()
    │
    ▼
analyzer.py      strips input, builds messages (system + user), calls Anthropic API
    │              receives text response, parses JSON, validates with Pydantic
    ▼
models.py        ProcurementAnalysis(issue, severity, recommended_action)
    │
    ▼
main.py          prints result.model_dump_json(indent=2) to stdout
    │
    ▼
User (terminal)
```

---

## Error Handling

| Scenario | Where caught | Behavior |
|---|---|---|
| Missing CLI argument | `main.py` | Usage message to stderr, exit 1 |
| Empty/whitespace-only input | `analyzer.py` | `AnalysisError` raised, caught in `main.py`, exit 1 |
| API error (network, auth, rate limit) | `analyzer.py` | Caught separately, re-raised as `AnalysisError` with cause |
| Pydantic validation failure | `analyzer.py` | Caught separately, re-raised as `AnalysisError` with cause |

No retry logic in v1.

---

## Dependencies (`requirements.txt`)

- `anthropic` — Anthropic Python SDK
- `pydantic` — output schema validation
- `python-dotenv` — `.env` loading

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | Loaded from `.env` via `python-dotenv` |
| `ANTHROPIC_MODEL` | No | Overrides default model; defaults to `claude-sonnet-4-6` |

`.env` is listed in `.gitignore`. No secrets ever touch source code.

---

## Output Guarantees

`analyze_text()` either returns a fully validated `ProcurementAnalysis` object or raises `AnalysisError`. It never returns a partial result, `None`, or a raw unparsed dict. Callers can rely on this binary contract.

---

## Non-Goals (v1)

- v1 does not guarantee factual correctness of the model's output. The analysis reflects the model's interpretation of the input text and may be incomplete or incorrect.
- v1 does not replace human procurement judgment. Output should be treated as a decision-support signal, not an authoritative finding.

---

## Out of Scope (v1)

The following are explicitly deferred. The architecture is designed so each can be added as an independent layer:

- Retry logic on API failures
- Batch / CSV input processing
- Logging to file
- Unit and integration tests
- HTTP REST API layer
- Interactive REPL mode

---

## Extension Points

The flat structure anticipates growth without requiring rewrites:

- **New output fields:** add to `ProcurementAnalysis` in `models.py`; the rest follows automatically
- **New analysis categories:** update the system prompt constant in `analyzer.py`
- **Batch processing:** a future `batch.py` imports `analyze_text()` directly
- **API layer:** a future `api.py` (FastAPI) imports `analyze_text()` directly; `main.py` stays as-is
- **Model swap:** change `ANTHROPIC_MODEL` env var or edit the `MODEL` constant in one place
