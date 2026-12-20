import re
from pathlib import Path

WF = Path(__file__).parent.parent / ".github" / "workflows" / "job-alert.yml"


def expand(field, lo, hi):
    out = set()
    for part in field.split(","):
        if part == "*":
            out |= set(range(lo, hi + 1))
        elif "-" in part:
            a, b = map(int, part.split("-"))
            out |= set(range(a, b + 1))
        else:
            out.add(int(part))
    return out


def test_cron_runs_every_30_min_from_kst_0807_to_2237():
    crons = re.findall(r'cron:\s*"([^"]+)"', WF.read_text(encoding="utf-8"))
    kst = set()
    for c in crons:
        minute, hour, *rest = c.split()
        assert rest == ["*", "*", "*"]
        for h in expand(hour, 0, 23):
            for m in expand(minute, 0, 59):
                kst.add(((h + 9) % 24, m))
    want = {(h, m) for h in range(8, 23) for m in (7, 37)}  # 붐비는 정각을 피한다
    assert kst == want


def test_no_overlapping_runs_and_manual_trigger():
    text = WF.read_text(encoding="utf-8")
    assert "group: job-alert" in text and "cancel-in-progress: false" in text
    assert "workflow_dispatch" in text
    assert "secrets.TELEGRAM_BOT_TOKEN" in text


def test_page_is_published_to_state_branch():
    text = WF.read_text(encoding="utf-8")
    assert "--page state/page.md" in text
    assert "git add state/seen.json README.md" in text
