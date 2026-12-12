from __future__ import annotations

from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..parsers.kau_card_notice_parser import KAUCardNoticeParser


class KAUNewsParser(KAUCardNoticeParser):
    """채널K(kaunews.kau.ac.kr) 기사 게시판 파서.

    상세 화면(div.view_header h4, ul.view_info, div.view_conts)은 학과 카드형 notice.php와 같고,
    목록만 ul.news_list 카드다. 기사 게시판에는 고정글이 없고, 발전기금처럼 글 번호가 아니라
    날짜순으로 늘어선 게시판이 있어 글 번호로 고정글을 가려내지 않는다.
    """

    def parse_post_items(self, html: str, page_url: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")
        items: list[dict] = []
        seen_urls: set[str] = set()

        for link in soup.select("ul.news_list > li a[href*='mode=read'][href*='seq=']"):
            href = (link.get("href") or "").strip()
            if not href:
                continue
            url = urljoin(page_url, href)
            if url in seen_urls:
                continue
            seen_urls.add(url)
            items.append({"url": url, "is_permanent_notice": False})

        return items
