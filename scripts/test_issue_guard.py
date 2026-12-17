#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘의 신문 — 같은 지면 안 중복 안전망 테스트 (네트워크 없음).

  python3 scripts/test_issue_guard.py

사용자 지적(2026-12-15, 349호): a1(매일경제)과 a4(동아일보)가 같은 사안 — 앤트로픽/앤스로픽
CEO 가 '인공지능이 인류를 멸종시킬 확률은 낮다'고 반박한 같은 날 두 매체 기사 — 이었고,
낱말 풀이 '통제'도 두 기사에 똑같이 들어갔다. 사진 단신 s3 도 최근 지면에 나온 사진이었다.

  · 같은 지면에 같은 사안(같은 회사·인물) 기사가 두 번 실리지 않는지
  · 서로 다른 주제는 막지 않는지(과학 기사 두 편이 모두 '과학'으로 겹친다고 막히면 안 됨)
  · 낱말도 뜻도 한 지면에 한 번만 들어가는지(모자라면 그 기사 낱말 퀴즈에서 되살리는지)
  · 사진·단신 중복 검사가 최근 7일 지면을 보는지
"""
import importlib.util
import json
import pathlib
import shutil
import sys
import tempfile
from datetime import datetime, timedelta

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


# --- 349호 실제 두 기사 ------------------------------------------------------
AI_MK = {"source": "매일경제",
         "title": "AI가 인류 멸종 시킨다?…앤트로픽 창업자 “가능성 10% 미만”",
         "description": ("인공지능이 인류를 멸종시킬 수 있다는 우려가 커지는 가운데, 인공지능 기업 "
                         "앤트로픽의 최고경영자가 그럴 가능성은 10퍼센트 미만이라고 말했다. 일부 "
                         "연구자들이 인류 멸종 확률을 높게 보는 주장에 반박하고 나선 것이다.")}
AI_DONGA = {"source": "동아일보",
            "title": "“공개 못 할 만큼 위험한 AI 없다”…앤스로픽 CEO, 인류 멸종 확률 10%에 반박",
            "description": ("앤스로픽 최고경영자 다리오 아모데이가 공개하지 못할 만큼 위험한 인공지능 "
                            "모델은 없다고 밝혔다. 인류 멸종 확률이 10퍼센트를 넘는다는 주장에 직접 "
                            "반박하면서, 기술 발전에 따른 위험은 관리할 수 있다고 강조했다.")}


def reason(new, picked):
    return fn.issue_duplicate_reason(fn.candidate_topic_text(new),
                                     [(fn.candidate_topic_text(old), title) for old, title in picked])


print("== 같은 사안 가려내기 ==")
check("349호 a1·a4 를 같은 사안으로 잡음", bool(reason(AI_DONGA, [(AI_MK, "a1")])),
      reason(AI_DONGA, [(AI_MK, "a1")]))
check("앤트로픽/앤스로픽 표기가 달라도 같은 이름으로 봄",
      bool(fn.shared_topic_tokens("앤트로픽 최고경영자", "앤스로픽 대표")))

ROSE = {"source": "Science News Explores", "title": "A true blue rose finally exists",
        "description": ("Researchers in Japan genetically engineered a blue rose. Adding blue pigment "
                        "alone was not enough, so scientists gave the flowers helper molecules too.")}
HABITAT = {"source": "Science News Explores", "title": "Scientists Say: Habitat",
           "description": ("A habitat is the place where an animal or plant lives. Scientists say "
                           "habitats give living things food, water and shelter.")}
check("파란 장미와 인공지능 기사는 다른 사안", reason(ROSE, [(AI_MK, "a1")]) == "",
      reason(ROSE, [(AI_MK, "a1")]))
check("같은 매체의 다른 과학 기사(장미·서식지)도 다른 사안", reason(ROSE, [(HABITAT, "a3")]) == "",
      reason(ROSE, [(HABITAT, "a3")]))

CALIFORNIA_NEWS = {"title": "캘리포니아 앞바다가 기록적으로 따뜻해졌어요",
                   "description": "미국 캘리포니아 앞바다의 바닷물 온도가 평소보다 5도 넘게 올랐어요."}
NEXO = {"title": "현대차 넥쏘, 수소 한 번 충전으로 기네스 세계기록 세웠어요",
        "description": "현대자동차 수소전기차 넥쏘가 미국 캘리포니아주에서 1469킬로미터를 달렸어요."}
check("같은 지명만 겹치는 다른 기사는 통과", reason(CALIFORNIA_NEWS, [(NEXO, "a5")]) == "",
      reason(CALIFORNIA_NEWS, [(NEXO, "a5")]))

SON_HEUNG_MIN_NEWS = {"title": "손흥민, 10년 연속 한국 빛낸 스포츠 선수 1위…김도영 4위",
                      "description": "손흥민 선수가 10년 연속 한국을 빛낸 스포츠 선수 1위로 뽑혔어요."}
SON_HEUNG_MIN_OLD = {"title": "손흥민, 10년 연속 올해의 스포츠 선수 1위…안세영 3위·김도영 4위",
                     "description": "손흥민 선수가 10년 내리 올해의 스포츠 선수 1위에 올랐어요."}
check("같은 선수·같은 상 기사도 같은 사안", bool(reason(SON_HEUNG_MIN_NEWS, [(SON_HEUNG_MIN_OLD, "a6")])),
      reason(SON_HEUNG_MIN_NEWS, [(SON_HEUNG_MIN_OLD, "a6")]))

print("== 조사·낱말 정리 ==")
check("조사를 떼어 같은 낱말로", fn.topic_tokens("인류를 멸종이") == fn.topic_tokens("인류 멸종"))
check("한 글자 낱말은 빼고 봄", "를" not in fn.topic_tokens("인류를"))
check("너무 긴 토큰(문장 조각)은 뺌", fn.topic_tokens("가" * 60) == set())
check("어디에나 나오는 낱말은 빼고 봄", fn.topic_tokens("오늘 어린이 기사 사람들") == set())
check("겹친 낱말이 하나뿐이면 같은 사안 아님",
      fn.issue_duplicate_reason("공원에서 너구리를 봤어요", [("공원에서 산책했어요", "a1")]) == "")

# --- build_feed: 같은 사안은 싣지 않고 다음 후보로 채운다 ---------------------
print("== build_feed == ")
LONG = ["가" * 200, "나" * 200, "다" * 200, "라" * 200]


def item(field, link, title, desc, age=1.0):
    return {"field": field, "field_source": "feed", "source": "테스트통신", "title": title,
            "description": desc, "link": link, "age": age,
            "published": datetime.now(fn.KST) - timedelta(hours=age),
            "image": "", "english": False}


def fake_editorial(article):
    return {"title": "다시 쓴 " + article["title"], "deck": article["title"][:40] + " 소개",
            "body": list(LONG), "why": "왜 그럴까요.",
            "words": [{"w": "낯말", "d": "뜻"}], "quiz": []}


original_editorial = fn.gemini_editorial
fn.gemini_editorial = fake_editorial

cands = [
    item("eco", "https://x/ai-mk", AI_MK["title"], AI_MK["description"], age=0.5),
    item("sci", "https://x/ai-donga", AI_DONGA["title"], AI_DONGA["description"], age=0.6),
    item("sci", "https://x/rose", ROSE["title"], ROSE["description"], age=0.7),
    item("world", "https://x/habitat", HABITAT["title"], HABITAT["description"], age=1.2),
    item("world", "https://x/neok", "비밀요원 레너드 우리 고전 3", "조선 시대로 시간 여행을 떠나는 책이에요.", age=1.4),
    item("sport", "https://x/snow", "이상호, 스노보드 월드컵 시즌 첫 우승", "스노보드 선수 이상호가 월드컵에서 우승했어요.", age=1.5),
    item("sport", "https://x/marathon", "동아마라톤꿈나무 15명에 장학금", "고교 마라톤 유망주 15명이 장학금을 받았어요.", age=1.6),
    item("sci", "https://x/whale", "바닷새가 위치를 숨긴 배를 찾아내요", "바닷새가 배를 찾아가는 방법을 과학자들이 밝혔어요.", age=1.8),
    item("eco", "https://x/market", "전통시장에서 어린이 장보기 체험", "어린이들이 전통시장에서 장보기를 해 보았어요.", age=1.9),
]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
links = [a["link"] for a in feed["articles"]]
check("같은 사안 두 편이 한 지면에 함께 실리지 않음",
      not ({"https://x/ai-mk", "https://x/ai-donga"} <= set(links)), str(links))
check("그 자리는 다음 후보로 채워 3편이 됨", len(links) == 3, str(links))
check("먼저 온 기사(a1 자리)는 남음", "https://x/ai-mk" in links, str(links))

# --- 낱말 풀이 중복 ---------------------------------------------------------
print("== 낱말 풀이 중복 ==")
articles = [
    {"id": "a1", "words": [{"w": "최고경영자", "d": "회사를 대표하는 사람이에요"},
                           {"w": "통제", "d": "마음대로 움직이지 못하게 막는 일이에요"}], "quiz": []},
    {"id": "a4", "words": [{"w": "통제", "d": "다른 낱말의 뜻이에요"},
                           {"w": "반박", "d": "다른 사람의 주장에 맞서 다시 말하는 일이에요"}], "quiz": []},
]
fn.dedupe_issue_words(articles)
check("같은 낱말은 뒤 기사에서 뺌",
      [w["w"] for w in articles[1]["words"]] == ["반박"], str(articles[1]["words"]))
check("앞 기사 낱말은 그대로", [w["w"] for w in articles[0]["words"]] == ["최고경영자", "통제"])

articles = [
    {"id": "a1", "words": [{"w": "통제", "d": "마음대로 움직이지 못하게 막는 일이에요"}], "quiz": []},
    {"id": "a4", "words": [{"w": "조종", "d": "마음대로 움직이지 못하게 막는 일이에요"},
                           {"w": "반박", "d": "다른 사람의 주장에 맞서 다시 말하는 일이에요"}], "quiz": []},
]
fn.dedupe_issue_words(articles)
check("낱말이 달라도 뜻이 같으면 뺌",
      [w["w"] for w in articles[1]["words"]] == ["반박"], str(articles[1]["words"]))

articles = [{"id": "a4", "words": [{"w": "통제", "d": "마음대로 움직이지 못하게 막는 일이에요"}],
             "quiz": []},
            {"id": "a5", "words": [{"w": "통제", "d": "마음대로 움직이지 못하게 막는 일이에요"}],
             "quiz": [{"kind": "word", "q": "색깔을 내는 물질을 뜻하는 낱말은 무엇인가요?",
                       "opts": ["색소", "유전자", "도움 분자"], "ans": 0}]}]
fn.dedupe_issue_words(articles)
check("버려서 모자라면 그 기사 퀴즈에서 되살림",
      [w["w"] for w in articles[1]["words"]] == ["색소"], str(articles[1]["words"]))
check("되살린 낱말의 뜻은 퀴즈 문제 문장",
      articles[1]["words"][0]["d"] == "색깔을 내는 물질", articles[1]["words"][0]["d"])

# --- 사진·단신 중복은 최근 7일 지면을 본다 ---------------------------------
print("== 사진·단신 7일 창 ==")
check("중복 검사 기간이 7일", fn.SHORT_REPEAT_DAYS == 7, str(fn.SHORT_REPEAT_DAYS))
today = datetime(2026, 12, 15, 6, 0, tzinfo=fn.KST)
tmp = tempfile.mkdtemp(prefix="kidsnews-issue-")
try:
    out = pathlib.Path(tmp) / "feed.json"
    archive = pathlib.Path(tmp) / "archive"
    archive.mkdir()
    old_short = {"id": "s3", "title": "로먼 우주망원경이 담은 용골 성운",
                 "link": "https://science.nasa.gov/image-article/apod-2026-december-8-carina-nebula-complex-from-roman-space-telescope/"}
    (archive / "2026-12-09.json").write_text(
        json.dumps({"date": "2026-12-09", "shorts": [old_short]}, ensure_ascii=False), encoding="utf-8")
    recent = fn.load_recent_shorts(str(out), today=today)
    check("6일 전 지면의 사진도 중복으로 봄",
          fn.short_repeat_reason({"title": "로먼 우주망원경이 담은 용골 성운", "link": ""}, recent) == "2026-12-09",
          str(recent["titles"]))
    (archive / "2026-12-09.json").unlink()
    (archive / "2026-12-07.json").write_text(
        json.dumps({"date": "2026-12-07", "shorts": [old_short]}, ensure_ascii=False), encoding="utf-8")
    recent = fn.load_recent_shorts(str(out), today=today)
    check("8일 전 지면의 사진은 다시 실을 수 있음",
          fn.short_repeat_reason({"title": "로먼 우주망원경이 담은 용골 성운", "link": ""}, recent) == "",
          str(recent["titles"]))
    (archive / "2026-12-07.json").unlink()
    for days in range(8, 15):
        (archive / f"2026-12-{days:02d}.json").write_text("{}", encoding="utf-8")
    (archive / "2026-12-14.json").write_text(
        json.dumps({"date": "2026-12-14", "shorts": [
            {"id": "s1", "title": "밤하늘을 가로지르는 쌍둥이자리 유성우", "link": "https://x/a"}]},
            ensure_ascii=False), encoding="utf-8")
    recent = fn.load_recent_shorts(str(out), today=today)
    check("최근 7개 지면을 모두 본다(12-08~12-14)",
          fn.short_repeat_reason({"title": "밤하늘을 가로지르는 쌍둥이자리 유성우", "link": ""}, recent) == "2026-12-14",
          str(recent["titles"]))
finally:
    fn.gemini_editorial = original_editorial
    shutil.rmtree(tmp, ignore_errors=True)

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
