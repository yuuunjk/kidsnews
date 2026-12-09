# 오늘의 신문 (kidsnews) v1.3.0

루카가 매일 아침 읽는 어린이 신문 웹앱입니다. **https://yuuunjk.github.io/kidsnews/**

- 제호 **오늘의 신문** · 조선일보명조 제호/제목 · 종이색 `#FAF6EC` 지면
- 1면 **⭐ 오늘의 추천 기사** + 분야별 필독 카드 6장 (과학·우주 / 생활·경제 / 세상·문화 / 스포츠 / 생각거리)
- 기사마다 **4문단 장문 본문(약 830~980자, 읽는 데 3~4분) · 💡 왜 그럴까? · 📖 낱말 풀이 · ❓ 1분 퀴즈 2문제 · 매체 이름 표기 · 🖨️ A4 문제지 인쇄(보통 2장)**. 아이가 외부 사이트로 나가지 않도록 앱 안에는 바깥 인터넷 링크를 두지 않습니다.
- 카드 아래 **📷 한눈에 보는 사진·짧은 뉴스** — NASA 오늘의 사진 같은 단신을 썸네일 카드로 분리하고, 누르면 사진·단신 팝업
- 상단 칩 **📰 전체 · 🚀 과학·우주 · 🪙 생활·경제 · 🌍 세상·문화 · ⚽ 스포츠 · 💭 생각거리** + **🔄 동기화 · 📌 스크랩 · 📊 통계 · ⚙️ 설정**
- **📌 스크랩** — 화면 위 **전체 · 과학·우주 · 생활·경제 · 세상·문화 · 스포츠 · 생각거리** 장르 칩(장르별 편수 표시)으로 모아보기. 스크랩할 때 기사 본문·낱말 풀이·퀴즈를 함께 저장해 두므로 날짜가 지나도 스크랩 목록의 **읽기**로 다시 펼쳐 읽을 수 있습니다(지난 기사는 오늘 읽은 기록·루틴 미션에 들어가지 않음). 사본이 없는 예전 스크랩은 제목·분야·날짜만 보입니다.
- **🎁 주말 별책부록** (v1.3.0) — 상단 `🎁 주말 별책부록` 버튼. **평일**에는 `토요일까지 D-N` + `N편 모였어요` + 요일 칩(월~금 ✓) + 진행 막대로 이번 주 기사를 모으는 중이고, **토·일**에는 세 가지 놀이가 열립니다 — **⭕❌ 뉴스 OX 퀴즈 5문제**(지식·원리형 · 해설 · 출처 · 문제별 ⭕/✕ 현황만) · **🧩 가로세로 퍼즐**(기사 낱말이 실제 글자로 교차, `다시 풀기`) · **★ 이번 주 1등 뉴스**(기사 6편 중 하나 고르기 + 한마디). OX 는 행사 기간·관람객 수처럼 외워야만 푸는 문제 대신 *왜 그런지·어떤 원리인지·무엇이 다른지*를 묻고, 수집기가 이번 주에 지식형 기사가 없으면 과학·기술·사회 원리 기사를 앞세워 **주 1회 이상** 싣습니다. 푼 상태는 `localStorage['luka.kidsnews.supp.v1']` 에 주별로 남고, 다음 주 월요일에 지난주 별책부록이 `지난주 별책부록 다시 보기` 로 보관됩니다. `?supplement=weekend` · `?supplement=weekday`(＋`&tab=ox|cross|best`)로 요일과 상관없이 미리 볼 수 있어요.
- **🗂️ 지난 호 다시 보기** (v1.3.0 · r13) — 제호·날짜 줄 오른쪽 **`◀ 지난 호`** 버튼. 날짜 내림차순 목록(그날의 1면 제목·호수·`✓ 읽음`)에서 날을 고르면 `data/archive/{YYYY-MM-DD}.json` 을 불러와 **그날의 1면·기사 7편·낱말·1분 퀴즈**를 그대로 보여 줍니다. 지면 위 띠의 **`오늘 신문으로 →`** 로 돌아오고, 새로고침해도 보던 지난 호가 그대로 열립니다. 지난 호에서 읽고 푼 기록은 **그 지면 날짜의 읽음·퀴즈·스크랩**으로 남아 통계·읽은 날 도장과 이어지고, **오늘의 미션·루틴 XP(`luka.kidsnews.done.v1`)는 오늘 지면에서만** 움직입니다. 지난 호 스크랩은 기사 번호가 날마다 겹치므로 `a3@2026-12-08` 처럼 날짜를 붙여 담습니다.
- **📊 내 신문 기록** — 분야별 도넛+편식 체크, 주간/월간 꺾은선(읽은 편수 실선·정답률 점선), 월간 신문 읽은 날 지면(연속일), 퀴즈 정답률(내용/낱말 분리), 스크랩 목록
- 퀴즈 2문제를 **모두 풀어야** 읽은 기사로 집계됩니다. 그때 오늘 날짜와 읽은 기사가 `localStorage['luka.kidsnews.done.v1']` 에 저장되고, 같은 `yuuunjk.github.io` 도메인의 **루틴 앱**이 이 값을 읽어 포켓몬센터 미션 `📰 신문 1편 읽기` 를 자동으로 체크합니다.
- **⚙️ 기기 연동** — 태블릿(갤럭시 탭 S9)·폰·PC의 읽은 기사·퀴즈 정답·스크랩을 구글 시트(Apps Script)로 동기화
- **PWA** — 화면 안에 설치 버튼은 두지 않습니다. 크롬·삼성 인터넷·사파리 브라우저 메뉴의 **홈 화면에 추가 / 앱 설치** 로 설치되며, 한 번 열면 오프라인에서도 마지막 신문을 볼 수 있습니다.

