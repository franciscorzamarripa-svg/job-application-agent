"""The agent: posting -> requirements -> match score -> cover letter."""

from __future__ import annotations

from dataclasses import dataclass

from .fetch import fetch_job_text
from .match import score_match
from .providers import LLMProvider, get_provider
from .schemas import CandidateProfile, CoverLetter, JobRequirements, MatchResult

EXTRACT_JOB = (
    "You are a recruiting analyst. Extract the requirements of the job posting. "
    "Separate hard requirements from nice-to-haves. Use short canonical skill names "
    "(e.g. 'Python', 'PostgreSQL', 'Power Automate'). Do not invent anything that is not in the text."
)
EXTRACT_CV = (
    "You read CVs. Extract the candidate profile. List concrete tools and technologies as skills. "
    "Highlights must be real, quantified achievements copied from the CV. Do not invent anything."
)
WRITE_LETTER = (
    "You write concise, specific cover letters (180-280 words). Use only facts from the candidate "
    "profile; never invent experience. Open with why this role, map 2-3 highlights to the "
    "must-have requirements, acknowledge at most one gap honestly, close with a call to action. "
    "No clichés. Write in the language given."
)


@dataclass
class ApplicationDraft:
    job: JobRequirements
    candidate: CandidateProfile
    match: MatchResult
    cover_letter: CoverLetter | None


def run(
    cv_text: str,
    job_text: str | None = None,
    job_url: str | None = None,
    language: str = "en",
    provider: LLMProvider | None = None,
    write_letter: bool = True,
) -> ApplicationDraft:
    if not job_text and not job_url:
        raise ValueError("Provide job_text or job_url")
    llm = provider or get_provider()
    if not job_text:
        job_text = fetch_job_text(job_url)  # type: ignore[arg-type]

    job = llm.generate_structured(EXTRACT_JOB, job_text, JobRequirements)
    candidate = llm.generate_structured(EXTRACT_CV, cv_text, CandidateProfile)
    match = score_match(job, candidate)

    letter = None
    if write_letter:
        context = (
            f"Language: {language}\n\nJob requirements:\n{job.model_dump_json(indent=2)}\n\n"
            f"Candidate profile:\n{candidate.model_dump_json(indent=2)}\n\n"
            f"Match analysis:\n{match.model_dump_json(indent=2)}"
        )
        letter = llm.generate_structured(WRITE_LETTER, context, CoverLetter)

    return ApplicationDraft(job=job, candidate=candidate, match=match, cover_letter=letter)
