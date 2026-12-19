import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from job_alert.saramin import _clean_deadline, build_url, is_empty_result, parse_search

FIX = Path(__file__).parent / "fixtures"


def read(name):
    return (FIX / name).read_text(encoding="utf-8")


def test_parse_flutter_fixture():
    jobs = parse_search(read("saramin_flutter_newcomer.html"))
    assert len(jobs) == 5
    j = jobs[0]
    assert j.site == "saramin"
    assert j.id.isdigit()
    assert j.title and j.company
    assert j.location.startswith(("서울", "경기", "인천"))
    assert j.career == "신입"
    assert re.fullmatch(r"\d\d/\d\d", j.deadline)
    assert j.url == f"https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx={j.id}"
    assert j.key == f"saramin:{j.id}"
    assert any(j.tags for j in jobs)


def test_parse_intern_fixture():
    jobs = parse_search(read("saramin_backend_intern.html"))
    assert any("인턴직" in j.employment for j in jobs)
    careers = {j.career for j in jobs}
    assert {"신입·경력", "경력무관"} <= careers


def test_no_result_page():
    html = read("saramin_no_result.html")
    assert parse_search(html) == []
    assert is_empty_result(html) is True
    assert is_empty_result("<html><body></body></html>") is False
    assert is_empty_result(read("saramin_flutter_newcomer.html")) is False


def test_build_url():
    q = parse_qs(urlparse(build_url("서버 개발", "new")).query)
    assert q["searchword"] == ["서버 개발"]
    assert q["exp_cd"] == ["1"]
    assert q["loc_mcd"] == ["101000,102000,108000"]
    assert q["sort"] == ["reg_dt"]
    assert q["recruitPageCount"] == ["40"]
    q2 = parse_qs(urlparse(build_url("Flutter", "any")).query)
    assert q2["exp_none"] == ["y"] and "exp_cd" not in q2


def test_deadline_fallback():
    assert _clean_deadline("~ 12/22(ȭ)") == "12/22"
    assert _clean_deadline("상시채용") == "상시채용"
    assert _clean_deadline("  오늘마감 ") == "오늘마감"


def test_location_cleanup():
    from job_alert.saramin import _clean_location
    assert _clean_location("서울전체, 강남구") == "서울 강남구"
    assert _clean_location("서울전체") == "서울전체"
    assert _clean_location("경기 성남시 분당구") == "경기 성남시 분당구"
