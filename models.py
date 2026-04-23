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
