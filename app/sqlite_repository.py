from __future__ import annotations

import asyncio
import json
import logging
import sqlite3
from math import ceil
from pathlib import Path

from app.classification import (
    classify_notice_audience,
    classify_notice_source_groups,
    get_clean_categories,
    is_maha_channel,
    normalize_filter_value,
    should_use_source_filter,
)
from app.crawler.config import HUB_HIDDEN_SOURCE_NAMES, MAHA_SOURCE_NAMES
from app.config import get_settings
from app.db import connect, initialize_schema
from app.normalize import normalize_content_markdown
from app.notice_labels import normalize_target
from app.repository import (
    NoticeRepositoryError,
    NoticeSearchQuery,
    NoticeSearchResult,
)
from app.schemas import Notice, NoticeAttachment, NoticeFacets
from app.search import (
    compact,
    expand_search_terms,
    extract_search_terms,
    normalize_whitespace,
    query_term_groups,
    rank_notices,
)


logger = logging.getLogger("app.sqlite_repository")

SEARCH_CANDIDATE_LIMIT = 500
_SOURCE_DELIMITER = "\x1f"

# notice_facets_cache stores None (no filter) for audience/source_group as this
# empty-string sentinel, since the keys are NOT NULL TEXT primary-key columns.
_FACET_CACHE_NULL = ""


def _channel_clause(channel: str | None) -> tuple[str, list[object]]:
    """공지를 보여 줄 화면 조건(app/classification.py is_visible_in_channel과 같은 규칙).

    Notice Hub는 마하 전용 출처로만 수집된 공지를 빼고, 마하는 5개 대상 사이트 출처가 하나라도
    있는 공지만 남긴다. facet은 캐시가 Notice Hub 기준 하나라 늘 Notice Hub 조건으로 만든다.
    """
    if is_maha_channel(channel):
        names = sorted(MAHA_SOURCE_NAMES)
        marks = ", ".join("?" for _ in names)
        return (
            "EXISTS(SELECT 1 FROM notice_sources cs WHERE cs.notice_id = n.id "
            f"AND cs.source_name IN ({marks}))",
            list(names),
        )
    names = sorted(HUB_HIDDEN_SOURCE_NAMES)
    marks = ", ".join("?" for _ in names)
    return (
        "(NOT EXISTS(SELECT 1 FROM notice_sources cs WHERE cs.notice_id = n.id) "
        "OR EXISTS(SELECT 1 FROM notice_sources cs WHERE cs.notice_id = n.id "
        f"AND cs.source_name NOT IN ({marks})))",
        list(names),
    )


def _facet_cache_key(value: str | None) -> str:
    """Map None (no filter) to the cache's empty-string sentinel."""
    return value if value else _FACET_CACHE_NULL


class SqliteNoticeRepository:
    def __init__(self, db_path: str | Path | None = None) -> None:
        configured = db_path or get_settings().notice_db_path
        self.db_path = Path(configured).expanduser().resolve()
        self._schema_ready = False

    def _connect(self) -> sqlite3.Connection:
        try:
            conn = connect(self.db_path)
            if not self._schema_ready:
                initialize_schema(conn)
                self._schema_ready = True
            return conn
        except sqlite3.Error as exc:
            raise NoticeRepositoryError(
                f"공지 DB에 연결할 수 없습니다: {self.db_path}"
            ) from exc

    async def list_all(self) -> list[Notice]:
        return await asyncio.to_thread(self._list_all_sync)

    async def get_by_id(self, notice_id: str) -> Notice | None:
        return await asyncio.to_thread(self._get_by_id_sync, notice_id)

    async def search(self, query: NoticeSearchQuery) -> NoticeSearchResult:
        return await asyncio.to_thread(self._search_sync, query)

    def _list_all_sync(self) -> list[Notice]:
        conn = self._connect()
        try:
            return _fetch_all(conn)
        except sqlite3.Error as exc:
            raise NoticeRepositoryError("공지 DB 조회 중 오류가 발생했습니다.") from exc
        finally:
            conn.close()

    def _get_by_id_sync(self, notice_id: str) -> Notice | None:
        conn = self._connect()
        try:
            return _fetch_one(conn, notice_id)
        except sqlite3.Error as exc:
            raise NoticeRepositoryError("공지 DB 조회 중 오류가 발생했습니다.") from exc
        finally:
            conn.close()

    def _search_sync(self, query: NoticeSearchQuery) -> NoticeSearchResult:
        conn = self._connect()
        try:
            return _search(conn, query)
        except sqlite3.Error as exc:
            raise NoticeRepositoryError("공지 DB 조회 중 오류가 발생했습니다.") from exc
        finally:
            conn.close()


