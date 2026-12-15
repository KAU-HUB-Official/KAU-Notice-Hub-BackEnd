from datetime import date

from app.schemas import Notice
from app.search import (
    expand_search_terms,
    extract_search_terms,
    filter_notices,
    rank_notices,
    recency_boost,
)


def make_notice(
    notice_id: str,
    title: str,
    *,
    content: str = "본문",
    source: str = "한국항공대학교 공식 홈페이지",
    category: str | None = None,
    date: str = "2026-04-20",
) -> Notice:
    return Notice(
        id=notice_id,
        title=title,
        content=content,
        source=source,
        sources=[source],
        category=category,
        date=date,
        tags=[category] if category else [],
        attachments=[],
    )


def test_extract_search_terms_removes_request_words() -> None:
    assert extract_search_terms("공모전 정보 알려줘") == ["공모전"]


def test_filter_notices_uses_multi_term_threshold() -> None:
    notices = [
        make_notice("a", "국제 공모전 안내", content="참가자 모집"),
        make_notice("b", "수강신청 안내", content="학사 일정"),
    ]

    result = filter_notices(notices, q="국제 공모전 정보 알려줘")

    assert [notice.id for notice in result] == ["a"]


def test_rank_notices_prioritizes_relevance_then_date() -> None:
    notices = [
        make_notice("old", "일반 안내", content="수강신청", date="2026-04-23"),
        make_notice("title", "수강신청 안내", content="본문", date="2026-04-20"),
    ]

    ranked = rank_notices(notices, "수강신청", today=date(2026, 4, 24))

    assert [item.notice.id for item in ranked] == ["title", "old"]


def test_recency_boost_tiers() -> None:
    today = date(2026, 5, 15)
    assert recency_boost("2026-05-10", today) == 5
    assert recency_boost("2026-04-20", today) == 3
    assert recency_boost("2026-03-01", today) == 1
    assert recency_boost("2025-12-01", today) == 0
    assert recency_boost("2024-01-01", today) == -2


def test_rank_notices_recency_boost_pushes_fresh_match_up() -> None:
    today = date(2026, 5, 15)
    fresh = make_notice(
        "fresh",
        "장학금 안내",
        content="본문",
        date="2026-05-12",
    )
    old = make_notice(
        "old",
        "장학금 안내",
        content="장학금 정책 정리",
        date="2024-01-10",
    )

    ranked = rank_notices([old, fresh], "장학금", today=today)

    assert [item.notice.id for item in ranked] == ["fresh", "old"]


def test_expand_search_terms_maps_exam_colloquial_synonyms() -> None:
    # "기말고사"는 공지에 쓰인 "기말시험"의 부분문자열이 아니어서 동의어 확장이 없으면
    # 검색에 잡히지 않는다. 좁은 전용 군으로 "기말시험"에만 매핑한다(일반 "시험" 제외).
    expanded = expand_search_terms(["기말고사"])
    assert "기말시험" in expanded
    assert "시험" not in expanded  # tangential 시험 공지 차단

    expanded_mid = expand_search_terms(["중간고사"])
    assert "중간시험" in expanded_mid
    assert "시험" not in expanded_mid


def test_expand_search_terms_maps_slang_to_notice_terms() -> None:
    # 질문에 쓰는 말 → 공지 제목에 쓰는 말 (2026-11-08 평가 실패 사례)
    assert "생활관" in expand_search_terms(["긱사"])
    assert "학위수여식" in expand_search_terms(["졸업식"])
    assert "k-mooc" in expand_search_terms(["kmooc"])
    assert "졸업인증" in expand_search_terms(["space인증"])
    # 영문 "space" 단독은 aerospace 등에 걸려 넣지 않았다
    assert expand_search_terms(["space"]) == ["space"]


def test_expand_search_terms_keeps_unrelated_terms_untouched() -> None:
    # 동의어군에 없는 term은 그대로 두고 군 확장을 일으키지 않는다.
    assert expand_search_terms(["수강신청"]) == ["수강신청"]



def test_expand_search_terms_keeps_opposite_terms_apart() -> None:
    """개강과 종강은 뜻이 달라 서로 넓어지지 않고, 수업기간으로만 이어진다."""
    assert set(expand_search_terms(["개강"])) == {"개강", "수업기간"}
    assert set(expand_search_terms(["종강"])) == {"종강", "수업기간"}


def test_recency_boost_ignores_impossible_calendar_date() -> None:
    # normalize_date는 YYYY-MM-DD 형식만 보므로 11월 31일 같은 날짜가 그대로 들어올 수 있다.
    assert recency_boost("2026-11-31", date(2026, 11, 21)) == 0


def test_typed_search_ranks_body_match_above_partial_title_match() -> None:
    title_only = make_notice("title", "현장실습 상담 안내", content="문의 바랍니다.")
    in_body = make_notice("body", "합격자 사전교육", content="교육 전에 상담 설문지를 작성해 제출합니다.")

    typed = rank_notices([title_only, in_body], "상담 설문지", today=date(2026, 4, 24), typed=True)
    keywords = rank_notices([title_only, in_body], "상담 설문지", today=date(2026, 4, 24))

    assert [item.notice.id for item in typed] == ["body", "title"]
    # 챗봇 키워드 검색의 점수는 바뀌지 않는다.
    assert [item.notice.id for item in keywords] == ["title", "body"]


def test_rank_notices_ignores_spacing_of_long_terms() -> None:
    """검색어를 붙여 써도 제목에 띄어 쓴 공지가 제목 점수를 받는다(2026-12-15 챗봇 실패 사례)."""
    answer = make_notice("answer", "[2026학년도 동계] 겨울 계절학기 실시 안내", content="수업기간: 12월 28일부터")
    other = make_notice("other", "우수 수업 수기 공모전 개최 안내", content="수업 수기를 모집합니다.")

    for query in ("겨울계절학기 수업 시작", "겨울 계절학기 수업 시작"):
        ranked = rank_notices([other, answer], query, today=date(2026, 4, 24))
        assert [item.notice.id for item in ranked] == ["answer", "other"], query


def test_rank_notices_keeps_spacing_for_short_terms() -> None:
    """짧은 검색어는 이웃한 두 단어에 걸치지 않는다. "학과 제안"은 "과제"가 아니다."""
    across = make_notice("across", "학과 제안 접수")

    assert rank_notices([across], "과제", today=date(2026, 4, 24))[0].score == 0
