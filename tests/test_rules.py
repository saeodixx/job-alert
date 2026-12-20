from job_alert.models import Job
from job_alert.rules import classify, keep_listed, passes_filters, select


def job(id="1", title="개발자", tags=(), location="서울 강남구", career="신입", employment="정규직"):
    return Job("saramin", id, title, "회사", location, career, employment, "01/01", tuple(tags))


def test_classify_flutter():
    assert classify(job(title="클라이언트(flutter) 개발자")) == "flutter"
    assert classify(job(title="앱 개발", tags=("Flutter",))) == "flutter"
    assert classify(job(title="플러터 앱 개발자")) == "flutter"
    # 둘 다 있으면 Flutter 우선
    assert classify(job(title="Flutter/백엔드 개발자")) == "flutter"


def test_classify_backend():
    for t in ["백엔드 개발", "Backend Engineer", "서버 개발자", "Spring 개발", "Kotlin 서버", "Java 개발자", "Node.js 개발"]:
        assert classify(job(title=t)) == "backend", t
    assert classify(job(title="웹 개발", tags=("백엔드/서버개발",))) == "backend"


def test_classify_none():
    assert classify(job(title="JavaScript 프론트엔드 개발자")) is None
    assert classify(job(title="크로스플랫폼 앱 개발자", tags=("앱개발",))) is None


def test_location_filter():
    assert not passes_filters(job(location="부산 해운대구"))
    assert passes_filters(job(location="서울전체 강남구"))
    assert passes_filters(job(location="경기 성남시 분당구"))
    assert passes_filters(job(location="인천 연수구"))
    assert not passes_filters(job(location=""))


def test_career_filter():
    for c in ["신입", "경력무관", "신입·경력"]:
        assert passes_filters(job(career=c)), c
    assert not passes_filters(job(career="경력 3~15년"))
    assert not passes_filters(job(career="경력5년↑"))
    # 인턴이어도 경력만 요구하면 제외
    assert not passes_filters(job(career="경력 3~15년", employment="정규직·인턴직"))
    assert passes_filters(job(career="신입", employment="인턴직"))


def test_select_dedup_and_order():
    b1 = job(id="1", title="백엔드 개발")
    f1 = job(id="2", title="Flutter 개발")
    b2 = job(id="3", title="Spring 개발")
    far = job(id="4", title="Flutter 개발", location="대전 유성구")
    other = job(id="5", title="디자이너")
    out = select([b1, f1, b1, b2, far, other, f1])
    assert [(c, j.id) for c, j in out] == [("flutter", "2"), ("backend", "1"), ("backend", "3")]


def test_non_dev_titles_are_dropped_even_with_dev_tags():
    # 2026-12-20 공개 목록에 실제로 섞여 들어온 제목들
    for t in ["보안솔루션 영업관리 및 유지보수 계약 담당자 모집", "종합광고대행사 플랫폼 사업부 웹 디자이너 채용",
              "일반직 신입사원 채용", "[셔틀버스/현대자회사]포티투닷 음성 데이터라벨링 채용",
              "Junior Business Development(2Y)", "International School Visual Arts Teacher (27 Spring)",
              "[용인,이천]Back-End 반도체 월 400만 기숙사 지원, 통근",
              "서버,워크스테이션,스토리지 구축 엔지니어 채용(비개발직)",
              "[신입/경력] 안랩 엔드포인트 보안 제품 기술지원 엔지니어",
              "[케이투코리아그룹] 12월 각 부문 신입/경력사원 채용"]:
        assert classify(job(title=t, tags=("Spring", "Java", "백엔드/서버개발"))) is None, t
    assert classify(job(title="IT 사업개발 담당자", tags=("백엔드/서버개발",))) is None
    assert classify(job(title="Back-End 공정 사원", tags=("단순생산직",))) is None


def test_dev_titles_are_kept():
    for t in ["웹 개발자 인턴 채용", "소프트웨어 엔지니어 (신입/경력)", "[포토위젯] Product Engineer 인턴",
              "웹 프로그래머 신입", "스마일소스 AI 자동화 풀스택 엔지니어", "Web/JQUERY/ DB 신입 및 경력",
              "정보보안 솔루션 개발 및 기술지원 채용",
              "Junior Business Development(2Y) / Backend Engineer", "Web Development 인턴",
              "[에임시스템] 공항사업 개발자 및 사업관리/QA 채용(신입/경력)",
              "함께 할 프로덕트 엔지니어·디자이너를 찾습니다 (인턴 6개월)",
              "영업관리 시스템 개발자", "반도체 설비 백엔드 개발자"]:
        assert classify(job(title=t, tags=("백엔드/서버개발",))) == "backend", t
    # Flutter 태그가 있으면 제목이 두루뭉술해도 남긴다 (1순위라 놓치지 않게)
    assert classify(job(title="서울/하남 사업장 각 분야 채용", tags=("Flutter",))) == "flutter"


def test_experienced_only_titles_are_dropped():
    # 사람인에는 신입·경력무관으로 등록됐지만 제목은 경력직인 공고
    for t in ["AWS / Snowflake 데이터 엔지니어 경력 개발자 구인", "[서울 광진구] 공공기관 웹개발 개발자 모집(경력)",
              "(주)리메이크아임에서 백엔드 리더를 찾고 있어요", "[JAVA SI 서울] HR 인사시스템 구축 PL (4)",
              "Flutter 개발자 경력 채용"]:
        assert classify(job(title=t, tags=("백엔드/서버개발",))) is None, t
        assert not keep_listed({"category": "flutter", "title": t}), t


def test_titles_open_to_juniors_are_kept():
    for t in ["백엔드 개발자 채용 (신입/경력)", "블록체인 개발자 (노드·월렛 운영) 경력무관", "웹 개발자 (경력 우대)",
              "백엔드 개발자 인턴/경력", "주니어 백엔드 개발자 경력 채용", "PL/SQL 개발자", "리더십 있는 백엔드 개발자",
              "신입 개발자 및 PL 모집"]:
        assert classify(job(title=t, tags=("백엔드/서버개발",))) == "backend", t
