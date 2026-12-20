# job-alert

사람인에 올라온 **Flutter / 앱 / 백엔드 신입 공고**를 30분마다 찾아 공개 페이지에 정리하는 작은 도구입니다.
AI 비서(피클 등)가 이 페이지를 읽고 알려 주게 쓰거나, 텔레그램으로 바로 받을 수 있습니다.

**공고 페이지: https://github.com/saeodixx/job-alert/blob/state/README.md**

공고를 찾는 시간을 줄이려고 만들었습니다. 지원은 직접 합니다.

## 무엇을 알려 주나

| 조건 | 값 |
|---|---|
| 사이트 | 사람인 공개 검색 결과 (로그인 없음) |
| 검색어 | Flutter, 플러터, 백엔드, Spring, 서버 개발, 앱 개발자, 모바일 개발자 |
| 직무 | 제목에 개발직이라는 말이 있는 공고만 (태그만 맞는 영업·디자인·기술지원 등은 제외, Flutter 태그는 예외) |
| 지역 | 서울, 경기, 인천 |
| 경력 | 신입, 경력무관, 신입·경력, 인턴 (경력만 요구하는 공고, 제목이 경력·리더·PL 채용인 공고는 제외) |
| 분류 | 🟦 Flutter (먼저) / 🟨 앱 개발 (제목에 앱·모바일·Android·iOS 등이 있는 개발직) / 🟩 백엔드 |
| 실행 | 매일 KST 08:07~22:37, 매시 7분·37분 (GitHub Actions, 혼잡하면 늦거나 빠질 수 있음) |

```
🟦 [Flutter] (주)스쿨버스 - 클라이언트(flutter) 개발자 신입 채용
📍 서울 강서구 · 신입 · 계약직 · 마감 01/14 · 사람인
https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55855807
```

- 페이지에는 최근 7일 동안 찾은 공고가 분류별로 묶여 발견 시각과 함께 최신순으로 나옵니다.
- 이미 알린 공고는 다시 알리지 않습니다 (`state` 브랜치의 `state/seen.json`, 60일 보관).
- 텔레그램은 한 번에 최대 10건을 따로 보내고, 나머지는 한 메시지로 묶습니다.
- 새 검색 조건을 처음 돌릴 때는 기존 공고를 "처음부터 있던 공고"로 따로 적고 알리지 않습니다.
- 같은 검색이 3번 연속 실패하면 페이지에 ⚠️ 경고가 나옵니다 (텔레그램으로는 한 번 보냄).

## 지키는 것

- `robots.txt` 가 허용하는 검색 결과 페이지(`/zf_user/search/recruit`)만 읽고, 공고 상세·지원 페이지는 요청하지 않습니다.
- 한 실행에 요청 14개, 요청 사이 2.5초 간격.
- 토큰 같은 비밀값은 코드에 두지 않습니다 (GitHub Secrets / 로컬 `.env`).

## 설정

### AI 비서로 받기 (토큰 필요 없음)
예약 작업을 지원하는 비서에게 이렇게 시킵니다.

> 매일 오전 9시와 오후 6시에 https://github.com/saeodixx/job-alert/blob/state/README.md 를 읽고, "새 공고" 목록에서 아직 나한테 안 알려 준 공고만 회사, 제목, 지역, 마감일, 링크로 알려 줘. 없으면 "새 공고 없음"이라고만 해 줘.

### 텔레그램으로 받기 (선택)
두 값을 모두 비워 두면 텔레그램은 쓰지 않습니다.

1. 텔레그램에서 **@BotFather** 에게 `/newbot` 을 보내고 이름을 정하면 **봇 토큰**을 받습니다.
2. 만든 봇과의 대화창을 열고 아무 메시지나 한 번 보냅니다.
3. 브라우저에서 `https://api.telegram.org/bot<토큰>/getUpdates` 를 열어 `"chat":{"id":...}` 숫자가 **chat_id** 입니다.


저장소 → Settings → Secrets and variables → Actions 에 두 값을 넣습니다.
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

Actions 탭에서 `job-alert` 워크플로를 **Run workflow** 로 한 번 돌려 보면 됩니다. 첫 실행은 알림을 보내지 않습니다.

### 로컬에서 돌려 보기
```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt   # macOS/Linux: .venv/bin/pip
cp .env.example .env                                # 텔레그램을 쓸 때만 값 채우기
python -m job_alert --dry-run                       # 보내지 않고 화면에 출력
python -m pytest
```

## 구조

```
job_alert/
  saramin.py   사람인 검색 URL·요청·HTML 파싱
  rules.py     지역·경력 거르기, Flutter/앱/백엔드 분류, 중복 제거
  state.py     본 공고·시드·실패 횟수 저장
  page.py      공개 페이지 만들기
  notify.py    텔레그램 메시지 형식과 전송
  run.py       한 번 실행 흐름
tests/         pytest (저장해 둔 검색 결과 HTML 로 파서 테스트)
.github/workflows/job-alert.yml
```
