"""python -m job_alert [--dry-run] [--state PATH]"""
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
from .notify import ConsoleNotifier, Telegram
from .run import FetchResult, run
from .state import load_state, save_state

KEYWORDS = ["Flutter", "플러터", "백엔드", "Spring", "서버 개발"]
KST = timezone(timedelta(hours=9))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="job_alert")
    p.add_argument("--dry-run", action="store_true", help="보내지 않고 화면에 출력, 상태 저장 안 함")
    p.add_argument("--state", default="state/seen.json")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    load_dotenv()

    session = requests.Session()
    if args.dry_run:
        notifier = ConsoleNotifier()
    else:
        token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
        if not token or not chat:
            print("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID 가 없습니다 (.env 또는 GitHub Secrets).",
                  file=sys.stderr)
            return 2
        notifier = Telegram(token, chat, session)

    def fetch(keyword: str, career: str) -> FetchResult:
        html = saramin.fetch(keyword, career, session)
        jobs = saramin.parse_search(html)
        logging.info("%s/%s: %d개", keyword, career, len(jobs))
        return FetchResult(jobs=jobs, empty=saramin.is_empty_result(html))

    state_path = Path(args.state)
    state = load_state(state_path)
    before = len(state.seen)
    run(fetch, notifier, state, datetime.now(KST).date(), KEYWORDS, sleep=time.sleep)
    logging.info("본 공고 %d → %d", before, len(state.seen))
    if not args.dry_run:
        logging.info("상태 %s", "저장함" if save_state(state, state_path) else "변화 없음")
    return 0


if __name__ == "__main__":
    sys.exit(main())
