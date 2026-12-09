import pytest

from jobagent import run
from jobagent.cli import main
from jobagent.fetch import FetchError, fetch_job_text, html_to_text
from jobagent.providers.fake import FakeProvider


def test_end_to_end_offline(cv_text, job_text):
    draft = run(cv_text=cv_text, job_text=job_text, provider=FakeProvider())
    assert draft.job.title.startswith("AI Automation Engineer")
    assert draft.job.min_years_experience == 3
    assert "python" in draft.job.must_have_skills
    assert "docker" in draft.match.missing_must_have
    assert 50 <= draft.match.score <= 100
    assert draft.cover_letter and len(draft.cover_letter.body) >= 200


def test_requires_some_job_input(cv_text):
    with pytest.raises(ValueError):
        run(cv_text=cv_text, provider=FakeProvider())


def test_cli_json(capsys, tmp_path):
    from pathlib import Path

    ex = Path(__file__).resolve().parent.parent / "examples"
    code = main(
        [
            "--cv",
            str(ex / "sample_cv.md"),
            "--job-file",
            str(ex / "sample_job.txt"),
            "--provider",
            "fake",
            "--json",
        ]
    )
    assert code == 0
    assert '"score"' in capsys.readouterr().out


def test_html_to_text_drops_scripts():
    assert html_to_text("<html><script>x()</script><p>Hello</p></html>") == "Hello"


@pytest.mark.parametrize("url", ["http://127.0.0.1/admin", "file:///etc/passwd", "http://localhost:8501"])
def test_fetch_refuses_local_urls(url):
    with pytest.raises(FetchError):
        fetch_job_text(url)


def test_cli_reports_fetch_errors_without_traceback(capsys):
    from pathlib import Path

    ex = Path(__file__).resolve().parent.parent / "examples"
    code = main(["--cv", str(ex / "sample_cv.md"), "--url", "http://127.0.0.1/x", "--provider", "fake"])
    assert code == 1
    assert "error:" in capsys.readouterr().err
