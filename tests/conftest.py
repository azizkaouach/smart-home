import pytest


@pytest.fixture(autouse=True)
def own_feedback_file(tmp_path, monkeypatch):
    """The tests must not write into the real feedback file."""
    monkeypatch.setattr("app.FEEDBACK_FILE", tmp_path / "feedback.jsonl")
