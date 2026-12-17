from typing import Literal, Optional
from pydantic import BaseModel, Field

Tier = Literal["CHAUD", "TIEDE", "FROID"]
LeadStatus = Literal["NEW", "PENDING_APPROVAL", "SCHEDULED", "CANCELLED", "NO_CALLBACK", "ERROR"]


class LeadInput(BaseModel):
    lead_id: str = Field(min_length=1, max_length=64)
    full_name: str = Field(min_length=1, max_length=120)
    company: str = Field(default="", max_length=120)
    language: Literal["fr", "ar", "de"] = "fr"
    notes: str = Field(min_length=1, max_length=2000)


class QualificationResult(BaseModel):
    tier: Tier
    interest: str = Field(min_length=1, max_length=300)
    budget: str = Field(min_length=1, max_length=300)
    timing: str = Field(min_length=1, max_length=300)
    reason: str = Field(min_length=1, max_length=500)
    model_used: str = Field(default="unknown", max_length=100)
    suggested_callback: Optional[str] = None