# API 명세서

## 범위

이 문서는 KAU Notice Hub FastAPI 백엔드의 현재 API 계약을 정의한다.

현재 백엔드는 아래 구성을 기준으로 한다.

- FastAPI 서버
- SQLite DB(`NOTICE_DB_PATH`) 우선 저장소
- JSON 전체 스냅샷(`NOTICE_JSON_PATH`) 안전망과 부트스트랩 원천
- 기존 Next.js MVP API와 호환되는 응답 shape
- Swagger UI 기반 API 명세 확인
- 카카오 로그인과 자체 JWT 액세스 토큰, 공지 북마크. 사용자·북마크 데이터는 별도 SQLite 파일(`USER_DB_PATH`)

현재 범위에서는 API 버전 관리, 관리자 API, 큐, 별도 검색엔진을 추가하지 않는다.

로그인·북마크의 설계 배경과 프론트 연동 흐름은 [AUTH_BOOKMARK_API.md](AUTH_BOOKMARK_API.md)를 참고한다.

크롤러 주기 실행, JSON 게시, SQLite ingest 방식은 [CRAWLING_UPDATE.md](CRAWLING_UPDATE.md)를 따른다.

## 기본 URL

로컬 개발:

```text
http://localhost:8000
```

프론트엔드 환경변수:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

## API 문서 UI

FastAPI가 OpenAPI 문서를 자동 생성한다.

| URL                                  | 용도                                                  |
| ------------------------------------ | ----------------------------------------------------- |
| `http://localhost:8000/docs`         | Swagger UI. 브라우저에서 API 명세 확인 및 요청 테스트 |
| `http://localhost:8000/redoc`        | ReDoc 문서                                            |
| `http://localhost:8000/openapi.json` | OpenAPI JSON                                          |

## 공통 규칙

### 콘텐츠 타입

모든 요청/응답 본문은 JSON을 사용한다.

```http
Content-Type: application/json
```

### 필드 이름

프론트엔드 호환성을 위해 API 응답은 camelCase를 유지한다.

예:

- `audienceGroup`
- `sourceGroup`
- `sourceGroups`
- `pageSize`
- `totalPages`

### 날짜 형식

공지 날짜는 `YYYY-MM-DD` 형식을 사용한다.

```json
{
  "date": "2026-04-20"
}
```

### 필터 정규화

서버는 아래 값을 필터 없음으로 처리한다.

- 빈 문자열
- 공백만 있는 문자열
- `전체`
- `전체 출처`
- `전체 홈페이지`
- `전체 중분류`
- `전체 그룹`
- `전체 부서`
- `전체 분류`
- `__ALL_SOURCES__`
- `__ALL_DEPARTMENTS__`
- `__ALL_CATEGORIES__`
- `__ALL_AUDIENCES__`
- `__ALL_SOURCE_GROUPS__`
- `all`

지원하지 않거나 현재 대분류에서 유효하지 않은 필터는 에러로 처리하지 않고 무시한다.

### 페이지네이션 정규화

| 입력              | 동작       |
| ----------------- | ---------- |
| `page` 누락       | `1` 사용   |
| 잘못된 `page`     | `1` 사용   |
| `page < 1`        | `1` 사용   |
| `pageSize` 누락   | `20` 사용  |
| 잘못된 `pageSize` | `20` 사용  |
| `pageSize < 1`    | `1` 사용   |
| `pageSize > 100`  | `100` 사용 |

### 레이트리밋

공개 엔드포인트는 IP 단위 레이트리밋이 걸린다(기본값, `RATE_LIMIT_*` 환경변수로 조정하거나 `RATE_LIMIT_ENABLED=false`로 끌 수 있다).

- `POST /api/chat`, `POST /api/chat/stream`: IP당 15회/분 (`RATE_LIMIT_CHAT`)
- `GET /api/notices`, `GET /api/notices/{id}`: IP당 120회/분 (`RATE_LIMIT_NOTICES`)
- `POST /api/auth/kakao`, `POST /api/auth/kakao/token`: 합쳐서 IP당 10회/분 (`RATE_LIMIT_AUTH`)
- `GET /api/me`, `DELETE /api/me`, `/api/bookmarks` 전체: 합쳐서 IP당 120회/분 (`RATE_LIMIT_BOOKMARKS`). 토큰 검증을 통과한 요청만 센다. 토큰이 없거나 틀린 요청은 DB 조회 없이 바로 `401`로 끝난다.

한도 초과 시 `429`로 응답한다.

```json
{ "error": "요청이 너무 많습니다. 잠시 후 다시 시도해주세요." }
```

운영에서는 Caddy가 신뢰 가능한 `X-Real-IP`로 클라이언트를 식별하며, Caddy에서 요청 본문 크기를 `1MB`로 제한한다(초과 시 Caddy가 `413` 반환).

프론트가 BFF(Next.js/Vercel) 프록시로 백엔드를 호출하면 모든 요청의 출발 IP가 프록시 IP 하나로 보이므로, per-IP 한도가 전체 공용이 되는 것을 막기 위해 BFF는 실제 브라우저 IP를 `X-Client-IP`로, 공유 시크릿을 `X-Internal-Token`으로 함께 보낸다. 백엔드는 `X-Internal-Token`이 `INTERNAL_PROXY_TOKEN`과 일치할 때만 `X-Client-IP`를 신뢰하고, 아니면 `X-Real-IP`(직접 peer)로 폴백한다.

### 분류 규칙

분류 기준 문서는 [CLASSIFICATION.md](CLASSIFICATION.md)다.

중요 동작:

- 크롤러 데이터의 `source_name`은 문자열 또는 배열일 수 있다.
- 정규화된 공지는 `source`와 `sources`를 모두 노출한다.
- 복수 출처 공지는 관련된 모든 source 필터에 매칭되어야 한다.
- `source` 쿼리는 아래 대분류에서만 동작한다.
  - `학부 재학생(학과/전공별)`
  - `대학원생`
  - `평생·전문교육원`
- 다른 대분류에서는 `source` 쿼리를 무시한다.
- 선택된 대분류에 중분류가 없으면 `group` 쿼리를 무시한다.
- 알 수 없는 source는 버리지 않고 `그 외`로 분류한다.

### 인증

로그인이 필요한 엔드포인트(`/api/me`, `/api/bookmarks`)는 `POST /api/auth/kakao`(웹) 또는 `POST /api/auth/kakao/token`(앱)이 발급한 액세스 토큰을 요구한다. 두 로그인이 발급하는 토큰은 같다.

```http
Authorization: Bearer <accessToken>
```

| 항목 | 값 |
| --- | --- |
| 형식 | JWT, HS256 서명 (`JWT_SECRET`) |
| 클레임 | `sub`(내부 사용자 ID), `iat`, `exp` |
| 만료 | 기본 14일 (`JWT_EXPIRE_SECONDS`) |
| refresh token | 없음. 만료되면 다시 카카오 로그인 |

