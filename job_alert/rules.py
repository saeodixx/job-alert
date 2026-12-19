"""어떤 공고를 알릴지 정한다: 지역·경력 거르기, Flutter/백엔드 분류, 중복 제거."""
import re

from .models import Job

REGIONS = ("서울", "경기", "인천")
FLUTTER = re.compile(r"flutter|플러터", re.I)
BACKEND = re.compile(r"백엔드|backend|back-end|서버|server|spring|kotlin|java(?!script)|node", re.I)
OK_CAREER = ("신입", "경력무관")


def classify(job: Job) -> str | None:
    text = " ".join((job.title, *job.tags))
    if FLUTTER.search(text):
        return "flutter"
    if BACKEND.search(text):
        return "backend"
    return None


def passes_filters(job: Job) -> bool:
    if not job.location.startswith(REGIONS):
        return False
    # 경력 표기에 신입·경력무관이 하나라도 있으면 통과. 경력만 요구하면 인턴이어도 제외.
    return any(word in job.career for word in OK_CAREER)


def select(jobs: list[Job]) -> list[tuple[str, Job]]:
    seen: set[str] = set()
    picked: list[tuple[str, Job]] = []
    for job in jobs:
        if job.key in seen:
            continue
        seen.add(job.key)
        category = classify(job)
        if category and passes_filters(job):
            picked.append((category, job))
    return sorted(picked, key=lambda p: p[0] != "flutter")  # 안정 정렬: Flutter 먼저
