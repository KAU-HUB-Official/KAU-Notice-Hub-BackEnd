"""제목만 같아서 옛 공지에 합쳐져 버린 공지를 다시 읽어 별도 공지로 되살린다.

예전 크롤러는 게시일과 관계없이 제목이 같으면 한 공지로 합치고 먼저 모은 공지의 본문을 남겼다
(2026-12-04 확인). 그래서 11월 '기말시험 기간 도서관 이용 안내'가 5월 공지에 묻혔다. 지금은 게시일이
TITLE_MERGE_MAX_DAYS 이내일 때만 합치지만, 이미 묻힌 공지는 URL이 source_meta 에 남아 있어 정기 수집이
아는 공지로 보고 다시 모으지 않는다.

- 대상: source_meta 중 공지 본체와 게시일이 TITLE_MERGE_MAX_DAYS 넘게 벌어진 항목. 보관 기간이 지난
  일반공지는 되살려도 바로 정리되므로 뺀다.
- 상세를 크롤러와 같은 경로로 다시 읽어 별도 공지로 넣고, 합쳐져 있던 공지에서는 그 출처와 첨부를 뺀다.
  되살린 공지끼리는 지금 규칙으로 다시 합친다. 원문을 읽지 못한 항목은 그대로 둔다.
- 기본은 미리보기다(학교 사이트만 읽고 파일은 그대로). --apply 를 주면 크롤러 게시 잠금을 잡은 채
  원본을 <파일>.bak-<시각> 으로 복사하고 atomic 하게 바꾼다. 이 스크립트는 OpenAI 를 부르지 않지만,
  반영하면 다음 정기 수집이 되살린 공지의 이미지 본문을 읽고 대상 라벨을 붙이느라 OpenAI 를 부른다.

실행 (운영 서버, api 컨테이너 안에서):
    docker compose exec api python -m scripts.split_merged_notices            # 미리보기
    docker compose exec api python -m scripts.split_merged_notices --apply    # 반영
DB 는 다음 정기 수집이 다시 적재한다.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app.config import get_settings
from app.crawler.config import NOTICE_BOARDS
from app.crawler.policies.notice_policy import should_prune_stale_notice
from app.crawler.services.dedup_service import (
    METADATA_ARRAY_FIELDS,
    merge_posts_with_dedup,
    posted_close_together,
)
from app.crawler_scheduler import FileLock
from scripts.refetch_failed_enrichment import FreshFetcher, _write_atomic, build_crawler_fetcher


def select_buried(post: dict[str, Any]) -> list[dict[str, Any]]:
    """post 에 합쳐진 출처 중 별도 공지로 되살릴 항목."""
    return [
        meta
        for meta in post.get("source_meta") or []
        if meta.get("original_url") != post.get("original_url")
        and not posted_close_together(post, meta)
        and not should_prune_stale_notice(meta)
    ]


def _board_key(meta: dict[str, Any]) -> str | None:
    """학교 홈페이지 게시판들은 source_name·source_type 이 같아 주소 경로까지 본다."""
    boards = [
        board
        for board in NOTICE_BOARDS
        if (board["source_name"], board["source_type"]) == (meta.get("source_name"), meta.get("source_type"))
    ]
    path = urlparse(str(meta.get("original_url") or "")).path
    same_path = [board for board in boards if urlparse(board["list_url"]).path == path]
    return next((board["key"] for board in same_path or boards), None)


def _detach(post: dict[str, Any], meta: dict[str, Any], fresh: dict[str, Any]) -> None:
    """post 에서 meta 출처와 그 공지가 가져온 첨부를 뺀다."""
    remaining = [entry for entry in post["source_meta"] if entry is not meta]
    moved_urls = {item.get("url") for item in fresh.get("attachments") or []}
    post["attachments"] = [item for item in post.get("attachments") or [] if item.get("url") not in moved_urls]
    post["is_permanent_notice"] = any(entry.get("is_permanent_notice") for entry in remaining)
    if len(remaining) == 1:
        del post["source_meta"]
        for field in METADATA_ARRAY_FIELDS:
            post[field] = remaining[0].get(field)
        return
    post["source_meta"] = remaining
    for field in METADATA_ARRAY_FIELDS:
        post[field] = list(dict.fromkeys(entry[field] for entry in remaining if entry.get(field)))


def split_posts(
    posts: list[dict[str, Any]], fetch: FreshFetcher
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """되살린 공지를 포함한 새 목록과 항목별 결과를 돌려준다."""
    recovered = []
    results = []
    for post in posts:
        for meta in select_buried(post):
            fresh = fetch({**meta, "board_key": _board_key(meta)})
            results.append(
                {
                    "title": str(post.get("title") or ""),
                    "kept": str(post.get("published_at") or "")[:10],
                    "buried": str(meta.get("published_at") or "")[:10],
                    "url": meta.get("original_url"),
                    "images": len((fresh or {}).get("content_assets") or []),
                    "status": "되살림" if fresh else "읽기 실패",
                }
            )
            if fresh is None:
                continue
            _detach(post, meta, fresh)
            recovered.append(fresh)
    if not recovered:
        return posts, results
    return merge_posts_with_dedup(posts, recovered).posts, results


def run(notices: Path, apply: bool, fetch: FreshFetcher) -> list[dict[str, Any]]:
    posts = json.loads(notices.read_text(encoding="utf-8"))
    before = len(posts)
    posts, results = split_posts(posts, fetch)
    for r in results:
        print(f"  {r['status']:<5} | {r['buried']} (남아 있던 공지 {r['kept']}) | 이미지 {r['images']}개 | {r['title'][:40]}")
    recovered = sum(1 for r in results if r["status"] == "되살림")
    print(json.dumps({"대상": len(results), "되살림": recovered, "읽기 실패": len(results) - recovered,
                      "공지 수": f"{before} → {len(posts)}"}, ensure_ascii=False))
    if not apply:
        print("미리보기입니다. 반영하려면 --apply 를 주세요.")
    elif not recovered:
        print("되살릴 공지가 없어 파일을 건드리지 않았습니다.")
    else:
        print(f"반영했습니다. 원본 복사본: {_write_atomic(notices, posts)}")
    return results


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--notices", type=Path, default=None, help="공지 스냅샷 JSON (기본 NOTICE_JSON_PATH)")
    parser.add_argument("--apply", action="store_true", help="실제로 파일을 바꾼다. 없으면 미리보기만 한다")
    args = parser.parse_args(argv)

    settings = get_settings()
    notices = (args.notices or settings.notice_json_path).expanduser().resolve()
    if not args.apply:
        run(notices, False, build_crawler_fetcher())
        return
    # 정기 수집이 같은 파일을 다시 쓰지 않도록 크롤러 게시 잠금을 잡은 채 읽고 쓴다.
    lock_path = (settings.crawler_lock_path or notices.parent / ".crawler.lock").expanduser().resolve()
    with FileLock(lock_path) as acquired:
        if not acquired:
            raise SystemExit("크롤러가 수집 중입니다. 끝난 뒤 다시 실행하세요.")
        run(notices, True, build_crawler_fetcher())


if __name__ == "__main__":
    main()
