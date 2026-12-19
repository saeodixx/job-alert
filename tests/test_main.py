import pytest

from job_alert import __main__ as m


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.setattr(m, "load_dotenv", lambda: None)
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    monkeypatch.setattr(m.saramin, "fetch", lambda *a: "<html></html>")
    monkeypatch.setattr(m.saramin, "is_empty_result", lambda html: True)
    return tmp_path


def test_works_without_telegram_and_writes_page(env):
    page = env / "out" / "page.md"
    assert m.main(["--state", str(env / "s.json"), "--page", str(page)]) == 0
    assert "새 공고가 없습니다" in page.read_text(encoding="utf-8")


def test_only_one_telegram_value_is_an_error(env, monkeypatch, capsys):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "x")
    assert m.main(["--state", str(env / "s.json")]) == 2
    assert "TELEGRAM_CHAT_ID" in capsys.readouterr().err


def test_dry_run_writes_nothing(env):
    page = env / "page.md"
    assert m.main(["--dry-run", "--state", str(env / "s.json"), "--page", str(page)]) == 0
    assert not page.exists() and not (env / "s.json").exists()
