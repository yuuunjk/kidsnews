#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘의 신문 — 공신력 있는 어린이 매체 소스 반영 테스트 (네트워크 없음).

  python3 scripts/test_sources.py

2026-12-18 사용자 요청:
 "오늘의 신문 기사는 어린이동아, 과학동아, 수학동아, 어린이경제신문, 시사원정대, 독서평설,
  개똥이네놀이터 등 공신력 있는 어린이 매체를 참고하도록 해"

실측 결과 반영한 소스:
 · 어린이동아 RSS(기존) · 어린이경제신문 RSS(econoi.com) · KISTI 과학향기 for Kids RSS ·
   뉴스펭귄 RSS · 동아사이언스 닷컴(HTML 목록 — 과학동아·수학동아 발행사, RSS 없음)
이 테스트는 위 소스가 수집기 설정·문체 지침·필터에 제대로 붙었는지, 그리고 새 소스에서 실제로
나온 모양의 기사(공지 글·'사주었지요'·시간대 없는 pubDate·동아사이언스 목록 HTML)가
제대로 걸러지고 읽히는지 본다.
"""
import importlib.util
import pathlib
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

FAILS = []


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


# --- 1. 소스 목록 ------------------------------------------------------------
print("== 소스 목록 (FEEDS)")
feeds = {(field, source): url for field, source, url in fn.FEEDS}
check("어린이동아 RSS 유지", feeds.get(("auto", "어린이동아")) == "https://kids.donga.com/rss/allArticle.xml",
      str(feeds.get(("auto", "어린이동아"))))
check("어린이경제신문 RSS 추가",
      feeds.get(("auto", "어린이경제신문")) == "https://www.econoi.com/rss/allArticle.xml",
      str(feeds.get(("auto", "어린이경제신문"))))
check("과학향기 for Kids RSS 추가",
      feeds.get(("sci", "과학향기 for Kids")) == "https://scent.kisti.re.kr/site/main/feed/rss/kidsepisode",
      str(feeds.get(("sci", "과학향기 for Kids"))))
check("뉴스펭귄 RSS 추가",
      feeds.get(("auto", "뉴스펭귄")) == "https://cdn.newspenguin.com/rss/gn_rss_allArticle.xml",
      str(feeds.get(("auto", "뉴스펭귄"))))
check("동아사이언스(HTML 목록) 추가",
      feeds.get(("sci", "동아사이언스")) == fn.DONGASCIENCE_NEWS
      and fn.DONGASCIENCE_NEWS in fn.HTML_FEEDS,
      str(feeds.get(("sci", "동아사이언스"))))
check("유료·차단 매체(과학동아·수학동아·시사원정대·독서평설·개똥이네)는 넣지 않음",
      not any(s in ("과학동아", "수학동아", "시사원정대", "독서평설", "개똥이네놀이터")
              for _f, s, _u in fn.FEEDS))
check("어린이경제신문 가점 26", fn.KID_SOURCE_BONUS.get("어린이경제신문") == 26,
      str(fn.KID_SOURCE_BONUS.get("어린이경제신문")))
check("과학향기 for Kids 가점 20", fn.KID_SOURCE_BONUS.get("과학향기 for Kids") == 20,
      str(fn.KID_SOURCE_BONUS.get("과학향기 for Kids")))
check("어린이 매체 가점이 일반 매체보다 높음",
      fn.kid_score("용돈을 모아 포켓몬 카드를 샀어요", "용돈과 저축 이야기", "어린이경제신문")
      == fn.kid_score("용돈을 모아 포켓몬 카드를 샀어요", "용돈과 저축 이야기", "동아일보") + 26)

# --- 2. 어린이 매체 문체 지침 ------------------------------------------------
print("== 어린이 매체 문체 지침 (build_prompt)")
ARTICLE = {"title": "달에서 감자를 키울 수 있을까?", "description": "달 흙에서 감자를 키웠어요.",
           "source": "어린이경제신문"}
p = fn.build_prompt(ARTICLE)
check("어린이경제신문 — 원문 흐름·표현 보존 지침", "문장 흐름·핵심 표현을 그대로 살려 다듬는다" in p)
check("어린이경제신문 — 매체 이름이 지침에", "「어린이경제신문」 기사다" in p, p[:200])
check("어린이경제신문 — 쉬운 말로 고쳐 쓰는 지침은 빠짐", "초등 2~3학년이 읽을 수 있게 다시 쓰되" not in p)
check("과학향기 for Kids — 어린이 과학 지침",
      "「과학향기 for Kids」 기사다" in fn.build_prompt(dict(ARTICLE, source="과학향기 for Kids")))
DONGA = fn.build_prompt(dict(ARTICLE, source="어린이동아"))
check("어린이동아 — 예전 지침 그대로", "「어린이동아」 기사다" in DONGA)
DEFAULT = fn.build_prompt(dict(ARTICLE, source="동아사이언스"))
check("동아사이언스 — 어른 매체로 다시 쓰기 지침", "초등 2~3학년이 읽을 수 있게 다시 쓰되" in DEFAULT)
check("뉴스펭귄 — 어른 매체로 다시 쓰기 지침",
      "초등 2~3학년이 읽을 수 있게 다시 쓰되" in fn.build_prompt(dict(ARTICLE, source="뉴스펭귄")))

# --- 3. 어린이경제신문 공지 글 거르기 ----------------------------------------
print("== 공지·안내 글 거르기")
check("[공지] 글은 공지·안내로 제외",
      fn.promo_reason("[공지] 길벗스쿨x어경이 도서 발송 명단", "이벤트 도서를 받아보실 대상자 명단입니다.")[0] == "공지·안내",
      str(fn.promo_reason("[공지] 길벗스쿨x어경이 도서 발송 명단", "이벤트 도서를 받아보실 대상자 명단입니다.")))
check("[마감] 글은 공지·안내로 제외",
      fn.promo_reason("[마감] 길벗스쿨 x 어경이 도서 이벤트", "")[0] == "공지·안내")
check("보통 기사는 그대로 통과",
      fn.promo_reason("달에서 감자를 키울 수 있을까?", "최근 과학자들이 달 흙을 흉내 낸 모의 월면토에서 감자를 키워냈어요.") == ("", ""))
check("blocked_reason 도 공지 글을 걸러 냄",
      fn.blocked_reason("[공지] 도서 발송 명단", "")[0] == "공지·안내")

# --- 4. '사주었지요' 오작동 고치기 -------------------------------------------
print("== '사주' 오작동 (어린이경제신문 요약: '분식점에서 떡볶이를 사주었지요')")
ASSET = ("자산이 요동치면 소비 심리도 오락가락",
         "하람이는 용돈을 모아 포켓몬 카드 한 팩을 샀습니다. 카드가 30만 원에 거래된다는 말에 기분이 좋아 "
         "학교 앞 분식점에서 친구들에게 떡볶이와 컵밥을 통 크게 사주었지요.")
check("'사주었지요'는 운세 기사가 아님", fn.adult_reason(*ASSET) == ("", ""), str(fn.adult_reason(*ASSET)))
check("'사주 팔자'는 운세 기사로 제외", fn.adult_reason("사주 팔자로 보는 오늘의 운세", "")[0] == "칼럼·인터뷰")
check("'사주를 봐요'도 운세 기사로 제외", fn.adult_reason("무료 사주를 봐요", "")[0] == "칼럼·인터뷰")

# --- 5. 시간대 없는 pubDate 는 KST ------------------------------------------
print("== 시간대 없는 pubDate (어린이동아·어린이경제신문·헬로디디)")
naive = fn.entry_time({"published": "2026-12-18 14:03:18"})
check("'2026-12-18 14:03:18' → 05:03:18 UTC (KST 14:03)",
      naive == datetime(2026, 12, 18, 5, 3, 18, tzinfo=timezone.utc), str(naive))
offset = fn.entry_time({"published": "Fri, 18 Dec 2026 14:03:18 +0900"})
check("시간대가 있는 날짜는 그대로", offset == naive, str(offset))
parsed = fn.entry_time({"published": "2026-12-18 14:03:18", "published_parsed": (2026, 12, 18, 14, 3, 18, 4, 352, 0)})
check("published_parsed 가 있어도 원문 날짜를 먼저 KST 로 읽음", parsed == naive, str(parsed))

# --- 6. 동아사이언스 HTML 목록 파서 ------------------------------------------
print("== 동아사이언스 목록 HTML")
PAGE = """
<a href="/ko/news/81478"><div class="article-card-hr"><img src="https://image.dongascience.com/Photo/2026/12/a.jpg" alt="t"/>
<h3 class="x">AI가 이끈 수학 혁명…사이언스 선정 &#x27;올해의 혁신&#x27; 10선</h3>
<p class="text-sm leading-[150%] hidden md:line-clamp-3">올해 인공지능(AI)이 수학자들이 풀지 못한 난제의 증명을 잇달아 내놨다.</p>
<div class="text-xs">2026.12.18</div></div></a>
<a href="/ko/news/81479"><div class="article-card-hr"><img src="https://img.dongascience.com/dotcom/news-og.jpg" alt="t"/>
<h3 class="x">[인사] 원자력안전위원회</h3>
<p class="text-sm leading-[150%] hidden md:line-clamp-3">◇원자력안전위원회 ▽과장급 전보</p>
<div class="text-xs">2026.12.17</div></div></a>
"""
entries = fn.parse_dongascience_list(PAGE)
check("카드 2건을 읽음", len(entries) == 2, str(len(entries)))
if len(entries) == 2:
    first = entries[0]
    check("제목 엔티티 풀기", first["title"] == "AI가 이끈 수학 혁명…사이언스 선정 '올해의 혁신' 10선", first["title"])
    check("링크는 절대 주소", first["link"] == "https://www.dongascience.com/ko/news/81478", first["link"])
    check("요약을 읽음", first["summary"].startswith("올해 인공지능(AI)이"), first["summary"][:40])
    check("날짜 2026.12.18 KST 자정 → 12-17 15:00 UTC",
          fn.entry_time(first) == datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc), str(fn.entry_time(first)))
    check("사진 주소", fn.entry_image(first) == "https://image.dongascience.com/Photo/2026/12/a.jpg",
          fn.entry_image(first))
    check("자리표시 그림(news-og.jpg)은 사진으로 쓰지 않음", fn.entry_image(entries[1]) == "", fn.entry_image(entries[1]))

# --- 7. 번역 API 경고문은 번역으로 쓰지 않는다 --------------------------------
print("== 번역 실패 시 원문 유지")
check("MyMemory 한도 경고문 잡기",
      bool(fn.BAD_TRANSLATION_RE.search("MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS FOR TODAY.")))
check("정상 번역문은 통과", not fn.BAD_TRANSLATION_RE.search("과학자들이 달에서 감자를 키웠어요."))


class _FakeResponse:
    status_code = 429

    def raise_for_status(self):
        raise RuntimeError("429")

    def json(self):
        return {"responseData": {"translatedText": "MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS"}}

    text = "MYMEMORY WARNING"


original_get = fn.requests.get
fn.requests.get = lambda *a, **k: _FakeResponse()
try:
    check("번역이 막히면 원문을 그대로 돌려준다",
          fn.translate("Potatoes on the Moon") == "Potatoes on the Moon", fn.translate("Potatoes on the Moon"))
finally:
    fn.requests.get = original_get

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
