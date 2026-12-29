"""
HealthCore Central API — Pydantic schemas.

Data models aligned with the business entities described in CONTEXT.md.
All field values are sourced from the company briefing.
"""

from datetime import date, time
from enum import Enum
from pydantic import BaseModel, Field


# ── Enums ──

class Country(str, Enum):
    US = "US"
    GB = "GB"


class ServiceType(str, Enum):
    PRIMARY_CARE = "primary_care"
    SPECIALIST = "specialist"
    CHRONIC_DISEASE = "chronic_disease"
    PREVENTIVE = "preventive"
    WOMENS_HEALTH = "womens_health"
    MENTAL_HEALTH = "mental_health"
    PAEDIATRIC = "paediatric"


class DepartmentId(str, Enum):
    CLINICAL_OPS = "clinical-operations"
    PATIENT_ACCESS = "patient-access"
    REVENUE_CYCLE = "revenue-cycle"
    COMPLIANCE = "compliance"
    PEOPLE = "people"
    TECHNOLOGY = "technology"
    EXECUTIVE = "executive"


# ── Clinic ──

class ClinicLocation(BaseModel):
    """A HealthCore outpatient clinic location."""

    id: str = Field(description="Unique clinic identifier")
    name: str = Field(description="Clinic name")
    address: str = Field(description="Street address")
    city: str = Field(description="City")
    state: str | None = Field(None, description="State (US) or region")
    country: Country = Field(description="Country code")
    phone: str = Field(description="Phone number")
    opening_hours: str = Field(description="Opening hours string")
    services: list[ServiceType] = Field(default_factory=lambda: ["primary_care"], description="Services offered")


# ── Department ──

class DepartmentHead(BaseModel):
    name: str = Field(description="Department head name")
    title: str = Field(description="Job title")


class Department(BaseModel):
    id: DepartmentId = Field(description="Department identifier")
    name: str = Field(description="Department display name")
    head: DepartmentHead = Field(description="Department head")
    headcount: int | None = Field(None, description="Number of staff")
    kpis: dict[str, str] = Field(default_factory=dict, description="Key metrics as key-value pairs")
    description: str = Field(description="Brief description of the department's challenges")


# ── Health check ──

class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.2.0"
    service: str = "HealthCore Central API"


# ── Incident Analysis ──

class RuleCounts(BaseModel):
    """Counts per validation rule for incident CSV analysis."""

    invalid_or_missing_clinic_id: int = 0
    country_clinic_mismatch: int = 0
    invalid_or_missing_category: int = 0
    empty_description: int = 0
    missing_patient_id: int = 0
    closed_case_no_score: int = 0
    satisfaction_score_out_of_range: int = 0


class SatisfactionDistribution(BaseModel):
    """Distribution of satisfaction scores 1–5."""

    score_1: int = 0
    score_2: int = 0
    score_3: int = 0
    score_4: int = 0
    score_5: int = 0


class IncidentAnalysisResponse(BaseModel):
    """Structured response from the POST /api/incidents/analyze endpoint."""

    filename: str = ""
    total_records: int = 0
    valid_records: int = 0
    invalid_records: int = 0
    rule_counts: RuleCounts = Field(default_factory=RuleCounts)
    category_counts: dict[str, int] = Field(default_factory=dict)
    status_counts: dict[str, int] = Field(default_factory=dict)
    country_counts: dict[str, int] = Field(default_factory=dict)
    scored_cases: int = 0
    average_satisfaction: float = 0.0
    satisfaction_distribution: SatisfactionDistribution = Field(default_factory=SatisfactionDistribution)