def _search(conn: sqlite3.Connection, query: NoticeSearchQuery) -> NoticeSearchResult:
    audience = normalize_filter_value(query.audience_group)
    requested_source_group = normalize_filter_value(query.source_group)
    source = normalize_filter_value(query.source)
    category = normalize_filter_value(query.category)
    department = normalize_filter_value(query.department)
    target = normalize_target(query.target)
    source_filter_enabled = should_use_source_filter(query.audience_group)

    facets, effective_source_group = _resolve_facets(
        conn,
        audience=audience,
        requested_source_group=requested_source_group,
        source_filter_enabled=source_filter_enabled,
    )

    where_clauses, params = _build_main_where(
        audience=audience,
        source_group=effective_source_group,
        source=source if source_filter_enabled else None,
        category=category,
        department=department,
        target=target,
        channel=query.channel,
    )

    page_size = max(1, query.page_size)
    page = max(1, query.page)

    if query.q and normalize_whitespace(query.q):
        items, total = _search_with_query(
            conn,
            where_clauses=where_clauses,
            params=params,
            q=query.q,
            typed=query.typed,
            page=page,
            page_size=page_size,
        )
    else:
        items, total = _paginate_no_query(
            conn,
            where_clauses=where_clauses,
            params=params,
            page=page,
            page_size=page_size,
        )

    return NoticeSearchResult(
        items=items,
        total=total,
        facets=facets,
        effective_source_group=effective_source_group,
    )


def _append_group_filters(
    clauses: list[str],
    params: list[object],
    *,
    audience: str | None,
    source_group: str | None,
    channel: str | None = None,
) -> None:
    """화면·대상 그룹·출처 그룹 조건을 붙인다. 본 검색과 facet 집계가 같은 조건을 쓴다."""
    channel_sql, channel_params = _channel_clause(channel)
    clauses.append(channel_sql)
    params.extend(channel_params)
    if audience:
        clauses.append("n.audience_group = ?")
        params.append(audience)
    if source_group:
        clauses.append(
            "EXISTS(SELECT 1 FROM notice_source_groups sg "
            "WHERE sg.notice_id = n.id AND sg.source_group = ?)"
        )
        params.append(source_group)


def _build_main_where(
    *,
    audience: str | None,
    source_group: str | None,
    source: str | None,
    category: str | None,
    department: str | None,
    target: str | None,
    channel: str | None = None,
) -> tuple[list[str], list[object]]:
    clauses: list[str] = []
    params: list[object] = []
    _append_group_filters(
        clauses, params, audience=audience, source_group=source_group, channel=channel
    )
    if source:
        clauses.append(
            "EXISTS(SELECT 1 FROM notice_sources s "
            "WHERE s.notice_id = n.id AND s.source_name = ?)"
        )
        params.append(source)
    if category:
        clauses.append("n.category = ?")
        params.append(category)
    if department:
        clauses.append("n.department = ?")
        params.append(department)
    if target:
        # 라벨이 없는 공지는 target과 무관하게 보인다. 라벨이 있으면 ingest가
        # covers()로 미리 계산한 notice_label_targets에 그 target이 있어야 한다.
        clauses.append(
            "(NOT EXISTS(SELECT 1 FROM notice_labels l WHERE l.notice_id = n.id) "
            "OR EXISTS(SELECT 1 FROM notice_label_targets t "
            "WHERE t.notice_id = n.id AND t.target = ?))"
        )
        params.append(target)
    return clauses, params


