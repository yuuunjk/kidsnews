#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘의 신문 — 1면·필독 기사 장문 조건 테스트 (네트워크 없음).

  python3 scripts/test_feed_quality.py

사용자 요구: "미션 기사는 단신이 오면 안 돼."
 → leadId(1면 미션)와 articles(필독)에는 4문단·450자 이상 장문 본문만 들어간다.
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


def item(field, link, title, desc, age=1.0, image=True, source="테스트통신"):
    return {
        "field": field, "source": source, "title": title, "description": desc, "link": link,
        "age": age, "published": datetime.now(fn.KST) - timedelta(hours=age),
        "image": "https://img.test/x.jpg" if image else "", "english": False,
    }


LONG = ["가" * 200, "나" * 200, "다" * 200, "라" * 200]     # 4문단 800자
THREE = ["가" * 200, "나" * 200, "다" * 200]                 # 3문단 600자


def fake_gemini(mode):
    def fake(article):
        if "brief" in article["link"]:
            return None
        body = THREE if "three" in article["link"] else LONG
        return {"title": "다시 쓴 " + article["title"], "deck": "한 줄 소개", "body": list(body),
                "why": "왜 그럴까요.", "words": [{"w": "낱말", "d": "뜻"}],
                "quiz": [{"kind": "content", "q": "?", "opts": ["a", "b", "c"], "ans": 0}]}
    return fake


original = fn.gemini_editorial

# --- 1. 후보 단계 필터 ---------------------------------------------------
print("== 후보 필터 ==")
check("짧은 요약은 탈락", fn.is_brief_candidate("동아일보", "https://x/a", "제목", "짧다"))
check("영상 링크는 탈락", fn.is_brief_candidate("BBC World", "https://x/news/videos/abc", "제목", "가" * 200))
check("정상 기사는 통과", not fn.is_brief_candidate("동아일보", "https://x/a", "제목", "가" * 200))
check("NASA 사진 단신은 shorts 로 살림",
      not fn.is_brief_candidate("NASA", "https://www.nasa.gov/image-article/x", "사진", "짧다"))

# --- 2. 결과물 장문 검사 -------------------------------------------------
print("== 단문·3문단 기사 배제 ==")
fn.gemini_editorial = lambda article: None   # 폴백(요약 1~3문장)만 나오는 상황
cands = [item("world", "https://x/brief1", "단신 기사", "한 줄 요약만 있는 기사입니다."),
         item("sci", "https://x/short2", "짧은 기사", "두 문장짜리 요약입니다. 본문이 짧습니다.")]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
check("짧은 본문은 articles 에 안 들어감", feed["articles"] == [], str(len(feed["articles"])))
check("그럴 때 leadId 는 비움", feed["leadId"] == "", feed["leadId"])

print("== 4문단 미만 배제·다음 후보로 채움 ==")
fn.gemini_editorial = fake_gemini("mixed")
cands = [item("world", "https://x/three-a", "3문단 기사", "가" * 200, age=0.5),
         item("sci", "https://x/three-b", "3문단 기사2", "가" * 200, age=0.6),
         item("world", "https://x/long-c", "4문단 기사", "가" * 200, age=2),
         item("eco", "https://x/long-d", "장학금 소식 기사", "가" * 200, age=3)]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
links = [a["link"] for a in feed["articles"]]
check("3문단 기사 제외", "https://x/three-a" not in links and "https://x/three-b" not in links, str(links))
check("4문단 기사로 채움", links == ["https://x/long-c", "https://x/long-d"], str(links))
check("모든 기사 4문단 이상", all(len(a["body"]) >= fn.MIN_BODY_PARAS for a in feed["articles"]))
check("모든 기사 450자 이상", all(a["chars"] >= fn.MIN_BODY_CHARS for a in feed["articles"]))

# --- 3. 1면 미션 기사 ----------------------------------------------------
print("== 1면 미션 기사 ==")
fn.gemini_editorial = fake_gemini("mixed")
cands = [item("world", "https://x/brief-lead", "단신이 1면이 되면 안 됨", "짧은 영상 소개", age=0.2),
         item("world", "https://x/long-lead", "1면 후보 기사", "가" * 300, age=1),
         item("sci", "https://x/long-sci", "긴 과학 기사", "가" * 300, age=2)]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
lead = next(a for a in feed["articles"] if a["id"] == feed["leadId"])
check("leadId 기사가 존재", bool(lead), feed["leadId"])
check("1면은 단신이 아님", lead["link"] != "https://x/brief-lead", lead["link"])
check("1면 본문 4문단 이상", len(lead["body"]) >= fn.MIN_BODY_PARAS, str(len(lead["body"])))
check("1면 본문 450자 이상", lead["chars"] >= fn.MIN_BODY_CHARS, str(lead["chars"]))
check("1면이 첫 번째 기사(a1)", feed["articles"][0]["id"] == "a1" and feed["leadId"] == "a1", feed["leadId"])

# --- 4. 스포츠는 1면이 되지 않음 -----------------------------------------
print("== 스포츠 1면 배제 ==")
cands = [item("sport", "https://x/long-sport", "장문 스포츠", "가" * 300, age=0.5)]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
check("스포츠만 있으면 1면도 그 기사(예외)", feed["leadId"] == "a1", feed["leadId"])
cands = [item("sport", "https://x/long-sport", "장문 스포츠", "가" * 300, age=0.5),
         item("think", "https://x/long-think", "생각해 볼 이야기", "가" * 300, age=3)]
feed = fn.build_feed(cands, {}, True, [], [], prev={}, edited_links=set())
lead = next(a for a in feed["articles"] if a["id"] == feed["leadId"])
check("스포츠보다 다른 분야를 1면으로", lead["link"] == "https://x/long-think", lead["link"])

fn.gemini_editorial = original

print("== Gemini 응답 검사 =")
import json as _json
four = {"title": "제목", "deck": "소개", "body": ["가" * 200, "나" * 200, "다" * 200, "라" * 200],
        "why": "왜", "words": [{"w": "낱말", "d": "뜻"}], "quiz": []}
data, reason = fn.gemini_parse(_json.dumps(four, ensure_ascii=False))
check("4문단 응답은 통과", data is not None and len(data["body"]) == 4, reason)
three = dict(four, body=["가" * 200, "나" * 200, "다" * 200])
data, reason = fn.gemini_parse(_json.dumps(three, ensure_ascii=False))
check("3문단 응답은 거절", data is None, str(reason))
data, reason = fn.gemini_parse("설명부터 하는 답변")
check("JSON 아닌 응답은 거절", data is None, str(reason))

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
