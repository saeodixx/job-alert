from datetime import date

import pytest

from job_alert.models import Job
from job_alert.run import FetchResult, run
from job_alert.state import State

TODAY = date(2026, 12, 19)
KW = ["Flutter"]
COMBOS = {"saramin|Flutter|new", "saramin|Flutter|any"}


def job(id, title="Flutter 앱 개발"):
    return Job("saramin", str(id), title, "회사", "서울 강남구", "신입", "정규직", "01/01")


class Notifier:
    def __init__(self, fail_ids=()):
        self.sent = []
        self.fail_ids = set(fail_ids)

    def send(self, text):
        if any(f"rec_idx={i}\n" in text + "\n" for i in self.fail_ids):
            return False
        self.sent.append(text)
        return True


def fetcher(new=(), any_=(), error=None, empty=False):
    def fetch(keyword, career):
        if error:
            raise error
        jobs = list(new if career == "new" else any_)
        return FetchResult(jobs=jobs, empty=empty and not jobs)
    return fetch


def go(fetch, state, notifier=None):
    n = notifier or Notifier()
    run(fetch, n, state, TODAY, KW, sleep=lambda s: None)
    return n


def test_first_run_seeds_without_alerts():
    s = State()
    n = go(fetcher(new=[job(1), job(2)], empty=True), s)
    assert n.sent == []
    assert set(s.seen) == {"saramin:1", "saramin:2"}
    assert s.seeded == COMBOS


def test_new_jobs_alert_flutter_first():
    s = State(seeded=set(COMBOS))
    n = go(fetcher(new=[job(1, "백엔드 개발"), job(2, "Flutter 개발")]), s)
    assert len(n.sent) == 2
    assert n.sent[0].startswith("🟦") and n.sent[1].startswith("🟩")
    assert {"saramin:1", "saramin:2"} <= set(s.seen)


def test_already_seen_not_sent_again():
    s = State(seeded=set(COMBOS), seen={"saramin:1": "2026-12-18"})
    assert go(fetcher(new=[job(1)]), s).sent == []


def test_overflow_digest():
    s = State(seeded=set(COMBOS))
    n = go(fetcher(new=[job(i) for i in range(13)]), s)
    assert len(n.sent) == 11
    assert n.sent[-1].startswith("📦 그 밖의 새 공고 3건")
    assert len(s.seen) == 13


def test_failed_send_not_marked_seen():
    s = State(seeded=set(COMBOS))
    go(fetcher(new=[job(1), job(2)]), s, Notifier(fail_ids={"1"}))
    assert "saramin:1" not in s.seen and "saramin:2" in s.seen


def test_same_job_from_two_combos_sent_once():
    s = State(seeded=set(COMBOS))
    assert len(go(fetcher(new=[job(1)], any_=[job(1)]), s).sent) == 1


def test_new_combo_seeds_while_old_combo_alerts():
    s = State(seeded={"saramin|Flutter|new"})
    n = go(fetcher(new=[job(1)], any_=[job(2)]), s)
    assert len(n.sent) == 1 and "rec_idx=1" in n.sent[0]
    assert "saramin:2" in s.seen


def test_three_failures_warn_once_then_recover():
    s = State(seeded=set(COMBOS))
    bad = fetcher(error=RuntimeError("boom"))
    for _ in range(2):
        assert go(bad, s).sent == []
    n = go(bad, s)
    assert len(n.sent) == 2 and all(t.startswith("⚠️") for t in n.sent)  # 조합 2개
    assert go(bad, s).sent == []  # 4번째는 다시 경고하지 않음
    n = go(fetcher(new=[]), s)  # 0개 + 정상 결과없음 아님 → 여전히 실패
    assert n.sent == []
    n = go(fetcher(new=[], empty=True), s)  # 정상적인 '결과 없음' 은 성공
    assert len(n.sent) == 2 and all(t.startswith("✅") for t in n.sent)
    assert s.failures == {} and s.warned == set()


def test_failed_combo_is_not_seeded():
    s = State()
    go(fetcher(error=RuntimeError("x")), s)
    assert s.seeded == set()


def test_prunes_old_seen():
    s = State(seeded=set(COMBOS), seen={"saramin:old": "2026-01-01"})
    go(fetcher(new=[]), s)
    assert "saramin:old" not in s.seen


def test_large_overflow_split_into_chunks():
    s = State(seeded=set(COMBOS))
    n = go(fetcher(new=[job(i) for i in range(55)]), s)
    digests = [t for t in n.sent if t.startswith("📦")]
    assert len(n.sent) == 10 + 3 and len(digests) == 3  # 45건 → 20+20+5
    assert all(len(t) < 4000 for t in n.sent)
    assert len(s.seen) == 55


def test_already_listed_non_dev_jobs_are_removed():
    base = {"new": True, "found": "2026-12-19 10:00"}
    state = State(listed=[
        {**base, "key": "a", "category": "backend", "title": "일반직 신입사원 채용"},
        {**base, "key": "b", "category": "backend", "title": "백엔드 개발자"},
        {**base, "key": "c", "category": "flutter", "title": "각 분야 채용"}])
    run(lambda k, c: FetchResult(empty=True), None, state, date(2026, 12, 20), ["Flutter"])
    assert [e["key"] for e in state.listed] == ["b", "c"]


def test_already_listed_app_jobs_move_to_app_group():
    base = {"new": True, "found": "2026-12-19 10:00"}
    state = State(listed=[
        {**base, "key": "a", "category": "backend", "title": "안드로이드 앱 개발자"},
        {**base, "key": "b", "category": "backend", "title": "앱 서버 개발자"},
        {**base, "key": "c", "category": "flutter", "title": "모바일 앱 개발자"}])
    run(lambda k, c: FetchResult(empty=True), None, state, date(2026, 12, 20), ["Flutter"])
    assert [e["category"] for e in state.listed] == ["app", "backend", "flutter"]


def test_new_keyword_lists_jobs_seen_before_but_never_listed():
    # 예전 검색에서 '해당 없음'이라 기록만 된 앱 공고도 새 검색어를 켜면 목록에 나온다
    s = State(seen={"saramin:1": "2026-12-19", "saramin:2": "2026-12-19"},
              listed=[{"key": "saramin:2", "found": "2026-12-19 10:00", "new": True,
                       "category": "app", "title": "앱 개발자"}])
    n = go(fetcher(new=[job(1, "iOS 개발자"), job(2, "앱 개발자")], empty=True), s)
    assert n.sent == []
    assert [(e["key"], e["new"]) for e in s.listed] == [("saramin:2", True), ("saramin:1", False)]
