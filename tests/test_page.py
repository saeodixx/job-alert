from datetime import date

from job_alert.models import Job
from job_alert.page import render
from job_alert.run import FetchResult, run
from job_alert.state import State, load_state, prune, save_state

TODAY = date(2026, 12, 19)
COMBOS = {"saramin|Flutter|new", "saramin|Flutter|any"}


def job(id, title="Flutter 앱 개발"):
    return Job("saramin", str(id), title, "회사", "서울 강남구", "신입", "정규직", "01/01")


class Notifier:
    def __init__(self, ok=True):
        self.ok = ok

    def send(self, text):
        return self.ok


def go(state, jobs, ok=True, found_at="2026-12-19 14:30"):
    run(lambda k, c: FetchResult(jobs=jobs, empty=not jobs), Notifier(ok), state, TODAY,
        ["Flutter"], found_at=found_at)


def test_new_job_is_listed_with_found_time():
    s = State(seeded=set(COMBOS))
    go(s, [job(1)])
    text = render(s, TODAY)
    new, old = text.split("## 처음부터 있던 공고")
    assert "새 공고 1건" in new
    assert "2026-12-19 14:30" in new and "회사 - Flutter 앱 개발" in new
    assert "rec_idx=1" in new and "서울 강남구" in new
    assert "rec_idx=1" not in old


def test_first_run_jobs_go_to_the_old_section():
    s = State()
    go(s, [job(1)])
    new, old = render(s, TODAY).split("## 처음부터 있던 공고")
    assert "새 공고가 없습니다" in new and "rec_idx=1" not in new
    assert "rec_idx=1" in old


def test_same_job_is_listed_once():
    s = State(seeded=set(COMBOS))
    go(s, [job(1)])
    go(s, [job(1)], found_at="2026-12-19 15:00")
    assert render(s, TODAY).count("rec_idx=1") == 1


def test_unsent_job_is_not_listed_until_retried():
    s = State(seeded=set(COMBOS))
    go(s, [job(1)], ok=False)
    assert s.listed == []
    go(s, [job(1)])
    assert len(s.listed) == 1


def test_newest_first():
    s = State(seeded=set(COMBOS))
    go(s, [job(1)], found_at="2026-12-19 09:00")
    go(s, [job(2)], found_at="2026-12-19 18:00")
    text = render(s, TODAY)
    assert text.index("rec_idx=2") < text.index("rec_idx=1")


def test_more_than_ten_new_jobs_are_all_listed():
    s = State(seeded=set(COMBOS))
    go(s, [job(i) for i in range(1, 36)])
    assert "새 공고 35건" in render(s, TODAY)


def test_listed_jobs_drop_after_seven_days_but_stay_seen():
    s = State(seeded=set(COMBOS))
    go(s, [job(1)], found_at="2026-12-19 09:00")
    prune(s, date(2026, 12, 26))
    assert len(s.listed) == 1
    prune(s, date(2026, 12, 27))
    assert s.listed == [] and "saramin:1" in s.seen


def test_search_failure_is_shown():
    s = State(warned={"saramin|Flutter|new"})
    assert "⚠️" in render(s, TODAY) and "Flutter" in render(s, TODAY)
    assert "⚠️" not in render(State(), TODAY)


def test_newline_in_title_cannot_break_the_list():
    s = State(seeded=set(COMBOS))
    go(s, [job(1, "Flutter\n## 가짜 제목")])
    assert "\n## 가짜" not in render(s, TODAY)


def test_listed_survives_save_and_load(tmp_path):
    s = State(seeded=set(COMBOS))
    go(s, [job(1)])
    save_state(s, tmp_path / "s.json")
    assert render(load_state(tmp_path / "s.json"), TODAY) == render(s, TODAY)


def test_jobs_are_grouped_by_category_with_counts():
    s = State(seeded=set(COMBOS))
    go(s, [job(1, "백엔드 개발자"), job(2, "백엔드 개발자"), job(3, "iOS 앱 개발자"), job(4)])
    new = render(s, TODAY).split("## 처음부터 있던 공고")[0]
    heads = [line for line in new.splitlines() if line.startswith("### ")]
    assert heads == ["### Flutter 1건", "### 앱 개발 1건", "### 백엔드 2건"]
    assert new.index("rec_idx=4") < new.index("rec_idx=3") < new.index("rec_idx=1")


def test_empty_group_is_shown_as_zero():
    s = State(seeded=set(COMBOS))
    go(s, [job(1, "백엔드 개발자")])
    new = render(s, TODAY).split("## 처음부터 있던 공고")[0]
    assert "### Flutter 0건\n\n없습니다." in new
