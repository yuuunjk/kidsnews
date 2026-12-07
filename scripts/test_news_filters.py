#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘의 신문 — 홍보성 기사 제외 · NASA APOD 단신 정리 테스트 (네트워크 없음).

  python3 scripts/test_news_filters.py

사용자 요구(2026-12-08):
 · 기업 홍보·단순 행사·제품/전시/협업/성금/프로모션 기사가 지면에 섞이지 않게.
   (박물관·과학관처럼 아이가 배울 것이 있는 전시는 남긴다.)
 · APOD 단신에 홈페이지 메뉴 찌꺼기(APOD·아카이브·제출·색인·검색·달력·RSS…)가 들어오지 않고,
   제목이 '-', '–', ':' 같은 선행 기호로 시작하지 않게.
"""
import importlib.util
import pathlib
import sys
from datetime import datetime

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


# --- 1. 기업 홍보성 기사 제외 ------------------------------------------------
print("== 홍보성 기사 감점·제외 ==")
MARSHALL = ("금빛 장식 대신 블랙…마샬, 충무로서 ‘피치 블랙’ 컬렉션 전시",
            "마샬이 12일부터 27일까지 서울 충무로 프로모 서울에서 국내 첫 피치 블랙 컬렉션 전시를 "
            "개최한다. 금빛 장식을 검은색으로 바꾼 헤드폰과 스피커 4종을 선보인다.")
DUNE = ("롯데월드타워 전망대 ‘서울스카이X듄’ 운영",
        "롯데월드타워 전망대 서울스카이는 워너브러더스 픽처스의 영화 ‘듄: 파트3’와 협업한 "
        "테마공간을 내년 3월 1일까지 운영한다고 7일 밝혔다.")
LOTTE = ("롯데, 이웃사랑 성금 70억 기탁",
         "롯데가 7일 사회복지공동모금회의 ‘희망 2027 나눔 캠페인’에 이웃사랑 성금 70억 원을 "
         "전달했다고 밝혔다.")
MUSEUM = ("국립중앙박물관, 겨울 특별전 ‘빛의 시대’ 개최",
          "국립중앙박물관이 내년 3월까지 조선시대 등잔과 촛대를 모은 겨울 특별전을 연다. "
          "어린이 눈높이 해설 프로그램도 함께 운영한다.")
SCIENCE_HALL = ("과천국립과학관, 공룡 특별전 연다",
                "국립과천과학관이 겨울방학을 맞아 공룡 화석 60점을 선보이는 특별전을 연다.")
KIDS_DONATION = ("어린이들이 모은 성금, 어려운 이웃에 전달",
                 "초등학생들이 저금통을 털어 모은 120만 원을 이웃돕기 성금으로 전달했다.")
NATURE = ("빙하기 멸종 늑대가 돌아왔다!",
          "눈처럼 하얀 털을 가진 새끼 늑대 두 마리가 태어났다. 약 1만2000년 전 사라진 "
          "다이어울프의 특징을 지닌 늑대들이어서 과학자들이 놀랐다.")

check("브랜드 컬렉션 전시는 제외", fn.promo_reason(*MARSHALL)[0] == "제품·컬렉션 홍보", str(fn.promo_reason(*MARSHALL)))
check("브랜드 협업 테마공간은 제외", fn.promo_reason(*DUNE)[0] == "브랜드 협업·테마 행사", str(fn.promo_reason(*DUNE)))
check("단순 성금 기부는 제외", fn.promo_reason(*LOTTE)[0] == "단순 성금·기부", str(fn.promo_reason(*LOTTE)))
check("신제품 출시 기사는 제외", fn.promo_reason("기아, 신형 전기차 ‘EV5’ 출시", "기아가 8일 신형 전기차를 출시한다고 밝혔다.")[0] == "신제품 출시")
check("할인·경품 행사는 제외", fn.promo_reason("편의점 1+1 할인 행사", "이번 주 편의점에서 할인 행사를 연다.")[0] == "할인·판촉 행사")
check("박물관 특별전은 살림", fn.promo_reason(*MUSEUM) == ("", ""), str(fn.promo_reason(*MUSEUM)))
check("과학관 공룡전은 살림", fn.promo_reason(*SCIENCE_HALL) == ("", ""), str(fn.promo_reason(*SCIENCE_HALL)))
check("아이들이 모은 성금은 살림", fn.promo_reason(*KIDS_DONATION) == ("", ""), str(fn.promo_reason(*KIDS_DONATION)))
check("자연·동물 기사는 그대로", fn.promo_reason(*NATURE) == ("", ""))

check("홍보성 기사는 후보에서 빠짐",
      [t for t, d in (NATURE, MARSHALL, DUNE, LOTTE, MUSEUM) if not fn.blocked_reason(t, d)[0]]
      == [NATURE[0], MUSEUM[0]])
check("어른 주제가 먼저 걸러짐",
      fn.blocked_reason("국회, 예산안 처리 두고 여야 공방", "")[0] == "정치"
      and fn.promo_reason("국회, 예산안 처리 두고 여야 공방", "") == ("", ""),
      str(fn.blocked_reason("국회, 예산안 처리 두고 여야 공방", "")))

check("홍보성 기사는 점수도 낮음",
      fn.kid_score(*NATURE) > fn.kid_score("현대백화점, 창립 기념 행사 개최", "백화점이 기념 행사를 운영한다."),
      f"{fn.kid_score(*NATURE)} vs {fn.kid_score('현대백화점, 창립 기념 행사 개최', '백화점이 기념 행사를 운영한다.')}")
check("공동기획·협찬 기사는 감점", fn.kid_score("로봇 팀, AI 교육 문턱 낮춘다", "[창업지원단 X 매체 공동기획]")
      < fn.kid_score("로봇 팀, AI 교육 문턱 낮춘다", "어린이가 직접 만든 로봇으로 교육을 돕는다."))

# --- 2. NASA APOD 단신 정리 -------------------------------------------------
print("== APOD 메뉴 찌꺼기·선행 기호 제거 ==")
APOD_EN = ("APOD Science APOD APOD: 2026 December 6: Parker:… Today’s APOD Archive Submissions "
           "Index Search Calendar RSS Education About Discuss   APOD Astronomy Picture of the Day "
           "Discover the cosmos! Each day a different image or photograph of our fascinating "
           "universe is featured, along with a brief explanation written by a professional "
           "astronomer. Explanation: What does the solar wind sound like? A wind of fast moving "
           "particles blows out from our Sun.")
APOD_KO = ("APOD Science APOD APOD: 2026년 12월 6일: Parker:… 오늘의 APOD 아카이브 제출 색인 검색 "
           "달력 RSS 교육 소개 토론 APOD 천문학 오늘의 사진 우주를 발견하세요! 매일매일 우리의 매혹적인 "
           "우주에 대한 다양한 이미지나 사진이 전문 천문학자의 간략한 설명과 함께 소개됩니다.")
APOD_KO_WITH_STORY = (APOD_KO + " 태양풍은 시속 수백 km로 우리를 스쳐 지나가는 입자의 흐름이에요.")

clean_en = fn.clean_apod_description(APOD_EN)
check("영문 설명에서 메뉴가 사라짐",
      clean_en.startswith("What does the solar wind sound like?"), clean_en[:80])
check("영문 설명에 남은 찌꺼기 없음",
      not any(w in clean_en for w in ("APOD", "Archive", "Submissions", "Index", "Search",
                                      "Calendar", "RSS", "Education", "Discuss",
                                      "Astronomy Picture", "Explanation", "cosmos")), clean_en[:160])
check("번역문에 섞인 한글 메뉴도 사라짐",
      not any(w in fn.clean_apod_description(APOD_KO) for w in
              ("아카이브", "제출", "색인", "검색", "달력", "RSS", "소개", "토론", "오늘의 APOD")))
check("실제 설명 문장은 남김",
      fn.clean_apod_description(APOD_KO_WITH_STORY).startswith("태양풍은 시속"),
      fn.clean_apod_description(APOD_KO_WITH_STORY)[:60])

check("제목의 'APOD: 날짜 –' 제거",
      fn.clean_apod_title("APOD: 2026 December 7 – Deep Andromeda") == "Deep Andromeda",
      fn.clean_apod_title("APOD: 2026 December 7 – Deep Andromeda"))
check("제목 앞 대시 제거", fn.clean_apod_title("– 메신저의 첫날") == "메신저의 첫날",
      fn.clean_apod_title("– 메신저의 첫날"))
check("제목 앞 콜론·날짜 제거",
      fn.clean_apod_title("APOD: 2026년 12월 6일: Parker: 태양풍의 소리") == "Parker: 태양풍의 소리",
      fn.clean_apod_title("APOD: 2026년 12월 6일: Parker: 태양풍의 소리"))
check("제목 안쪽 콜론은 그대로", "Parker:" in fn.clean_apod_title("APOD: 2026 December 6: Parker: Sounds of the Solar Wind"))

# --- 3. 단신 카드 만들기 ----------------------------------------------------
print("== 단신 카드 ==")


def apod_item(title, desc, link="https://science.nasa.gov/image-article/apod-2026-december-6-parker/"):
    return {"field": "sci", "source": "NASA", "title": title, "description": desc, "link": link,
            "age": 1.0, "published": datetime.now(fn.KST), "image": "https://img.test/apod.jpg",
            "english": False}


shorts = fn.build_shorts([apod_item("APOD: 2026년 12월 6일: Parker: 태양풍의 소리", APOD_KO_WITH_STORY)], [])
check("단신 1건 생성", len(shorts) == 1, str(len(shorts)))
if shorts:
    short = shorts[0]
    check("단신 제목에 선행 기호·APOD 없음",
          short["title"] == "Parker: 태양풍의 소리", short["title"])
    joined = " ".join(short["lines"])
    check("단신 줄에 메뉴 찌꺼기 없음",
          not any(w in joined for w in ("APOD", "아카이브", "제출", "색인", "달력", "RSS")), joined[:120])
    check("단신 줄이 설명 문장으로 시작", joined.startswith("태양풍은 시속"), joined[:80])

shorts = fn.build_shorts([apod_item("– 메신저의 첫날", APOD_KO)], [])
check("설명이 없으면 제목만 남기고 대시는 지움",
      shorts and shorts[0]["title"] == "메신저의 첫날", shorts[0]["title"] if shorts else "없음")

junk_short = {"id": "s2", "kind": "사진", "source": "NASA", "sourceDate": "12월 5일",
              "title": "– 메신저의 첫날", "lines": [APOD_KO, "매일매일 우리의 우주 사진이 소개됩니다."],
              "img": "https://img.test/old.jpg", "imageCredit": "사진 NASA",
              "link": "https://science.nasa.gov/image-article/apod-2026-december-5-messengers-first-day/"}
shorts = fn.build_shorts([], [junk_short])
check("지난 지면의 찌꺼기 단신은 버림", shorts == [], str(shorts))

index = {fn.normalize_link("https://science.nasa.gov/image-article/apod-2026-december-7-deep-andromeda/"):
         {"title": "Deep Andromeda",
          "description": "What are those clouds surrounding the Andromeda galaxy? "
                         "This galaxy is the nearest large spiral galaxy."}}
item = apod_item("APOD: 2026 December 7 – Deep Andromeda", APOD_EN,
                 "https://science.nasa.gov/image-article/apod-2026-december-7-deep-andromeda/")
fn.enrich_apod(item, index)
check("깨끗한 APOD 피드 설명으로 바뀜", item["description"].startswith("What are those clouds"), item["description"][:60])
check("깨끗한 APOD 피드 제목으로 바뀜", item["title"] == "Deep Andromeda", item["title"])

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
