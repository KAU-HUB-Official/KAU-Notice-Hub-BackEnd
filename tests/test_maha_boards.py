"""부기장 마하 전용 수집 대상(채널K·학생역량관리시스템·대학일자리센터 교외 공지) 파서·주소 처리."""

from __future__ import annotations

from app.crawler.config import NOTICE_BOARDS, SCM_SOURCE_NAME
from app.crawler.parsers.kau_career_parser import KAUCareerParser
from app.crawler.parsers.kau_news_parser import KAUNewsParser
from app.crawler.parsers.kau_program_parser import KAUProgramParser
from app.crawler.services.board_registry import (
    _resolve_career_client,
    build_board_adapters,
    build_clients,
)
from app.crawler.services.url_normalizer import canonicalize_original_url

NEWS_LIST_URL = "https://kaunews.kau.ac.kr/pages/fund.php?searchkey=&searchvalue=&code=s1401&page=1"


def _news_row(seq: int) -> str:
    return (
        f'<li><a href="../pages/fund.php?searchkey=&amp;searchvalue=&amp;code=s1401&amp;page=1'
        f'&selstrdate=&selenddate=&mode=read&seq={seq}"><div class="news_txt"><h4>기사 {seq}</h4>'
        '<span class="date">2026-11-23</span></div></a></li>'
    )


def test_news_list_keeps_date_order_without_pinning() -> None:
    # 발전기금 게시판은 날짜순이라 글 번호가 거꾸로 선 글(3978 다음 3986)이 있다. 고정글로 보면 안 된다.
    html = '<ul class="news_list">' + "".join(_news_row(seq) for seq in (4093, 3978, 3986)) + "</ul>"
    parser = KAUNewsParser(source_name="채널K", source_type="t", category_fallback="발전기금")
    items = parser.parse_post_items(html, NEWS_LIST_URL)
    assert [item["is_permanent_notice"] for item in items] == [False, False, False]
    assert canonicalize_original_url(items[0]["url"]) == (
        "https://kaunews.kau.ac.kr/pages/fund.php?code=s1401&mode=read&seq=4093"
    )


def test_news_detail_uses_board_category() -> None:
    html = (
        '<div class="view"><div class="view_header"><h4>기부 소식</h4>'
        '<ul class="view_info"><li class="date">2026-11-23</li></ul></div>'
        '<div class="view_conts"><p>발전기금 기부 본문</p></div></div>'
    )
    parser = KAUNewsParser(source_name="채널K", source_type="t", category_fallback="발전기금")
    post = parser.parse_post(html, "https://kaunews.kau.ac.kr/pages/fund.php?code=s1401&mode=read&seq=1")
    assert (post.title, post.published_at, post.category_raw) == ("기부 소식", "2026-11-23", "발전기금")
    assert "발전기금 기부 본문" in post.content


def test_career_parser_falls_back_to_board_category_and_list_path() -> None:
    # 학생역량관리시스템 게시판은 breadcrumb이 없고, 목록 표가 비면 그 게시판 /view/ 링크만 본다.
    html = (
        '<a href="/ko/guide/notige/view/7?p=1">홍보 글</a>'
        '<a href="/ko/guide/job/view/9?p=1">다른 게시판 글</a>'
    )
    parser = KAUCareerParser(source_name=SCM_SOURCE_NAME, source_type="t", category_fallback="홍보게시판")
    items = parser.parse_post_items(html, "https://scm.kau.ac.kr/ko/guide/notige/list/2")
    assert [item["url"] for item in items] == ["https://scm.kau.ac.kr/ko/guide/notige/view/7?p=1"]
    post = parser.parse_post("<article data-role='post'></article>", items[0]["url"])
    assert post.category_raw == "홍보게시판"


PROGRAM_VIEW = """
<div id="ModuleEcoProgramView">
  <div class="title"><h4>2026 동계 Global Honors 프로그램</h4>
    <ul>
      <li class="tag"><a href="#">#영어</a></li>
      <li class="target"><label>모집대상</label><span>전체 학생</span></li>
      <li><label>학년/성별</label><span>전체 학년/전체 성별</span></li>
      <li class="department"><label>학과</label><span>전체 학과</span></li>
    </ul>
  </div>
  <div class="box"><div class="info">
    <div><ul><li><div class="department"><a href="#">국제교류원 <span class="sub"></span></a></div>
      <div class="category"> 학습역량 <i class="fa fa-angle-right"></i> 교육 </div></li></ul></div>
    <div><ul>
      <li><div><i class="fa fa-envelope"></i><span>studyabroad@kau.ac.kr</span></div></li>
      <li><div><i class="fa fa-phone"></i><span>02-300-0366</span></div></li>
      <li><div><i class="fa fa-map-marker"></i><span>국제교류팀</span></div></li>
    </ul></div>
  </div></div>
  <form data-role="topic"><ul><li><div><label>
    <time datetime="2026-12-01T00:00:00+09:00">2026.12.01(Tue) 00:00</time> ~
    <time datetime="2027-01-31T15:00:00+09:00">2027.01.31(Sun) 15:00</time>
  </label></div></li></ul></form>
  <div data-role="wysiwyg-content"><p>공인어학시험 응시료를 지원합니다.</p></div>
</div>
"""


