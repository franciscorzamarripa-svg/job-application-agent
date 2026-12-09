"""Typed contracts for everything the LLM returns.

Every LLM response is parsed into one of these models. If the JSON does not
match, the pipeline retries once with the validation error, then fails loudly.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class Seniority(StrEnum):
    junior = "junior"
    mid = "mid"
    senior = "senior"
    lead = "lead"
    unknown = "unknown"


def _clean_skills(values: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for v in values:
        v = v.strip()
        if v and v.lower() not in seen:
            seen[v.lower()] = v
    return list(seen.values())


class JobRequirements(BaseModel):
    """What a job posting asks for."""

    title: str = Field(description="Job title as written in the posting")
    company: str | None = Field(default=None, description="Company name, if stated")
    location: str | None = Field(default=None, description="Location or 'Remote'")
    remote: bool | None = Field(default=None, description="True if fully remote")
    seniority: Seniority = Field(default=Seniority.unknown)
    min_years_experience: int | None = Field(default=None, ge=0, le=40)
    must_have_skills: list[str] = Field(
        default_factory=list, description="Hard requirements (tools, languages, platforms)"
    )
    nice_to_have_skills: list[str] = Field(default_factory=list, description="Optional / bonus skills")
    responsibilities: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list, description="Spoken languages required")
    salary: str | None = Field(default=None, description="Salary range as written, if any")

    _clean = field_validator("must_have_skills", "nice_to_have_skills")(
        classmethod(lambda cls, v: _clean_skills(v))
    )


class CandidateProfile(BaseModel):
    """What a CV says the candidate can do."""

    name: str | None = None
    headline: str | None = None
    years_experience: int | None = Field(default=None, ge=0, le=60)
    skills: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list, description="Concrete, quantified achievements")

    _clean = field_validator("skills")(classmethod(lambda cls, v: _clean_skills(v)))


class MatchResult(BaseModel):
    """Deterministic score (0-100) plus the evidence behind it."""

    score: int = Field(ge=0, le=100)
    matched_must_have: list[str]
    missing_must_have: list[str]
    matched_nice_to_have: list[str]
    experience_ok: bool | None
    summary: str
    reliable: bool = True  # False when the posting yielded no skills to compare


class CoverLetter(BaseModel):
    subject: str
    body: str = Field(min_length=200)
    language: str = Field(description="ISO code, e.g. 'en' or 'es'")
