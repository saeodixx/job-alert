"""사람인 공개 검색 결과 페이지(/zf_user/search/recruit)만 읽는다.

robots.txt 가 공고 상세·지원 경로를 막고 있으므로 그쪽은 요청하지 않는다.
"""
import re
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from .models import Job

SEARCH_URL = "https://www.saramin.co.kr/zf_user/search/recruit"
REGIONS = "101000,102000,108000"  # 서울, 경기, 인천
CAREER_PARAMS = {
    "new": {"exp_cd": "1"},  # 신입 (인턴·신입·경력 포함)
    "any": {"exp_none": "y"},  # 경력무관
}
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


def build_url(keyword: str, career: str) -> str:
    params = {"searchword": keyword, **CAREER_PARAMS[career], "loc_mcd": REGIONS,
              "sort": "reg_dt", "recruitPageCount": "40"}
    return f"{SEARCH_URL}?{urlencode(params)}"


def fetch(keyword: str, career: str, session) -> str:
    r = session.get(build_url(keyword, career), headers={"User-Agent": USER_AGENT}, timeout=30)
    r.raise_for_status()
    return r.text


def _clean_deadline(text: str) -> str:
    m = re.search(r"\d{2}/\d{2}", text)
    return m.group(0) if m else text.strip().lstrip("~").strip()


def _clean_location(text: str) -> str:
    loc = re.sub(r"\s*,\s*", " ", text).strip()
    return re.sub(r"^(\S+)전체 (?=\S)", r"\1 ", loc)


def _text(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def parse_search(html: str) -> list[Job]:
    soup = BeautifulSoup(html, "html.parser")
    jobs = []
    # 결과가 없을 때도 추천 공고가 item_recruit 로 나오므로 실제 결과 목록 안만 본다.
    for item in soup.select("#recruit_info_list div.item_recruit[value]"):
        link = item.select_one("h2.job_tit a")
        conds = [_text(s) for s in item.select(".job_condition > span")]
        conds += [""] * (4 - len(conds))
        jobs.append(Job(
            site="saramin",
            id=item["value"].strip(),
            title=(link.get("title") or _text(link)).strip() if link else "",
            company=_text(item.select_one(".corp_name a") or item.select_one(".corp_name")),
            location=_clean_location(conds[0]),
            career=conds[1],
            employment=conds[3],
            deadline=_clean_deadline(_text(item.select_one(".job_date .date"))),
            tags=tuple(_text(a) for a in item.select(".job_sector a") if _text(a)),
        ))
    return jobs


def is_empty_result(html: str) -> bool:
    """정상적인 '검색 결과 없음' 페이지인지. 레이아웃이 바뀌어 0개가 된 것과 구별한다."""
    soup = BeautifulSoup(html, "html.parser")
    return soup.select_one("div.not_found") is not None and not soup.select("#recruit_info_list div.item_recruit")