def _paginate_no_query(
    conn: sqlite3.Connection,
    *,
    where_clauses: list[str],
    params: list[object],
    page: int,
    page_size: int,
) -> tuple[list[Notice], int]:
    where_sql = (" WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
    total = conn.execute(
        f"SELECT COUNT(*) FROM notices n{where_sql}",
        params,
    ).fetchone()[0]

    total_pages = max(1, ceil(total / page_size))
    current_page = min(page, total_pages)
    offset = (current_page - 1) * page_size

    rows = conn.execute(
        f"""
        SELECT id, title, content, url, category, department,
               published_at, audience_group, source_group, content_markdown
        FROM notices n
        {where_sql}
        ORDER BY published_at DESC, title ASC, id ASC
        LIMIT ? OFFSET ?
        """,
        [*params, page_size, offset],
    ).fetchall()
    return _rows_to_notices(conn, rows), total


_LIKE_ESCAPE_CLAUSE = "ESCAPE '\\'"


def _like_contains(text: str) -> str:
    """LIKE '%text%' 패턴. text 안의 \\, %, _는 escape해 글자 그대로 찾는다."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _search_with_query(
    conn: sqlite3.Connection,
    *,
    where_clauses: list[str],
    params: list[object],
    q: str,
    typed: bool,
    page: int,
    page_size: int,
) -> tuple[list[Notice], int]:
    normalized = normalize_whitespace(q).lower()
    compact_query = compact(normalized)
    terms = expand_search_terms(extract_search_terms(q))

    # phrase + 각 term을 OR로 합친다. 이전엔 AND여서 본문에 phrase가 그대로 등장하지
    # 않으면 결과가 0건이 되는 P0 버그가 있었다.
    # 검색어의 %·_는 글자 그대로 찾는다(_like_contains). 와일드카드로 두면 상관없는 최신 공지가
    # 후보 상한을 채워 그 글자가 실제로 든 공지가 빠진다.
    candidate_or_parts: list[str] = [
        f"n.searchable_text LIKE ? {_LIKE_ESCAPE_CLAUSE}",
        f"n.searchable_compact LIKE ? {_LIKE_ESCAPE_CLAUSE}",
    ]
    candidate_params: list[object] = [
        _like_contains(normalized),
        _like_contains(compact_query),
    ]
    for term in terms:
        candidate_or_parts.append(f"n.searchable_text LIKE ? {_LIKE_ESCAPE_CLAUSE}")
        candidate_or_parts.append(f"n.searchable_compact LIKE ? {_LIKE_ESCAPE_CLAUSE}")
        candidate_params.extend([_like_contains(term), _like_contains(compact(term))])

    candidate_clause = "(" + " OR ".join(candidate_or_parts) + ")"

    # 외부 filter(audience/source_group/...)는 AND, 키워드 매칭은 OR group.
    filter_parts = [*where_clauses, candidate_clause]
    where_sql = " WHERE " + " AND ".join(filter_parts)

    # 최신순으로만 상한까지 자르면 흔한 단어 하나만 걸린 최신 공지가 자리를 채워, 검색어가 모두 본문에 든
    # 공지가 빠진다. 사이트 검색에서는 검색어를 많이 담은 공지부터 남긴다.
    order_sql = ""
    order_params: list[object] = []
    if typed:
        matches = [f"(n.searchable_compact LIKE ? {_LIKE_ESCAPE_CLAUSE})"]
        order_params.append(_like_contains(compact_query))
        for members in query_term_groups(q):
            likes = [f"n.searchable_text LIKE ? {_LIKE_ESCAPE_CLAUSE}" for _ in members]
            matches.append(f"({' OR '.join(likes)})")
            order_params.extend(_like_contains(member) for member in members)
        order_sql = f"{' + '.join(matches)} DESC, "

    rows = conn.execute(
        f"""
        SELECT id, title, content, url, category, department,
               published_at, audience_group, source_group,
               searchable_text, searchable_compact, content_markdown
        FROM notices n
        {where_sql}
        ORDER BY {order_sql}published_at DESC, title ASC, id ASC
        LIMIT ?
        """,
        [*params, *candidate_params, *order_params, SEARCH_CANDIDATE_LIMIT],
    ).fetchall()

    candidates = _rows_to_notices(conn, rows)
    matched = _apply_text_filter(
        candidates,
        rows,
        normalized=normalized,
        compact_query=compact_query,
        terms=terms,
    )

    ranked = rank_notices(matched, q, typed=typed)
    # total은 실제로 순위를 매긴 결과 수다. 메모리 보호로 SEARCH_CANDIDATE_LIMIT건만
    # 후보로 읽으므로, SQL COUNT 전체를 total로 주면 상한 뒤쪽 페이지가 빈 목록이 된다.
    total = len(ranked)
    total_pages = max(1, ceil(total / page_size))
    current_page = min(max(1, page), total_pages)
    start = (current_page - 1) * page_size
    end = start + page_size
    items = [item.notice for item in ranked[start:end]]
    return items, total


def _apply_text_filter(
    notices: list[Notice],
    rows: list[sqlite3.Row],
    *,
    normalized: str,
    compact_query: str,
    terms: list[str],
) -> list[Notice]:
    if not normalized and not terms:
        return notices

    matched: list[Notice] = []
    for notice, row in zip(notices, rows, strict=True):
        searchable = row["searchable_text"] or ""
        compact_searchable = row["searchable_compact"] or ""

        if normalized and normalized in searchable:
            matched.append(notice)
            continue
        if compact_query and compact_query in compact_searchable:
            matched.append(notice)
            continue

        if not terms:
            continue

        # 한 term이라도 매치하면 후보로 인정한다. 최종 순위는 rank_notices의
        # 가중 점수 (title 7, tags 3, source/category 2, content 1) + recency boost가 결정.
        # 이전엔 min(2, len(terms)) 빡빡한 필터가 후보를 너무 잘라냈다.
        for term in terms:
            if term in searchable:
                matched.append(notice)
                break
            compact_term = compact(term)
            if compact_term and compact_term in compact_searchable:
                matched.append(notice)
                break
    return matched


def _resolve_facets(
    conn: sqlite3.Connection,
    *,
    audience: str | None,
    requested_source_group: str | None,
    source_filter_enabled: bool,
) -> tuple[NoticeFacets, str | None]:
    """Return facets for this query, preferring the ingest-time cache.

    Facets only change when the data changes (i.e. on ingest), so they are
    precomputed once per (audience, source_group) combination and stored in
    ``notice_facets_cache``. On a cache miss (legacy DB, unknown audience) we
    fall back to computing them live so behaviour is unchanged.
    """
    cached = _facets_from_cache(
        conn,
        audience=audience,
        requested_source_group=requested_source_group,
        source_filter_enabled=source_filter_enabled,
    )
    if cached is not None:
        return cached
    return _compute_facets_live(
        conn,
        audience=audience,
        requested_source_group=requested_source_group,
        source_filter_enabled=source_filter_enabled,
    )


def _compute_facet_bundle(
    conn: sqlite3.Connection,
    *,
    audience: str | None,
    source_group: str | None,
    source_filter_enabled: bool,
) -> dict[str, list[str]]:
    """Single source of truth for a facet payload (keys match NoticeFacets).

    Both the read-time live fallback (_compute_facets_live) and the ingest-time
    precompute (build_and_store_facets) build payloads through this function, so
    the cached and freshly-computed shapes cannot drift apart.
    """
    return {
        "audienceGroups": _query_audience_groups(conn),
        "sourceGroups": _query_source_groups(conn, audience),
        "sources": (
            _query_sources(conn, audience, source_group)
            if source_filter_enabled
            else []
        ),
        "categories": _query_categories(conn, audience, source_group),
        "departments": _query_departments(conn, audience, source_group),
    }


def _compute_facets_live(
    conn: sqlite3.Connection,
    *,
    audience: str | None,
    requested_source_group: str | None,
    source_filter_enabled: bool,
) -> tuple[NoticeFacets, str | None]:
    source_groups_in_audience = _query_source_groups(conn, audience)
    effective_source_group = (
        requested_source_group
        if requested_source_group and requested_source_group in source_groups_in_audience
        else None
    )
    bundle = _compute_facet_bundle(
        conn,
        audience=audience,
        source_group=effective_source_group,
        source_filter_enabled=source_filter_enabled,
    )
    return NoticeFacets(**bundle), effective_source_group


def _facets_from_cache(
    conn: sqlite3.Connection,
    *,
    audience: str | None,
    requested_source_group: str | None,
    source_filter_enabled: bool,
) -> tuple[NoticeFacets, str | None] | None:
    base = _read_facet_row(conn, audience, None)
    if base is None:
        return None
    source_groups_in_audience = base.get("sourceGroups", [])
    effective_source_group = (
        requested_source_group
        if requested_source_group and requested_source_group in source_groups_in_audience
        else None
    )
    # audienceGroups (global) and sourceGroups (audience-level) are identical
    # across every source_group row for an audience, so the effective row holds
    # a complete, correct bundle on its own.
    payload = (
        base
        if effective_source_group is None
        else _read_facet_row(conn, audience, effective_source_group)
    )
    if payload is None:
        return None
    facets = NoticeFacets(
        audienceGroups=payload.get("audienceGroups", []),
        sourceGroups=payload.get("sourceGroups", []),
        # Re-gate defensively; matches the live path's source_filter_enabled.
        sources=payload.get("sources", []) if source_filter_enabled else [],
        categories=payload.get("categories", []),
        departments=payload.get("departments", []),
    )
    return facets, effective_source_group


def _read_facet_row(
    conn: sqlite3.Connection, audience: str | None, source_group: str | None
) -> dict | None:
    try:
        row = conn.execute(
            "SELECT payload FROM notice_facets_cache "
            "WHERE audience = ? AND source_group = ?",
            (_facet_cache_key(audience), _facet_cache_key(source_group)),
        ).fetchone()
    except sqlite3.Error as exc:
        # Abnormal: the cache table is unreadable (corruption, locking, etc.).
        # A normal cache miss is `row is None` below and stays silent.
        logger.warning(
            "facet cache read failed (audience=%r, source_group=%r); "
            "falling back to live computation: %s",
            audience,
            source_group,
            exc,
        )
        return None
    if row is None:
        return None
    try:
        payload = json.loads(row[0])
    except (TypeError, ValueError) as exc:
        logger.warning(
            "facet cache payload is corrupt (audience=%r, source_group=%r); "
            "falling back to live computation: %s",
            audience,
            source_group,
            exc,
        )
        return None
    return payload if isinstance(payload, dict) else None


def build_and_store_facets(conn: sqlite3.Connection) -> None:
    """Precompute facets for every (audience, source_group) combination.

    Called from ingest after the notices are written. The combination space is
    bounded (audiences come from a fixed list, source groups from another), so
    this runs once per ingest instead of on every API request. The rebuild
    (DELETE + INSERT) runs in a single transaction so the cache is never left
    partially populated.
    """
    present_audiences = [
        row[0]
        for row in conn.execute(
            "SELECT DISTINCT n.audience_group FROM notices n "
            f"WHERE n.audience_group IS NOT NULL AND {_channel_clause(None)[0]}",
            _channel_clause(None)[1],
        ).fetchall()
        if row[0]
    ]

    rows: list[tuple[str, str, str]] = []
    for audience in [None, *present_audiences]:
        source_filter_enabled = should_use_source_filter(audience)
        source_groups_in_audience = _query_source_groups(conn, audience)
        for source_group in [None, *source_groups_in_audience]:
            payload = _compute_facet_bundle(
                conn,
                audience=audience,
                source_group=source_group,
                source_filter_enabled=source_filter_enabled,
            )
            rows.append(
                (
                    _facet_cache_key(audience),
                    _facet_cache_key(source_group),
                    json.dumps(payload, ensure_ascii=False),
                )
            )

    conn.execute("BEGIN")
    try:
        conn.execute("DELETE FROM notice_facets_cache")
        if rows:
            conn.executemany(
                "INSERT OR REPLACE INTO notice_facets_cache "
                "(audience, source_group, payload) VALUES (?, ?, ?)",
                rows,
            )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise


def _query_audience_groups(conn: sqlite3.Connection) -> list[str]:
    from app.classification import AUDIENCE_GROUP_ORDER

    channel_sql, channel_params = _channel_clause(None)
    rows = conn.execute(
        "SELECT DISTINCT n.audience_group FROM notices n "
        f"WHERE n.audience_group IS NOT NULL AND {channel_sql}",
        channel_params,
    ).fetchall()
    present = {row[0] for row in rows if row[0]}
    return [group for group in AUDIENCE_GROUP_ORDER if group in present]


def _query_source_groups(conn: sqlite3.Connection, audience: str | None) -> list[str]:
    from app.classification import SOURCE_GROUP_ORDER, ordered_by_known_groups

    channel_sql, channel_params = _channel_clause(None)
    if audience:
        rows = conn.execute(
            f"""
            SELECT DISTINCT sg.source_group
            FROM notice_source_groups sg
            JOIN notices n ON n.id = sg.notice_id
            WHERE n.audience_group = ? AND {channel_sql}
            """,
            (audience, *channel_params),
        ).fetchall()
    else:
        rows = conn.execute(
            f"""
            SELECT DISTINCT sg.source_group
            FROM notice_source_groups sg
            JOIN notices n ON n.id = sg.notice_id
            WHERE {channel_sql}
            """,
            channel_params,
        ).fetchall()
    present = [row[0] for row in rows if row[0]]
    return ordered_by_known_groups(present, SOURCE_GROUP_ORDER)


def _query_sources(
    conn: sqlite3.Connection,
    audience: str | None,
    source_group: str | None,
) -> list[str]:
    base = (
        "SELECT n.id, n.title, n.category, "
        "GROUP_CONCAT(s.source_name, ?) AS sources "
        "FROM notices n JOIN notice_sources s ON s.notice_id = n.id"
    )
    clauses: list[str] = []
    params: list[object] = [_SOURCE_DELIMITER]
    _append_group_filters(clauses, params, audience=audience, source_group=source_group)
    if clauses:
        base += " WHERE " + " AND ".join(clauses)
    base += " GROUP BY n.id"

    collected: set[str] = set()
    for row in conn.execute(base, params):
        sources = [s for s in row["sources"].split(_SOURCE_DELIMITER) if s]
        scoped: list[str] = []
        for src in sources:
            synth = Notice(
                id="",
                title=row["title"] or "",
                content="",
                category=row["category"],
                source=src,
                sources=[src],
            )
            if audience and classify_notice_audience(synth) != audience:
                continue
            if source_group and source_group not in classify_notice_source_groups(synth):
                continue
            scoped.append(src)
        collected.update(scoped if scoped else sources)
    return sorted(collected)


def _query_categories(
    conn: sqlite3.Connection,
    audience: str | None,
    source_group: str | None,
) -> list[str]:
    base = "SELECT n.category FROM notices n"
    clauses: list[str] = ["n.category IS NOT NULL"]
    params: list[object] = []
    _append_group_filters(clauses, params, audience=audience, source_group=source_group)
    base += " WHERE " + " AND ".join(clauses)

    notices_with_category = [
        Notice(
            id="",
            title="",
            content="",
            category=row[0],
        )
        for row in conn.execute(base, params)
    ]
    return get_clean_categories(notices_with_category)


def _query_departments(
    conn: sqlite3.Connection,
    audience: str | None,
    source_group: str | None,
) -> list[str]:
    base = "SELECT DISTINCT n.department FROM notices n"
    clauses: list[str] = ["n.department IS NOT NULL"]
    params: list[object] = []
    _append_group_filters(clauses, params, audience=audience, source_group=source_group)
    base += " WHERE " + " AND ".join(clauses)
    rows = conn.execute(base, params).fetchall()
    return sorted({row[0] for row in rows if row[0]})


def _rows_to_notices(
    conn: sqlite3.Connection, rows: list[sqlite3.Row]
) -> list[Notice]:
    if not rows:
        return []
    notice_ids = [row["id"] for row in rows]
    placeholders = ",".join("?" for _ in notice_ids)

    sources_map = _gather_grouped(
        conn,
        f"SELECT notice_id, source_name FROM notice_sources "
        f"WHERE notice_id IN ({placeholders}) ORDER BY notice_id, source_order",
        notice_ids,
        "source_name",
    )
    source_groups_map = _gather_grouped(
        conn,
        f"SELECT notice_id, source_group FROM notice_source_groups "
        f"WHERE notice_id IN ({placeholders}) ORDER BY notice_id, source_group_order",
        notice_ids,
        "source_group",
    )
    attachments_map: dict[str, list[NoticeAttachment]] = {}
    for row in conn.execute(
        f"SELECT notice_id, name, url FROM notice_attachments "
        f"WHERE notice_id IN ({placeholders}) ORDER BY notice_id, attachment_order",
        notice_ids,
    ):
        attachments_map.setdefault(row["notice_id"], []).append(
            NoticeAttachment(name=row["name"], url=row["url"])
        )
    tags_map = _gather_grouped(
        conn,
        f"SELECT notice_id, tag FROM notice_tags "
        f"WHERE notice_id IN ({placeholders}) ORDER BY notice_id, tag_order",
        notice_ids,
        "tag",
    )
    labels_map: dict[str, tuple[list[str], list[str]]] = {}
    for row in conn.execute(
        f"SELECT notice_id, audiences_json, excludes_json FROM notice_labels "
        f"WHERE notice_id IN ({placeholders})",
        notice_ids,
    ):
        labels_map[row["notice_id"]] = (
            json.loads(row["audiences_json"]),
            json.loads(row["excludes_json"]),
        )
    return [
        _row_to_notice(
            row, sources_map, source_groups_map, attachments_map, tags_map, labels_map
        )
        for row in rows
    ]


def _gather_grouped(
    conn: sqlite3.Connection,
    query: str,
    params: list[str],
    value_column: str,
) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for row in conn.execute(query, params):
        result.setdefault(row["notice_id"], []).append(row[value_column])
    return result


def _fetch_all(conn: sqlite3.Connection) -> list[Notice]:
    rows = conn.execute(
        """
        SELECT id, title, content, url, category, department,
               published_at, audience_group, source_group, content_markdown
        FROM notices
        ORDER BY published_at DESC, id ASC
        """
    ).fetchall()
    return _rows_to_notices(conn, rows)


def _fetch_one(conn: sqlite3.Connection, notice_id: str) -> Notice | None:
    row = conn.execute(
        """
        SELECT id, title, content, url, category, department,
               published_at, audience_group, source_group, content_markdown
        FROM notices WHERE id = ?
        """,
        (notice_id,),
    ).fetchone()
    if not row:
        return None
    notices = _rows_to_notices(conn, [row])
    return notices[0] if notices else None


def _row_to_notice(
    row: sqlite3.Row,
    sources_map: dict[str, list[str]],
    source_groups_map: dict[str, list[str]],
    attachments_map: dict[str, list[NoticeAttachment]],
    tags_map: dict[str, list[str]],
    labels_map: dict[str, tuple[list[str], list[str]]],
) -> Notice:
    notice_id = row["id"]
    sources = sources_map.get(notice_id, [])
    source_groups = source_groups_map.get(notice_id, [])
    audience_group = _column_or_none(row, "audience_group")
    representative_source_group = _column_or_none(row, "source_group")
    # content_markdown is precomputed at ingest; only legacy rows that bypassed
    # ingest (NULL column) need normalizing on read.
    precomputed_markdown = _column_or_none(row, "content_markdown")
    label = labels_map.get(notice_id)
    content = (
        precomputed_markdown
        if precomputed_markdown is not None
        else normalize_content_markdown(row["content"])
    )
    return Notice(
        id=notice_id,
        title=row["title"],
        content=content,
        url=row["url"],
        source=sources[0] if sources else None,
        sources=sources or None,
        audienceGroup=audience_group,
        sourceGroup=representative_source_group,
        sourceGroups=source_groups,
        category=row["category"],
        department=row["department"],
        date=row["published_at"],
        tags=tags_map.get(notice_id, []),
        attachments=attachments_map.get(notice_id, []),
        targetAudiences=label[0] if label else None,
        targetExcludes=label[1] if label else [],
    )


def _column_or_none(row: sqlite3.Row, key: str) -> str | None:
    try:
        return row[key]
    except (IndexError, KeyError):
        return None
