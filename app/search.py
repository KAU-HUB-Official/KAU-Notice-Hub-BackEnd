from __future__ import annotations

from dataclasses import dataclass
from datetime import date as date_cls, datetime
import re

from app.classification import (
    classify_notice_audience,
    classify_notice_source_groups,
    compact,
    get_notice_source_names,
    normalize_facet_value,
    normalize_filter_value,
    normalize_whitespace,
)
from app.privacy import mask_personal_identifiers
from app.schemas import Notice


SEARCH_STOP_WORDS = {
    "공지",
    "공지사항",
    "정보",
    "내용",
    "관련",
    "문의",
    "질문",
    "알려줘",
    "알려주세요",
    "보여줘",
    "보여주세요",
    "뭐야",
    "무엇",
    "뭔지",
    "정리",
    "요약",
    "최신",
    "최근",
    "확인",
    "안내",
    "좀",
    "해줘",
    "해주세요",
    "please",
    "show",
    "find",
    "about",
    "latest",
    "info",
}


# 사이트 검색창에만 쓰는 가산점(rank_notices의 typed_query). 제목 점수(7)가 커서, 검색어가 모두 본문에 든
# 공지가 제목에 한 단어만 걸린 공지보다 뒤로 밀리는 것을 막는다.
EXTRA_TERM_SCORE = 5  # 검색어를 둘째부터 하나 더 담을 때마다
PHRASE_SCORE = 10  # 여러 단어 검색어가 그대로 이어서 나올 때

# 이 글자 수 이상인 검색어는 띄어쓰기가 달라도 같은 말로 본다("겨울계절학기" = "겨울 계절학기").
# 짧은 검색어까지 그러면 "학과 제안"이 "과제"에 걸리는 식으로 이웃한 단어끼리 잘못 이어진다.
SPACING_INSENSITIVE_MIN_LENGTH = 4


@dataclass(frozen=True)
class RankedNotice:
    notice: Notice
    score: int


def extract_search_terms(input_value: str | None = None) -> list[str]:
    normalized_input = normalize_whitespace(input_value or "")
    if not normalized_input:
        return []

    raw_tokens = [
        token.strip()
        for token in re.split(r"[^\w]+", normalized_input.lower(), flags=re.UNICODE)
        if token.strip()
    ]
    if not raw_tokens:
        return []

    significant = [
        token
        for token in raw_tokens
        if token not in SEARCH_STOP_WORDS and not (len(token) == 1 and not token.isdigit())
    ]
    selected = significant if significant else raw_tokens

    seen: set[str] = set()
    terms: list[str] = []
    for token in selected:
        if token in seen:
            continue
        seen.add(token)
        terms.append(token)
    return terms


def build_search_text(notice: Notice) -> str:
    # 검색 인덱스에서 학번과 이름을 가린다. 본문 마스킹(PRIVACY_MASK_BODY)을
    # 꺼도 인덱스는 여기서 가려진다. SQLite 적재(app/ingest.py)와 JSON 폴백 검색이
    # 함께 쓰는 관문이라, 이 한 곳만 막으면 두 경로 모두 학번으로 사람을 찾을 수 없다.
    values = [
        mask_personal_identifiers(notice.title),
        mask_personal_identifiers(notice.content),
        classify_notice_audience(notice),
        *classify_notice_source_groups(notice),
        normalize_facet_value(notice.source),
        normalize_facet_value(notice.department),
        normalize_facet_value(notice.category),
        *get_notice_source_names(notice),
        *notice.tags,
    ]
    return "\n".join(value for value in values if value).lower()


def compact_search_text(searchable_text: str) -> str:
    return compact(searchable_text)


