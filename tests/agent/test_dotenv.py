import os

from course_waitlist.agent.chat import load_dotenv


def test_load_dotenv_sets_missing_but_never_overrides(tmp_path, monkeypatch):
    monkeypatch.delenv("DOTENV_A", raising=False)
    monkeypatch.setenv("DOTENV_B", "from-env")
    f = tmp_path / ".env"
    f.write_text('# comment\nDOTENV_A="quoted"\nexport DOTENV_C=3\nDOTENV_B=from-file\nbad line\n', encoding="utf-8")
    assert load_dotenv(f) is True
    assert os.environ["DOTENV_A"] == "quoted"
    assert os.environ["DOTENV_B"] == "from-env"
    monkeypatch.delenv("DOTENV_C", raising=False)


def test_load_dotenv_missing_file(tmp_path):
    assert load_dotenv(tmp_path / ".env") is False
