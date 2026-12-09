"""Command line entry point: `jobagent --cv cv.md --url https://...`"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .fetch import FetchError
from .pipeline import run
from .providers import ProviderError, get_provider


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="jobagent", description=__doc__)
    p.add_argument("--cv", required=True, type=Path, help="CV as .md or .txt")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--url", help="Job posting URL")
    src.add_argument("--job-file", type=Path, help="Job posting as a text file")
    p.add_argument("--lang", default="en", help="Cover letter language (en, es, ...)")
    p.add_argument("--provider", help="e.g. gemini, groq, anthropic, fake or 'gemini,groq'")
    p.add_argument("--no-letter", action="store_true", help="Skip the cover letter")
    p.add_argument("--json", action="store_true", help="Print raw JSON")
    a = p.parse_args(argv)

    try:
        draft = run(
            cv_text=a.cv.read_text(encoding="utf-8"),
            job_text=a.job_file.read_text(encoding="utf-8") if a.job_file else None,
            job_url=a.url,
            language=a.lang,
            provider=get_provider(a.provider),
            write_letter=not a.no_letter,
        )
    except (FetchError, ProviderError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if a.json:
        out = {
            "job": draft.job.model_dump(mode="json"),
            "match": draft.match.model_dump(mode="json"),
            "cover_letter": draft.cover_letter.model_dump(mode="json") if draft.cover_letter else None,
        }
        json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
        print()
        return 0

    j, m = draft.job, draft.match
    print(f"\n{j.title}" + (f" @ {j.company}" if j.company else ""))
    print(f"Match score: {m.score}/100  {m.summary}")
    print(f"  matched: {', '.join(m.matched_must_have) or '-'}")
    print(f"  missing: {', '.join(m.missing_must_have) or '-'}")
    if draft.cover_letter:
        print(f"\nSubject: {draft.cover_letter.subject}\n\n{draft.cover_letter.body}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