# 같은 의미군의 term들. 사용자가 한 표현만 검색해도 다른 표현이 들어간 공지가
# 매치되도록 SQL candidate 단계에서 OR로 확장된다.
SYNONYM_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"기숙사", "생활관", "긱사"}),
    frozenset({"공모전", "대회", "경진대회", "공모"}),
    frozenset({"장학", "장학금", "장학생"}),
    frozenset({"입시", "입학", "신입생"}),
    # "기말고사"는 공지의 "기말시험"과 동의어다. 일반 "시험"까지 끌어오면
    # 무관한 시험(시험부 제작, 시험기간 행사 등)이 섞이므로 좁은 전용 군으로 둔다.
    frozenset({"기말고사", "기말시험"}),
    frozenset({"중간고사", "중간시험"}),
    frozenset({"시험", "기말시험", "중간시험"}),
    frozenset({"박람회", "설명회"}),
    frozenset({"AI융합대", "AI융합대학", "AI융합"}),
    frozenset({"항공경영대", "항공경영대학", "항공·경영대학"}),
    frozenset({"공과대", "공과대학"}),
    frozenset({"휴학", "휴학신청"}),
    frozenset({"복학", "복학신청"}),
    frozenset({"채용", "모집", "선발"}),
    frozenset({"인턴", "인턴십"}),
    # 2026-11-08 추가: 질문에 쓰는 말과 공지 제목에 쓰는 말이 다른 경우. 생성 질문 510개·실사용자 질문 156개
    # 평가에서 후보 15개 밖으로 밀린 사례로 골랐다(PaperWork 노트 25). "space"만 따로 넣으면
    # aerospace 등 무관한 공지 67건에 걸려 space인증 형태만 넣는다.
    frozenset({"졸업식", "학위수여식", "학위식"}),
    frozenset({"졸업인증", "졸업인증제", "space인증", "스페이스", "스페이스인증"}),
    frozenset({"k-mooc", "kmooc", "mooc", "케이묵", "케이무크"}),
    frozenset({"드랍", "드롭", "수강취소", "수강철회", "수강신청 취소"}),
    frozenset({"복전", "복수전공"}),
    frozenset({"소웨", "소웨과", "소프트웨어학과"}),
    frozenset({"학사경고", "성적경고", "학점경고"}),
    frozenset({"교환학생", "파견학생"}),
    frozenset({"축제", "활공제"}),
    frozenset({"프린트", "프린터", "출력실"}),
    frozenset({"와이파이", "wifi", "무선랜", "인터넷 설정"}),
    # 개강과 종강은 뜻이 달라 묶지 않는다. 날짜가 "수업기간"으로 적힌 공지만 잇는다.
    # 단어는 처음 맞는 묶음만 쓰므로 "수업기간"으로 물으면 위쪽 묶음의 "개강"으로만 넓어진다.
    frozenset({"개강", "수업기간"}),
    frozenset({"종강", "수업기간"}),
)


def expand_search_terms(terms: list[str]) -> list[str]:
    """`SYNONYM_GROUPS`에 해당하는 term을 같은 군의 다른 표현으로 확장한다.

    중복은 case-insensitive 기준으로 제거하고, 원래 term 순서를 보존한다.
    """
    expanded: list[str] = []
    seen: set[str] = set()
    for term in terms:
        if not term:
            continue
        lower = term.lower()
        if lower in seen:
            continue
        seen.add(lower)
        expanded.append(term)
        matched_group: frozenset[str] | None = None
        for group in SYNONYM_GROUPS:
            if lower in {member.lower() for member in group}:
                matched_group = group
                break
        if matched_group is None:
            continue
        for synonym in matched_group:
            if synonym.lower() in seen:
                continue
            seen.add(synonym.lower())
            expanded.append(synonym)
    return expanded


def recency_boost(notice_date: str, today: date_cls | None = None) -> int:
    # normalize_date는 형식(YYYY-MM-DD)만 보므로 2026-11-31 같은 날짜가 들어올 수 있다.
    # 읽을 수 없는 날짜는 최신성 가산·감산 없이 0점으로 둔다(to_comparable_date와 같은 처리).
    try:
        parsed = datetime.fromisoformat(notice_date).date()
    except ValueError:
        return 0
    reference = today or date_cls.today()
    delta_days = (reference - parsed).days
    if delta_days < 0:
        return 0
    if delta_days <= 7:
        return 5
    if delta_days <= 30:
        return 3
    if delta_days <= 90:
        return 1
    if delta_days > 365:
        return -2
    return 0


def filter_notices(
    notices: list[Notice],
    *,
    q: str | None = None,
    source: str | None = None,
    department: str | None = None,
    category: str | None = None,
) -> list[Notice]:
    source_filter = normalize_filter_value(source)
    department_filter = normalize_filter_value(department)
    category_filter = normalize_filter_value(category)
    terms = extract_search_terms(q)
    normalized_query = normalize_whitespace(q or "").lower()
    compact_query = compact(normalized_query)

    filtered: list[Notice] = []
    for notice in notices:
        source_names = get_notice_source_names(notice)
        notice_department = normalize_facet_value(notice.department)
        notice_category = normalize_facet_value(notice.category)

        if source_filter and source_filter not in source_names:
            continue

        if department_filter and notice_department != department_filter:
            continue

        if category_filter and notice_category != category_filter:
            continue

        if not normalized_query:
            filtered.append(notice)
            continue

        searchable = build_search_text(notice)
        if normalized_query in searchable:
            filtered.append(notice)
            continue

        compact_searchable = compact(searchable)
        if compact_query and compact_query in compact_searchable:
            filtered.append(notice)
            continue

        if not terms:
            continue

        matched_count = 0
        for term in terms:
            if term in searchable:
                matched_count += 1
                continue

            compact_term = compact(term)
            if compact_term and compact_term in compact_searchable:
                matched_count += 1

        required_matches = min(2, len(terms))
        if matched_count >= required_matches:
            filtered.append(notice)

    return filtered


