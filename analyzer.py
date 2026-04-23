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

    if not response.content or not hasattr(response.content[0], "text"):
        raise AnalysisError(
            f"Unexpected response structure. stop_reason={response.stop_reason!r}, "
            f"content={str(response.content)[:300]!r}"
        )
    raw_response = response.content[0].text

    if raw_response.startswith("```"):
        raw_response = raw_response.strip().removeprefix("```json").removeprefix("```").strip().removesuffix("```").strip()

    try:
        data = json.loads(raw_response)
    except json.JSONDecodeError as e:
        raise AnalysisError(
            f"Model returned invalid JSON: {e}\nRaw response: {raw_response[:300]!r}"
        ) from e

    try:
        return ProcurementAnalysis(**data)
    except ValidationError as e:
        raise AnalysisError(
            f"Response did not match expected schema: {e}\nRaw data: {str(data)[:300]!r}"
        ) from e
