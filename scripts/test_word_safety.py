#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""348호(2026-12-14) 오류 재발 방지 회귀 테스트 (네트워크·API 키 없음).

  python3 scripts/test_word_safety.py

사용자 지적(r18):
- a4 「기사 속 낱말 풀이」 3건이 낱말이 아니라 뜻풀이 문장이었고(w 와 d 가 같은 문장),
  낱말 퀴즈가 정답으로 묻는 '관측소'는 낱말 목록에 없었다.
- 단신 s2·s3 가 어제(347호) s1·s2 와 사진·문장이 똑같았다.
- a4 '프랜시스 할젠(프랜시스 할젠)' 처럼 같은 이름을 괄호로 한 번 더 썼다.
→ 편집본이 실리기 전에 ① 낱말 풀이를 낱말 꼴로 자르고 ② 낱말 퀴즈와 맞추고
  ③ 최근 지면에 실린 사진·단신을 건너뛰는지 본다.
"""
import importlib.util
import json
import pathlib
import sys
import tempfile
from datetime import datetime, timedelta, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "scripts" / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

FAILS = []
KST = timezone(timedelta(hours=9))


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


# --- 1) 낱말 항목 검사 -------------------------------------------------------
print("== 낱말 항목 검사 ==")
BROKEN = [{"w": "우주에서 날아오는 아주 작고 눈에 보이지 않는 입자",
           "d": "우주에서 날아오는 아주 작고 눈에 보이지 않는 입자"},
          {"w": "하늘이나 자연의 현상을 살피고 연구하는 기관",
           "d": "하늘이나 자연의 현상을 살피고 연구하는 기관"},
          {"w": "전기를 만들어 내는 기계", "d": "전기를 만들어 내는 기계"}]
check("w == d 는 걸러 냄", all(fn.word_problem(w) for w in BROKEN), str([fn.word_problem(w) for w in BROKEN]))
kept, problems = fn.sanitize_words(BROKEN)
check("문장 꼴 낱말은 하나도 남지 않음", kept == [], str(kept))
check("걸린 까닭을 남김", len(problems) == 3, str(problems))

GOOD = [{"w": "중성미자", "d": "우주에서 날아오는 아주 작고 눈에 보이지 않는 입자"},
        {"w": "멸종 위기", "d": "동식물 종류가 아주 적어져서 사라질 위기에 처함"},
        {"w": "자유계약선수", "d": "구단과 자유롭게 계약할 수 있는 권리를 가진 선수"}]
kept, problems = fn.sanitize_words(GOOD)
check("정상 낱말은 그대로", kept == GOOD and problems == [], str(kept))
for bad, why in (({"w": "하늘을 살피는 곳이에요", "d": "하늘을 살피는 곳"}, "문장 끝맺음"),
                 ({"w": "관측소는 무엇인가요?", "d": "하늘을 살피는 곳"}, "물음표"),
                 ({"w": "가" * 20, "d": "긴 낱말"}, "너무 긴 낱말"),
                 ({"w": "관측소", "d": ""}, "뜻이 빈 항목"),
                 ({"w": "", "d": "뜻만 있음"}, "낱말이 빈 항목")):
    check(f"{why} 걸러 냄", fn.word_problem(bad) != "", fn.word_problem(bad))
check("중복 낱말은 한 번만", fn.sanitize_words(GOOD + [GOOD[0]])[0] == GOOD)
check("None·빈 목록 안전", fn.sanitize_words(None) == ([], []))

# --- 2) 낱말 퀴즈에서 되살리기 -----------------------------------------------
print("== 낱말 퀴즈 되살리기 ==")
QUIZ_A4 = [{"kind": "content", "q": "과학자들이 남극 얼음 속에 망원경을 세운 까닭은 무엇인가요?",
            "opts": ["남극의 두꺼운 얼음이 우주 입자를 찾는 데 알맞기 때문이에요.", "전기 시설이 많기 때문이에요.", "따뜻해서요."], "ans": 0},
           {"kind": "word", "q": "하늘이나 자연의 현상을 살피고 연구하는 곳을 뜻하는 낱말은 무엇인가요?",
            "opts": ["발전기", "관측소", "중성미자"], "ans": 1}]
recovered = fn.words_from_quiz(QUIZ_A4)
check("퀴즈 정답 낱말을 되살림", recovered and recovered[0]["w"] == "관측소", str(recovered))
check("퀴즈 문제 문장이 곧 뜻", recovered and recovered[0]["d"] == "하늘이나 자연의 현상을 살피고 연구하는 곳",
      str(recovered))
aligned = fn.align_words_with_quiz([{"w": "중성미자", "d": "아주 작은 입자"}], QUIZ_A4)
check("빠진 퀴즈 낱말을 목록에 더함", [w["w"] for w in aligned] == ["중성미자", "관측소"], str(aligned))
check("이미 있으면 겹쳐 넣지 않음",
      [w["w"] for w in fn.align_words_with_quiz(recovered, QUIZ_A4)] == ["관측소"])
check("정답 index 가 이상하면 넘어감",
      fn.words_from_quiz([{"kind": "word", "q": "…을 뜻하는 낱말은?", "opts": ["가"], "ans": 9}]) == [])
check("보기 없는 퀴즈도 안전", fn.words_from_quiz([{"kind": "word"}]) == [])

# --- 3) 편집본 안전망 --------------------------------------------------------
print("== 편집본 안전망 ==")
EDITORIAL = {
    "deck": "남극 얼음 속에서 우주를 보는 망원경",
    "body": ["남극의 얼음 속에서 우주를 보는 아이스큐브 중성미자 관측소를 세운 "
             "프랜시스 할젠(프랜시스 할젠) 박사가 과정을 이야기했어요."],
    "why": "남극은 주변이 조용해서 우주 입자를 찾기에 알맞아요.",
    "words": BROKEN,
    "quiz": QUIZ_A4,
}
polished = fn.polish_editorial(json.loads(json.dumps(EDITORIAL)))
body = " ".join(polished["body"])
check("같은 이름을 괄호로 두 번 쓰지 않음", "할젠(프랜시스 할젠)" not in body, body)
check("한 번만 남김", body.count("프랜시스 할젠") == 1, body)
check("문장 꼴 낱말이 실리지 않음", all(fn.word_problem(w) == "" for w in polished["words"]),
      str(polished["words"]))
check("낱말 퀴즈와 어긋나지 않음", "관측소" in [w["w"] for w in polished["words"]],
      str([w["w"] for w in polished["words"]]))
check("두 번 돌려도 같음", fn.polish_editorial(json.loads(json.dumps(polished)))["words"] == polished["words"])

check("괄호 중복 제거", fn.strip_repeated_parenthetical("장미셸 바스키아(장미셸 바스키아)의 그림") == "장미셸 바스키아의 그림")
check("다른 괄호는 그대로", fn.strip_repeated_parenthetical("자유계약선수(FA) 시장") == "자유계약선수(FA) 시장")
check("바스키아 표기 교정", fn.fix_proper_nouns("장 피셸 바스키아의 그림") == "장미셸 바스키아의 그림")
check("새 이름이 또 갈리지 않게", fn.fix_proper_nouns("장미쉘 바스키아") == "장미셸 바스키아")

# --- 4) 사진·단신 중복 검사 --------------------------------------------------
print("== 사진·단신 중복 검사 ==")
today = datetime(2026, 12, 14, 8, 0, tzinfo=KST)
with tempfile.TemporaryDirectory() as tmp:
    out_path = pathlib.Path(tmp) / "feed.json"
    os_archive = pathlib.Path(tmp) / "archive"
    os_archive.mkdir()
    (os_archive / "2026-12-13.json").write_text(json.dumps({"date": "2026-12-13", "shorts": [
        {"id": "s1", "title": "쌍둥이자리 유성우를 만드는 소행성 파에톤",
         "link": "https://science.nasa.gov/image-article/apod-2026-december-12-phaethons-brood/"},
        {"id": "s2", "title": "로먼이 찍은 은하 중심, 별 3억 개",
         "link": "https://science.nasa.gov/image-article/apod-2026-december-10-toward-the-galactic-center-with-roman/"},
    ]}, ensure_ascii=False), encoding="utf-8")
    (os_archive / "2026-12-14.json").write_text(json.dumps({"date": "2026-12-14", "shorts": [
        {"id": "s1", "title": "밤하늘을 가로지르는 쌍둥이자리 유성우", "link": "https://example.com/new"},
    ]}, ensure_ascii=False), encoding="utf-8")
    recent = fn.load_recent_shorts(str(out_path), today=today)
    check("어제 지면 단신을 읽음", len(recent["titles"]) == 2, str(recent["titles"]))
    check("오늘 지면 단신은 빼고 봄", "https://example.com/new" not in recent["links"])
    check("링크가 같으면 중복",
          fn.short_repeat_reason({"title": "다른 제목",
                                  "link": "https://science.nasa.gov/image-article/apod-2026-december-12-phaethons-brood/"},
                                 recent) == "2026-12-13")
    check("제목이 같아도 중복",
          fn.short_repeat_reason({"title": "로먼이 찍은 은하 중심, 별 3억 개", "link": ""}, recent) == "2026-12-13")
    check("새 사진은 통과", fn.short_repeat_reason({"title": "화로자리 은하", "link": "https://example.com/x"},
                                                   recent) == "")
    check("검사 정보가 없으면 모두 통과", fn.short_repeat_reason({"title": "가", "link": "나"}, None) == "")

# build_shorts 가 어제 사진을 건너뛰고 다음 후보로 채우는지
print("== build_shorts ==")
published = datetime(2026, 12, 13, 14, 5, tzinfo=KST)


def apod_item(slug, title, description, published=published):
    return {"source": "NASA", "title": title, "description": description,
            "link": f"https://science.nasa.gov/image-article/{slug}/", "published": published,
            "image": f"https://example.com/{slug}.jpg", "english": False, "age": 1.0}


POOL = [apod_item("apod-2026-december-13-geminid", "Geminid Meteors", "밤하늘에 유성이 쏟아졌어요. 망원경이 빛을 잡았어요."),
        apod_item("apod-2026-december-12-phaethons-brood", "Phaethon's Brood", "소행성이 별 사이를 지나갔어요. 유성우의 고향이에요."),
        apod_item("apod-2026-december-11-galaxies-in-the-furnace", "Galaxies in the Furnace", "두 은하가 부딪히고 있어요. 망원경이 찍었어요."),
        apod_item("apod-2026-december-10-toward-the-galactic-center-with-roman", "Roman Galactic Center", "은하 중심을 찍었어요. 별이 3억 개예요."),
        apod_item("apod-2026-december-09-gaia-exoplanets", "Gaia Exoplanets", "가이아가 외계 행성 후보를 찾았어요. 별빛이 잠깐 어두워졌어요.")]
shorts = fn.build_shorts(POOL, [], use_gemini=False, recent_shorts=recent)
check("어제 사진은 빼고 새 사진 3건으로 채움", len(shorts) == 3, str([s["title"] for s in shorts]))
check("어제 실린 파에톤이 없음", all("Phaethon" not in (s["link"] or "") for s in shorts),
      str([s["link"] for s in shorts]))
check("어제 실린 로먼 은하도 없음", all("toward-the-galactic-center" not in (s["link"] or "") for s in shorts))
check("먼저 온 새 사진이 앞", "december-13-geminid" in shorts[0]["link"], shorts[0]["link"])
check("id 는 s1·s2·s3", [s["id"] for s in shorts] == ["s1", "s2", "s3"], str([s["id"] for s in shorts]))
check("2줄씩 담김", all(1 <= len(s["lines"]) <= 2 for s in shorts), str([len(s["lines"]) for s in shorts]))

# 풀이 모자라도 어제 사진을 다시 싣지 않는다 — 채울 사진이 없으면 그만큼만 싣는다(r22)
thin = POOL[:1]
existing = [{"id": "s2", "kind": "사진", "source": "NASA", "sourceDate": "12월 12일",
             "title": "쌍둥이자리 유성우를 만드는 소행성 파에톤",
             "lines": ["소행성이 별 사이를 지나갔어요."], "img": "https://example.com/p.jpg",
             "imageCredit": "사진 NASA",
             "link": "https://science.nasa.gov/image-article/apod-2026-december-12-phaethons-brood/"}]
filled = fn.build_shorts(thin, existing, use_gemini=False, recent_shorts=recent)
check("모자라도 어제 사진은 다시 싣지 않음", len(filled) == 1, str([s["title"] for s in filled]))
check("실린 사진은 어느 것도 최근 지면 사진이 아님",
      all(fn.short_repeat_reason(s, recent) == "" for s in filled),
      str([fn.short_repeat_reason(s, recent) for s in filled]))

same_topic = [{"id": "s1", "kind": "사진", "source": "NASA", "sourceDate": "12월 12일",
               "title": "쌍둥이자리 유성우를 만드는 소행성 파에톤", "lines": ["소행성이 지나갔어요."],
               "img": "https://example.com/q.jpg", "imageCredit": "사진 NASA",
               "link": "https://example.com/another-link"}]
check("제목이 같은 단신은 폴백에서도 다시 싣지 않음",
      fn.build_shorts([], same_topic, use_gemini=False, recent_shorts=recent) == [])

# 최근 7일 밖 지난 지면 사진을 대체 후보로 찾는지(r22)
print("== 지난 지면 사진(최근 7일 밖) ==")
with tempfile.TemporaryDirectory() as tmp2:
    out2 = pathlib.Path(tmp2) / "feed.json"
    arch2 = pathlib.Path(tmp2) / "archive"
    arch2.mkdir()
    (arch2 / "2026-12-13.json").write_text(json.dumps({"date": "2026-12-13", "shorts": [
        {"id": "s1", "title": "쌍둥이자리 유성우를 만드는 소행성 파에톤",
         "link": "https://science.nasa.gov/image-article/apod-2026-december-12-phaethons-brood/"}]},
        ensure_ascii=False), encoding="utf-8")
    (arch2 / "2026-12-14.json").write_text(json.dumps({"date": "2026-12-14", "shorts": [
        {"id": "s1", "title": "오늘 지면 단신", "link": "https://example.com/today"}]},
        ensure_ascii=False), encoding="utf-8")
    (arch2 / "2026-11-30.json").write_text(json.dumps({"date": "2026-11-30", "shorts": [
        {"id": "s1", "kind": "사진", "source": "NASA", "sourceDate": "11월 30일",
         "title": "달 뒤로 지나간 지구의 그림자", "lines": ["지구 그림자가 달을 가로질렀어요."],
         "img": "https://example.com/old.jpg", "imageCredit": "사진 NASA",
         "link": "https://example.com/old-shadow"}]}, ensure_ascii=False), encoding="utf-8")
    older = fn.load_older_shorts(str(out2), today=today)
    check("최근 7일 밖 지난 사진만 고름", [d for d, _ in older] == ["2026-11-30"], str([d for d, _ in older]))
    check("오늘·어제 지면 사진은 빼고 봄",
          all("2026-12-13" != d and "2026-12-14" != d for d, _ in older))
    recent2 = fn.load_recent_shorts(str(out2), today=today)
    filled2 = fn.build_shorts(thin, existing, use_gemini=False, recent_shorts=recent2, older_shorts=older)
    check("모자라면 더 오래전 지면 사진으로 채움", len(filled2) == 2, str([s["title"] for s in filled2]))
    check("그때도 어제 사진은 안 씀",
          all(fn.short_repeat_reason(s, recent2) == "" for s in filled2),
          str([fn.short_repeat_reason(s, recent2) for s in filled2]))
    check("지난 사진이 뒤에 붙음", filled2[-1]["link"] == "https://example.com/old-shadow",
          str([s["link"] for s in filled2]))


# --- 6) 어린이동아 사진 단신 후보(r19) --------------------------------------
print("== 어린이동아 사진 단신 후보 ==")
DONGA_EN = ("A couple looks at a display of holiday lights at the Blossoms of Light exhibit "
            "to mark Christmas at the Denver Botanic Gardens in Denver, Wednesday, Dec. 9, 2026. "
            "Denver=AP뉴시스>> 9일 (미국 콜로라도 주) 덴버. 덴버 식물원에서 크리스마스를 기념해 "
            "열린 전시에서 한 커플이 화려한 조명을 보고 있어요.*식물원에 형형색색 빛의 꽃이 피어났어요.*")
DONGA_PLAIN = ("조개껍데기와 작은 돌, 산호 조각을 몸에 주렁주렁 달고 다니는 달팽이가 있어요. "
               "미국 미시간대 연구진은 지게꾼고둥이 껍데기를 꾸밀 때 재료를 고른다고 밝혔어요.")
check("영어 사진 설명 + AP 데이터라인이면 사진 단신", fn.is_donga_photo_brief("어린이동아", DONGA_EN))
check("어린이동아 보통 기사는 사진 단신 아님", not fn.is_donga_photo_brief("어린이동아", DONGA_PLAIN))
check("다른 매체의 영어 요약은 사진 단신 아님", not fn.is_donga_photo_brief("동아일보", DONGA_EN))
check("데이터라인이 잘려도 영어 문장이면 사진 단신",
      fn.is_donga_photo_brief("어린이동아", "Fans throw stuffed animals during the Champions League "
                             "opening-phase soccer match between Betis and Como in Seville, Spain, Wednesday"))
DONGA_ITEM = {"source": "어린이동아", "link": "https://kids.donga.com/news/articleView.html?idxno=170543",
              "title": "꽃 대신 빛이 피어난 식물원", "description": DONGA_EN}
check("is_short_item 이 어린이동아 사진을 단신으로", fn.is_short_item(DONGA_ITEM))
check("is_short_item 이 보통 어린이동아 기사를 단신으로 보지 않음",
      not fn.is_short_item(dict(DONGA_ITEM, description=DONGA_PLAIN)))
cleaned_donga = fn.clean_donga_photo_text(DONGA_EN)
check("영어 사진 설명·별표를 걷어 냄",
      "AP뉴시스" not in cleaned_donga and "*" not in cleaned_donga
      and cleaned_donga.startswith("9일"), cleaned_donga[:60])
check("이미 다듬은 글은 그대로", fn.clean_donga_photo_text(cleaned_donga) == cleaned_donga)

# 원문에서 사진·설명 받기(테스트는 네트워크 없이 가짜 응답으로)
DETAIL_STUB = {"image": "https://cdn.kids.donga.com/news/photo/202612/170543_268962_4635.jpg",
               "description": "A caption line here. Denver=AP뉴시스>> 9일 (미국 콜로라도 주) 덴버. "
                              "덴버 식물원이 조명으로 꾸며졌어요.행사는 내년 1월 10일까지 이어져요."}
raw_pool = [{"source": "어린이동아", "title": "꽃 대신 빛이 피어난 식물원", "description": DONGA_EN,
             "link": "https://kids.donga.com/news/articleView.html?idxno=170543", "image": ""}]
fn.enrich_donga_photos(raw_pool, detail_reader=lambda link: DETAIL_STUB)
check("원문 사진을 붙임", raw_pool[0].get("image") == DETAIL_STUB["image"], str(raw_pool[0].get("image")))
check("사진 단신으로 표시", raw_pool[0].get("photo_brief") is True)
check("설명을 한국어로 바꿈",
      "AP뉴시스" not in raw_pool[0]["description"] and raw_pool[0]["description"].startswith("9일"),
      raw_pool[0]["description"][:60])
blind_pool = [dict(raw_pool[0], image="", photo_brief=False)]
fn.enrich_donga_photos(blind_pool, detail_reader=lambda link: {"image": "", "description": ""})
check("사진을 못 받으면 단신으로 표시하지 않음", not blind_pool[0].get("photo_brief"))

# build_shorts — 사진 있는 어린이동아 단신만 싣고, 중복·필독 기사와 겹치면 뺀다.
print("== build_shorts 어린이동아 ==")
donga_pub = datetime(2026, 12, 14, 8, 0, tzinfo=KST)


def donga_short(idx, title, description=DONGA_PLAIN, image="https://cdn.kids.donga.com/x.jpg"):
    return {"source": "어린이동아", "title": title, "description": description, "image": image,
            "link": f"https://kids.donga.com/news/articleView.html?idxno={idx}",
            "published": donga_pub, "english": False, "age": 1.0, "photo_brief": True}


DONGA_POOL = [donga_short(170543, "꽃 대신 빛이 피어난 식물원", cleaned_donga),
              donga_short(170530, "축구장에 내린 따뜻한 인형 비!",
                          "9일 스페인 세비야. 베티스와 코모의 경기에서 팬들이 인형을 던졌어요.구단이 인형을 어린이들에게 선물로 줘요."),
              donga_short(170530 + 1, "우리는 짧은 다리 강아지 산타!",
                          "5일 (영국) 런던. 코기들이 크리스마스 점퍼 퍼레이드에 모였어요.해마다 버킹엄 궁전 근처에서 열려요.")]
with tempfile.TemporaryDirectory() as tmp:
    out_path = pathlib.Path(tmp) / "feed.json"
    (pathlib.Path(tmp) / "archive").mkdir()
    (pathlib.Path(tmp) / "archive" / "2026-12-13.json").write_text(json.dumps({"date": "2026-12-13", "shorts": [
        {"id": "s1", "title": "축구장에 내린 따뜻한 인형 비!",
         "link": "https://kids.donga.com/news/articleView.html?idxno=170530"},
    ]}, ensure_ascii=False), encoding="utf-8")
    donga_recent = fn.load_recent_shorts(str(out_path), today=today)
    built = fn.build_shorts(DONGA_POOL, [], use_gemini=False, recent_shorts=donga_recent,
                            photo_detail=lambda link: {"image": "", "description": ""})
    check("어제 실린 어린이동아 사진은 다시 안 실음",
          all("idxno=170530" not in (s.get("link") or "") for s in built), str([s.get("link") for s in built]))
    check("사진 단신으로 담김", built and built[0]["kind"] == "사진", str(built[0].get("kind")))
    check("출처가 어린이동아", built and built[0]["source"] == "어린이동아")
    check("영어 사진 설명이 줄에 들어가지 않음",
          all("AP뉴시스" not in " ".join(s["lines"]) for s in built),
          str([s["lines"] for s in built]))
    check("두 줄씩 담김", all(1 <= len(s["lines"]) <= 2 for s in built), str([len(s["lines"]) for s in built]))
    check("어린이동아 단신은 '~해요'체",
          all(all(line.rstrip().endswith("요.") for line in s["lines"]) for s in built),
          str([s["lines"] for s in built]))

    # 사진 없는 어린이동아 단신은 싣지 않는다
    noimg = fn.build_shorts([donga_short(170999, "사진이 없는 단신", image="")], [], use_gemini=False,
                            recent_shorts=donga_recent,
                            photo_detail=lambda link: {"image": "", "description": ""})
    check("사진 없는 어린이동아 단신은 빠짐", noimg == [], str([s.get("title") for s in noimg]))

    # 오늘 필독 기사와 같은 사진·제목이면 단신으로 또 싣지 않는다
    clash = fn.build_shorts([donga_short(170777, "꽃 대신 빛이 피어난 식물원", cleaned_donga)], [],
                            use_gemini=False, recent_shorts=donga_recent,
                            main_articles=[{"title": "꽃 대신 빛이 피어난 식물원",
                                            "link": "https://kids.donga.com/news/articleView.html?idxno=170543"}],
                            photo_detail=lambda link: {"image": "", "description": ""})
    check("필독 기사와 겹치는 단신은 빠짐", clash == [], str([s.get("title") for s in clash]))

    # 같은 매체 사진이 3건을 다 차지하지 않는다 — NASA 사진과 섞어 싣는다
    mixed = fn.build_shorts([DONGA_POOL[0], DONGA_POOL[2], POOL[0]], [], use_gemini=False,
                            recent_shorts=donga_recent,
                            photo_detail=lambda link: {"image": "", "description": ""})
    check("매체당 2건까지만(어린이동아 2 + NASA 1)",
          [s["source"] for s in mixed] == ["어린이동아", "어린이동아", "NASA"],
          str([s["source"] for s in mixed]))

# --- 5) 348호 지면 ----------------------------------------------------------
print("== 348호 지면 ==")
live = json.loads((ROOT / "data" / "feed.json").read_text(encoding="utf-8"))
yesterday = json.loads((ROOT / "data" / "archive" / "2026-12-13.json").read_text(encoding="utf-8"))
archive = json.loads((ROOT / "data" / "archive" / "2026-12-14.json").read_text(encoding="utf-8"))
# 348호 다음 날이 되면 feed.json 은 새 지면이다 — 그때는 보관본으로 348호 규칙을 본다.
feed = live if live.get("date") == "2026-12-14" else archive
supp = json.loads((ROOT / "data" / "supplement.json").read_text(encoding="utf-8"))
by_id = {a["id"]: a for a in feed["articles"]}
bad_words = [(a["id"], w["w"]) for a in feed["articles"] for w in a.get("words") or [] if fn.word_problem(w)]
check("348호 지면", feed.get("date") == "2026-12-14", str(feed.get("date")))
check("모든 낱말이 낱말 꼴", bad_words == [], str(bad_words[:3]))
check("a4 낱말 3개", [w["w"] for w in by_id["a4"]["words"]] == ["중성미자", "관측소", "발전기"],
      str([w["w"] for w in by_id["a4"]["words"]]))
check("a4 낱말 퀴즈 정답이 목록에 있음",
      by_id["a4"]["quiz"][1]["opts"][by_id["a4"]["quiz"][1]["ans"]] in [w["w"] for w in by_id["a4"]["words"]])
check("a1 수상작 뜻", by_id["a1"]["words"][1]["d"] == "상을 받은 작품", by_id["a1"]["words"][1]["d"])
all_text = json.dumps(feed, ensure_ascii=False)
check("'쇳물' 없음", "쇳물" not in all_text)
check("할젠 괄호 중복 없음", "할젠(프랜시스 할젠)" not in all_text)
check("장 피셸 없음", "장 피셸" not in all_text and "장미셸 바스키아" in all_text)
if live.get("date") == "2026-12-14":
    check("보관본이 지면과 같음",
          archive["articles"] == live["articles"] and archive["shorts"] == live["shorts"])
else:
    print(f"  [SKIP] live feed.json 은 {live.get('date')} 지면 — 보관본과 견주는 검사는 그날에만 합니다")
old = {(fn.normalize_link(s.get("link") or ""), s.get("title") or "") for s in yesterday.get("shorts") or []}
new_titles = [s.get("title") or "" for s in feed["shorts"]]
check("단신 3건", len(new_titles) == 3, str(new_titles))
check("어제 단신과 제목이 겹치지 않음",
      not any(t in [o[1] for o in old] for t in new_titles), str(new_titles))
check("어제 단신과 링크가 겹치지 않음",
      not any(fn.normalize_link(s.get("link") or "") in [o[0] for o in old if o[0]] for s in feed["shorts"]))
week = [a for a in (supp.get("currentWeek") or {}).get("articles") or [] if a.get("date") == "2026-12-14"]
if week:
    sby = {a["id"]: a for a in week}
    check("별책부록 낱말도 같음", sby["a4"]["words"] == by_id["a4"]["words"],
          str(sby["a4"]["words"]))
    check("별책부록 a1 수상작 뜻", sby["a1"]["words"][1]["d"] == "상을 받은 작품")
    weekend = supp.get("weekend") or {}
    clue = [w for w in (weekend.get("cross") or {}).get("words") or [] if w.get("ans") == "수상작"]
    if clue:
        check("주말 퍼즐 수상작 단서", clue[0]["clue"] == "상을 받은 작품", clue[0]["clue"])

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