def to_comparable_date(value: str | None = None) -> float:
    if not value:
        return 0

    try:
        return datetime.fromisoformat(value).timestamp()
    except ValueError:
        return 0


def query_term_groups(q: str | None) -> list[list[str]]:
    """질의어를 동의어군 단위로 묶는다.

    각 그룹은 `score_by_groups`에서 한 번만 가산된다. 후보 선정은 동의어를 모두
    OR로 펼치지만(recall), 점수는 그룹당 1회만 줘서 "장학금"과 그 부분문자열
    "장학"이 같은 글자를 두 번 가산하는 문제를 막는다.
    """
    groups: list[list[str]] = []
    used: set[str] = set()
    for term in extract_search_terms(q):
        low = term.strip().lower()
        if not low or low in used:
            continue
        members = {low}
        for group in SYNONYM_GROUPS:
            if low in {member.lower() for member in group}:
                members |= {member.lower() for member in group}
                break
        used |= members
        groups.append(sorted(members))
    return groups


def _contains_any(text: str, members: list[str]) -> bool:
    """검색어(동의어 포함) 중 하나라도 text에 있는지 본다. 긴 검색어는 띄어쓰기를 무시하고도 찾는다."""
    if any(member in text for member in members):
        return True
    compact_members = [
        joined for joined in map(compact, members) if len(joined) >= SPACING_INSENSITIVE_MIN_LENGTH
    ]
    if not compact_members:
        return False
    compact_text = compact(text)
    return any(member in compact_text for member in compact_members)


def score_by_groups(
    notice: Notice,
    groups: list[list[str]],
    today: date_cls | None = None,
    typed_query: str | None = None,
) -> int:
    """동의어 그룹 단위 점수. 그룹 내 어떤 동의어가 매칭되든 필드당 1회만 가산한다.

    typed_query(공백·구두점을 뺀 검색어)를 주면 본문까지 검색어를 얼마나 담았는지도 가산한다.
    """
    if not groups:
        return 0

    title = notice.title.lower()
    content = notice.content.lower()
    source = (normalize_facet_value(notice.source) or "").lower()
    category = (normalize_facet_value(notice.category) or "").lower()
    tags = " ".join(notice.tags).lower()
    full_text = build_search_text(notice)

    score = 0
    matched_groups = 0
    for members in groups:
        if not _contains_any(full_text, members):
            continue
        matched_groups += 1
        score += 1
        if _contains_any(title, members):
            score += 7
        if any(member in tags for member in members):
            score += 3
        if any(member in source or member in category for member in members):
            score += 2
        if _contains_any(content, members):
            score += 1

    if typed_query and matched_groups > 1:
        score += EXTRA_TERM_SCORE * (matched_groups - 1)
        if typed_query in compact(full_text):
            score += PHRASE_SCORE

    if score > 0 and notice.date:
        score += recency_boost(notice.date, today)

    return score


def rank_notices(
    notices: list[Notice],
    q: str | None = None,
    today: date_cls | None = None,
    *,
    typed: bool = False,
) -> list[RankedNotice]:
    """관련도와 최신성으로 정렬한다. typed는 q가 사용자가 검색창에 친 말 그대로일 때 True.

    챗봇은 LLM이 뽑은 키워드를 나열해 검색하므로 False로 둔다. "수강신청 학점"이 우연히 이어진
    학점교류 공지가 수강신청 안내를 밀어낸다.
    """
    # 후보 선정(_search_with_query)과 동일하게 동의어를 점수에 반영하되,
    # 그룹당 1회만 가산한다. 확장하지 않으면 "기말고사" 질의에서 "기말시험"
    # 공지가 점수 0으로 밀리고, 중복 가산하면 본문에 키워드가 여러 번 든
    # 오래된 공지가 최신 공지를 역전한다.
    groups = query_term_groups(q)
    typed_query = compact(normalize_whitespace(q or "").lower()) if typed else None
    ranked = [
        RankedNotice(notice=notice, score=score_by_groups(notice, groups, today, typed_query))
        for notice in notices
    ]
    return sorted(
        ranked,
        key=lambda item: (
            -(item.score if groups else 0),
            -to_comparable_date(item.notice.date),
            item.notice.title,
        ),
    )

