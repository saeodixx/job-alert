"""공개 페이지(state 브랜치 README.md) 만들기. 사람과 AI 비서가 읽기 쉬운 단순한 목록."""
from datetime import date

from .models import Job
from .rules import ORDER
from .state import KEEP_LISTED_DAYS, State

NAME = {"flutter": "Flutter", "app": "앱 개발", "backend": "백엔드"}


def entry(category: str, job: Job, found: str, new: bool) -> dict:
    return {"key": job.key, "found": found, "new": new, "category": category,
            "title": job.title, "company": job.company, "location": job.location,
            "career": job.career, "employment": job.employment, "deadline": job.deadline,
            "url": job.url}


def _line(e: dict) -> str:
    info = " · ".join(x for x in (e["location"], e["career"], e["employment"],
                                  f"마감 {e['deadline']}" if e["deadline"] else "") if x)
    text = f"[{NAME[e['category']]}] {e['company']} - {e['title']} / {info} / 발견 {e['found']}"
    return f"- {' '.join(text.split())}\n  {e['url']}"


def _section(entries: list[dict], empty: str) -> str:
    """분류별로 묶고, 묶음 안에서는 최신순."""
    if not entries:
        return empty
    parts = []
    for category in ORDER:
        group = sorted((e for e in entries if e["category"] == category),
                       key=lambda e: e["found"], reverse=True)
        parts += [f"### {NAME[category]} {len(group)}건", "\n".join(_line(e) for e in group) or "없습니다."]
    return "\n\n".join(parts)


def render(state: State, today: date) -> str:
    new = [e for e in state.listed if e["new"]]
    old = [e for e in state.listed if not e["new"]]
    parts = ["# 신입 개발 공고 (Flutter · 앱 개발 · 백엔드, 서울·경기·인천)",
             f"확인한 날짜: {today.isoformat()} (한국 시간) · 최근 {KEEP_LISTED_DAYS}일 동안 찾은 공고"]
    if state.warned:
        names = sorted({combo.split("|")[1] for combo in state.warned})
        parts.append(f"⚠️ 검색이 계속 실패하고 있어요: {', '.join(names)}. 빠진 공고가 있을 수 있어요.")
    parts += [f"## 새 공고 {len(new)}건", _section(new, "새 공고가 없습니다."),
              "## 처음부터 있던 공고", "이 도구를 켰을 때 이미 올라와 있던 공고입니다.",
              _section(old, "없습니다.")]
    return "\n\n".join(parts) + "\n"
