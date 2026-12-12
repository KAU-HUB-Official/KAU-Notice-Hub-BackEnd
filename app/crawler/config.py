import os
from pathlib import Path

BASE_URL = "https://kau.ac.kr"
START_URL = "https://kau.ac.kr/index/main.php"
NOTICE_LIST_URL = "https://kau.ac.kr/kaulife/notice.php"
CAREER_BASE_URL = "https://career.kau.ac.kr"
CAREER_NOTICE_LIST_URL = "https://career.kau.ac.kr/ko/community/notice"
COLLEGE_BASE_URL = "http://college.kau.ac.kr"
COLLEGE_NOTICE_LIST_URL = "http://college.kau.ac.kr/web/pages/gc63585b.do"
RESEARCH_BASE_URL = "https://research.kau.ac.kr"
RESEARCH_NOTICE_LIST_URL = "https://research.kau.ac.kr/info/info_011.php"
ADMISSION_BASE_URL = "https://ibhak.kau.ac.kr"
ADMISSION_NOTICE_LIST_URL = "https://ibhak.kau.ac.kr/admission/html/guide/notice.asp"
CTL_BASE_URL = "https://ctl.kau.ac.kr"
CTL_NOTICE_LIST_URL = "https://ctl.kau.ac.kr/notice/list.php"
LIBRARY_BASE_URL = "https://lib.kau.ac.kr"
LIBRARY_NOTICE_LIST_URL = "https://lib.kau.ac.kr/sb/default_notice_list.mir"
HUMAN_RIGHTS_NOTICE_LIST_URL = "http://college.kau.ac.kr/web/pages/gc22052b.do"
FTC_BASE_URL = "https://ftc.kau.ac.kr"
FTC_NOTICE_LIST_URL = "https://ftc.kau.ac.kr/info/notice_02.php"
AMTC_BASE_URL = "http://amtc.kau.ac.kr"
AMTC_NOTICE_LIST_URL = "http://amtc.kau.ac.kr/bbs/board.php"
FSC_BASE_URL = "http://fsc.kau.ac.kr"
FSC_NOTICE_LIST_URL = "http://fsc.kau.ac.kr/info/info_01.php"
GRAD_BASE_URL = "https://grad.kau.ac.kr"
GRAD_NOTICE_LIST_URL = "https://grad.kau.ac.kr/community/notice_02.php"
# http 요청은 Cloudflare가 도메인과 경로 사이 "/"가 빠진 주소(https://gradbus.kau.ac.krcommunity/...)로
# 리다이렉트해 이름 해석에 실패한다. https로 바로 요청한다.
GRADBUS_BASE_URL = "https://gradbus.kau.ac.kr"
GRADBUS_NOTICE_LIST_URL = "https://gradbus.kau.ac.kr/community/notice_01.php"
AISW_BASE_URL = "http://aisw.kau.ac.kr"
AISW_NOTICE_LIST_URL = "http://aisw.kau.ac.kr/pages/notice.php"
LMS_BASE_URL = "https://lms.kau.ac.kr"
LMS_NOTICE_LIST_URL = "https://lms.kau.ac.kr/mod/ubboard/view.php?id=55398"
ASBT_BASE_URL = "https://asbt.kau.ac.kr"
ASBT_NOTICE_LIST_URL = "https://asbt.kau.ac.kr/customer/notice.php"
# 부기장 마하(공모전 출품 챗봇) 전용 수집 대상. Notice Hub 화면과 챗봇에서는 숨긴다(app/classification.py).
KAUNEWS_BASE_URL = "https://kaunews.kau.ac.kr"
CAREER_EXTERNAL_NOTICE_LIST_URL = "https://career.kau.ac.kr/ko/community/notice2"
# 학생역량관리시스템은 대학일자리플러스센터와 같은 업체 솔루션이라 게시판 구조가 같다.
SCM_BASE_URL = "https://scm.kau.ac.kr"
SCM_PROGRAM_LIST_URL = "https://scm.kau.ac.kr/ko/program/all"
# scm.kau.ac.kr robots.txt는 루트 외 전체를 막는다. 공모전 주최(AI 교육 혁신 TF)가 로그인 없이
# 보이는 게시판 수집을 허락해(2026-12-12) robots 검사를 끈다.
SCM_RESPECT_ROBOTS = False

