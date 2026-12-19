from job_alert.__main__ import main


def test_missing_secrets_exits_2(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.chdir(tmp_path)  # .env 를 읽지 않도록
    assert main(["--state", str(tmp_path / "s.json")]) == 2
    assert "TELEGRAM_BOT_TOKEN" in capsys.readouterr().err
