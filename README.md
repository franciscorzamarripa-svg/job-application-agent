# 🧭 Job Application Agent

[![CI](https://github.com/franciscorzamarripa-svg/job-application-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/franciscorzamarripa-svg/job-application-agent/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Cost](https://img.shields.io/badge/running%20cost-%240-brightgreen)

An LLM agent that reads a job posting, extracts its requirements as **schema-validated JSON**,
scores how well a CV matches, and drafts a tailored cover letter.

It runs entirely on **free tiers** (Gemini or Groq), and the model provider is swappable:
Claude, or any OpenAI-compatible endpoint, plugs in with one environment variable.

**Live demo:** [fran-job-agent.streamlit.app](https://fran-job-agent.streamlit.app) (free tier, may take ~1 min to wake up)

<p align="center">
  <img src="docs/result.svg" alt="Result card: match score 81/100, must-haves 6/7, seniority, experience and verdict" width="90%">
</p>

## What it does

1. **Reads** a job posting from a URL or pasted text.
2. **Extracts** title, seniority, years of experience, must-have and nice-to-have skills into a
   Pydantic model. If the LLM returns invalid JSON, the agent re-asks once with the validation errors.
3. **Scores** the match with a deterministic, explainable formula (no LLM, fully unit-tested):
   `70% must-have coverage + 15% nice-to-have coverage + 15% experience fit`.
4. **Writes** a cover letter that uses only facts from the CV and addresses the biggest gap.

## How the score works

The score is plain arithmetic on the two validated JSON objects, so the same inputs always give the
same number and the LLM can't inflate it. Skills are lower-cased and mapped through an alias table
first, so `Postgres` and `PostgreSQL`, or `LLM APIs` and `LLMs`, count as the same skill.

```
score = round( 70 × must-haves covered / must-haves asked
             + 15 × nice-to-haves covered / nice-to-haves asked
             + 15 × min(1, CV years / years asked) )
```

| Rule | Effect |
| --- | --- |
| The posting lists no nice-to-haves (or no must-haves) | That part counts in full |
| Years missing in the posting or the CV | Experience counts half (7.5) |
| The posting yields no skills at all (e.g. a JavaScript-only page) | No score: "n/a" and a warning to paste the text |
| 75 or more / 50 to 74 / under 50 | Apply / apply and address the gaps / probably skip |

Worked example with the sample files in offline mode: 8 of 9 must-haves (70 × 8/9 = 62.2), 3 of 7
nice-to-haves (15 × 3/7 = 6.4) and 6 years against 3 asked (15) give **84**, "Strong match: apply.
Missing: docker."

<p align="center">
  <img src="docs/requirements.svg" alt="Requirements tab: skills you have in green, missing in red, nice-to-haves in blue" width="62%">
</p>

## Architecture

```mermaid
flowchart LR
    A[Job URL or text] --> B[fetch.py<br/>HTML to text + SSRF guard]
    B --> C{{LLM provider}}
    CV[CV .md / .pdf] --> C
    C -->|JobRequirements JSON| V[Pydantic validation<br/>retry on error]
    C -->|CandidateProfile JSON| V
    V --> M[match.py<br/>deterministic score]
    M --> L{{LLM provider}}
    L -->|CoverLetter JSON| O[Streamlit UI / CLI]
    M --> O

    subgraph Providers [Swappable providers, with fallback]
      G[Gemini free tier]
      Q[Groq free tier]
      AN[Claude, optional]
      F[Offline rule-based]
    end
    C -.-> Providers
    L -.-> Providers
```

| Design choice | Why |
| --- | --- |
| One `generate_structured()` for every provider | Validation and retry logic live in one place; adding a provider is ~30 lines. |
| `FallbackProvider` (Gemini → Groq) | Free tiers rate-limit; the agent falls through to the next one instead of failing. |
| Deterministic scoring | The score is reproducible and testable, and the LLM can't inflate it. |
| Offline `FakeProvider` | Tests and CI run with no API key and no cost. |
| Raw `httpx` instead of vendor SDKs | Fewer dependencies, request shapes are visible and tested with `respx`. |

## Quick start

```bash
git clone https://github.com/franciscorzamarripa-svg/job-application-agent
cd job-application-agent
python -m venv .venv && source .venv/bin/activate
pip install -e ".[app,dev]"

cp .env.example .env          # add a free GEMINI_API_KEY and/or GROQ_API_KEY
export $(grep -v '^#' .env | xargs)

# CLI
jobagent --cv examples/sample_cv.md --job-file examples/sample_job.txt --lang en
jobagent --cv examples/sample_cv.md --url https://example.com/some-job --json

# Web UI
streamlit run app.py
```

No key? Add `--provider fake` (or toggle **Offline mode** in the UI) to try the full flow with a
rule-based extractor.

### Free API keys

| Provider | Where | Free tier |
| --- | --- | --- |
| Gemini | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | No credit card; a few requests per minute on Flash |
| Groq | [console.groq.com/keys](https://console.groq.com/keys) | No credit card; daily request cap per model |

Choose the order with `LLM_PROVIDER=gemini,groq`. Free tiers may use your inputs to improve the
provider's products, so don't paste anything confidential.

## Tests and CI

```bash
pytest -q          # 25 tests, no network, no keys
ruff check .
```

GitHub Actions runs lint, tests on Python 3.11 and 3.13, and an end-to-end CLI smoke test with the
offline provider on every push.

## Project layout

```
src/jobagent/
  schemas.py        Pydantic contracts for every LLM output
  providers/        gemini, groq (OpenAI-compatible), anthropic, fake + fallback
  fetch.py          URL to clean text, blocks private addresses
  match.py          deterministic scoring
  pipeline.py       the agent: extract -> score -> write
  cli.py            `jobagent` command
app.py              Streamlit UI
examples/           fictional CV and job posting
```

## Roadmap

- Batch mode: score a spreadsheet of postings and rank them.
- Save results to Supabase (free tier) to track applications.
- Evaluation set: labelled postings to measure extraction accuracy per provider.

## License

MIT
