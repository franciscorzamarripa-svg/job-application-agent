import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402


def test_app_runs_offline():
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.run()
    at.radio[0].set_value("Offline (rule-based)").run()
    at.button[0].click().run()
    assert not at.exception
    assert at.metric[0].value.endswith("/100")
