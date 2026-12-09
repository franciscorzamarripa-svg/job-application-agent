"""Offline, rule-based provider: no API key, no network.

Used by the test suite, by CI, and by the demo's "offline mode" so anyone can
try the app without a key. Quality is lower than a real LLM, on purpose.
"""

from __future__ import annotations

import json
import re

from ..skills import find_in_text
from .base import LLMProvider

_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:years|años|yrs)", re.IGNORECASE)


class FakeProvider(LLMProvider):
    name = "fake"

    def complete(self, system: str, user: str, *, json_mode: bool = False) -> str:
        if '"title": "JobRequirements"' in system:
            return json.dumps(self._job(user))
        if '"title": "CandidateProfile"' in system:
            return json.dumps(self._cv(user))
        if '"title": "CoverLetter"' in system:
            return json.dumps(self._letter(user))
        return "{}"

    @staticmethod
    def _job(text: str) -> dict:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        title = lines[0][:120] if lines else "Unknown role"
        low = text.lower()
        split = re.split(r"nice to have|bonus|deseable|plus:", low, maxsplit=1)
        must = find_in_text(split[0])
        nice = [s for s in find_in_text(split[1])] if len(split) > 1 else []
        years = _YEARS.search(text)
        return {
            "title": title,
            "remote": "remote" in low or "remoto" in low,
            "seniority": next(
                (s for s in ("lead", "senior", "junior") if s in low), "mid" if "mid" in low else "unknown"
            ),
            "min_years_experience": int(years.group(1)) if years else None,
            "must_have_skills": [s for s in must if s not in nice],
            "nice_to_have_skills": nice,
        }

    @staticmethod
    def _cv(text: str) -> dict:
        lines = [ln.strip("# ").strip() for ln in text.splitlines() if ln.strip()]
        years = _YEARS.search(text)
        highlights = [
            ln.strip().lstrip("-* ")
            for ln in text.splitlines()
            if ln.strip().startswith(("-", "*")) and re.search(r"\d", ln)
        ]
        return {
            "name": lines[0] if lines else None,
            "years_experience": int(years.group(1)) if years else None,
            "skills": find_in_text(text),
            "highlights": highlights[:5],
        }

    @staticmethod
    def _letter(text: str) -> dict:
        title = re.search(r'"title":\s*"([^"]+)"', text)
        role = title.group(1) if title else "this role"
        body = (
            f"Dear Hiring Team,\n\nI am applying for {role}. My background in automation, "
            "integrations and LLM-based tooling maps directly to the requirements you listed, "
            "and I have shipped production workflows end to end, from scraping and data "
            "pipelines to internal tools used every day.\n\n(Offline mode: connect a free "
            "Gemini or Groq key to get a tailored letter.)\n\nBest regards"
        )
        return {"subject": f"Application: {role}", "body": body, "language": "en"}
