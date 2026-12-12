from __future__ import annotations

import re
from datetime import datetime, UTC
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from bs4.element import Tag

from ..models.post import Post
from ..parsers.base_parser import BaseParser


class KAUProgramParser(BaseParser):
    """학생역량관리시스템(scm.kau.ac.kr) 비교과 프로그램 파서.

    프로그램은 게시글과 달리 작성일이 없어, 첫 회차(일정) 시작일을 게시일로 쓴다.
    운영 부서·역량 분류·모집 대상·일정·문의처를 본문 앞에 목록으로 붙여 챗봇이 답할 수 있게 한다.
    목록은 회차마다 한 줄이라 같은 프로그램이 여러 번 나온다.
    """

    def __init__(
        self,
        *,
        source_name: str,
        source_type: str,
        category_fallback: str | None = None,
    ) -> None:
        self.source_name = source_name
        self.source_type = source_type
        self.category_fallback = category_fallback

    def parse_post_items(self, html: str, page_url: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")
        list_path = urlparse(page_url).path.split("/list/", 1)[0].rstrip("/")
        items: list[dict] = []
        seen_urls: set[str] = set()

        for link in soup.select("ul[class^='columns'] > li a[href*='/view/']"):
            href = (link.get("href") or "").strip()
            if not href:
                continue
            parsed = urlparse(urljoin(page_url, href))
            if not parsed.path.startswith(f"{list_path}/view/"):
                continue
            url = f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}"
            if url in seen_urls:
                continue
            seen_urls.add(url)
            items.append({"url": url, "is_permanent_notice": False})

        return items

    def parse_post_urls(self, html: str, page_url: str) -> list[str]:
        return [str(item["url"]) for item in self.parse_post_items(html, page_url)]

    def parse_post(self, html: str, detail_url: str) -> Post:
        soup = BeautifulSoup(html, "html.parser")
        view = soup.select_one("#ModuleEcoProgramView") or soup

        title = self._text(view.select_one("div.title h4"))
        schedules = self._extract_schedules(view)
        body = self.render_content_markdown(
            view.select_one("[data-role='wysiwyg-content']"),
            base_url=detail_url,
        )
        if not body:
            body = self._text(view.select_one("div.abstract div.text"))

        summary = self._summary_lines(view, schedules)
        content = "\n".join(summary)
        if body:
            content = f"{content}\n\n{body}" if content else body

        return Post(
            source_name=self.source_name,
            source_type=self.source_type,
            category_raw=self.category_fallback,
            title=title,
            content=content,
            published_at=schedules[0][0][:10] if schedules else None,
            original_url=detail_url,
            attachments=self._extract_attachments(soup, detail_url),
            crawled_at=datetime.now(UTC).isoformat(),
        )

    def _text(self, node: Tag | None) -> str:
        if node is None:
            return ""
        return self.normalize_whitespace(node.get_text(" ", strip=True))

    def _extract_schedules(self, view: Tag) -> list[tuple[str, str | None]]:
        """회차별 (시작, 끝) 시각. 'YYYY-MM-DD HH:MM' 형식이다."""
        schedules: list[tuple[str, str | None]] = []
        for row in view.select("form[data-role='topic'] li"):
            times = [
                self._format_time(node.get("datetime") or "")
                for node in row.select("time[datetime]")
            ]
            times = [value for value in times if value]
            if not times:
                continue
            # 회차 li 안에 li가 또 들어 있는 화면이 있어 같은 일정이 두 번 잡힌다.
            schedule = (times[0], times[1] if len(times) > 1 else None)
            if schedule not in schedules:
                schedules.append(schedule)
        return schedules

    @staticmethod
    def _format_time(raw: str) -> str | None:
        match = re.match(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})", raw.strip())
        if not match:
            return None
        return f"{match.group(1)} {match.group(2)}"

    def _summary_lines(self, view: Tag, schedules: list[tuple[str, str | None]]) -> list[str]:
        lines: list[str] = []

        department = self._text(view.select_one("div.info div.department a"))
        place = ""
        email = phone = ""
        for item in view.select("div.info li"):
            icon = item.select_one("i")
            value = self._text(item.select_one("span"))
            classes = " ".join(icon.get("class") or []) if icon else ""
            if "fa-envelope" in classes:
                email = value
            elif "fa-phone" in classes:
                phone = value
            elif "fa-map-marker" in classes:
                place = value
        if department:
            lines.append(f"- 운영 부서: {department}" + (f" ({place})" if place and place != department else ""))

        category_node = view.select_one("div.info div.category")
        if category_node is not None:
            # "학습역량 <i>›</i> 교육" 꼴이라 글자 조각을 이어 붙인다.
            parts = [self.normalize_whitespace(text) for text in category_node.stripped_strings]
            category = " > ".join(part for part in parts if part)
            if category:
                lines.append(f"- 역량 분류: {category}")

        targets = [
            value
            for value in (
                self._text(view.select_one("div.title li.target span")),
                self._text(view.select_one("div.title li:not(.tag):not(.target):not(.department) span")),
                self._text(view.select_one("div.title li.department span")),
            )
            if value
        ]
        if targets:
            lines.append(f"- 모집 대상: {' / '.join(targets)}")

        for start, end in schedules[:10]:
            lines.append(f"- 일정: {start}" + (f" ~ {end}" if end else ""))
        if len(schedules) > 10:
            lines.append(f"- 일정: 외 {len(schedules) - 10}회차")

        contacts = [value for value in (email, phone) if value]
        if contacts:
            lines.append(f"- 문의: {', '.join(contacts)}")
        return lines

    def _extract_attachments(self, soup: BeautifulSoup, detail_url: str) -> list[dict]:
        attachments: list[dict] = []
        seen: set[str] = set()
        for link in soup.select("[data-module='attachment'] a[href]"):
            raw_url = (link.get("data-download") or link.get("href") or "").strip()
            if not raw_url:
                continue
            url = urljoin(detail_url, raw_url)
            if url in seen:
                continue
            seen.add(url)
            name = re.sub(r"^\([^)]{1,20}\)\s*", "", self._text(link)).strip()
            attachments.append({"name": name, "url": url})
        return attachments