- 서버는 세션을 저장하지 않는다. 요청마다 토큰 서명과 만료를 검증하고, `sub` 사용자가 DB에 있는지 확인한다.
- 탈퇴한 사용자의 토큰은 만료 전이라도 `401`이 된다.
- 로그아웃 엔드포인트는 없다. 프론트(BFF)가 토큰을 담은 쿠키를 지운다.
- `JWT_SECRET`을 바꾸면 이미 발급한 토큰이 모두 `401`이 된다.

토큰이 없거나, 형식이 틀렸거나, 서명이 맞지 않거나, 만료됐거나, 사용자가 없으면 모두 같은 응답을 준다. 어느 경우인지는 서버 로그에만 남긴다.

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer
```

```json
{ "error": "로그인이 필요합니다." }
```

프론트는 `401`을 받으면 쿠키를 지우고 로그인을 다시 안내한다.

## 응답 모델

### `NoticeAttachment`

```ts
interface NoticeAttachment {
  name: string;
  url: string;
}
```

### `Notice`

```ts
interface Notice {
  id: string;
  title: string;
  content: string;
  url?: string;
  source?: string;
  sources?: string[];
  audienceGroup?: string;
  sourceGroup?: string;
  sourceGroups?: string[];
  category?: string;
  department?: string;
  date?: string;
  tags: string[];
  attachments: NoticeAttachment[];
  targetAudiences: string[] | null; // 적용 대상 라벨. null은 라벨 없음, []는 모든 학생
  targetExcludes: string[]; // 본문이 분명히 뺀 대상. 지금은 "신입생·편입생"만 쓴다
}
```

규칙:

- `tags`는 항상 배열이다.
- `attachments`는 항상 배열이다.
- `audienceGroup`, `sourceGroup`, `sourceGroups`는 백엔드에서 계산해 붙인다.
- `targetAudiences`, `targetExcludes`는 연구 세션이 검수한 라벨 파일(`NOTICE_LABELS_PATH`)에서 원문 URL로 맞춰 붙인다. 연구 라벨이 없는 새 공지는 크롤링 때 게시판 규칙과 LLM으로 만든 자동 라벨(`NOTICE_AUTO_LABELS_PATH`, [CRAWLING_UPDATE.md](CRAWLING_UPDATE.md#공지-대상-자동-라벨))을 쓴다. 게시판 기준 분류인 `audienceGroup`과는 별개다. [적용 대상 라벨](#적용-대상-라벨) 참고.
- `id`는 크롤링을 반복해도 바뀌지 않는 고정값이다. 클라이언트는 형식 없는 문자열로 다루고 길이나 형식에 의존하지 않는다.
  - 원본 JSON에 `id`가 있으면 그 값을 쓴다. 크롤러 JSON에는 없다.
  - 없으면 정규화한 원문 URL(`canonicalize_original_url`)의 SHA-256 앞 16자리 hex를 쓴다. 예: `a3f9c2e81b7d4056`
  - 원문 URL도 없으면 `제목`, `날짜`, `출처`로 같은 방식의 해시를 만든다.
  - 결과가 겹치면 뒤에 `-2`, `-3`을 붙인다.
  - 학교 사이트가 공지 URL을 바꾸거나 URL 정규화 규칙이 바뀌면 해당 공지의 ID도 바뀐다. 이때 옛 ID는 `404`가 되고, 다른 공지를 가리키지는 않는다.

### `NoticeFacets`

```ts
interface NoticeFacets {
  audienceGroups: string[];
  sourceGroups: string[];
  sources: string[];
  categories: string[];
  departments: string[];
}
```

facet 계산 기준:

| 필드             | 계산 범위                                                 |
| ---------------- | --------------------------------------------------------- |
| `audienceGroups` | 전체 데이터                                               |
| `sourceGroups`   | 대분류 필터 적용 후                                       |
| `sources`        | 대분류/중분류 필터 적용 후, source 필터 허용 대분류에서만 |
| `categories`     | 대분류/중분류 필터 적용 후                                |
| `departments`    | 대분류/중분류 필터 적용 후                                |

### `NoticeListResult`

```ts
interface NoticeListResult {
  items: Notice[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
  facets: NoticeFacets;
}
```

### `ErrorResponse`

```ts
interface ErrorResponse {
  error: string;
  detail?: string;
}
```

MVP에서는 에러 응답을 단순하게 유지한다. 내부 상세 원인은 서버 로그에 남긴다.

### `User`

```ts
interface User {
  id: string; // 내부 사용자 ID. 카카오 회원번호가 아니다.
  nickname?: string; // 카카오 닉네임. 현재 동의항목으로 받지 않아 항상 null
}
```

카카오 회원번호는 서버 DB에만 저장하고 응답에 내보내지 않는다. 현재 카카오 동의항목을 하나도 설정하지 않아 회원번호 외의 개인정보(닉네임, 프로필 이미지, 이메일 등)는 받지 않는다. `nickname`은 나중에 카카오 콘솔에서 닉네임 동의항목을 켜면 코드 수정 없이 채워지도록 남겨 둔 필드다.

### `AuthResult`

```ts
interface AuthResult {
  accessToken: string;
  tokenType: "Bearer";
  expiresIn: number; // 초 단위
  user: User;
}
```

### `Bookmark`

```ts
interface Bookmark {
  noticeId: string;
  bookmarkedAt: string; // UTC ISO 8601. 예: "2026-09-19T06:30:00Z"
  notice: Notice | null; // 현재 공지 스냅샷에 있으면 전체 공지, 없으면 null
  saved: NoticeReference; // 북마크한 시점에 저장한 사본. 항상 있다
}
```

- 공지는 1년이 지나면 스냅샷에서 빠질 수 있다. 이때 `notice`는 `null`이 되지만 북마크는 지우지 않는다. 프론트는 `saved.title`과 원문 링크 `saved.url`로 "삭제된 공지" 카드를 보여준다.
- `notice`가 있으면 공지 목록과 같은 카드 컴포넌트를 그대로 쓸 수 있다.
- `saved`는 북마크한 시점의 값이다. 이후 공지 제목이 바뀌어도 갱신하지 않는다.
- `bookmarkedAt`은 공지 `date`(`YYYY-MM-DD`)와 달리 시각까지 포함한다.

### `BookmarkListResult`

```ts
interface BookmarkListResult {
  items: Bookmark[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}
```

## 엔드포인트

### `GET /health`

헬스 체크 API.

#### 응답 `200`

```json
{
  "status": "ok"
}
```

MVP는 `status`만 반환해도 된다.

### `GET /api/notices`

페이지네이션된 공지 목록과 필터 후보(facet)를 반환한다.

#### 쿼리 파라미터

| 이름          | 타입           | 필수   | 설명                                               |
| ------------- | -------------- | ------ | -------------------------------------------------- |
| `audience`    | string         | 아니오 | 대상자 대분류                                      |
| `group`       | string         | 아니오 | 중분류                                             |
| `sourceGroup` | string         | 아니오 | `group` 별칭. 호환성 용도                          |
| `source`      | string         | 아니오 | 세부 홈페이지/source 필터                          |
| `q`           | string         | 아니오 | 검색어                                             |
| `category`    | string         | 아니오 | category 필터                                      |
| `department`  | string         | 아니오 | department 필터                                    |
| `target`      | string         | 아니오 | 적용 대상 필터. [적용 대상 라벨](#적용-대상-라벨) 참고 |
| `channel`     | string         | 아니오 | 공지를 보여 줄 화면. 없거나 `maha`가 아니면 Notice Hub. [화면별 공지 범위](#화면별-공지-범위) 참고 |
| `page`        | string/integer | 아니오 | 페이지 번호. 잘못된 값은 `1`로 보정                |
| `pageSize`    | string/integer | 아니오 | 페이지 크기. 잘못된 값은 `20`으로 보정, 최대 `100` |

#### 화면별 공지 범위

같은 공지 DB를 KAU Notice Hub와 부기장 마하(공모전 출품 챗봇)가 함께 쓴다. 구현은 `app/classification.py`의 `is_visible_in_channel`과 `app/sqlite_repository.py`의 `_channel_clause`.

| `channel` | 보이는 공지 |
| --- | --- |
| 없음·`hub`·그 밖의 값 | 마하 전용 출처(`한국항공대학교 채널K`, `한국항공대학교 학생역량관리시스템`, `한국항공대학교 대학일자리플러스센터 교외 공지사항`)로만 수집된 공지를 뺀 전체 |
| `maha` | 공모전 대상 5개 사이트 출처(`한국항공대학교 공식 홈페이지`, 채널K, 학생역량관리시스템, 대학일자리플러스센터, 대학일자리플러스센터 교외 공지사항, `한국항공대학교 산학협력단`)가 하나라도 있는 공지 |

출처 목록은 `app/crawler/config.py`의 `HUB_HIDDEN_SOURCE_NAMES`, `MAHA_SOURCE_NAMES`. facet은 `channel`과 무관하게 Notice Hub 기준으로 계산한다. 공지 상세(`GET /api/notices/{id}`)는 화면을 가리지 않는다.

#### 필터 적용 순서

1. 전체 공지 로드
2. `channel`에 맞는 공지만 남김, `audience` 필터 적용
3. 사용 가능한 `sourceGroups` 계산
4. 선택된 대분류에서 유효한 경우에만 `group` 필터 적용
5. `source` 필터 허용 여부 판단
6. `source`, `category`, `department`, `target`, `q` 필터 적용
7. 검색 점수화 및 정렬
8. 페이지네이션
9. 응답 항목에 분류 필드 추가

`q`가 있으면 필터와 검색어에 걸린 공지 중 500건만 후보로 읽어 점수를 매긴다(메모리 보호). 검색어를 많이 담은 공지부터, 같으면 최신순으로 남긴다. 이때 `total`과 `totalPages`는 점수를 매긴 결과 수 기준이라 모든 페이지에 항목이 있다. 500건보다 많이 걸리는 넓은 검색어는 나머지 공지가 결과에서 빠지므로, 검색어나 필터를 좁혀야 찾을 수 있다.

#### 적용 대상 라벨

`target` 값은 5개다. 이 밖의 값이나 필터 없음 값(`전체` 등)은 무시한다. facet은 `target`과 무관하게 계산한다.

| `target` | 보이는 `targetAudiences` 코드 |
| --- | --- |
| `학부재학생` | `학부재학생` |
| `신입생·편입생` | `신입생·편입생`, `학부재학생` |
| `일반대학원생` | `일반대학원생` |
| `특수대학원생` | `항공경영대학원생`, `항공우주정책대학원생` |
| `교직원·기타` | `교직원`, `부속기관교육생`, `외부` |

공지 하나가 `target`에 보이는지는 아래 순서로 정한다. 연구 코드(이 저장소 밖 `noticebench/audience.py`의 `covers`)와 같은 규칙이다. 구현은 `app/notice_labels.py`의 `covers`.

1. 라벨이 없으면(`targetAudiences: null`) 보인다. 라벨이 없다고 공지가 사라지지 않게 한다.
2. `target`이 `targetExcludes`에 있으면 보이지 않는다.
3. `targetAudiences`가 빈 목록이면(모든 학생) 보인다.
4. 위 표에서 그 `target`이 보는 코드 중 하나라도 `targetAudiences`에 있으면 보인다.

챗봇(`/api/chat`, `/api/chat/stream`)은 요청의 `userGroup`을 같은 `target` 값으로 검색 후보에 건다. 답변 프롬프트에는 넣지 않는다.

#### 검색어 매칭

`q`는 다음 순서로 시도하며, 하나라도 통과하면 결과에 포함된다.

1. 정규화한 `q` 전체가 검색 텍스트에 부분 문자열로 포함
2. 공백/구두점을 제거한 `q`가 동일하게 정규화한 검색 텍스트에 포함 (띄어쓰기 변종 흡수)
3. 토큰별 매칭. 토큰은 stop word(`알려줘`, `최신`, `안내` 등)와 1글자 한글을 제거한 결과이며, 토큰 개수가 2개 이상이면 최소 2개가 매칭되어야 한다.

#### 정렬

`q`가 있으면:

1. 검색 점수 내림차순. 점수는 토큰별 매칭 위치 가중치(title 7, tags 3, source/category 2, content 1)에 최신성 보정을 합산한다. 제목과 본문에서는 4글자 이상인 토큰을 띄어쓰기를 무시하고 찾는다(`겨울계절학기` = `겨울 계절학기`).
2. 검색어가 두 단어 이상이면 제목과 본문을 합쳐 단어를 하나 더 담을 때마다 5점, 검색어가 그대로 이어서 나오면 10점을 더한다. 검색어가 모두 본문에 든 공지가, 제목에 한 단어만 걸린 공지보다 앞에 온다.

챗봇 검색은 2번 가산점과 후보를 고르는 순서(검색어를 많이 담은 순)를 쓰지 않는다. LLM이 뽑은 키워드를 나열해 검색하므로, 키워드가 우연히 이어진 다른 공지가 앞으로 온다.

### Notice.content 포맷

`content` 필드는 **Markdown(CommonMark + GFM 표) 문자열**이다. 프론트엔드는 Markdown renderer(react-markdown, marked 등)로 그려야 한다.

- 헤딩: `# ## ### ...`
- 목록: `-`, `1.`
- 표: GFM 표 (`| 헤더 | 헤더 |` 형태)
- 링크: `[text](url)` — 상대 경로는 크롤링 시 절대 URL로 치환됨
- 이미지: `![alt](url)` — 동일하게 절대 URL 보장
- 본문이 비어 있는 공지는 `**[이미지 본문]**`, `**[동영상 본문]**`, `**[첨부파일 공지]**` 같은 fallback 헤더로 시작한다. 마이그레이션 이전 데이터에는 `[이미지 본문] ...`처럼 bold 없는 plain text 형태가 남아 있을 수 있고, 둘 다 Markdown으로 안전하게 렌더된다.

