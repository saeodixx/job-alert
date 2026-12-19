"""실행 사이에 남기는 상태: 본 공고, 시드한 검색 조합, 연속 실패 횟수, 경고 보낸 조합."""
import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

KEEP_LISTED_DAYS = 7


@dataclass
class State:
    seen: dict[str, str] = field(default_factory=dict)  # 공고 key -> 처음 본 날짜
    seeded: set[str] = field(default_factory=set)  # "saramin|검색어|new"
    failures: dict[str, int] = field(default_factory=dict)
    warned: set[str] = field(default_factory=set)
    listed: list[dict] = field(default_factory=list)  # 공개 페이지에 보일 공고


def _dump(state: State) -> str:
    data = {"seen": dict(sorted(state.seen.items())), "seeded": sorted(state.seeded),
            "failures": dict(sorted(state.failures.items())), "warned": sorted(state.warned),
            "listed": state.listed}
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def load_state(path: Path) -> State:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return State(seen=dict(data.get("seen", {})), seeded=set(data.get("seeded", [])),
                     failures=dict(data.get("failures", {})), warned=set(data.get("warned", [])),
                     listed=list(data.get("listed", [])))
    except (OSError, ValueError, AttributeError, TypeError):
        return State()


def save_state(state: State, path: Path) -> bool:
    path = Path(path)
    text = _dump(state)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def prune(state: State, today: date, days: int = 60) -> None:
    cutoff = (today - timedelta(days=days)).isoformat()
    state.seen = {k: d for k, d in state.seen.items() if d >= cutoff}
    listed_cutoff = (today - timedelta(days=KEEP_LISTED_DAYS)).isoformat()
    state.listed = [e for e in state.listed if e["found"][:10] >= listed_cutoff]
