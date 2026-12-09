from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def cv_text() -> str:
    return (EXAMPLES / "sample_cv.md").read_text(encoding="utf-8")


@pytest.fixture
def job_text() -> str:
    return (EXAMPLES / "sample_job.txt").read_text(encoding="utf-8")