## 구조

```
index.html                 앱 (정적 한 장, data/feed.json·data/supplement.json 을 읽음)
data/feed.json             오늘의 기사 — 기사 7편(body 4문단) + 사진·단신 3건(shorts)
data/supplement.json       🎁 주말 별책부록 — 이번 주 기사 누적 + OX·퍼즐·1등 뉴스(weekend/lastWeekend)
data/archive/index.json    🗂️ 지난 호 목록 — [{date, issue, leadTitle}] 날짜 내림차순
data/archive/{날짜}.json    🗂️ 그날 지면 (feed.json 과 같은 형식 그대로)
assets/                    기사 사진 (NASA 공개 이미지 · Wikimedia Commons CC0 · 원문 공개 이미지)
manifest.webmanifest       PWA 매니페스트
sw.js                      서비스 워커 — 오늘 기사는 네트워크 우선, 화면·사진은 캐시 우선
icon-192.png / icon-512.png / apple-touch-icon.png   기본 아이콘
apps-script/kidsnews_apps-script.gs   기기 연동용 Apps Script (downloads/에도 같은 파일)
scripts/fetch_news.py      무료 RSS 수집 · 금칙어 필터 · 분야 상한 · Gemini 장문 편집 · 단신 분리
                           · 주말 별책부록 누적/생성(OX · 교차 퍼즐 · 1등 뉴스)
scripts/test_supplement.py 별책부록 생성 점검 (네트워크 없음)
scripts/test_archive.py    지난 호 보관(data/archive) 점검 (네트워크 없음)
scripts/requirements.txt
```

## 데이터 형식

```json
{
  "version": "1.2.0",
  "date": "2026-12-06",
  "leadId": "a1",
  "articles": [
    {
      "id": "a1", "field": "sci", "tag": "과학·우주",
      "source": "Science News Explores", "sourceDate": "2026.12.4",
      "len": "4분", "chars": 952,
      "title": "…", "deck": "한 줄 소개",
      "body": ["1문단", "2문단", "3문단", "4문단"],
      "why": "…", "words": [{"w": "낱말", "d": "뜻"}],
      "quiz": [{"kind": "content", "q": "…", "opts": ["…"], "ans": 0},
               {"kind": "word", "q": "…", "opts": ["…"], "ans": 0}],
      "link": "https://…", "image": "assets/lead_scorpion.jpg", "imageCredit": "…"
    }
  ],
  "shorts": [
    {"id": "s1", "kind": "사진", "field": "sci", "source": "NASA", "sourceDate": "2026.12.5",
     "title": "…", "lines": ["…", "…"], "img": "assets/short_orion.jpg",
     "imageCredit": "…", "link": "https://…"}
  ]
}
```

`sum`(3줄 요약)은 v1.0.0 편집본 호환용으로만 남아 있고, 앱은 `body` 가 있으면 그것을 읽습니다.
`shorts` 의 `field` 로 분야 칩이 사진·단신도 함께 걸러 줍니다.