def test_program_detail_puts_schedule_and_contacts_before_body() -> None:
    parser = KAUProgramParser(source_name=SCM_SOURCE_NAME, source_type="t", category_fallback="비교과 프로그램")
    post = parser.parse_post(PROGRAM_VIEW, "https://scm.kau.ac.kr/ko/program/all/view/2655")

    assert post.title == "2026 동계 Global Honors 프로그램"
    assert post.published_at == "2026-12-01"  # 작성일이 없어 첫 회차 시작일을 쓴다
    assert post.category_raw == "비교과 프로그램"
    lines = post.content.splitlines()
    assert lines[:6] == [
        "- 운영 부서: 국제교류원 (국제교류팀)",
        "- 역량 분류: 학습역량 > 교육",
        "- 모집 대상: 전체 학생 / 전체 학년/전체 성별 / 전체 학과",
        "- 일정: 2026-12-01 00:00 ~ 2027-01-31 15:00",  # 회차 li가 겹쳐도 한 번만
        "- 문의: studyabroad@kau.ac.kr, 02-300-0366",
        "",
    ]
    assert "공인어학시험 응시료를 지원합니다." in post.content


def test_program_list_dedups_rows_of_same_program() -> None:
    rows = "".join(
        f'<li><div class="item"><a href="/ko/program/all/view/{pid}">p</a></div></li>'
        for pid in (2702, 2678, 2678, 2570)
    )
    html = f'<ul class="columns-4">{rows}</ul><ul class="columns-4"><li><a href="/ko/guide/job/view/1">x</a></li></ul>'
    parser = KAUProgramParser(source_name=SCM_SOURCE_NAME, source_type="t")
    items = parser.parse_post_items(html, "https://scm.kau.ac.kr/ko/program/all/list/0/1?sort=date")
    assert [item["url"].rsplit("/", 1)[-1] for item in items] == ["2702", "2678", "2570"]


def test_detail_urls_drop_paging_query() -> None:
    assert canonicalize_original_url("https://scm.kau.ac.kr/ko/guide/job/view/10643?p=2") == (
        "https://scm.kau.ac.kr/ko/guide/job/view/10643"
    )
    assert canonicalize_original_url("https://career.kau.ac.kr/ko/community/notice2/view/21821?p=2") == (
        "https://career.kau.ac.kr/ko/community/notice2/view/21821"
    )


def test_adapters_route_each_board_to_its_site() -> None:
    clients = build_clients()
    try:
        adapters = build_board_adapters(clients)
        boards = {board["key"]: board for board in NOTICE_BOARDS}

        assert _resolve_career_client(boards["scm_job"], clients=clients) is clients.scm
        assert _resolve_career_client(boards["job_external_notice"], clients=clients) is clients.career
        assert _resolve_career_client(boards["job_notice"], clients=clients) is clients.career

        career = adapters["kau_career"]
        assert career.build_list_page_url(boards["scm_job"], 2) == "https://scm.kau.ac.kr/ko/guide/job/list/2"
        assert career.build_list_page_url(boards["job_notice"], 2) == (
            "https://career.kau.ac.kr/ko/community/notice/list/2"
        )
        assert adapters["kau_program"].build_list_page_url(boards["scm_program"], 3) == (
            "https://scm.kau.ac.kr/ko/program/all/list/0/3?sort=date"
        )
        # 채널K는 한 사이트에 게시판 페이지가 여럿이라 게시판마다 자기 목록 주소를 써야 한다.
        news = adapters["kau_news"]
        assert news.build_list_page_url(boards["kaunews_people"], 1).startswith(
            "https://kaunews.kau.ac.kr/pages/people.php?"
        )
        assert news.build_list_page_url(boards["kaunews_fund"], 1).startswith(
            "https://kaunews.kau.ac.kr/pages/fund.php?"
        )
    finally:
        clients.close()


def test_maha_only_boards_are_not_auto_labeled(tmp_path) -> None:
    import json

    from app.notice_auto_label import UNLABELED_BOARDS, label_unlabeled_notices

    assert {"kaunews_news", "scm_program", "job_external_notice"} <= UNLABELED_BOARDS
    assert "job_notice" not in UNLABELED_BOARDS
    snapshot = tmp_path / "posts.json"
    snapshot.write_text(
        json.dumps(
            [
                {
                    "board_key": "kaunews_research",
                    "title": "대학원생 연구팀 논문상",  # 학과 규칙이면 LLM으로 넘어갈 제목
                    "content": "교수 연구팀",
                    "original_url": "https://kaunews.kau.ac.kr/pages/research.php?code=s1501&mode=read&seq=1",
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    result = label_unlabeled_notices(
        json_path=snapshot,
        labels_path=tmp_path / "labels.jsonl",
        auto_labels_path=tmp_path / "auto.jsonl",
        api_key="unused",  # 후보가 없어 호출하지 않는다
        model="unused",
        max_llm_calls=10,
    )
    assert result.candidates == 0
    assert not (tmp_path / "auto.jsonl").exists()
