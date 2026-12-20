"""어떤 공고를 알릴지 정한다: 지역·경력 거르기, Flutter/앱/백엔드 분류, 중복 제거."""
import re

from .models import Job

REGIONS = ("서울", "경기", "인천")
ORDER = ("flutter", "app", "backend")  # 보여 주는 순서
FLUTTER = re.compile(r"flutter|플러터", re.I)
BACKEND = re.compile(r"백엔드|backend|back-end|서버|server|spring|kotlin|java(?!script)|node", re.I)
# 앱 개발은 제목만 본다. '앱개발' 태그는 웹·서버 공고에도 흔히 달린다.
APP_TITLE = re.compile(
    r"(?<!\(주\))(?<!㈜)앱|모바일(?!\s*웹)|안드로이드|크로스\s*플랫폼|리액트\s*네이티브|react[\s-]?native"
    r"|(?<![a-z])(?:app|android|ios|aos|swift)(?![a-z])", re.I)
# 앱 회사의 서버 개발자, 기기용 시스템(BSP) 개발자는 앱 개발이 아니다.
NOT_APP_TITLE = re.compile(r"백엔드|back-?end|서버|server|(?<![a-z])bsp(?![a-z])", re.I)
# 태그는 회사가 넉넉히 달아 믿기 어렵다. 제목에도 개발직이라는 말이 있어야 한다.
DEV_TITLE = re.compile(
    r"(?<!사업)(?<!사업 )개발|개발자|프로그래머|프로덕트 엔지니어|백엔드|풀스택|소프트웨어|플러터|자바|스프링"
    r"|(?<!business )develop|programmer|back-?end|full[\s-]?stack|software|product engineer"
    r"|flutter|java|spring|kotlin|node\.?js|\bjsp\b|jquery|react|python|php|\.net\b|c#"
    r"|(?:android|안드로이드|ios)\s*(?:앱\s*)?(?:engineer|엔지니어)", re.I)
# 개발 단어가 들어 있어도 개발직이 아닌 제목. 반도체 Back-End 는 후공정 생산직이다.
NON_DEV_TITLE = re.compile(
    r"비개발|teacher|교사|강사"
    r"|back-?end\s*반도체|반도체\s*back-?end", re.I)
NON_DEV_TAG = re.compile(r"생산직|기계조작")
# 사람인에는 신입·경력무관으로 등록됐어도 제목이 경력직이면 뺀다. 신입도 뽑는다고 적혀 있으면 남긴다.
JUNIOR_TITLE = re.compile(r"신입|무관|인턴|주니어|junior|intern(?!ation)", re.I)
SENIOR_TITLE = re.compile(r"경력(?!\s*자?\s*우대)|리더(?!십)|(?<![A-Za-z])PL(?![A-Za-z/])")
OK_CAREER = ("신입", "경력무관")


def is_dev_title(title: str) -> bool:
    return bool(DEV_TITLE.search(title)) and not NON_DEV_TITLE.search(title)


def is_app_title(title: str) -> bool:
    return bool(APP_TITLE.search(title)) and not NOT_APP_TITLE.search(title) and is_dev_title(title)


def is_senior_title(title: str) -> bool:
    return bool(SENIOR_TITLE.search(title)) and not JUNIOR_TITLE.search(title)


def keep_listed(entry: dict) -> bool:
    """이미 적어 둔 공고에도 지금 규칙을 적용한다 (태그는 저장하지 않아 제목만 본다)."""
    title = entry["title"]
    return not is_senior_title(title) and (entry["category"] == "flutter" or is_dev_title(title))


def listed_category(entry: dict) -> str:
    """앱 개발 분류가 생기기 전에 백엔드로 적어 둔 앱 공고를 옮긴다."""
    if entry["category"] == "backend" and is_app_title(entry["title"]):
        return "app"
    return entry["category"]


def classify(job: Job) -> str | None:
    text = " ".join((job.title, *job.tags))
    if is_senior_title(job.title) or NON_DEV_TITLE.search(job.title) or any(NON_DEV_TAG.search(t) for t in job.tags):
        return None
    if FLUTTER.search(text):
        return "flutter"
    if is_app_title(job.title):
        return "app"
    if BACKEND.search(text) and is_dev_title(job.title):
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
    return sorted(picked, key=lambda p: ORDER.index(p[0]))  # 안정 정렬
