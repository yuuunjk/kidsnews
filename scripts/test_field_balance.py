#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘의 신문 — 분야 균형 · 분류 · 대표 사진 테스트 (네트워크 없음).

  python3 scripts/test_field_balance.py

사용자 요구(2026-12-09 → 2026-12-18 개편):
 · 지면은 1면 미션 기사 1편 + 아래 기사 2편 = 하루 3편(사진·단신 2건).
   세 편이 같은 분야로 몰리지 않게 먼저 한 분야에 한 편씩 고르고,
   모자란 날에만 한 분야 2편, 그래도 안 되면 상한을 푼다.
   (1면은 sci·eco·world·think 순환, 스포츠는 아래 기사로만.)
 · "우정 이야기" 같은 기사가 요약의 '뇌과학' 한 마디로 과학·우주가 되지 않게.
 · Gemini 응답의 field 가 피드가 정한 분야를 덮어쓰지 못하게.
 · 정식 기사도 원문 대표 사진(og:image)을 싣는다(로고·자리표시 그림은 빼고).
"""
import importlib.util
import pathlib
import sys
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


LONG = ["가" * 200, "나" * 200, "다" * 200, "라" * 200]     # 4문단 800자


def item(field, link, title, desc="가" * 120, age=1.0, image="", source="테스트통신",
         field_source="feed"):
    return {
        "field": field, "field_source": field_source, "source": source, "title": title,
        "description": desc, "link": link, "age": age,
        "published": datetime.now(fn.KST) - timedelta(hours=age),
        "image": image, "english": False,
    }


def fake_editorial(article):
    """네트워크 없이 4문단 편집본을 주는 가짜 Gemini."""
    return {"title": "다시 쓴 " + article["title"], "deck": "한 줄 소개", "body": list(LONG),
            "why": "왜 그럴까요.", "words": [{"w": "낯말", "d": "뜻"}],
            "quiz": [{"kind": "content", "q": "?", "opts": ["가", "나", "다"], "ans": 1}]}


original_editorial = fn.gemini_editorial
original_og = fn.og_image
fn.gemini_editorial = fake_editorial
fn.og_image = lambda url: ""          # 기본은 사진 없음 — 사진 시험에서만 값을 준다

# --- 1. 분야 균형 -----------------------------------------------------------
print("== 하루 3편(1면 1 + 아래 2) 분야 균형 ==")
cands = []
for i in range(6):
    cands.append(item("sci", f"https://x/sci{i}", f"과학 기사 {i}", age=i + 1))
for i in range(6):
    cands.append(item("world", f"https://x/world{i}", f"세상 기사 {i}", age=i + 2))
for i in range(6):
    cands.append(item("sport", f"https://x/sport{i}", f"스포츠 기사 {i}", age=i + 3))
for i in range(4):
    cands.append(item("eco", f"https://x/eco{i}", f"경제 기사 {i}", age=i + 4))
for i in range(4):
    cands.append(item("think", f"https://x/think{i}", f"생각 기사 {i}", age=i + 5))
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
counts = {}
for a in feed["articles"]:
    counts[a["field"]] = counts.get(a["field"], 0) + 1
check("모두 모였을 때 3편", len(feed["articles"]) == 3, str(len(feed["articles"])))
check("세 편이 서로 다른 분야", len(counts) == 3 and max(counts.values()) == 1, str(counts))
check("기사 번호가 a1·a2·a3", [a["id"] for a in feed["articles"]] == ["a1", "a2", "a3"],
      str([a["id"] for a in feed["articles"]]))
check("1면은 a1 이고 스포츠가 아님", feed["leadId"] == "a1" and feed["articles"][0]["field"] != "sport",
      str([(a["id"], a["field"]) for a in feed["articles"]]))
check("분야 태그가 분야 이름과 맞음", all(a["tag"] == fn.FIELD_NAME[a["field"]] for a in feed["articles"]))

print("== 모자란 날에만 한 분야 2편까지 ==")
cands = [item("sci", f"https://x/s{i}", f"과학 {i}", age=i + 1) for i in range(3)]
cands += [item("world", f"https://x/w{i}", f"세상 {i}", age=i + 1) for i in range(3)]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
counts = {}
for a in feed["articles"]:
    counts[a["field"]] = counts.get(a["field"], 0) + 1
check("두 분야뿐이면 한 분야 2편까지 열어 3편", len(feed["articles"]) == 3, str(len(feed["articles"])))
check("그때도 2편 상한은 지킴", max(counts.values()) <= 2, str(counts))

print("== 정말 모자란 날에만 상한을 푼다 ==")
cands = [item("sci", f"https://x/only{i}", f"과학만 {i}", age=i + 1) for i in range(9)]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
check("장문 기사가 한 분야뿐이면 상한을 풀어 3편을 채운다(극단적 경우)",
      len(feed["articles"]) == 3, str(len(feed["articles"])))

# --- 2. 분야 분류 -----------------------------------------------------------
print("== 분야 분류 (auto 피드) ==")
WOOJUNG_TITLE = "정재승의 인간 탐구 보고서 20. 우정은 반짝이는 삶의 보물"
WOOJUNG_DESC = ("친구와 함께 있으면 즐거운 이유는 무엇일까요? … 뇌과학과 심리학으로 알아보는 과학동화예요. "
                "이 시리즈에는 지구에 찾아온 외계인들이 등장해요. 먼 행성에서 온 외계인들은 인간의 우정을 관찰하지요.")
check("우정 이야기는 세상·문화", fn.guess_field(WOOJUNG_TITLE, WOOJUNG_DESC) == "world",
      fn.guess_field(WOOJUNG_TITLE, WOOJUNG_DESC))
check("진짜 우주 기사는 과학·우주",
      fn.guess_field("제임스 웹 망원경이 찍은 새로운 은하", "우주 망원경이 먼 은하의 사진을 보내왔다.") == "sci")
check("축구 기사는 스포츠",
      fn.guess_field("우리 학교 축구팀, 결승에서 우승", "결승전에서 2-1로 이겼다.") == "sport")
check("용돈 기사는 생활·경제",
      fn.guess_field("용돈으로 저축하는 법 배웠어요", "은행에 가서 통장을 만들었다.") == "eco")

cands = [item(fn.guess_field(WOOJUNG_TITLE, WOOJUNG_DESC), "https://x/woojung", WOOJUNG_TITLE,
              WOOJUNG_DESC, age=0.5, field_source="guess")]
cands += [item("sci", f"https://x/w{i}", f"과학 {i}", age=i + 1, field_source="guess") for i in range(3)]
cands += [item("sport", f"https://x/p{i}", f"스포츠 {i}", age=i + 1, field_source="guess") for i in range(3)]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
woo = next((a for a in feed["articles"] if a["link"] == "https://x/woojung"), None)
check("우정 기사가 지면에 실릴 때 과학·우주가 아님", woo is not None and woo["field"] != "sci",
      woo["field"] if woo else "(빠짐)")

# --- 3. Gemini 응답의 field 가 분야를 덮어쓰지 못한다 -------------------------
print("== Gemini 응답의 field 무시 ==")
sport_item = item("sport", "https://x/sport-hijack", "우리 학교 농구팀 우승",
                  "농구 결승에서 이겼다. 선수들이 기뻐했다.")


def hijack(article):
    data = fake_editorial(article)
    data["field"] = "sci"          # 엉뚱한 분야를 실어 보내는 응답
    return data


fn.gemini_editorial = hijack
feed = fn.build_feed([sport_item], {}, True, [], [], prev={}, edited_links=set())
check("피드가 정한 스포츠는 그대로", feed["articles"] and feed["articles"][0]["field"] == "sport",
      feed["articles"][0]["field"] if feed["articles"] else "(빠짐)")

guess_item = item("world", "https://x/guess-hijack", "동네 도서관에서 책 읽는 날",
                  "도서관에서 할머니가 그림책을 읽어 주셨다.", field_source="guess")
feed = fn.build_feed([guess_item], {}, True, [], [], prev={}, edited_links=set())
check("키워드가 맞지 않는 제안은 받지 않음", feed["articles"] and feed["articles"][0]["field"] == "world",
      feed["articles"][0]["field"] if feed["articles"] else "(빠짐)")
fn.gemini_editorial = fake_editorial

# --- 4. 대표 사진 -----------------------------------------------------------
print("== 기사 대표 사진 ==")
check("http 주소가 아니면 버림", fn.valid_photo("data:image/png;base64,AAAA") == "")
check("로고는 버림", fn.valid_photo("https://x.test/images/logo.png") == "")
check("자리표시 그림은 버림", fn.valid_photo("https://x.test/img/noimage.jpg") == "")
check("기사 사진은 살림", fn.valid_photo("https://img.test/2026/12/09/photo1.jpg")
      == "https://img.test/2026/12/09/photo1.jpg")

fn.og_image = lambda url: "https://img.test/og.png" if "og-only" in url else ""
cands = [item("sci", "https://x/og-only", "사진 없는 피드 기사", age=1)]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
check("피드에 사진이 없으면 og:image 를 씀",
      feed["articles"] and feed["articles"][0].get("image") == "https://img.test/og.png",
      str(feed["articles"][0].get("image") if feed["articles"] else None))
check("사진 출처도 함께 남김",
      feed["articles"] and feed["articles"][0].get("imageCredit") == "사진 테스트통신",
      str(feed["articles"][0].get("imageCredit") if feed["articles"] else None))

fn.og_image = lambda url: "https://img.test/images/logo.png"
feed = fn.build_feed([item("sci", "https://x/logo-only", "로고만 있는 기사")], {}, True, [], [],
                     prev={}, edited_links=set())
check("og:image 가 로고면 사진 없이", feed["articles"] and not feed["articles"][0].get("image"),
      str(feed["articles"][0].get("image") if feed["articles"] else None))

fn.gemini_editorial = original_editorial
fn.og_image = original_og

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
