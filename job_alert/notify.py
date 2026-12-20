"""텔레그램 메시지 만들기와 보내기. HTML 해석 없이 일반 텍스트로 보낸다."""
import logging

from .models import Job

log = logging.getLogger(__name__)
LABEL = {"flutter": "🟦 [Flutter]", "app": "🟨 [앱 개발]", "backend": "🟩 [백엔드]"}
SITE_NAME = {"saramin": "사람인"}


def format_job(category: str, job: Job) -> str:
    intern = "[인턴] " if job.is_intern else ""
    info = " · ".join(x for x in (job.location, job.career, job.employment,
                                  f"마감 {job.deadline}" if job.deadline else "",
                                  SITE_NAME.get(job.site, job.site)) if x)
    return f"{LABEL[category]} {intern}{job.company} - {job.title}\n📍 {info}\n{job.url}"


def format_digest(items: list[tuple[str, Job]]) -> str:
    lines = [f"📦 그 밖의 새 공고 {len(items)}건"]
    for category, job in items:
        lines.append(f"{LABEL[category].split()[0]} {job.company} - {job.title}\n{job.url}")
    return "\n\n".join(lines)


class Telegram:
    def __init__(self, token: str, chat_id: str, session):
        self._url = f"https://api.telegram.org/bot{token}/sendMessage"
        self._chat_id = chat_id
        self._session = session

    def send(self, text: str) -> bool:
        body = {"chat_id": self._chat_id, "text": text[:4000], "disable_web_page_preview": True}
        try:
            r = self._session.post(self._url, json=body, timeout=30)
        except Exception as e:  # 네트워크 오류. 토큰이 든 URL은 로그에 남기지 않는다.
            log.warning("telegram send failed: %s", type(e).__name__)
            return False
        if not r.ok:
            log.warning("telegram send failed: HTTP %s", r.status_code)
        return bool(r.ok)


class SilentNotifier:
    """텔레그램을 쓰지 않을 때: 공개 페이지에만 적는다."""

    def send(self, text: str) -> bool:
        return True


class ConsoleNotifier:
    """--dry-run 용: 보내지 않고 화면에 찍는다."""

    def send(self, text: str) -> bool:
        print(text, end="\n\n")
        return True
