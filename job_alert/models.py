from dataclasses import dataclass

SARAMIN_VIEW = "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx={id}"


@dataclass(frozen=True)
class Job:
    site: str
    id: str
    title: str
    company: str
    location: str
    career: str
    employment: str
    deadline: str
    tags: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return f"{self.site}:{self.id}"

    @property
    def url(self) -> str:
        return SARAMIN_VIEW.format(id=self.id)

    @property
    def is_intern(self) -> bool:
        return "인턴" in self.employment