SOURCE_NAME = "한국항공대학교 공식 홈페이지"
SOURCE_TYPE = "university_official_notice"
CAREER_SOURCE_NAME = "한국항공대학교 대학일자리플러스센터"
CAREER_SOURCE_TYPE = "university_career_notice"
COLLEGE_SOURCE_NAME = "한국항공대학교 국제교류처 공지"
COLLEGE_SOURCE_TYPE = "university_college_notice"
RESEARCH_SOURCE_NAME = "한국항공대학교 산학협력단"
RESEARCH_SOURCE_TYPE = "university_research_notice"
ADMISSION_SOURCE_NAME = "한국항공대학교 입학처"
ADMISSION_SOURCE_TYPE = "university_admission_notice"
CTL_SOURCE_NAME = "한국항공대학교 교수학습센터"
CTL_SOURCE_TYPE = "university_ctl_notice"
LIBRARY_SOURCE_NAME = "한국항공대학교 학술정보관"
LIBRARY_SOURCE_TYPE = "university_library_notice"
HUMAN_RIGHTS_SOURCE_NAME = "한국항공대학교 인권센터"
HUMAN_RIGHTS_SOURCE_TYPE = "university_human_rights_notice"
DORM_SOURCE_NAME = "한국항공대학교 생활관"
DORM_SOURCE_TYPE = "university_dormitory_notice"
MUSEUM_SOURCE_NAME = "한국항공대학교 항공우주박물관"
MUSEUM_SOURCE_TYPE = "university_museum_notice"
FTC_SOURCE_NAME = "한국항공대학교 비행교육원"
FTC_SOURCE_TYPE = "university_ftc_notice"
ATCI_SOURCE_NAME = "한국항공대학교 항공교통관제교육원"
ATCI_SOURCE_TYPE = "university_atci_notice"
AMTC_SOURCE_NAME = "한국항공대학교 항공기술교육원"
AMTC_SOURCE_TYPE = "university_amtc_notice"
KASI_SOURCE_NAME = "한국항공대학교 항공안전교육원"
KASI_SOURCE_TYPE = "university_kasi_notice"
LIFE_SOURCE_NAME = "한국항공대학교 평생교육원"
LIFE_SOURCE_TYPE = "university_life_notice"
DREAM_SOURCE_NAME = "한국항공대학교 드림칼리지디자인"
DREAM_SOURCE_TYPE = "university_dream_college_notice"
FSC_SOURCE_NAME = "한국항공대학교 새내기성공센터"
FSC_SOURCE_TYPE = "university_fsc_notice"
GRAD_SOURCE_NAME = "한국항공대학교 대학원"
GRAD_SOURCE_TYPE = "university_graduate_notice"
GRADBUS_SOURCE_NAME = "한국항공대학교 경영대학원"
GRADBUS_SOURCE_TYPE = "university_graduate_business_notice"
POLICY_GRAD_SOURCE_NAME = "한국항공대학교 항공우주정책대학원"
POLICY_GRAD_SOURCE_TYPE = "university_policy_graduate_notice"
ENGINEERING_COLLEGE_SOURCE_NAME = "한국항공대학교 공과대학"
ENGINEERING_COLLEGE_SOURCE_TYPE = "university_engineering_college_notice"
AISW_COLLEGE_SOURCE_NAME = "한국항공대학교 AI융합대학"
AISW_COLLEGE_SOURCE_TYPE = "university_aisw_college_notice"
AVIATION_MANAGEMENT_COLLEGE_SOURCE_NAME = "한국항공대학교 항공·경영대학"
AVIATION_MANAGEMENT_COLLEGE_SOURCE_TYPE = "university_aviation_management_college_notice"
FREE_MAJOR_SOURCE_NAME = "한국항공대학교 자유전공학부"
FREE_MAJOR_SOURCE_TYPE = "university_free_major_notice"
HUMANITIES_NATURAL_SOURCE_NAME = "한국항공대학교 인문자연학부"
HUMANITIES_NATURAL_SOURCE_TYPE = "university_humanities_natural_notice"
MATERIALS_GRAD_SOURCE_NAME = "한국항공대학교 신소재공학과 대학원"
MATERIALS_GRAD_SOURCE_TYPE = "university_materials_graduate_notice"
MATERIALS_JOB_SOURCE_NAME = "한국항공대학교 신소재공학과 취업공지"
MATERIALS_JOB_SOURCE_TYPE = "university_materials_job_notice"
LMS_SOURCE_NAME = "한국항공대학교 LMS 공지사항"
LMS_SOURCE_TYPE = "university_lms_notice"
ASBT_SOURCE_NAME = "한국항공대학교 첨단분야 부트캠프사업단"
ASBT_SOURCE_TYPE = "university_asbt_notice"
KAUNEWS_SOURCE_NAME = "한국항공대학교 채널K"
KAUNEWS_SOURCE_TYPE = "university_kaunews"
CAREER_EXTERNAL_SOURCE_NAME = "한국항공대학교 대학일자리플러스센터 교외 공지사항"
CAREER_EXTERNAL_SOURCE_TYPE = "university_career_external_notice"
SCM_SOURCE_NAME = "한국항공대학교 학생역량관리시스템"
SCM_SOURCE_TYPE = "university_scm"

USER_AGENT = (
    "Mozilla/5.0 (compatible; KAU-Notice-Crawler/1.0; +https://kau.ac.kr)"
)
REQUEST_TIMEOUT_SECONDS = 15
VERIFY_SSL = True

