from datetime import date

from job_alert.state import State, load_state, prune, save_state


def test_load_missing_or_broken(tmp_path):
    assert load_state(tmp_path / "none.json") == State()
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert load_state(bad) == State()


def test_roundtrip_and_changed_flag(tmp_path):
    p = tmp_path / "state" / "seen.json"
    s = State(seen={"saramin:1": "2026-12-19"}, seeded={"saramin|Flutter|new"},
              failures={"saramin|Flutter|any": 2}, warned={"x"})
    assert save_state(s, p) is True
    assert load_state(p) == s
    assert save_state(load_state(p), p) is False  # 내용이 같으면 다시 쓰지 않음


def test_prune():
    s = State(seen={"old": "2026-10-19", "keep": "2026-10-21"})
    prune(s, date(2026, 12, 19), days=60)
    assert s.seen == {"keep": "2026-10-21"}
