"""Alerts should be optional, and should never show the secret token."""
import run_log


def test_no_alert_without_telegram_settings(monkeypatch, capsys):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    run_log.send_alert("test")
    assert "not set up" in capsys.readouterr().out


def test_a_failed_alert_does_not_show_the_token(monkeypatch, capsys):
    def broken(request, timeout):
        raise OSError(f"could not open {request.full_url}")

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "secret-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    monkeypatch.setattr(run_log, "urlopen", broken)
    run_log.send_alert("test")
    output = capsys.readouterr().out
    assert "Alert not sent" in output
    assert "secret-token" not in output
