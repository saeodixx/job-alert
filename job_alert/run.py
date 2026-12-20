"""한 번 실행: 검색 → 거르기 → 새 공고만 알림 → 상태 갱신."""
import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Callable

from .models import Job
from .notify import format_digest, format_job
from .page import entry
from .rules import keep_listed, listed_category, select
from .state import State, prune

log = logging.getLogger(__name__)

CAREERS = ("new", "any")
CAREER_NAME = {"new": "신입", "any": "경력무관"}
MAX_SINGLE = 10
DIGEST_SIZE = 20  # 텔레그램 한 메시지 4096자 제한 안에 들도록
FAIL_LIMIT = 3
DELAY_SECONDS = 2.5


@dataclass
class FetchResult:
    jobs: list[Job] = field(default_factory=list)
    empty: bool = False  # 사이트가 정상적으로 '검색 결과 없음'을 보여 줬는지


def _combo(keyword: str, career: str) -> str:
    return f"saramin|{keyword}|{career}"


def run(fetch_fn: Callable[[str, str], FetchResult], notifier, state: State, today: date,
        keywords: list[str], sleep=None, found_at: str | None = None) -> State:
    prune(state, today)
    state.listed = [{**e, "category": listed_category(e)} for e in state.listed if keep_listed(e)]
    listed_keys = {e["key"] for e in state.listed}
    stamp = today.isoformat()
    found = found_at or stamp
    candidates: list[Job] = []
    first_seen: list[Job] = []

    for i, (keyword, career) in enumerate((k, c) for k in keywords for c in CAREERS):
        if i and sleep:
            sleep(DELAY_SECONDS)
        combo = _combo(keyword, career)
        label = f"사람인 '{keyword}' ({CAREER_NAME[career]})"
        try:
            result = fetch_fn(keyword, career)
            ok = bool(result.jobs) or result.empty
        except Exception as e:
            log.warning("%s fetch failed: %s", combo, e)
            ok = False

        if not ok:
            state.failures[combo] = state.failures.get(combo, 0) + 1
            if state.failures[combo] >= FAIL_LIMIT and combo not in state.warned:
                if notifier.send(f"⚠️ {label} 검색이 {FAIL_LIMIT}번 연속 실패했어요. "
                                 "사이트가 바뀌었거나 막혔을 수 있어요."):
                    state.warned.add(combo)
            continue

        state.failures.pop(combo, None)
        if combo in state.warned and notifier.send(f"✅ {label} 검색이 다시 정상이에요."):
            state.warned.discard(combo)

        if combo not in state.seeded:  # 처음 보는 조합: 알리지 않고 기록만
            for job in result.jobs:
                if job.key not in listed_keys:
                    first_seen.append(job)
                state.seen.setdefault(job.key, stamp)
            state.seeded.add(combo)
        else:
            candidates.extend(result.jobs)

    state.listed += [entry(c, j, found, new=False) for c, j in select(first_seen)]
    fresh = [(c, j) for c, j in select(candidates) if j.key not in state.seen]
    for category, job in fresh[:MAX_SINGLE]:
        if notifier.send(format_job(category, job)):
            state.seen[job.key] = stamp
            state.listed.append(entry(category, job, found, new=True))
    rest = fresh[MAX_SINGLE:]
    for start in range(0, len(rest), DIGEST_SIZE):
        chunk = rest[start:start + DIGEST_SIZE]
        if notifier.send(format_digest(chunk)):
            for category, job in chunk:
                state.seen[job.key] = stamp
                state.listed.append(entry(category, job, found, new=True))
    return state