## 기기 연동 (구글 시트 + Apps Script)

1. https://script.google.com 에서 새 프로젝트를 만들고 `apps-script/kidsnews_apps-script.gs` 를 붙여 넣습니다.
2. 편집기에서 **`setupSheet()`** 를 한 번 실행합니다 — `오늘의 신문 동기화` 스프레드시트와 `읽은기사`·`스크랩` 탭이 자동으로 만들어집니다.
3. 편집기에서 **`setupSecurity('가족이 쓸 암호')`** 를 실행합니다. 암호는 솔트+SHA-256 해시로만 ScriptProperties에 저장되고, 코드·시트·응답 어디에도 원문이 남지 않습니다.
4. **배포 → 새 배포 → 웹 앱** · 실행 계정 `나` · 액세스 `모든 사용자` 로 배포하고 나온 **`/exec`** 주소를 복사합니다.
5. 오늘의 신문 오른쪽 위 **⚙️ 설정** 에서 웹앱 주소와 가족 동기화 암호를 넣고 **연결하고 동기화** 를 누릅니다. 암호 칸은 저장 후 비워지고 `저장됨` 배지가 붙습니다.

보안 요약:
- 스크랩 본문 사본(`article`)은 이 기기(localStorage)에만 저장됩니다. 시트의 `스크랩` 탭은 제목·분야·날짜만 보관하고, 동기화가 서버 응답으로 로컬 사본을 지우지 않도록 앱이 보존합니다.
- doGet은 시트를 읽지 않고 데이터를 내보내지 않습니다. 읽기·쓰기 모두 POST 본문으로만 받습니다.
- 암호로 한 번 인증하면 이 기기 전용 **동기화 토큰**(긴 무작위 문자열)을 받아 저장하고, 이후에는 토큰으로만 요청합니다. 앱은 암호를 localStorage에 평문으로 남기지 않습니다.
- `LockService.getScriptLock()` 으로 동시 쓰기를 막고, 암호를 12번 틀리면 10분 동안 막습니다.
- 시트에 쓰기 전에 `=,+,-,@` 로 시작하는 글자를 막아 수식 인젝션을 예방합니다.
- 스크랩을 풀면 삭제 표식을 남겨, 오래된 기기가 다시 동기화해도 되살아나지 않습니다.
- 암호를 바꾸면 예전 기기 토큰은 모두 끊깁니다. 기기를 잃어버렸다면 편집기에서 `revokeAllTokens()` 를 실행하세요.

## PWA 설치

화면 안에 별도 설치 버튼은 없습니다. 크롬/삼성 인터넷은 주소창 오른쪽 메뉴 → **앱 설치 / 홈 화면에 추가**, 사파리는 공유 → **홈 화면에 추가** 로 설치합니다.
`manifest.webmanifest` + `sw.js` + 아이콘 192/512 + HTTPS(GitHub Pages) 조건을 갖췄습니다.
오프라인에서는 마지막으로 저장된 지면과 `data/feed.json` 을 보여 줍니다.

## 자동 갱신

`scripts/fetch_news.py` 는 검증된 공개 RSS에서 기사를 모아 `data/feed.json` 을 만듭니다.

```bash
python3 scripts/fetch_news.py                 # data/feed.json + data/supplement.json + data/archive 갱신
python3 scripts/fetch_news.py --dry-run       # 파일을 쓰지 않고 결과만 확인
python3 scripts/fetch_news.py --supp-weekend  # 오늘 요일과 상관없이 주말 놀이를 다시 만들기(미리보기·점검)
python3 scripts/fetch_news.py --archive-only  # 수집 없이, 이미 있는 feed.json 을 data/archive 에만 옮겨 적기
```

🗂️ 지난 호 보관 — 같은 실행에서 오늘 지면을 `data/archive/{YYYY-MM-DD}.json` 에 그대로 남기고
`data/archive/index.json`(날짜 내림차순 `{date, issue, leadTitle}`)을 갱신합니다. 같은 날짜를 다시 발행하면
최신 지면으로 덮어쓰고 목록에는 한 번만 남습니다. 워크플로는 `data/archive` 도 함께 커밋하고,
오늘 지면이 이미 있어 수집을 건너뛰는 날에도 `--archive-only` 로 그날 지면을 보관해 둡니다.