DEFAULT_MAX_PAGES = 0
DEFAULT_POSTS_PER_BOARD = 20


def _positive_int_from_env(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    value = int(raw)
    if value <= 0:
        raise ValueError(f"{name}는 양의 정수여야 합니다: {raw!r}")
    return value


def _delay_range_from_env(name: str, default: tuple[float, float]) -> tuple[float, float]:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    parts = [part.strip() for part in raw.split(",")]
    if len(parts) != 2:
        raise ValueError(f"{name}는 '최소,최대' 형식이어야 합니다: {raw!r}")
    low, high = float(parts[0]), float(parts[1])
    if low < 0 or high < low:
        raise ValueError(f"{name}는 0 이상이고 최소 <= 최대여야 합니다: {raw!r}")
    return low, high


# 기본값이 운영 수집 정책이다. 평가용 고정 스냅샷처럼 넓은 기간을 한 번에 모을 때만
# 환경변수로 바꾼다. scripts/run_incremental_crawl_publish.sh 는 게시 전 정리를 365일로
# 따로 수행하므로, 기간을 바꾼 수집은 게시 스크립트가 아니라 app.crawler.main 을 직접
# 실행해 별도 경로에 저장한다.
REQUEST_DELAY_SECONDS = _delay_range_from_env("CRAWLER_REQUEST_DELAY_SECONDS", (0.5, 1.2))
RECENT_NOTICE_DAYS = _positive_int_from_env("CRAWLER_RECENT_NOTICE_DAYS", 365)
# 이미 수집한 공지 중 게시일이 이 일수 이내인 것은 상세를 다시 읽어 수정 여부를 확인한다(상시공지는 매번 확인).
RECHECK_DAYS = _positive_int_from_env("CRAWLER_RECHECK_DAYS", 7)


def _source_name(label: str) -> str:
    return f"한국항공대학교 {label}"


def _source_type(key: str) -> str:
    return f"university_{key}"


def _college_notice_board(
    *,
    key: str,
    label: str,
    list_url: str,
    site_flag: str,
    bbs_id: str,
    mnu_id: str,
) -> dict:
    return {
        "key": key,
        "name": f"{label} 공지사항",
        "board_type": "kau_college",
        "list_url": list_url,
        "site_flag": site_flag,
        "bbs_id": bbs_id,
        "mnu_id": mnu_id,
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": _source_name(label),
        "source_type": _source_type(key),
    }


def _card_notice_board(
    *,
    key: str,
    label: str,
    list_url: str,
    base_url: str,
    code: str,
) -> dict:
    return {
        "key": key,
        "name": f"{label} 공지사항",
        "board_type": "kau_card_notice",
        "list_url": list_url,
        "base_url": base_url,
        "code": code,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": _source_name(label),
        "source_type": _source_type(key),
    }


def _kaunews_board(*, key: str, label: str, page: str, code: str) -> dict:
    return {
        "key": key,
        "name": f"채널K {label}",
        "category": label,
        "board_type": "kau_news",
        "list_url": f"{KAUNEWS_BASE_URL}/pages/{page}.php",
        "base_url": KAUNEWS_BASE_URL,
        "code": code,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": KAUNEWS_SOURCE_NAME,
        "source_type": KAUNEWS_SOURCE_TYPE,
    }


def _scm_board(*, key: str, label: str, path: str) -> dict:
    return {
        "key": key,
        "name": f"학생역량관리시스템 {label}",
        "category": label,
        "board_type": "kau_career",
        "list_url": f"{SCM_BASE_URL}{path}",
        "base_url": SCM_BASE_URL,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SCM_SOURCE_NAME,
        "source_type": SCM_SOURCE_TYPE,
    }


NOTICE_BOARDS = [
    {
        "key": "general_notice",
        "name": "일반공지",
        "board_type": "kau_official",
        "list_url": "https://kau.ac.kr/kaulife/notice.php",
        "code": "s1101",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SOURCE_NAME,
        "source_type": SOURCE_TYPE,
    },
    {
        "key": "academic_notice",
        "name": "학사공지",
        "board_type": "kau_official",
        "list_url": "https://kau.ac.kr/kaulife/acdnoti.php",
        "code": "s1201",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SOURCE_NAME,
        "source_type": SOURCE_TYPE,
    },
    {
        "key": "scholarship_notice",
        "name": "장학/대출공지",
        "board_type": "kau_official",
        "list_url": "https://kau.ac.kr/kaulife/scholnoti.php",
        "code": "s1301",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SOURCE_NAME,
        "source_type": SOURCE_TYPE,
    },
    {
        "key": "event_notice",
        "name": "행사공지",
        "board_type": "kau_official",
        "list_url": "https://kau.ac.kr/kaulife/event.php",
        "code": "s1401",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SOURCE_NAME,
        "source_type": SOURCE_TYPE,
    },
    {
        "key": "bid_notice",
        "name": "입찰공지",
        "board_type": "kau_official",
        "list_url": "https://kau.ac.kr/kaulife/bid.php",
        "code": "s1601",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SOURCE_NAME,
        "source_type": SOURCE_TYPE,
    },
    {
        "key": "covid_notice",
        "name": "감염병 관리 공지사항",
        "board_type": "kau_official",
        "list_url": "https://kau.ac.kr/kaulife/covidnoti.php",
        "code": "s1701",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SOURCE_NAME,
        "source_type": SOURCE_TYPE,
    },
    {
        "key": "it_notice",
        "name": "IT공지사항",
        "board_type": "kau_official",
        "list_url": "https://kau.ac.kr/kaulife/itnoti.php",
        "code": "s1801",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SOURCE_NAME,
        "source_type": SOURCE_TYPE,
    },
    {
        "key": "job_notice",
        "name": "대학일자리센터 공지사항",
        "board_type": "kau_career",
        "list_url": CAREER_NOTICE_LIST_URL,
        "min_pages": 2,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": CAREER_SOURCE_NAME,
        "source_type": CAREER_SOURCE_TYPE,
    },
    {
        "key": "college_gc63585_notice",
        "name": "국제교류처 공지(gc63585b)",
        "board_type": "kau_college",
        "list_url": COLLEGE_NOTICE_LIST_URL,
        "site_flag": "inter_www",
        "bbs_id": "0123",
        "mnu_id": "gc63585b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": COLLEGE_SOURCE_NAME,
        "source_type": COLLEGE_SOURCE_TYPE,
    },
    {
        "key": "engineering_college_notice",
        "name": "공과대학 공지사항",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc17891b.do",
        "site_flag": "engineer_col",
        "bbs_id": "0369",
        "mnu_id": "gc17891b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": ENGINEERING_COLLEGE_SOURCE_NAME,
        "source_type": ENGINEERING_COLLEGE_SOURCE_TYPE,
    },
    {
        "key": "aisw_college_notice",
        "name": "AI융합대학 공지사항",
        "board_type": "kau_card_notice",
        "list_url": AISW_NOTICE_LIST_URL,
        "base_url": AISW_BASE_URL,
        "code": "s1201",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": AISW_COLLEGE_SOURCE_NAME,
        "source_type": AISW_COLLEGE_SOURCE_TYPE,
    },
    {
        "key": "aviation_management_college_notice",
        "name": "항공·경영대학 공지사항",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc306b.do",
        "site_flag": "avimanagement_col",
        "bbs_id": "0372",
        "mnu_id": "gc306b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": AVIATION_MANAGEMENT_COLLEGE_SOURCE_NAME,
        "source_type": AVIATION_MANAGEMENT_COLLEGE_SOURCE_TYPE,
    },
    {
        "key": "free_major_notice",
        "name": "자유전공학부 공지사항",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc46051b.do",
        "site_flag": "free_www",
        "bbs_id": "0072",
        "mnu_id": "gc46051b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": FREE_MAJOR_SOURCE_NAME,
        "source_type": FREE_MAJOR_SOURCE_TYPE,
    },
    {
        "key": "humanities_natural_notice",
        "name": "인문자연학부 공지사항",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc87634b.do",
        "site_flag": "ct_www",
        "bbs_id": "0088",
        "mnu_id": "gc87634b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": HUMANITIES_NATURAL_SOURCE_NAME,
        "source_type": HUMANITIES_NATURAL_SOURCE_TYPE,
    },
    _college_notice_board(
        key="aeronautics_major_notice",
        label="항공공학전공",
        list_url="http://college.kau.ac.kr/web/pages/gc99647b.do",
        site_flag="new_major_aeronautics",
        bbs_id="0395",
        mnu_id="gc99647b",
    ),
    _college_notice_board(
        key="mechanical_engineering_major_notice",
        label="기계공학전공",
        list_url="http://college.kau.ac.kr/web/pages/gc5953b.do",
        site_flag="new_major_mech",
        bbs_id="0392",
        mnu_id="gc5953b",
    ),
    _college_notice_board(
        key="aviation_mro_major_notice",
        label="항공MRO전공",
        list_url="http://college.kau.ac.kr/web/pages/gc46188b.do",
        site_flag="new_major_amem",
        bbs_id="0389",
        mnu_id="gc46188b",
    ),
    _college_notice_board(
        key="space_engineering_major_notice",
        label="우주공학전공",
        list_url="http://college.kau.ac.kr/web/pages/gc41675b.do",
        site_flag="spc_www",
        bbs_id="0421",
        mnu_id="gc41675b",
    ),
    _college_notice_board(
        key="aerospace_engineering_department_notice",
        label="항공우주공학과",
        list_url="http://college.kau.ac.kr/web/pages/gc64016b.do",
        site_flag="ade_www",
        bbs_id="0323",
        mnu_id="gc64016b",
    ),
    _college_notice_board(
        key="mechanical_aerospace_engineering_department_notice",
        label="기계항공공학과",
        list_url="http://college.kau.ac.kr/web/pages/gc30562b.do",
        site_flag="mae_www",
        bbs_id="0283",
        mnu_id="gc30562b",
    ),
    _college_notice_board(
        key="materials_undergrad_notice",
        label="신소재공학과 학부",
        list_url="http://college.kau.ac.kr/web/pages/gc46806b.do",
        site_flag="materials_www",
        bbs_id="0096",
        mnu_id="gc46806b",
    ),
    _college_notice_board(
        key="aerospace_mechanical_engineering_division_notice",
        label="항공우주및기계공학부",
        list_url="http://college.kau.ac.kr/web/pages/gc1986b.do",
        site_flag="am_www",
        bbs_id="0024",
        mnu_id="gc1986b",
    ),
    _college_notice_board(
        key="space_aerospace_materials_major_notice",
        label="우주항공신소재전공",
        list_url="http://college.kau.ac.kr/web/pages/gc49194b.do",
        site_flag="new_major_aam",
        bbs_id="0402",
        mnu_id="gc49194b",
    ),
    _college_notice_board(
        key="semiconductor_materials_major_notice",
        label="반도체신소재전공",
        list_url="http://college.kau.ac.kr/web/pages/gc55157b.do",
        site_flag="mic_www",
        bbs_id="0423",
        mnu_id="gc55157b",
    ),
    _college_notice_board(
        key="smart_drone_engineering_department_notice",
        label="스마트드론공학과",
        list_url="http://college.kau.ac.kr/web/pages/gc13106b.do",
        site_flag="smartdrone_www",
        bbs_id="0101",
        mnu_id="gc13106b",
    ),
    # AI융합대학 전공 게시판은 ai.kau.ac.kr:8100~8140 포트 주소에서 전공별 도메인으로 옮겨졌다(2026-09 확인).
    # 도메인이 Cloudflare 뒤로 가면서 81xx 포트는 중계되지 않아 옛 주소로는 연결 시간 초과가 난다.
    _card_notice_board(
        key="ai_major_notice",
        label="인공지능전공",
        list_url="https://ai.kau.ac.kr/pages/notice.php",
        base_url="https://ai.kau.ac.kr",
        code="s1401",
    ),
    _college_notice_board(
        key="engineering_convergence_major_notice",
        label="공과대학 융합전공",
        list_url="http://college.kau.ac.kr/web/pages/gc33372b.do",
        site_flag="sme_www",
        bbs_id="0127",
        mnu_id="gc33372b",
    ),
    _card_notice_board(
        key="semiconductor_system_major_notice",
        label="반도체시스템전공",
        list_url="https://sse.kau.ac.kr/pages/notice.php",
        base_url="https://sse.kau.ac.kr",
        code="s1401",
    ),
    _card_notice_board(
        key="computer_engineering_major_notice",
        label="컴퓨터공학전공",
        list_url="https://com.kau.ac.kr/pages/notice.php",
        base_url="https://com.kau.ac.kr",
        code="s1401",
    ),
    _card_notice_board(
        key="electronics_aerospace_electronics_major_notice",
        label="전자및항공전자전공",
        list_url="https://eae.kau.ac.kr/pages/notice.php",
        base_url="https://eae.kau.ac.kr",
        code="s1401",
    ),
    _card_notice_board(
        key="ai_convergence_ict_major_notice",
        label="AI융합ICT전공",
        list_url="https://ict.kau.ac.kr/pages/notice.php",
        base_url="https://ict.kau.ac.kr",
        code="s1401",
    ),
    _college_notice_board(
        key="electrical_electronics_engineering_department_notice",
        label="전기전자공학과",
        list_url="http://college.kau.ac.kr/web/pages/gc84580b.do",
        site_flag="eee_www",
        bbs_id="0324",
        mnu_id="gc84580b",
    ),
    _card_notice_board(
        key="software_department_notice",
        label="소프트웨어학과",
        list_url="http://sw.kau.ac.kr/pages/notice.php",
        base_url="http://sw.kau.ac.kr",
        code="s1401",
    ),
    _college_notice_board(
        key="eie_notice",
        label="항공전자정보공학부",
        list_url="http://college.kau.ac.kr/web/pages/gc23761b.do",
        site_flag="eie_www",
        bbs_id="0015",
        mnu_id="gc23761b",
    ),
    _card_notice_board(
        key="ai_autonomous_vehicle_system_department_notice",
        label="AI자율주행시스템공학과",
        list_url="http://ave.kau.ac.kr/pages/notice.php",
        base_url="http://ave.kau.ac.kr",
        code="s1401",
    ),
    _college_notice_board(
        key="computer_engineering_department_notice",
        label="컴퓨터공학과",
        list_url="http://college.kau.ac.kr/web/pages/gc34907b.do",
        site_flag="dcs_www",
        bbs_id="0319",
        mnu_id="gc34907b",
    ),
    _college_notice_board(
        key="aisw_convergence_major_notice",
        label="AI융합대학 융합전공",
        list_url="http://college.kau.ac.kr/web/pages/gc29417b.do",
        site_flag="ai_www",
        bbs_id="0117",
        mnu_id="gc29417b",
    ),
    _college_notice_board(
        key="logistics_major_notice",
        label="물류전공",
        list_url="http://college.kau.ac.kr/web/pages/gc10416b.do",
        site_flag="new_major_logist",
        bbs_id="0386",
        mnu_id="gc10416b",
    ),
    _college_notice_board(
        key="air_traffic_major_notice",
        label="항공교통전공",
        list_url="http://college.kau.ac.kr/web/pages/gc51246b.do",
        site_flag="new_major_atm",
        bbs_id="0383",
        mnu_id="gc51246b",
    ),
    _college_notice_board(
        key="aviation_management_major_notice",
        label="항공경영전공",
        list_url="http://college.kau.ac.kr/web/pages/gc34408b.do",
        site_flag="new_major_avm",
        bbs_id="0399",
        mnu_id="gc34408b",
    ),
    _college_notice_board(
        key="business_administration_major_notice",
        label="경영전공",
        list_url="http://college.kau.ac.kr/web/pages/gc19393b.do",
        site_flag="new_major_bam",
        bbs_id="0378",
        mnu_id="gc19393b",
    ),
    _college_notice_board(
        key="flight_operation_department_notice",
        label="항공운항학과",
        list_url="http://college.kau.ac.kr/web/pages/gc61682b.do",
        site_flag="hw_www",
        bbs_id="0003",
        mnu_id="gc61682b",
    ),
    _college_notice_board(
        key="international_exchange_division_notice",
        label="국제교류학부",
        list_url="http://college.kau.ac.kr/web/pages/gc14416b.do",
        site_flag="diekor_www",
        bbs_id="0356",
        mnu_id="gc14416b",
    ),
    _college_notice_board(
        key="air_transport_logistics_division_notice",
        label="항공교통물류학부",
        list_url="http://college.kau.ac.kr/web/pages/gc93464b.do",
        site_flag="attll_www",
        bbs_id="0048",
        mnu_id="gc93464b",
    ),
    _college_notice_board(
        key="business_administration_department_notice",
        label="경영학과",
        list_url="http://college.kau.ac.kr/web/pages/gc99805b.do",
        site_flag="dba_www",
        bbs_id="0320",
        mnu_id="gc99805b",
    ),
    _college_notice_board(
        key="business_administration_division_notice",
        label="경영학부",
        list_url="http://college.kau.ac.kr/web/pages/gc25685b.do",
        site_flag="biz_www",
        bbs_id="0056",
        mnu_id="gc25685b",
    ),
    _college_notice_board(
        key="aviation_management_college_convergence_major_notice",
        label="항공경영대학융합전공",
        list_url="http://college.kau.ac.kr/web/pages/gc60453b.do",
        site_flag="samc_www",
        bbs_id="0124",
        mnu_id="gc60453b",
    ),
    _college_notice_board(
        key="aviation_business_department_notice",
        label="항공경영학과",
        list_url="http://college.kau.ac.kr/web/pages/gc84986b.do",
        site_flag="dam_www",
        bbs_id="0322",
        mnu_id="gc84986b",
    ),
    {
        "key": "college_gc24251_notice",
        "name": "드림칼리지디자인 공지사항",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc24251b.do",
        "site_flag": "mat_WWW",
        "bbs_id": "0414",
        "mnu_id": "gc24251b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": DREAM_SOURCE_NAME,
        "source_type": DREAM_SOURCE_TYPE,
    },
    {
        "key": "research_notice",
        "name": "산학협력단 공지사항",
        "board_type": "kau_research",
        "list_url": RESEARCH_NOTICE_LIST_URL,
        "code": "s2101",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": RESEARCH_SOURCE_NAME,
        "source_type": RESEARCH_SOURCE_TYPE,
    },
    {
        "key": "admission_notice",
        "name": "입학처 공지사항",
        "board_type": "kau_admission",
        "list_url": ADMISSION_NOTICE_LIST_URL,
        "board_id": "BBS0004",
        "site_type": "MAM0001",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": ADMISSION_SOURCE_NAME,
        "source_type": ADMISSION_SOURCE_TYPE,
    },
    {
        "key": "ctl_notice",
        "name": "교수학습센터 공지사항",
        "board_type": "kau_ctl",
        "list_url": CTL_NOTICE_LIST_URL,
        "code": "s1101",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": CTL_SOURCE_NAME,
        "source_type": CTL_SOURCE_TYPE,
    },
    {
        "key": "library_notice",
        "name": "학술정보관 일반공지",
        "board_type": "kau_library",
        "list_url": LIBRARY_NOTICE_LIST_URL,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": LIBRARY_SOURCE_NAME,
        "source_type": LIBRARY_SOURCE_TYPE,
    },
    {
        "key": "human_rights_notice",
        "name": "인권센터 공지사항",
        "board_type": "kau_college",
        "list_url": HUMAN_RIGHTS_NOTICE_LIST_URL,
        "site_flag": "rights_www",
        "bbs_id": "0142",
        "mnu_id": "gc22052b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": HUMAN_RIGHTS_SOURCE_NAME,
        "source_type": HUMAN_RIGHTS_SOURCE_TYPE,
    },
    {
        "key": "dorm_notice",
        "name": "생활관 일반공지",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc65332b.do",
        "site_flag": "dorm_www",
        "bbs_id": "0230",
        "mnu_id": "gc65332b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": DORM_SOURCE_NAME,
        "source_type": DORM_SOURCE_TYPE,
    },
    {
        "key": "museum_notice",
        "name": "항공우주박물관 공지사항",
        "board_type": "kau_college",
        # aerospacemuseum.or.kr는 frame으로 college.kau.ac.kr 공지 페이지(gc73673b)를 로드한다.
        "list_url": "http://college.kau.ac.kr/web/pages/gc73673b.do",
        "site_flag": "museum",
        "bbs_id": "0276",
        "mnu_id": "gc73673b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": MUSEUM_SOURCE_NAME,
        "source_type": MUSEUM_SOURCE_TYPE,
    },
    {
        "key": "ftc_notice",
        "name": "비행교육원 공지사항",
        "board_type": "kau_ftc",
        "list_url": FTC_NOTICE_LIST_URL,
        "code": "s1102",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": FTC_SOURCE_NAME,
        "source_type": FTC_SOURCE_TYPE,
    },
    {
        "key": "fsc_notice",
        "name": "새내기성공센터 공지사항",
        "board_type": "kau_community_php",
        "list_url": FSC_NOTICE_LIST_URL,
        "base_url": FSC_BASE_URL,
        "code": "s1101",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": FSC_SOURCE_NAME,
        "source_type": FSC_SOURCE_TYPE,
    },
    {
        "key": "grad_notice",
        "name": "대학원 공지사항",
        "board_type": "kau_community_php",
        "list_url": GRAD_NOTICE_LIST_URL,
        "base_url": GRAD_BASE_URL,
        "code": "s1201",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": GRAD_SOURCE_NAME,
        "source_type": GRAD_SOURCE_TYPE,
    },
    {
        "key": "gradbus_notice",
        "name": "경영대학원 공지사항",
        "board_type": "kau_community_php",
        "list_url": GRADBUS_NOTICE_LIST_URL,
        "base_url": GRADBUS_BASE_URL,
        "code": "s1101",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": GRADBUS_SOURCE_NAME,
        "source_type": GRADBUS_SOURCE_TYPE,
    },
    {
        "key": "atci_notice",
        "name": "항공교통관제교육원 공지사항",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc80226b.do",
        "site_flag": "atci",
        "bbs_id": "0226",
        "mnu_id": "gc80226b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": ATCI_SOURCE_NAME,
        "source_type": ATCI_SOURCE_TYPE,
    },
    {
        "key": "college_gc91652_notice",
        "name": "항공우주정책대학원 공지사항",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc91652b.do",
        "site_flag": "lawpolicy_www",
        "bbs_id": "0349",
        "mnu_id": "gc91652b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": POLICY_GRAD_SOURCE_NAME,
        "source_type": POLICY_GRAD_SOURCE_TYPE,
    },
    {
        "key": "materials_grad_notice",
        "name": "신소재공학과 대학원 공지사항",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc74927b.do",
        "site_flag": "materials_www",
        "bbs_id": "0097",
        "mnu_id": "gc74927b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": MATERIALS_GRAD_SOURCE_NAME,
        "source_type": MATERIALS_GRAD_SOURCE_TYPE,
    },
    {
        "key": "materials_job_notice",
        "name": "신소재공학과 취업공지",
        "board_type": "kau_college",
        "list_url": "http://college.kau.ac.kr/web/pages/gc34619b.do",
        "site_flag": "materials_www",
        "bbs_id": "0098",
        "mnu_id": "gc34619b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": MATERIALS_JOB_SOURCE_NAME,
        "source_type": MATERIALS_JOB_SOURCE_TYPE,
    },
    {
        "key": "amtc_notice",
        "name": "항공기술교육원 공지사항",
        "board_type": "kau_amtc",
        "list_url": AMTC_NOTICE_LIST_URL,
        "bo_table": "notice",
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": AMTC_SOURCE_NAME,
        "source_type": AMTC_SOURCE_TYPE,
    },
    {
        "key": "kasi_notice",
        "name": "항공안전교육원 공지사항",
        "board_type": "kau_college",
        # index.do(siteFlag=kasi_www)에서 커뮤니티 > 공지사항(gc63977b) 페이지를 사용한다.
        "list_url": "http://college.kau.ac.kr/web/pages/gc63977b.do",
        "site_flag": "kasi_www",
        "bbs_id": "0136",
        "mnu_id": "gc63977b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": KASI_SOURCE_NAME,
        "source_type": KASI_SOURCE_TYPE,
    },
    {
        "key": "life_notice",
        "name": "평생교육원 공지사항",
        "board_type": "kau_college",
        # index.do(siteFlag=life_www)에서 커뮤니티 > 공지사항(gc11101b) 페이지를 사용한다.
        "list_url": "http://college.kau.ac.kr/web/pages/gc11101b.do",
        "site_flag": "life_www",
        "bbs_id": "0120",
        "mnu_id": "gc11101b",
        "bbs_auth": "30",
        "page_unit": DEFAULT_POSTS_PER_BOARD,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": LIFE_SOURCE_NAME,
        "source_type": LIFE_SOURCE_TYPE,
    },
    {
        "key": "lms_notice",
        "name": "LMS 공지사항",
        "board_type": "kau_lms_ubboard",
        "list_url": LMS_NOTICE_LIST_URL,
        "base_url": LMS_BASE_URL,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": LMS_SOURCE_NAME,
        "source_type": LMS_SOURCE_TYPE,
    },
    {
        "key": "asbt_notice",
        "name": "첨단분야 부트캠프사업단 공지사항",
        "board_type": "kau_asbt",
        "list_url": ASBT_NOTICE_LIST_URL,
        "base_url": ASBT_BASE_URL,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": ASBT_SOURCE_NAME,
        "source_type": ASBT_SOURCE_TYPE,
    },
    # ---- 부기장 마하 전용 (Notice Hub에서는 숨김) ----
    # 채널K '언론에서 본 항대'(외부 기사 링크만 있음)와 '뉴스레터'는 본문이 없어 넣지 않는다.
    _kaunews_board(key="kaunews_news", label="교내뉴스", page="news", code="s1101"),
    _kaunews_board(key="kaunews_people", label="피플", page="people", code="s1201"),
    _kaunews_board(key="kaunews_research", label="연구성과", page="research", code="s1501"),
    _kaunews_board(key="kaunews_event", label="행사", page="event", code="s1601"),
    _kaunews_board(key="kaunews_fund", label="발전기금", page="fund", code="s1401"),
    _kaunews_board(key="kaunews_hakbosa", label="학보사", page="hakbosa", code="s1801"),
    {
        "key": "job_external_notice",
        "name": "대학일자리센터 교외 공지사항",
        "board_type": "kau_career",
        "list_url": CAREER_EXTERNAL_NOTICE_LIST_URL,
        "min_pages": 2,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": CAREER_EXTERNAL_SOURCE_NAME,
        "source_type": CAREER_EXTERNAL_SOURCE_TYPE,
    },
    # 대학일자리센터 '채용정보'는 사람인·잡코리아 모음 글이라 넣지 않는다. 대학일자리센터
    # '프로그램'은 학생역량관리시스템 비교과 프로그램과 같은 목록(같은 글 번호)이라 따로 받지 않는다.
    _scm_board(key="scm_notice", label="공지사항", path="/ko/guide/notice"),
    _scm_board(key="scm_promotion", label="홍보게시판", path="/ko/guide/notige"),
    _scm_board(key="scm_job", label="취업자료실", path="/ko/guide/job"),
    {
        "key": "scm_program",
        "name": "학생역량관리시스템 비교과 프로그램",
        "category": "비교과 프로그램",
        "board_type": "kau_program",
        "list_url": SCM_PROGRAM_LIST_URL,
        "base_url": SCM_BASE_URL,
        "max_posts": DEFAULT_POSTS_PER_BOARD,
        "source_name": SCM_SOURCE_NAME,
        "source_type": SCM_SOURCE_TYPE,
    },
]

# Notice Hub 목록·필터·챗봇에서 숨기는 출처. 이 출처로만 수집된 공지는 마하(channel=maha)에서만 보인다.
HUB_HIDDEN_SOURCE_NAMES = frozenset(
    {KAUNEWS_SOURCE_NAME, CAREER_EXTERNAL_SOURCE_NAME, SCM_SOURCE_NAME}
)
# 부기장 마하가 검색하는 출처: 공모전 대상 5개 사이트(kau·kaunews·scm·career·research).
MAHA_SOURCE_NAMES = frozenset(
    {
        SOURCE_NAME,
        KAUNEWS_SOURCE_NAME,
        SCM_SOURCE_NAME,
        CAREER_SOURCE_NAME,
        CAREER_EXTERNAL_SOURCE_NAME,
        RESEARCH_SOURCE_NAME,
    }
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data"
OUTPUT_FILE = OUTPUT_DIR / "kau_official_posts.json"
FAILED_OUTPUT_FILE = OUTPUT_DIR / "kau_official_failed.json"
LOG_FILE = OUTPUT_DIR / "crawler.log"
