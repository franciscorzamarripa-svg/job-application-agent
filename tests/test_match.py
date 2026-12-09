from jobagent.match import score_match
from jobagent.schemas import CandidateProfile, JobRequirements


def job(**kw):
    base = {"title": "Eng", "must_have_skills": ["Python", "SQL"], "nice_to_have_skills": ["n8n"]}
    base.update(kw)
    return JobRequirements(**base)


def test_perfect_match_scores_100():
    cv = CandidateProfile(skills=["python", "sql", "n8n"], years_experience=5)
    m = score_match(job(min_years_experience=3), cv)
    assert m.score == 100
    assert m.missing_must_have == []
    assert m.experience_ok is True


def test_missing_must_have_is_reported_and_lowers_score():
    cv = CandidateProfile(skills=["Python"], years_experience=5)
    m = score_match(job(min_years_experience=3), cv)
    assert m.missing_must_have == ["SQL"]
    assert m.score == 35 + 0 + 15
    assert "SQL" in m.summary


def test_aliases_are_normalised():
    cv = CandidateProfile(skills=["Postgres"])
    m = score_match(job(must_have_skills=["PostgreSQL"], nice_to_have_skills=[]), cv)
    assert m.matched_must_have == ["PostgreSQL"]


def test_unknown_experience_is_neutral():
    cv = CandidateProfile(skills=["python", "sql", "n8n"])
    m = score_match(job(), cv)
    assert m.experience_ok is None
    assert m.score == 92  # 70 + 15 + 7.5, banker's rounding


def test_duplicate_skills_are_removed():
    j = job(must_have_skills=["Python", "python ", "SQL"])
    assert j.must_have_skills == ["Python", "SQL"]


def test_llm_api_alias():
    cv = CandidateProfile(skills=["LLM"])
    m = score_match(job(must_have_skills=["LLM APIs"], nice_to_have_skills=[]), cv)
    assert m.missing_must_have == []


def test_empty_requirements_are_not_a_strong_match():
    job = JobRequirements(title="Something", must_have_skills=[], nice_to_have_skills=[])
    cv = CandidateProfile(name="A", skills=["python"], years_experience=5)
    m = score_match(job, cv)
    assert m.reliable is False
    assert m.score == 0
    assert "Not enough data" in m.summary
