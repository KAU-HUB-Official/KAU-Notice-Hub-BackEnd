from app.crawler.parsers.kau_card_notice_parser import KAUCardNoticeParser

LIST_URL = "http://sw.kau.ac.kr/pages/notice.php?code=s1401&page="


def _pinned(seqs: list[int], *, page: int) -> list[int]:
    rows = "".join(
        f'<li><a href="../pages/notice.php?code=s1401&amp;page={page}&amp;mode=read&amp;seq={seq}">'
        f"<h4>안내 {seq}</h4></a></li>"
        for seq in seqs
    )
    parser = KAUCardNoticeParser(source_name="소프트웨어학과", source_type="test")
    items = parser.parse_post_items(f'<ul class="list_01">{rows}</ul>', f"{LIST_URL}{page}")
    assert len(items) == len(seqs)
    return [seq for seq, item in zip(seqs, items, strict=True) if item["is_permanent_notice"]]


def test_post_above_newer_post_is_pinned() -> None:
    # 2026-12-04 소프트웨어학과 첫 페이지. 787(2022)·786(2020)은 849(2026-09)보다 위에 걸린 고정글이다.
    assert _pinned([865, 860, 840, 787, 786, 849, 847, 846], page=1) == [840, 787, 786]


def test_newest_first_list_has_no_pinned_post() -> None:
    assert _pinned([14, 9, 7, 5], page=1) == []


def test_mixed_order_on_later_page_is_not_pinned() -> None:
    # AI자율주행시스템공학과 3페이지는 일반글 번호가 뒤섞여 있다.
    assert _pinned([96, 165, 95, 94, 262, 258], page=3) == []
