"""Skill normalisation so 'Postgres', 'PostgreSQL' and 'postgresql' count as one."""

from __future__ import annotations

import re

ALIASES: dict[str, str] = {
    "postgres": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "node": "node.js",
    "nodejs": "node.js",
    "gcp": "google cloud",
    "llms": "llm",
    "llm apis": "llm",
    "llm api": "llm",
    "openai api": "llm",
    "large language models": "llm",
    "genai": "generative ai",
    "gen ai": "generative ai",
    "ms power automate": "power automate",
    "microsoft power automate": "power automate",
    "google apps script": "apps script",
    "web scraping": "scraping",
    "rest apis": "rest api",
    "apis": "rest api",
    "github actions": "ci/cd",
    "ci": "ci/cd",
    "rpa": "automation",
    "n8n.io": "n8n",
}

# Known vocabulary, used by the offline FakeProvider and for word-boundary matching.
VOCABULARY: list[str] = [
    "python",
    "javascript",
    "typescript",
    "sql",
    "postgresql",
    "supabase",
    "node.js",
    "react",
    "next.js",
    "fastapi",
    "django",
    "flask",
    "streamlit",
    "docker",
    "kubernetes",
    "aws",
    "azure",
    "google cloud",
    "llm",
    "generative ai",
    "rag",
    "prompt engineering",
    "langchain",
    "openai",
    "gemini",
    "claude",
    "vector databases",
    "power automate",
    "power apps",
    "copilot studio",
    "vba",
    "excel",
    "apps script",
    "zapier",
    "make",
    "n8n",
    "scraping",
    "selenium",
    "playwright",
    "rest api",
    "graphql",
    "ci/cd",
    "git",
    "automation",
    "airflow",
    "pandas",
    "machine learning",
    "english",
    "spanish",
]


def normalize(skill: str) -> str:
    s = re.sub(r"\s+", " ", skill.strip().lower())
    return ALIASES.get(s, s)


def find_in_text(text: str, vocabulary: list[str] | None = None) -> list[str]:
    """Return vocabulary terms (and aliases) that appear in ``text``."""
    haystack = text.lower()
    terms = set(vocabulary or VOCABULARY) | set(ALIASES)
    found: set[str] = set()
    for term in terms:
        if re.search(rf"(?<![\w.]){re.escape(term)}(?![\w])", haystack):
            found.add(normalize(term))
    return sorted(found)
