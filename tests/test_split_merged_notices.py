"""scripts/split_merged_notices.py 검증 (네트워크 없이 fetch 를 바꿔 끼운다)."""

from __future__ import annotations

from datetime import date, timedelta

from scripts.split_merged_notices import _board_key, split_posts

TODAY = date.today()
MAY = (TODAY - timedelta(days=200)).isoformat()
NOVEMBER = (TODAY - timedelta(days=10)).isoformat()
EXPIRED = (TODAY - timedelta(days=500)).isoformat()


def _meta(url: str, published_at: str, source: str) -> dict:
    return {
        "source_name": source,
        "source_type": f"{source}_type",
        "category_raw": "공지",
        "original_url": url,
        "published_at": published_at,
        "crawled_at": "2026-05-21T00:00:00+00:00",
        "is_permanent_notice": False,
    }


def _merged_post(*metas: dict) -> dict:
    return {
        "title": "기말시험 기간 도서관 이용 안내",
        "content": "5월 일정",
        "original_url": metas[0]["original_url"],
        "published_at": metas[0]["published_at"],
        "source_name": [meta["source_name"] for meta in metas],
        "source_type": [meta["source_type"] for meta in metas],
        "category_raw": ["공지"],
        "attachments": [{"name": "5월.pdf", "url": "may.pdf"}, {"name": "11월.pdf", "url": "november.pdf"}],
        "is_permanent_notice": False,
        "source_meta": list(metas),
    }


def _fetch(meta: dict) -> dict:
    return {
        **{key: meta[key] for key in ("original_url", "published_at", "source_name", "source_type", "category_raw")},
        "title": "기말시험 기간 도서관 이용 안내",
        "content": "11월 일정",
        "attachments": [{"name": "11월.pdf", "url": "november.pdf"}],
        "is_permanent_notice": False,
    }


def test_buried_notice_becomes_its_own_notice() -> None:
    merged = _merged_post(
        _meta("https://example.com/may", MAY, "도서관"),
        _meta("https://example.com/november", NOVEMBER, "도서관"),
        _meta("https://example.com/crosspost", NOVEMBER, "대학원"),
    )

    posts, results = split_posts([merged], _fetch)

    assert [r["status"] for r in results] == ["되살림", "되살림"]
    may, november = posts
    assert (may["content"], may["source_name"], may["attachments"]) == (
        "5월 일정",
        "도서관",
        [{"name": "5월.pdf", "url": "may.pdf"}],
    )
    assert "source_meta" not in may
    # 같은 시기에 두 게시판에 올라온 공지는 지금 규칙대로 하나로 합친다.
    assert (november["content"], november["source_name"]) == ("11월 일정", ["도서관", "대학원"])


def test_keeps_close_expired_and_unreadable_entries_merged() -> None:
    merged = _merged_post(
        _meta("https://example.com/november", NOVEMBER, "도서관"),
        _meta("https://example.com/crosspost", NOVEMBER, "대학원"),
        _meta("https://example.com/expired", EXPIRED, "도서관"),
        _meta("https://example.com/deleted", MAY, "도서관"),
    )

    posts, results = split_posts([merged], lambda meta: None)

    assert [(r["url"], r["status"]) for r in results] == [("https://example.com/deleted", "읽기 실패")]
    assert len(posts) == 1
    assert len(posts[0]["source_meta"]) == 4


def test_board_key_uses_path_for_official_homepage_boards() -> None:
    meta = {
        "source_name": "한국항공대학교 공식 홈페이지",
        "source_type": "university_official_notice",
        "original_url": "https://kau.ac.kr/kaulife/acdnoti.php?mode=read&seq=1",
    }

    assert _board_key(meta) == "academic_notice"
