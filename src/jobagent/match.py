"""Deterministic, explainable match score. No LLM involved, so it is testable.

score = 70% must-have coverage + 15% nice-to-have coverage + 15% experience fit
"""

from __future__ import annotations

from .schemas import CandidateProfile, JobRequirements, MatchResult
from .skills import normalize

W_MUST, W_NICE, W_EXP = 70, 15, 15


def _split(required: list[str], have: set[str]) -> tuple[list[str], list[str]]:
    hit, miss = [], []
    for skill in required:
        (hit if normalize(skill) in have else miss).append(skill)
    return hit, miss


def score_match(job: JobRequirements, cv: CandidateProfile) -> MatchResult:
    have = {normalize(s) for s in cv.skills}

    if not job.must_have_skills and not job.nice_to_have_skills:
        return MatchResult(
            score=0,
            matched_must_have=[],
            missing_must_have=[],
            matched_nice_to_have=[],
            experience_ok=None,
            summary=(
                "Not enough data: no skills were found in the posting. The page may "
                "need JavaScript or a login. Paste the posting text instead."
            ),
            reliable=False,
        )

    must_hit, must_miss = _split(job.must_have_skills, have)
    nice_hit, _ = _split(job.nice_to_have_skills, have)

    must_ratio = len(must_hit) / len(job.must_have_skills) if job.must_have_skills else 1.0
    nice_ratio = len(nice_hit) / len(job.nice_to_have_skills) if job.nice_to_have_skills else 1.0

    if job.min_years_experience is None or cv.years_experience is None:
        exp_ok, exp_ratio = None, 0.5
    else:
        exp_ok = cv.years_experience >= job.min_years_experience
        exp_ratio = min(1.0, cv.years_experience / max(job.min_years_experience, 1))

    score = round(W_MUST * must_ratio + W_NICE * nice_ratio + W_EXP * exp_ratio)

    if score >= 75:
        verdict = "Strong match: apply."
    elif score >= 50:
        verdict = "Partial match: apply and address the gaps in the cover letter."
    else:
        verdict = "Weak match: probably skip."
    gaps = f" Missing: {', '.join(must_miss)}." if must_miss else ""

    return MatchResult(
        score=score,
        matched_must_have=must_hit,
        missing_must_have=must_miss,
        matched_nice_to_have=nice_hit,
        experience_ok=exp_ok,
        summary=verdict + gaps,
    )
