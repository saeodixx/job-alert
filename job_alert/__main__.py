"""python -m job_alert [--dry-run] [--state PATH] [--page PATH]"""
import argparse
import logging
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

from . import saramin
from .notify import ConsoleNotifier, SilentNotifier, Telegram
from .page import render
from .run import FetchResult, run
from .state import load_state, save_state

KEYWORDS = ["Flutter", "플러터", "백엔드", "Spring", "서버 개발", "앱 개발자", "모바일 개발자"]
KST = timezone(timedelta(hours=9))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="job_alert")
    p.add_argument("--dry-run", action="store_true", help="보내지 않고 화면에 출력, 상태 저장 안 함")
    p.add_argument("--state", default="state/seen.json")
    p.add_argument("--page", help="공고 목록 페이지를 쓸 경로")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    load_dotenv()

    session = requests.Session()
    if args.dry_run:
        notifier = ConsoleNotifier()
    else:
        token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
        if bool(token) != bool(chat):
            print("TELEGRAM_BOT_TOKEN 과 TELEGRAM_CHAT_ID 는 둘 다 넣거나 둘 다 비워야 합니다.",
                  file=sys.stderr)
            return 2
        notifier = Telegram(token, chat, session) if token else SilentNotifier()

    def fetch(keyword: str, career: str) -> FetchResult:
        html = saramin.fetch(keyword, career, session)
        jobs = saramin.parse_search(html)
        logging.info("%s/%s: %d개", keyword, career, len(jobs))
        return FetchResult(jobs=jobs, empty=saramin.is_empty_result(html))

    state_path = Path(args.state)
    state = load_state(state_path)
    before = len(state.seen)
    now = datetime.now(KST)
    run(fetch, notifier, state, now.date(), KEYWORDS, sleep=time.sleep,
        found_at=now.strftime("%Y-%m-%d %H:%M"))
    logging.info("본 공고 %d → %d", before, len(state.seen))
    if not args.dry_run:
        logging.info("상태 %s", "저장함" if save_state(state, state_path) else "변화 없음")
        if args.page:
            page = Path(args.page)
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(render(state, now.date()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
