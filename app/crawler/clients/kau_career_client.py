from __future__ import annotations

from ..clients.base_client import BaseClient
from ..config import (
    CAREER_BASE_URL,
    CAREER_NOTICE_LIST_URL,
    REQUEST_DELAY_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    USER_AGENT,
    VERIFY_SSL,
)


class KAUCareerClient(BaseClient):
    """대학일자리플러스센터와 같은 업체 솔루션 사이트(학생역량관리시스템 포함) 클라이언트.

    게시판 목록은 ``{list_url}/list/{page}``, 비교과 프로그램 목록은
    ``{list_url}/list/0/{page}?sort=date``(최신순) 주소를 쓴다.
    """

    def __init__(
        self,
        *,
        base_url: str = CAREER_BASE_URL,
        notice_list_url: str = CAREER_NOTICE_LIST_URL,
        # 사용자 요청으로 career 게시판은 robots 검사 예외 처리한다.
        respect_robots: bool = False,
    ) -> None:
        super().__init__(
            base_url=base_url,
            user_agent=USER_AGENT,
            timeout=REQUEST_TIMEOUT_SECONDS,
            request_delay=REQUEST_DELAY_SECONDS,
            respect_robots=respect_robots,
            verify_ssl=VERIFY_SSL,
        )
        self.notice_list_url = notice_list_url

    def build_notice_list_url(self, page: int = 1, *, list_url: str | None = None) -> str:
        base = list_url or self.notice_list_url
        if page <= 1:
            return base
        return f"{base}/list/{page}"

    def fetch_notice_list(self, page: int = 1, *, list_url: str | None = None) -> str | None:
        return self.get(
            self.build_notice_list_url(page, list_url=list_url),
            referer=list_url or self.notice_list_url,
        )

    def build_program_list_url(self, page: int = 1, *, list_url: str) -> str:
        return f"{list_url}/list/0/{max(1, page)}?sort=date"

    def fetch_program_list(self, page: int = 1, *, list_url: str) -> str | None:
        return self.get(self.build_program_list_url(page, list_url=list_url), referer=list_url)

    def fetch_notice_detail(self, detail_url: str, *, referer: str | None = None) -> str | None:
        return self.get(detail_url, referer=referer or self.notice_list_url)
