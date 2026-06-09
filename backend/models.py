"""BRV API Models — Pydantic schemas for request/response validation."""
import re
from pydantic import BaseModel, field_validator
from typing import Optional

class CompanyOut(BaseModel):
    id: int
    domain: str
    name: Optional[str] = None
    website: Optional[str] = None
    country: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = "pending"

class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    website: Optional[str] = None
    country: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class ContactOut(BaseModel):
    id: int
    company_id: int
    type: str
    value: str
    source: Optional[str] = None
    verification_status: Optional[str] = "raw"

class ContactUpdate(BaseModel):
    verification_status: Optional[str] = None

class PersonOut(BaseModel):
    id: int
    company_id: int
    name: str
    title: Optional[str] = None
    linkedin_url: Optional[str] = None
    department: Optional[str] = None
    seniority: Optional[str] = None

class ResearchRequest(BaseModel):
    domain: str
    name: Optional[str] = ""

class WorkflowRunOut(BaseModel):
    id: int
    run_id: str
    domain: str
    stage: str
    status: str
    summary: Optional[str] = None
    error_msg: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None

class CaseCreate(BaseModel):
    domain: str
    company_name: Optional[str] = None
    region: Optional[str] = None
    product_context: Optional[str] = None

class CaseOut(BaseModel):
    id: int
    case_id: str
    domain: str
    company_name: Optional[str] = None
    region: Optional[str] = None
    product_context: Optional[str] = None
    status: str = "open"

class EntityCandidateCreate(BaseModel):
    entity_type: str
    display_name: str
    normalized_key: Optional[str] = None
    source_type: str = "AUTOMATED"
    status: str = "candidate"
    confidence: float = 0
    source_url: Optional[str] = None
    snippet: Optional[str] = None

class EntityCandidateOut(BaseModel):
    id: int
    case_id: str
    candidate_id: str
    entity_type: str
    display_name: str
    normalized_key: Optional[str] = None
    source_type: str = "AUTOMATED"
    status: str = "candidate"
    confidence: float = 0

class EvidenceCreate(BaseModel):
    candidate_id: Optional[str] = None
    tool_name: str
    evidence_type: str
    source_url: Optional[str] = None
    snippet: Optional[str] = None
    signal: Optional[str] = None
    polarity: str = "supporting"
    confidence_delta: float = 0

class EvidenceOut(BaseModel):
    id: int
    case_id: str
    candidate_id: Optional[str] = None
    tool_name: str
    evidence_type: str
    source_url: Optional[str] = None
    snippet: Optional[str] = None
    signal: Optional[str] = None
    polarity: str = "supporting"
    confidence_delta: float = 0
    captured_at: str

class LinkedinImportCreate(BaseModel):
    profile_url: str
    name: str
    title: Optional[str] = None
    snippet: Optional[str] = None

    @field_validator("profile_url")
    @classmethod
    def validate_public_profile_url(cls, value: str) -> str:
        if not re.match(r"^https?://([a-z]{2,3}\.)?linkedin\.com/in/[^/?#]+/?$", value):
            raise ValueError("Only public LinkedIn /in/ profile URLs are accepted")
        return value

class CandidateStatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        allowed = {"guessed", "candidate", "checked", "supported", "high_confidence", "rejected", "manual_review"}
        if value not in allowed:
            raise ValueError("Invalid candidate status")
        return value
