from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class AuditStatus(str, Enum):
    APPROVED = "APPROVED"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    REJECTED = "REJECTED"


class AuditRecord(BaseModel):
    case_id: str
    po_number: str
    invoice_number: str
    status: AuditStatus
    confidence_score: float = Field(ge=0.0, le=1.0)
    technical_rationale: str
    financial_alerts: list[str] = Field(default_factory=list)
    deterministic_flags: list[str] = Field(default_factory=list)
