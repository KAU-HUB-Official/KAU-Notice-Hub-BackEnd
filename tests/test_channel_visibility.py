"""Notice Hub(기본)와 부기장 마하(channel=maha)가 보는 공지 범위."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from app.classification import is_visible_in_channel
from app.ingest import ingest_json_snapshot
from app.repository import NoticeSearchQuery
from app.service_pipeline import legacy_search
from app.sqlite_repository import SqliteNoticeRepository
from app.normalize import normalize_notice

NOTICES = [
    {
        "id": "official",
        "title": "수강신청 안내",
        "content": "수강신청 본문",
        "source_name": "한국항공대학교 공식 홈페이지",
        "category_raw": "학사공지",
        "published_at": "2026-12-01",
        "original_url": "https://kau.ac.kr/kaulife/acdnoti.php?code=s1201&mode=read&seq=1",
    },
    {
        "id": "dept",
        "title": "컴퓨터공학과 수강신청 안내",
        "content": "학과 수강신청 본문",
        "source_name": "한국항공대학교 컴퓨터공학과",
        "category_raw": "컴퓨터공학과 공지사항",
        "published_at": "2026-12-02",
        "original_url": "https://example.com/dept/1",
    },
    {
        "id": "news",
        "title": "수강신청 이야기",
        "content": "교내뉴스 본문",
        "source_name": "한국항공대학교 채널K",
        "category_raw": "교내뉴스",
        "published_at": "2026-12-03",
        "original_url": "https://kaunews.kau.ac.kr/pages/news.php?code=s1101&mode=read&seq=1",
    },
    {
        "id": "program",
        "title": "수강신청 비교과 프로그램",
        "content": "비교과 본문",
        "source_name": "한국항공대학교 학생역량관리시스템",
        "category_raw": "비교과 프로그램",
        "published_at": "2026-12-04",
        "original_url": "https://scm.kau.ac.kr/ko/program/all/view/1",
    },
]


@pytest.fixture()
def repository(tmp_path: Path) -> SqliteNoticeRepository:
    json_path = tmp_path / "notices.json"
    db_path = tmp_path / "notices.db"
    json_path.write_text(json.dumps(NOTICES, ensure_ascii=False), encoding="utf-8")
    ingest_json_snapshot(json_path=json_path, db_path=db_path)
    return SqliteNoticeRepository(db_path)


def _search_ids(repository: SqliteNoticeRepository, **kwargs) -> set[str]:
    result = asyncio.run(repository.search(NoticeSearchQuery(page_size=50, **kwargs)))
    return {item.title for item in result.items}


def test_hub_hides_maha_only_sources(repository: SqliteNoticeRepository) -> None:
    titles = _search_ids(repository)
    assert titles == {"수강신청 안내", "컴퓨터공학과 수강신청 안내"}
    assert _search_ids(repository, q="수강신청", typed=True) == titles
    assert _search_ids(repository, channel="hub") == titles


def test_maha_sees_only_competition_sites(repository: SqliteNoticeRepository) -> None:
    assert _search_ids(repository, channel="maha", q="수강신청") == {
        "수강신청 안내",
        "수강신청 이야기",
        "수강신청 비교과 프로그램",
    }


def test_hub_facets_leave_out_hidden_boards(repository: SqliteNoticeRepository) -> None:
    for channel in (None, "maha"):
        facets = asyncio.run(repository.search(NoticeSearchQuery(channel=channel))).facets
        assert "교내뉴스" not in facets.categories
        assert "비교과 프로그램" not in facets.categories
        assert "그 외" not in facets.audienceGroups


def test_legacy_pipeline_follows_same_rule() -> None:
    notices = [normalize_notice(item, index) for index, item in enumerate(NOTICES)]
    hub = legacy_search(notices, NoticeSearchQuery(page_size=50))
    maha = legacy_search(notices, NoticeSearchQuery(page_size=50, channel="maha"))
    assert {item.title for item in hub.items} == {"수강신청 안내", "컴퓨터공학과 수강신청 안내"}
    assert {item.title for item in maha.items} == {
        "수강신청 안내",
        "수강신청 이야기",
        "수강신청 비교과 프로그램",
    }


def test_crossposted_notice_stays_in_hub_when_one_source_is_visible() -> None:
    notice = {"sources": ["한국항공대학교 채널K", "한국항공대학교 공식 홈페이지"]}
    assert is_visible_in_channel(notice, None)
    assert is_visible_in_channel(notice, "maha")
    assert not is_visible_in_channel({"sources": ["한국항공대학교 컴퓨터공학과"]}, "maha")


def test_api_passes_channel_to_list_and_chat(repository: SqliteNoticeRepository, monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.dependencies import get_notice_service
    from app.main import app
    from app.service import NoticeService

    settings = get_settings()
    # 검색 분기·답변 LLM을 끄고 로컬 경로로만 돌린다(OpenAI 호출 없음).
    monkeypatch.setattr(settings, "rag_enabled", False)
    monkeypatch.setattr(settings, "openai_api_key", None)
    monkeypatch.setattr(settings, "chat_logging_enabled", False)
    app.dependency_overrides[get_notice_service] = lambda: NoticeService(repository)
    try:
        with TestClient(app) as client:
            hub = client.get("/api/notices", params={"pageSize": 50}).json()
            maha = client.get("/api/notices", params={"pageSize": 50, "channel": "maha"}).json()
            chat_hub = client.post("/api/chat", json={"question": "비교과 프로그램"}).json()
            chat_maha = client.post(
                "/api/chat", json={"question": "비교과 프로그램", "channel": "maha"}
            ).json()
    finally:
        app.dependency_overrides.clear()

    assert hub["total"] == 2
    assert maha["total"] == 3
    assert "수강신청 비교과 프로그램" not in {ref["title"] for ref in chat_hub["references"]}
    assert "수강신청 비교과 프로그램" in {ref["title"] for ref in chat_maha["references"]}
