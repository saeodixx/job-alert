from job_alert.models import Job
from job_alert.rules import classify, passes_filters, select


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
