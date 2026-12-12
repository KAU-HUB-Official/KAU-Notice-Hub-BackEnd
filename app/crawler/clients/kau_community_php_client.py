from __future__ import annotations

from urllib.parse import urlencode

from ..clients.base_client import BaseClient
from ..config import REQUEST_DELAY_SECONDS, REQUEST_TIMEOUT_SECONDS, USER_AGENT, VERIFY_SSL


class KAUCommunityPHPClient(BaseClient):
    """
    공통 PHP 게시판(mode=read&seq) 클라이언트.

    fsc/grad/gradbus 및 학과 카드형 notice.php 게시판에 사용한다.
    """

    def __init__(self, *, base_url: str, notice_list_url: str) -> None:
        super().__init__(
            base_url=base_url,
            user_agent=USER_AGENT,
            timeout=REQUEST_TIMEOUT_SECONDS,
            request_delay=REQUEST_DELAY_SECONDS,
            verify_ssl=VERIFY_SSL,
        )
        self.notice_list_url = notice_list_url

    def build_notice_list_url(self, *, code: str, page: int = 1, list_url: str | None = None) -> str:
        """list_url은 한 사이트에 게시판 페이지가 여럿일 때(채널K) 게시판별 목록 주소다."""
        params = {
            "searchkey": "",
            "searchvalue": "",
            "code": code,
            "page": page,
        }
        return f"{list_url or self.notice_list_url}?{urlencode(params)}"

    def fetch_notice_list(self, *, code: str, page: int = 1, list_url: str | None = None) -> str | None:
        page_url = self.build_notice_list_url(code=code, page=page, list_url=list_url)
        return self.get(page_url, referer=list_url or self.notice_list_url)

    def fetch_notice_detail(self, detail_url: str, *, referer: str | None = None) -> str | None:
        return self.get(detail_url, referer=referer or self.notice_list_url)