   - 7일 이내 `+5`, 30일 이내 `+3`, 90일 이내 `+1`, 365일 초과 `-2`
   - 매칭 점수가 0인 공지에는 최신성 보정을 적용하지 않는다.
2. 최신 `date` 내림차순
3. 제목 가나다순

`q`가 없으면:

1. 최신 `date` 내림차순
2. 제목 가나다순

#### 요청 예시

```http
GET /api/notices?audience=학부%20재학생(학과%2F전공별)&group=공과대&source=한국항공대학교%20컴퓨터공학과&page=1&pageSize=20
```

#### 응답 `200`

```json
{
  "items": [
    {
      "id": "notice-001",
      "title": "2026학년도 수강신청 안내",
      "content": "수강신청 기간은 ...",
      "url": "https://example.com/notice/1",
      "source": "한국항공대학교 컴퓨터공학과",
      "sources": ["한국항공대학교 컴퓨터공학과"],
      "audienceGroup": "학부 재학생(학과/전공별)",
      "sourceGroup": "AI융합대",
      "sourceGroups": ["AI융합대"],
      "category": "학사",
      "department": "교무처",
      "date": "2026-04-20",
      "tags": ["학사", "한국항공대학교 컴퓨터공학과"],
      "attachments": []
    }
  ],
  "total": 1,
  "page": 1,
  "pageSize": 20,
  "totalPages": 1,
  "facets": {
    "audienceGroups": ["공식 홈페이지", "학부 재학생(학과/전공별)", "그 외"],
    "sourceGroups": ["공과대", "AI융합대", "항공경영대", "그 외 학부"],
    "sources": ["한국항공대학교 컴퓨터공학과"],
    "categories": ["학사"],
    "departments": ["교무처"]
  }
}
```

#### 응답 `500`

```json
{
  "error": "공지 목록을 불러오지 못했습니다."
}
```

대표 원인:

- SQLite DB 조회 실패
- SQLite DB 부트스트랩에 필요한 JSON 파일 없음
- JSON 최상위 타입이 배열이 아님
- JSON 파싱 실패 및 이전 정상 캐시 없음

### `GET /api/notices/{id}`

ID로 공지 상세를 반환한다.

#### 경로 파라미터

| 이름 | 타입   | 필수 | 설명    |
| ---- | ------ | ---- | ------- |
| `id` | string | 예   | 공지 ID |

#### 요청 예시

```http
GET /api/notices/notice-001
```

#### 응답 `200`

```json
{
  "id": "notice-001",
  "title": "2026학년도 수강신청 안내",
  "content": "수강신청 기간은 ...",
  "url": "https://example.com/notice/1",
  "source": "한국항공대학교 공식 홈페이지",
  "sources": ["한국항공대학교 공식 홈페이지"],
  "audienceGroup": "공식 홈페이지",
  "sourceGroup": "학사",
  "sourceGroups": ["학사"],
  "category": "학사",
  "department": "교무처",
  "date": "2026-04-20",
  "tags": ["학사", "한국항공대학교 공식 홈페이지"],
  "attachments": [
    {
      "name": "수강신청 안내.pdf",
      "url": "https://example.com/files/course.pdf"
    }
  ]
}
```

#### 응답 `404`

```json
{
  "error": "공지 항목을 찾을 수 없습니다."
}
```

#### 응답 `500`

```json
{
  "error": "공지 상세를 불러오지 못했습니다."
}
```

### `POST /api/chat`

공지 검색 결과를 근거로 사용자 질문에 답변한다.

MVP 기준:

- `GET /api/notices`와 같은 키워드 검색/필터로 관련 공지를 찾는다.
- `RAG_ENABLED=true`이고 `OPENAI_API_KEY`가 설정돼 있으면 OpenAI Responses API로 답변을 생성한다 (`usedFallback=false`, `model`은 공지를 찾은 질문이면 `ANSWER_MODEL`, 이전 대화만으로 답하면 `OPENAI_MODEL`).
- `RAG_QUERY_EXTRACTION_ENABLED=true`(기본)이면 검색 직전 분기(triage) LLM이 `search`/`history`/`out_of_domain`을 정하고, `search`면 질문에서 명사 키워드를 뽑아 검색어로 쓴다. 분기가 실패하면 질문 원문을 그대로 검색한다.
- `history` 분기: 이전 대화가 쌓인 상태에서 직전 답변을 재가공하는 후속 질문("더 짧게", "두 번째 거 제목 뭐였지")이면 새 검색 없이 history만으로 답한다. 이때 `references`는 빈 배열이다. 이전 대화가 없으면 이 분기는 쓰지 않고 검색으로 강등한다.
- `out_of_domain` 분기: 질문을 공지 도메인 밖으로 판정하면 검색을 skip하고 "KAU 공지 안내만 도와드릴 수 있어요" 안내를 `usedFallback=true`로 돌려준다. SSE에서는 `search_completed`의 `references`가 빈 배열이고 `answer_completed`에 안내 문구가 들어간다. 단 `history`가 비어 있지 않으면 도메인 외로 단정하지 않고 질문 원문으로 검색을 시도한다.
- 검색은 `RAG_CANDIDATE_POOL`(기본 15)개 후보를 가져온 뒤, 후보가 `RAG_MAX_REFERENCES`보다 많으면 rerank LLM이 제목·게시일·본문 발췌를 보고 관련 공지를 최종 n개로 좁힌다. "지금 신청 가능한" 류 질문은 발췌의 접수·마감 기간과 오늘 날짜로 마감 지난 공지·결과발표·조달 공지를 제외한다. 후보가 n개 이하면 rerank를 생략한다.
- 키워드 기반 검색이 0건이거나 rerank가 관련 공지 없음(빈 배열)으로 판정하면 무관한 최신 공지로 채우지 않고 빈 `references`와 fallback 답변을 반환한다.
- 비활성화/키 부재/호출 실패 시 local fallback 답변을 반환한다 (`usedFallback=true`, `model="local-fallback"`).
- 벡터 검색 기반 RAG는 아직 구현하지 않는다. 자세한 동작과 환경변수는 [RAG_PLAN.md](RAG_PLAN.md)를 참고한다.
- UI에서 단계별 진행("공지 검색중 → 검색 완료 → 답변 생성")을 그려야 하면 아래 `POST /api/chat/stream` SSE 엔드포인트를 사용한다.
- 후속 질문 맥락을 유지하려면 요청 본문의 `history` 필드(`ChatMessage[]`)에 이전 대화를 함께 전달한다. 서버는 최근 10개 메시지까지만 사용하고 각 메시지는 500자에서 잘라 LLM 프롬프트에 포함시킨다. history는 데이터로만 취급되며 시스템 지시 변경에 사용되지 않는다.
- 답변 LLM에는 서버 기준 오늘 날짜가 시스템 프롬프트로 주입된다. 사용자가 "지금", "현재", "이번주", "신청 가능" 같은 시간 한정 표현을 쓰면 LLM이 각 공지 본문의 마감일을 오늘 기준으로 비교해 마감이 지난 공지를 답에서 제외하고, 마감 정보가 불분명하면 "마감 정보 확인 필요"라고 안내한다.

### `POST /api/chat/stream`

`POST /api/chat`과 동일한 입력을 받아 Server-Sent Events(SSE)로 단계별 결과를 스트리밍한다. 응답 `Content-Type`은 `text/event-stream`이며 각 줄은 `data: {...}\n\n` 형식의 JSON이다.

#### 이벤트 타입

| `type`             | 시점                          | 추가 필드                                               |
| ------------------ | ----------------------------- | ------------------------------------------------------- |
| `search_started`   | 검색 시작 직전                | 없음                                                    |
| `search_completed` | references가 결정된 직후      | `references: NoticeReference[]`                         |
| `answer_delta`     | LLM 답변 토큰이 생성될 때마다 | `delta: string` (부분 답변 조각)                        |
| `answer_completed` | LLM 답변 또는 fallback 완료   | `answer: string`, `usedFallback: bool`, `model: string` |
| `error`            | 처리 중 예외 발생             | `error: string`                                         |

이벤트 순서는 정상 흐름에서 `search_started` → `search_completed` → (`answer_delta` 0회 이상) → `answer_completed`다. LLM 답변은 OpenAI Responses API의 스트리밍으로 받아 토큰 단위 `answer_delta`로 흘려보내며, `answer_completed.answer`는 모든 `delta`를 순서대로 이어 붙인 최종 전체 답변과 같다. RAG 비활성/키 부재/호출 실패로 local fallback을 쓰는 경우에는 `answer_delta` 없이 `answer_completed`만 한 번 보낸다(`usedFallback=true`). 실패 시 마지막에 `error` 이벤트가 추가될 수 있다.

#### 요청 본문

`POST /api/chat`과 동일한 `ChatRequestBody`.

#### 응답 예시

```text
data: {"type": "search_started"}

data: {"type": "search_completed", "references": [{"id": "...", "title": "...", "url": "...", "source": "...", "date": "..."}]}

data: {"type": "answer_delta", "delta": "수강신청은 "}

data: {"type": "answer_delta", "delta": "3월 2일부터 "}

data: {"type": "answer_completed", "answer": "수강신청은 3월 2일부터 ...", "usedFallback": false, "model": "gpt-4.1-mini"}
```

클라이언트는 `answer_delta.delta`를 도착 순서대로 이어 붙여 답변을 점진적으로 렌더링하고, `answer_completed.answer`로 최종 본문을 확정하면 된다. 검색 결과가 0건이거나 RAG가 비활성/실패면 `answer_delta` 없이 `answer_completed`만 오고 `usedFallback`이 `true`, `model`이 `"local-fallback"`이며 `answer`는 local fallback 메시지다.

#### 요청 본문

```ts
interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

interface ChatRequestBody {
  question: string;
  history?: ChatMessage[]; // 선택. 최근 대화 turn (default [])
  audienceGroup?: string;
  sourceGroup?: string;
  source?: string;
  category?: string;
  department?: string;
  userGroup?: string; // 선택. 사용자가 고른 공지 대상. 목록 target과 같은 5개 값
  sessionId?: string; // 선택. 세션 로깅이 켜진 경우에만 사용 (아래 참고)
  channel?: string; // 선택. "maha"면 부기장 마하 범위로 검색. 목록 channel과 같은 규칙
}
```

`userGroup`은 `학부재학생`, `신입생·편입생`, `일반대학원생`, `특수대학원생`, `교직원·기타` 중 하나다. 주면 챗봇이 찾는 공지 후보(검색과, 검색 결과가 없을 때의 최신 공지)를 [적용 대상 라벨](#적용-대상-라벨) 규칙으로 거른다. 라벨 없는 공지는 거르지 않는다. 답변 프롬프트에는 넣지 않는다. 모르는 값이나 빈 값은 필터 없음으로 보고 400으로 막지 않는다. 세션 로깅이 켜져 있으면 user·assistant 턴 모두 `user_group`에 남는다.

`channel`은 검색 후보(검색과, 검색 결과가 없을 때의 최신 공지)에 [화면별 공지 범위](#화면별-공지-범위)를 건다. 없으면 Notice Hub 범위다.

`sessionId`는 선택 필드다. 클라이언트가 대화 시작 시 한 번 발급(예: UUID)해 같은 대화의 매 `/api/chat`·`/api/chat/stream` 요청에 함께 보낸다. 서버에서 `CHAT_LOGGING_ENABLED=true`이고 요청에 `sessionId`가 있을 때만, 평가셋·챗봇 개선용으로 각 턴(사용자 질문 / LLM 답변)을 별도 SQLite 파일(`CHAT_LOG_DB_PATH`, 운영 notice DB와 분리)에 append 저장한다. 저장은 응답 전송과 분리된 백그라운드에서 best-effort로 수행되며, 실패해도 응답에는 영향을 주지 않는다. `sessionId`가 없거나 로깅이 꺼져 있으면 아무것도 저장하지 않으며 응답 형태도 동일하다(비파괴적). 응답 본문에는 로깅 관련 필드가 추가되지 않는다.

assistant 턴에는 검색 단계 trace(triage keywords, 후보 목록, rerank 결과, 단계별 latency)가 `retrieval_json`으로 함께 저장된다. 검색이 어긋난 세션이 triage / 검색 / rerank 중 어디서 틀어졌는지 로그만으로 판별하기 위한 진단용이며, 응답 body와 SSE 이벤트에는 노출되지 않는다.

#### 요청 예시

```json
{
  "question": "공모전 정보 알려줘",
  "audienceGroup": "재학생 비교과·글로벌 프로그램",
  "sourceGroup": "국제교류"
}
```

#### 응답 모델

```ts
interface NoticeReference {
  id: string;
  title: string;
  url?: string;
  source?: string;
  date?: string;
}

interface ChatAnswer {
  answer: string;
  references: NoticeReference[];
  usedFallback: boolean;
  model: string;
}
```

#### 응답 `200`

```json
{
  "answer": "관련 공지를 찾았습니다. 자세한 내용은 아래 공지를 확인하세요.",
  "references": [
    {
      "id": "notice-101",
      "title": "국제교류 프로그램 모집 안내",
      "url": "https://example.com/notice/101",
      "source": "한국항공대학교 국제교류처",
      "date": "2026-04-22"
    }
  ],
  "usedFallback": true,
  "model": "local-fallback"
}
```

#### 응답 `400`

```json
{
  "error": "question 필드는 필수입니다."
}
```

#### 응답 `500`

```json
{
  "error": "챗봇 응답을 생성하지 못했습니다."
}
```

### `POST /api/auth/kakao`

카카오 인가 code를 받아 로그인하고 액세스 토큰을 발급한다. 처음 로그인하는 카카오 계정이면 사용자를 새로 만들고, 이미 있으면 마지막 로그인 시각을 갱신한다(닉네임 동의항목을 켜면 닉네임도 갱신).

백엔드는 code를 카카오 토큰으로 교환하고(`https://kauth.kakao.com/oauth/token`), 그 토큰으로 사용자 정보를 조회한다(`https://kapi.kakao.com/v2/user/me`). 카카오 토큰은 저장하지 않는다. 인가 요청을 시작하고 CSRF 방지용 `state`를 검증하는 일은 프론트가 맡는다.

#### 요청 본문

```ts
interface KakaoLoginRequest {
  code: string; // 카카오가 콜백으로 준 인가 code
  redirectUri: string; // 인가 요청에 사용한 redirect_uri와 같은 값
}
```

- `redirectUri`는 `KAKAO_ALLOWED_REDIRECT_URIS`에 있는 값과 정확히 같아야 한다. 로컬과 운영의 콜백 주소가 달라 요청으로 받되, 허용 목록 밖이면 카카오를 호출하지 않고 거부한다.
- 인가 code는 1회용이다. 같은 code로 다시 요청하면 `401`이다.

#### 요청 예시

```http
POST /api/auth/kakao
Content-Type: application/json

{
  "code": "kakao-authorization-code",
  "redirectUri": "https://kau-notice-hub.app/auth/kakao/callback"
}
```

#### 응답 `200`

```json
{
  "accessToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "tokenType": "Bearer",
  "expiresIn": 1209600,
  "user": {
    "id": "u_7f3a9c21d04e8b65",
    "nickname": null
  }
}
```

#### 오류 응답

| 상태 | `error` | 원인 |
| --- | --- | --- |
| `400` | `code와 redirectUri는 필수입니다.` | 필드 누락 또는 빈 문자열 |
| `400` | `허용되지 않은 redirectUri입니다.` | 허용 목록 밖의 `redirectUri` |
| `401` | `카카오 인증에 실패했습니다.` | code 만료·재사용·위조, redirect_uri 불일치, 잘못된 앱 키 |
| `429` | `요청이 너무 많습니다. 잠시 후 다시 시도해주세요.` | 레이트리밋 |
| `500` | `로그인을 처리하지 못했습니다.` | 사용자 DB 저장 실패 |
| `502` | `카카오 서버와 통신하지 못했습니다.` | 카카오 API 타임아웃(5초)·5xx·예상과 다른 응답 |
| `503` | `로그인을 사용할 수 없습니다.` | `KAKAO_REST_API_KEY`, `KAKAO_ALLOWED_REDIRECT_URIS`, `JWT_SECRET`(32자 이상) 중 하나가 없음 |

카카오가 돌려준 오류 코드(`KOE320` 등)는 응답에 넣지 않고 서버 로그에만 남긴다.

### `POST /api/auth/kakao/token`

앱 로그인. 앱의 카카오 SDK가 발급받은 카카오 access token으로 로그인하고 액세스 토큰을 발급한다. 사용자 생성·갱신과 응답 형식은 `POST /api/auth/kakao`와 같다. 웹과 앱이 같은 카카오 앱을 쓰면 회원번호가 같으므로 같은 사용자(북마크 포함)로 로그인된다.

백엔드는 먼저 토큰 정보를 조회해(`https://kapi.kakao.com/v1/user/access_token_info`) 토큰의 `app_id`가 `KAKAO_APP_ID`와 같은지 확인한 뒤, 사용자 정보를 조회한다(`https://kapi.kakao.com/v2/user/me`). 다른 카카오 앱에서 발급된 토큰은 사용자 정보를 조회하지 않고 거부한다. 카카오 토큰은 저장하지 않는다.

#### 요청 본문

```ts
interface KakaoTokenLoginRequest {
  accessToken: string; // 카카오 SDK가 발급받은 카카오 access token
}
```

#### 요청 예시

```http
POST /api/auth/kakao/token
Content-Type: application/json

{
  "accessToken": "kakao-access-token"
}
```

#### 응답 `200`

`POST /api/auth/kakao`의 응답과 같다.

#### 오류 응답

| 상태 | `error` | 원인 |
| --- | --- | --- |
| `400` | `accessToken은 필수입니다.` | 필드 누락 또는 빈 문자열 |
| `401` | `카카오 인증에 실패했습니다.` | 만료·위조된 카카오 토큰, 다른 카카오 앱에서 발급된 토큰 |
| `429` | `요청이 너무 많습니다. 잠시 후 다시 시도해주세요.` | 레이트리밋(`POST /api/auth/kakao`와 합산) |
| `500` | `로그인을 처리하지 못했습니다.` | 사용자 DB 저장 실패 |
| `502` | `카카오 서버와 통신하지 못했습니다.` | 카카오 API 타임아웃(5초)·5xx·예상과 다른 응답 |
| `503` | `로그인을 사용할 수 없습니다.` | `KAKAO_APP_ID`, `JWT_SECRET`(32자 이상) 중 하나가 없음 |

### `GET /api/me`

토큰 주인의 정보를 반환한다. 프론트가 로그인 상태를 표시할 때 쓴다.

#### 응답 `200`

```json
{
  "id": "u_7f3a9c21d04e8b65",
  "nickname": null
}
```

#### 오류 응답

| 상태 | `error` |
| --- | --- |
| `401` | `로그인이 필요합니다.` |
| `429` | `요청이 너무 많습니다. 잠시 후 다시 시도해주세요.` |
| `500` | `사용자 정보를 확인하지 못했습니다.` |

### `DELETE /api/me`

회원 탈퇴. 사용자와 그 사용자의 북마크를 모두 삭제한다.

- 삭제 후 기존 토큰은 `401`이 된다.
- 같은 카카오 계정으로 다시 로그인하면 새 사용자로 만든다.
- 카카오 쪽 앱 연결 끊기(unlink)는 하지 않는다. 사용자는 카카오 계정 설정에서 직접 연결을 끊을 수 있다.

#### 응답 `204`

본문 없음.

#### 오류 응답

| 상태 | `error` |
| --- | --- |
| `401` | `로그인이 필요합니다.` |
| `429` | `요청이 너무 많습니다. 잠시 후 다시 시도해주세요.` |
| `500` | `회원 탈퇴를 처리하지 못했습니다.` 또는 `사용자 정보를 확인하지 못했습니다.` |

### `GET /api/bookmarks`

내 북마크 목록을 최근에 북마크한 순서로 반환한다. 로그인이 필요하다.

#### 쿼리 파라미터

| 이름 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `page` | string/integer | 아니오 | 페이지 번호. 잘못된 값은 `1`로 보정. 마지막 페이지를 넘으면 마지막 페이지를 반환 |
| `pageSize` | string/integer | 아니오 | 페이지 크기. 잘못된 값은 `20`으로 보정, 최대 `100` |

#### 응답 `200`

```json
{
  "items": [
    {
      "noticeId": "a3f9c2e81b7d4056",
      "bookmarkedAt": "2026-09-19T06:30:00Z",
      "notice": {
        "id": "a3f9c2e81b7d4056",
        "title": "2026학년도 2학기 수강신청 안내",
        "content": "수강신청 기간은 ...",
        "url": "https://www.kau.ac.kr/...",
        "source": "한국항공대학교 공식 홈페이지",
        "sources": ["한국항공대학교 공식 홈페이지"],
        "audienceGroup": "공식 홈페이지",
        "sourceGroup": "학사",
        "sourceGroups": ["학사"],
        "category": "학사",
        "date": "2026-08-20",
        "tags": ["학사"],
        "attachments": []
      },
      "saved": {
        "id": "a3f9c2e81b7d4056",
        "title": "2026학년도 2학기 수강신청 안내",
        "url": "https://www.kau.ac.kr/...",
        "source": "한국항공대학교 공식 홈페이지",
        "date": "2026-08-20"
      }
    },
    {
      "noticeId": "5d10be7f02c94a8e",
      "bookmarkedAt": "2025-09-02T01:12:00Z",
      "notice": null,
      "saved": {
        "id": "5d10be7f02c94a8e",
        "title": "2025학년도 국가장학금 2차 신청 안내",
        "url": "https://www.kau.ac.kr/...",
        "source": "한국항공대학교 공식 홈페이지",
        "date": "2025-08-28"
      }
    }
  ],
  "total": 2,
  "page": 1,
  "pageSize": 20,
  "totalPages": 1
}
```

#### 오류 응답

| 상태 | `error` |
| --- | --- |
| `401` | `로그인이 필요합니다.` |
| `429` | `요청이 너무 많습니다. 잠시 후 다시 시도해주세요.` |
| `500` | `북마크 목록을 불러오지 못했습니다.` |

### `GET /api/bookmarks/ids`

내가 북마크한 공지 ID 전체를 최근 순으로 반환한다. 공지 목록·상세 화면에서 북마크 아이콘을 채울지 판단하는 데 쓴다. 로그인이 필요하다.

기존 `GET /api/notices` 응답에 북마크 여부를 섞지 않기 위해 따로 둔다. 사용자당 북마크 수에 상한(`BOOKMARK_MAX_PER_USER`)이 있어 응답 크기가 제한된다.

#### 응답 `200`

```json
{
  "noticeIds": ["a3f9c2e81b7d4056", "5d10be7f02c94a8e"]
}
```

#### 오류 응답

| 상태 | `error` |
| --- | --- |
| `401` | `로그인이 필요합니다.` |
| `429` | `요청이 너무 많습니다. 잠시 후 다시 시도해주세요.` |
| `500` | `북마크 목록을 불러오지 못했습니다.` |

### `PUT /api/bookmarks/{noticeId}`

공지를 북마크한다. 이미 북마크한 공지면 아무것도 바꾸지 않고 기존 북마크를 반환한다(멱등). 로그인이 필요하고 요청 본문은 없다.

#### 경로 파라미터

| 이름 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `noticeId` | string | 예 | 공지 ID |

#### 응답

| 상태 | 의미 | 본문 |
| --- | --- | --- |
| `201` | 새로 북마크함 | `Bookmark` |
| `200` | 이미 북마크돼 있음 | `Bookmark` (기존 `bookmarkedAt`, `saved` 유지) |

#### 오류 응답

| 상태 | `error` | 원인 |
| --- | --- | --- |
| `401` | `로그인이 필요합니다.` | 인증 실패 |
| `404` | `공지 항목을 찾을 수 없습니다.` | 현재 공지 스냅샷에 없는 ID. 새 북마크만 해당하고, 이미 북마크한 공지는 스냅샷에서 빠졌어도 `200` |
| `409` | `북마크는 최대 500개까지 저장할 수 있습니다.` | 상한 초과. 숫자는 `BOOKMARK_MAX_PER_USER`. 이미 있는 북마크 재요청은 상한과 무관하게 `200` |
| `429` | `요청이 너무 많습니다. 잠시 후 다시 시도해주세요.` | 레이트리밋 |
| `500` | `북마크를 저장하지 못했습니다.` | 저장 실패 |

### `DELETE /api/bookmarks/{noticeId}`

북마크를 삭제한다. 북마크하지 않은 공지여도 성공으로 처리한다(멱등). 로그인이 필요하다.

#### 응답 `204`

본문 없음.

#### 오류 응답

| 상태 | `error` |
| --- | --- |
| `401` | `로그인이 필요합니다.` |
| `429` | `요청이 너무 많습니다. 잠시 후 다시 시도해주세요.` |
| `500` | `북마크를 삭제하지 못했습니다.` |

## CORS

MVP 로컬 개발에서는 프론트엔드 origin을 허용한다.

```text
http://localhost:3000
```

필요하면 환경변수로 허용 origin을 관리한다.

```env
BACKEND_CORS_ORIGINS=http://localhost:3000
```

## 환경변수

| 이름                                       | 필수   | 기본값                           | 설명                                                                                 |
| ------------------------------------------ | ------ | -------------------------------- | ------------------------------------------------------------------------------------ |
| `NOTICE_JSON_PATH`                         | 아니오 | `./data/kau_official_posts.json` | 크롤러 JSON 파일 경로                                                                |
| `NOTICE_DB_PATH`                           | 아니오 | `./data/kau_notice_hub.db`       | API가 우선 읽는 SQLite DB 경로                                                       |
| `NOTICE_LABELS_PATH`                       | 아니오 | `./data/notice_labels.jsonl`     | 공지 적용 대상 라벨 JSONL. 없으면 라벨 없이 ingest                                   |
| `NOTICE_AUTO_LABEL_ENABLED`                | 아니오 | `false`                          | 새 공지 대상 자동 라벨(게시판 규칙 + LLM). compose 기본은 `true`                     |
| `NOTICE_AUTO_LABELS_PATH`                  | 아니오 | `./data/notice_labels_auto.jsonl` | 자동 라벨 JSONL. 연구 라벨이 없는 공지에만 쓴다                                     |
| `NOTICE_AUTO_LABEL_MODEL`                  | 아니오 | `gpt-6-luna`                     | 자동 라벨 LLM 모델                                                                   |
| `NOTICE_AUTO_LABEL_REASONING_EFFORT`       | 아니오 | `none`                           | 추론 모델 effort. 비우면 temperature 0으로 호출(추론 모델이 아닐 때)                  |
| `NOTICE_AUTO_LABEL_MAX_LLM_CALLS_PER_RUN`  | 아니오 | `100`                            | 수집 1회당 자동 라벨 LLM 호출 상한                                                   |
| `OPENAI_API_KEY`                           | 아니오 | empty                            | content 보강과 RAG 챗봇 OpenAI 호출에 사용. 없으면 챗봇은 local fallback             |
| `OPENAI_MODEL`                             | 아니오 | `gpt-4.1-mini`                   | 질문자 대상이 없는 rerank, 이전 대화만으로 답하는 답변                               |
| `ANSWER_MODEL`                             | 아니오 | `gpt-6-luna`                     | 공지를 찾은 질문의 답변 생성 모델                                                    |
| `ANSWER_REASONING_EFFORT`                  | 아니오 | `none`                           | 위 모델의 추론 effort. 비우면 temperature 0으로 호출(추론 모델이 아닐 때)             |
| `TRIAGE_MODEL`                             | 아니오 | `gpt-6-luna`                     | `/api/chat` 분기(키워드 추출) 모델                                                    |
| `TRIAGE_REASONING_EFFORT`                  | 아니오 | `none`                           | 위 모델의 추론 effort. 비우면 temperature 0으로 호출(추론 모델이 아닐 때)             |
| `TARGET_RERANK_MODEL`                      | 아니오 | `gpt-6-luna`                     | 질문자 대상(`userGroup`)이 있는 요청의 rerank 모델. 대상이 없으면 `OPENAI_MODEL`      |
| `TARGET_RERANK_REASONING_EFFORT`           | 아니오 | `none`                           | 위 모델의 추론 effort. 비우면 temperature 0으로 호출(추론 모델이 아닐 때)             |
| `RAG_ENABLED`                              | 아니오 | `false`                          | `true`이고 API key가 있으면 `/api/chat`이 OpenAI 답변 생성                           |
| `RAG_MAX_REFERENCES`                       | 아니오 | `6`                              | rerank 후 응답 references 최대 수(최종 n)                                            |
| `RAG_CANDIDATE_POOL`                       | 아니오 | `15`                             | rerank 전에 가져올 후보 공지 수. n 이하면 rerank 생략                                |
| `RAG_QUERY_EXTRACTION_ENABLED`             | 아니오 | `true`                           | RAG 활성화 시 검색 전 분기(triage) LLM 사용                                          |
| `CONTENT_ENRICHMENT_ENABLED`               | 아니오 | `false`                          | 이미지/HWP 기반 content 보강 활성화                                                  |
| `CONTENT_ENRICHMENT_PROVIDER`              | 아니오 | `openai`                         | content 보강 provider                                                                |
| `CONTENT_ENRICHMENT_MODEL`                 | 아니오 | `gpt-4.1-mini`                   | content 보강 기본 모델                                                               |
| `CONTENT_ENRICHMENT_FALLBACK_MODEL`        | 아니오 | `gpt-5.5`                        | 이미지 텍스트 부족 시 재시도 모델                                                    |
| `CONTENT_ENRICHMENT_IMAGE_DETAIL`          | 아니오 | `high`                           | 이미지 입력 detail 값                                                                |
| `CONTENT_ENRICHMENT_MIN_TEXT_LENGTH`       | 아니오 | `30`                             | 보강 후보 판단 최소 본문 길이                                                        |
| `CONTENT_ENRICHMENT_MAX_ASSETS_PER_NOTICE` | 아니오 | `3`                              | 공지 1건당 처리할 최대 asset 수                                                      |
| `CONTENT_ENRICHMENT_MAX_FILE_BYTES`        | 아니오 | `10485760`                       | 다운로드할 asset 최대 크기                                                           |
| `CONTENT_ENRICHMENT_MAX_CALLS_PER_RUN`     | 아니오 | `50`                             | crawl 1회당 보강 API 호출 상한                                                       |
| `CONTENT_ENRICHMENT_ALLOWED_DOMAINS`       | 아니오 | (비움)                           | asset 다운로드 도메인 allowlist. 공개 IP 호스트 전체 허용(사설 IP는 차단)            |
| `BACKEND_CORS_ORIGINS`                     | 아니오 | `http://localhost:3000`          | 쉼표 구분 CORS origin 목록                                                           |
| `CRAWLER_SCHEDULER_ENABLED`                | 아니오 | `false`                          | API 프로세스 내 크롤러 스케줄러 활성화                                               |
| `CRAWLER_INTERVAL_SECONDS`                 | 아니오 | `10800`                          | 크롤링 주기. 기본 3시간                                                              |
| `CRAWLER_RUN_ON_STARTUP`                   | 아니오 | `true`                           | 서버 시작 직후 1회 크롤링                                                            |
| `CRAWLER_MAX_PAGES`                        | 아니오 | `0`                              | 게시판별 목록 페이지 상한. 0이면 최근성 정책으로 자동 중단                           |
| `CRAWLER_MIN_RECORDS`                      | 아니오 | `1`                              | 게시 허용 최소 레코드 수                                                             |
| `CRAWLER_MIN_RETAIN_RATIO`                 | 아니오 | `0.5`                            | 기존 개수 대비 급감 방어 비율                                                        |
| `CRAWLER_LOCK_PATH`                        | 아니오 | empty                            | 크롤러 중복 실행 방지 lock 파일 경로. 미지정 시 JSON 디렉터리의 `.crawler.lock` 사용 |
| `CHAT_LOGGING_ENABLED`                     | 아니오 | `false`                          | 챗봇 Q/A 세션 로깅. `true`이고 요청에 `sessionId`가 있을 때만 저장                   |
| `CHAT_LOG_DB_PATH`                         | 아니오 | `./data/chat_sessions.db`        | 세션 로그 저장 SQLite 파일(운영 notice DB와 분리된 append 전용)                      |
| `KAKAO_REST_API_KEY`                       | 로그인 사용 시 | empty                    | 카카오 앱 REST API 키                                                                |
| `KAKAO_CLIENT_SECRET`                      | 아니오 | empty                            | REST API 키의 클라이언트 시크릿. 콘솔 기본값이 켜짐이라 사실상 필요                  |
| `KAKAO_ALLOWED_REDIRECT_URIS`              | 로그인 사용 시 | empty                    | 허용할 `redirectUri` 목록. 쉼표 구분. 카카오 콘솔 Redirect URI와 같아야 함           |
| `KAKAO_APP_ID`                             | 앱 로그인 사용 시 | empty                 | 카카오 앱 ID. 앱 로그인 토큰이 이 앱에서 발급됐는지 확인                             |
| `JWT_SECRET`                               | 로그인 사용 시 | empty                    | 액세스 토큰 서명 키. 32자 이상 랜덤 값(`openssl rand -hex 32`)                       |
| `JWT_EXPIRE_SECONDS`                       | 아니오 | `1209600`                        | 액세스 토큰 유효 시간. 기본 14일                                                     |
| `USER_DB_PATH`                             | 아니오 | `./data/users.db`                | 사용자·북마크 SQLite 파일(공지 DB와 분리, 크롤링으로 교체되지 않음)                  |
| `BOOKMARK_MAX_PER_USER`                    | 아니오 | `500`                            | 사용자당 북마크 상한                                                                 |
| `RATE_LIMIT_AUTH`                          | 아니오 | `10/minute`                      | `POST /api/auth/kakao`, `POST /api/auth/kakao/token` IP당 한도(합산)                 |
| `RATE_LIMIT_BOOKMARKS`                     | 아니오 | `120/minute`                     | `/api/me`, `/api/bookmarks` IP당 한도(합산)                                          |

## MVP 비목표

초기 백엔드 버전에서는 아래 기능을 구현하지 않는다.

- 카카오 외 로그인, refresh token, 서버 측 세션
- 관리자 대시보드 API
- Alembic migration
- Redis/Celery/별도 작업 큐
- 벡터 검색
- 별도 검색엔진
- 복잡한 API 버전 관리