주말 별책부록(`data/supplement.json`)은 같은 실행에서 함께 갱신됩니다.
- 이번 주(월~) 발행 기사를 `currentWeek.articles` 에 쌓고, `daysCollected` 에 발행한 날을 남깁니다.
- 토·일(또는 `weekend` 가 비었을 때) Gemini 로 **OX 5문제**와 **퍼즐 낱말**을 만들고, 글자가 실제로 교차하도록 자체 배치 알고리즘으로 격자를 짭니다(교차가 모자라면 안전한 낱말 상자로 채웁니다). Gemini 가 없거나 응답이 어긋나면 본문 숫자 사실 문장으로 OX 를, 기사 낱말 풀이로 퍼즐을 만드는 폴백으로 안전하게 돌아갑니다.
- 1등 뉴스 후보는 이번 주 기사에서 분야가 겹치지 않게 최대 6편. 사진이 없으면 낱말을 큰 활자로 보여 주는 활자 카드로 그립니다.
- 새 주 월요일이 되면 직전 `weekend` 를 `lastWeekend` 로 옮겨 `지난주 별책부록 다시 보기` 로 남깁니다.

- 최근 96시간 기사만, 금칙어(사건·사고·정치·전쟁 등) 제외, 분야별 상한(과학 2·경제 2·세상 2·스포츠 1·생각 1, 하루 7건)
- NASA `image-article`·APOD 같은 2~3줄 단신은 필독에서 빼고 `shorts` 로 분리합니다. APOD은 `science.nasa.gov/feed/apod-basic` 의 깨끗한 제목·설명을 먼저 쓰고, 홈페이지 메뉴 찌꺼기(Archive·Index·RSS…)와 제목 앞의 `-` `–` `:` 는 걷어 냅니다.
- 기업 홍보성 기사(제품·컬렉션 출시, 브랜드 협업 테마공간·전시, 단순 성금·기부, 할인·경품 판촉)는 후보에서 뺍니다. 박물관·과학관·국립기관의 전시처럼 아이가 배울 것이 있는 기사는 남깁니다.
- `GEMINI_API_KEY` 가 있으면 Gemini 모델이 4문단 장문 본문·왜·낱말·퀴즈를 만듭니다(무료 등급)
- 출처가 `어린이동아`인 기사는 이미 어린이 눈높이 기사라, 원문의 문체·흐름·비유를 최대한 살려 다듬기만 하고(기자 이름·캡션·관련 기사 안내만 정리, 4문단 600자 이상) 다른 매체는 초2~3 눈높이로 쉽게 다시 씁니다.
- 키가 없으면 같은 링크의 기존 편집본(body·why·words·quiz)을 그대로 살리고, 새 기사는 피드 요약문으로 안전하게 폴백합니다
- 1면 추천은 스포츠를 뺀 `sci/eco/world/think` 에서만 고릅니다

매일 06:30 KST 자동 갱신을 원하면 GitHub Actions에 `python3 scripts/fetch_news.py` → `data/feed.json`·`data/supplement.json`·`data/archive` 커밋 워크플로를 추가하고, 저장소 **Settings → Secrets and variables → Actions** 에 `GEMINI_API_KEY` 를 넣으세요.

## 출처와 사진

- RSS 제목 + 출처 표기 + 원문 링크, 원문을 어린이 눈높이로 **다시 쓴** 본문만 씁니다. 본문 전체 복제·전체 번역은 하지 않습니다.
- 사진은 NASA 공개 이미지(공공 저작물), Wikimedia Commons CC0, 원문이 공개한 사진(출처 표기)만 사용합니다.
  현재 1면 사진은 Wikimedia Commons `FAT TAILED SCORPION (KUWAIT SALMI DESERT)` (CC0, R. P. Balakrishnan), 사진·단신은 NASA/JPL-Caltech·NASA/Kim Shiflett, 스코틀랜드 돌고래는 Hebridean Whale and Dolphin Trust 가 원문에 공개한 사진입니다.
- 아이콘은 신문 지면을 단순화한 임시 기본 아이콘입니다. 새 시안이 정해지면 `icon-192.png`·`icon-512.png`·`apple-touch-icon.png` 만 교체하면 됩니다.
