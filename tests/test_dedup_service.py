from datetime import date

from app.crawler.services.dedup_service import merge_posts_with_dedup, prune_stale_posts


TODAY = date(2026, 4, 30)


def make_post(
    post_id: str,
    *,
    title: str,
    published_at: str,
    is_permanent_notice: bool = False,
) -> dict:
    return {
        "id": post_id,
        "title": title,
        "content": "본문",
        "original_url": f"https://example.com/{post_id}",
        "source_name": "source",
        "source_type": "type",
        "category_raw": "category",
        "published_at": published_at,
        "crawled_at": "2026-04-30T00:00:00+00:00",
        "attachments": [],
        "is_permanent_notice": is_permanent_notice,
    }


def test_prune_stale_posts_removes_only_stale_general_notices() -> None:
    posts = [
        make_post("old", title="오래된 공지", published_at="2025-04-30"),
        make_post("recent", title="최근 공지", published_at="2025-05-01"),
        make_post(
            "permanent",
            title="상시 공지",
            published_at="2024-04-30",
            is_permanent_notice=True,
        ),
    ]

    result = prune_stale_posts(posts, current_date=TODAY)

    assert result.stale_pruned == 1
    assert [post["id"] for post in result.posts] == ["recent", "permanent"]


def test_same_title_is_merged_only_when_posted_within_seven_days() -> None:
    may = make_post("may", title="기말시험 기간 도서관 이용 안내", published_at="2026-05-21")
    november = make_post("november", title="기말시험 기간 도서관 이용 안내", published_at="2026-11-20")
    crosspost = make_post("crosspost", title="기말시험 기간  도서관 이용 안내", published_at="2026-11-27")

    result = merge_posts_with_dedup([may], [november, crosspost])

    assert result.title_dedup_removed == 1
    assert [post["id"] for post in result.posts] == ["may", "november"]
    assert "source_meta" not in result.posts[0]
    assert [meta["original_url"] for meta in result.posts[1]["source_meta"]] == [
        "https://example.com/november",
        "https://example.com/crosspost",
    ]


def test_same_title_eight_days_apart_stays_separate() -> None:
    first = make_post("first", title="같은 제목", published_at="2026-04-01")
    second = make_post("second", title="같은 제목", published_at="2026-04-09")

    result = merge_posts_with_dedup([], [first, second])

    assert (len(result.posts), result.title_dedup_removed) == (2, 0)


def test_new_round_replaces_last_year_notice_with_same_title() -> None:
    old_post = make_post("old", title="같은 제목", published_at="2024-04-30")
    recent_post = make_post("recent", title="같은 제목", published_at="2026-04-01")

    merge_result = merge_posts_with_dedup([old_post], [recent_post])
    prune_result = prune_stale_posts(merge_result.posts, current_date=TODAY)

    assert [post["id"] for post in prune_result.posts] == ["recent"]


def test_title_duplicate_with_permanent_source_meta_survives_pruning() -> None:
    old_post = make_post("old", title="같은 제목", published_at="2024-04-30")
    permanent_post = make_post(
        "permanent",
        title="같은 제목",
        published_at="2024-04-30",
        is_permanent_notice=True,
    )

    merge_result = merge_posts_with_dedup([old_post], [permanent_post])
    prune_result = prune_stale_posts(merge_result.posts, current_date=TODAY)

    assert merge_result.title_dedup_removed == 1
    assert prune_result.stale_pruned == 0
    assert [post["id"] for post in prune_result.posts] == ["old"]


def test_research_merge_keeps_same_title_notices_from_different_years() -> None:
    last_year = make_post("2025", title="유고결석 신청 관련 공지", published_at="2025-04-01")
    this_year = make_post("2026", title="유고결석  신청 관련 공지", published_at="2026-03-31")

    result = merge_posts_with_dedup([], [last_year, this_year], merge_title_duplicates=False)

    assert result.title_dedup_removed == 0
    assert [post["published_at"] for post in result.posts] == ["2025-04-01", "2026-03-31"]
    assert all(isinstance(post["source_name"], str) for post in result.posts)
    assert all("source_meta" not in post for post in result.posts)


def test_research_merge_still_removes_same_url() -> None:
    first = make_post("same", title="공지", published_at="2026-03-31")
    again = make_post("same", title="공지", published_at="2026-03-31")

    result = merge_posts_with_dedup([], [first, again], merge_title_duplicates=False)

    assert (len(result.posts), result.url_dedup_removed) == (1, 1)
