from job_alert.models import Job
from job_alert.notify import Telegram, format_digest, format_job

JOB = Job("saramin", "55855807", "클라이언트(flutter) 개발자 신입 채용", "(주)스쿨버스",
          "서울 강서구", "신입", "계약직", "01/14", ("Flutter",))


def test_format_job_flutter():
    assert format_job("flutter", JOB) == (
        "🟦 [Flutter] (주)스쿨버스 - 클라이언트(flutter) 개발자 신입 채용\n"
        "📍 서울 강서구 · 신입 · 계약직 · 마감 01/14 · 사람인\n"
        "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55855807"
    )


def test_format_job_backend_intern_and_special_chars():
    j = Job("saramin", "9", "서버 개발 <인턴>", "A&B", "경기 안양시", "신입", "인턴직", "상시채용")
    text = format_job("backend", j)
    assert text.startswith("🟩 [백엔드] [인턴] A&B - 서버 개발 <인턴>\n")
    assert "마감 상시채용" in text


def test_format_digest():
    text = format_digest([("flutter", JOB), ("backend", JOB)])
    assert text.startswith("📦 그 밖의 새 공고 2건")
    assert text.count("rec_idx=55855807") == 2


class FakeResp:
    def __init__(self, ok): self.ok = ok; self.status_code = 200 if ok else 400; self.text = ""


class FakeSession:
    def __init__(self, ok=True): self.ok = ok; self.calls = []
    def post(self, url, json, timeout):
        self.calls.append((url, json)); return FakeResp(self.ok)


def test_telegram_send_plain_text():
    s = FakeSession()
    assert Telegram("TOKEN", "123", s).send("A&B <x>") is True
    url, body = s.calls[0]
    assert url == "https://api.telegram.org/botTOKEN/sendMessage"
    assert body == {"chat_id": "123", "text": "A&B <x>", "disable_web_page_preview": True}
    assert "parse_mode" not in body


def test_telegram_send_failure():
    assert Telegram("T", "1", FakeSession(ok=False)).send("x") is False


def test_format_app_label():
    assert format_job("app", JOB).startswith("🟨 [앱 개발]")
