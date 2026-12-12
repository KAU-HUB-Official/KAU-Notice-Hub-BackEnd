from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from app.config import get_settings
from app.normalize import assign_unique_id, normalize_notice
from app.schemas import Notice, NoticeFacets

logger = logging.getLogger(__name__)


class NoticeRepositoryError(RuntimeError):
    pass


@dataclass(frozen=True)
class NoticeSearchQuery:
    q: str | None = None
    audience_group: str | None = None
    source_group: str | None = None
    source: str | None = None
    category: str | None = None
    department: str | None = None
    target: str | None = None
    # q가 사용자가 검색창에 친 말 그대로인지(app/search.py rank_notices의 typed). 챗봇 키워드 검색은 False다.
    typed: bool = False
    # 공지를 보여 줄 화면(app/classification.py is_visible_in_channel). None은 Notice Hub다.
    channel: str | None = None
    page: int = 1
    page_size: int = 20


@dataclass(frozen=True)
class NoticeSearchResult:
    items: list[Notice]
    total: int
    facets: NoticeFacets
    effective_source_group: str | None = None


class NoticeRepository(Protocol):
    async def list_all(self) -> list[Notice]:
        ...

    async def get_by_id(self, notice_id: str) -> Notice | None:
        ...

    async def search(self, query: NoticeSearchQuery) -> NoticeSearchResult:
        ...


@dataclass
class CacheEntry:
    mtime_ns: int
    notices: list[Notice]


class JsonNoticeRepository:
    def __init__(self, file_path: str | Path | None = None) -> None:
        configured_path = file_path or get_settings().notice_json_path
        self.file_path = Path(configured_path).expanduser().resolve()
        self._cache: CacheEntry | None = None

    async def list_all(self) -> list[Notice]:
        cache = self._read_and_normalize()
        return cache.notices

    async def get_by_id(self, notice_id: str) -> Notice | None:
        notices = await self.list_all()
        return next((notice for notice in notices if notice.id == notice_id), None)

    async def search(self, query: NoticeSearchQuery) -> NoticeSearchResult:
        # In-memory fallback: delegate to legacy in-process pipeline.
        # Imported lazily to avoid circular import with service module.
        from app.service_pipeline import legacy_search

        notices = await self.list_all()
        return legacy_search(notices, query)

    def _read_and_normalize(self) -> CacheEntry:
        try:
            file_stat = self.file_path.stat()
        except OSError as exc:
            if self._cache:
                return self._cache
            raise NoticeRepositoryError(f"공지 JSON 파일을 읽을 수 없습니다: {self.file_path}") from exc

        if self._cache and self._cache.mtime_ns == file_stat.st_mtime_ns:
            return self._cache

        try:
            parsed = json.loads(self.file_path.read_text(encoding="utf-8"))
            if not isinstance(parsed, list):
                raise ValueError("공지 JSON 파일은 배열(Array) 형식이어야 합니다.")

            used_ids: dict[str, int] = {}
            notices: list[Notice] = []
            for index, item in enumerate(parsed):
                if not isinstance(item, dict):
                    continue

                notices.append(assign_unique_id(normalize_notice(item, index), used_ids))
        except Exception as exc:
            if self._cache:
                logger.warning("notice JSON normalize failed; serving previous cache: %s", exc)
                return self._cache
            raise NoticeRepositoryError(f"공지 JSON 파일을 정규화할 수 없습니다: {self.file_path}") from exc

        self._cache = CacheEntry(
            mtime_ns=file_stat.st_mtime_ns,
            notices=notices,
        )
        return self._cache
