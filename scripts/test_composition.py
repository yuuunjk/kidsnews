#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘의 신문 — 지면 구성(1면 1 + 아래 2 = 3편 · 사진·단신 2건) 테스트 (네트워크 없음).

  python3 scripts/test_composition.py

2026-12-18 사용자 확정:
 · 메인 미션 기사 1개 · 아래 기사 2개 — 모두 3편(a1·a2·a3) · 사진·단신 2개(s1·s2).
 · 지난 호(data/archive/*.json)는 그날 기사 수 그대로(예: 7편·단신 3건) 남아 있어야 한다 —
   지면(app)은 기사 수를 세어 그리므로 예전 호도 깨지지 않는다.
"""
import importlib.util
import json
import pathlib
import sys
from datetime import datetime, timedelta

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

FAILS = []


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


LONG = ["가" * 200, "나" * 200, "다" * 200, "라" * 200]
NOW = datetime.now(fn.KST)


def item(field, link, title, age=1.0):
    return {"field": field, "field_source": "feed", "source": "테스트통신", "title": title,
            "description": "가" * 120, "link": link, "age": age,
            "published": NOW - timedelta(hours=age), "image": "", "english": False}


def fake_editorial(article):
    return {"title": article["title"], "deck": "한 줄 소개", "body": list(LONG),
            "why": "왜 그럴까요.", "words": [{"w": "낯말", "d": "뜻"}],
            "quiz": [{"kind": "content", "q": "?", "opts": ["가", "나"], "ans": 1}]}


def apod(slug, age):
    return {"source": "NASA", "title": f"사진 {slug}", "description": "별이 보여요. 망원경이 찍었어요.",
            "link": f"https://science.nasa.gov/image-article/{slug}/", "published": NOW - timedelta(hours=age),
            "image": f"https://example.com/{slug}.jpg", "english": False, "age": age}


fn.gemini_editorial = fake_editorial
fn.og_image = lambda url: ""
fn.translate = lambda text: text          # 네트워크 없이 — 영문 제목도 그대로 둔다

print("== 지면 구성 ==")
check("하루 기사는 3편", fn.MAX_TOTAL == 3, str(fn.MAX_TOTAL))
check("사진·단신은 2건", fn.MAX_SHORTS == 2, str(fn.MAX_SHORTS))

cands = [item("sci", "https://x/sci", "과학 기사"), item("sport", "https://x/sport", "스포츠 기사"),
         item("world", "https://x/world", "세상 기사"), item("eco", "https://x/eco", "경제 기사")]
pool = [apod("2026-december-17-x", 2), apod("2026-december-16-y", 26)]
feed = fn.build_feed(cands, {}, True, pool, [], prev={}, edited_links=set())

check("기사 3편", len(feed["articles"]) == 3, str(len(feed["articles"])))
check("기사 번호 a1·a2·a3", [a["id"] for a in feed["articles"]] == ["a1", "a2", "a3"],
      str([a["id"] for a in feed["articles"]]))
check("1면(leadId)은 a1", feed["leadId"] == "a1", str(feed.get("leadId")))
check("1면은 스포츠가 아님", feed["articles"][0]["field"] != "sport", feed["articles"][0]["field"])
check("아래 기사 2편", len(feed["articles"]) - 1 == 2, str(len(feed["articles"])))
check("사진·단신 2건", len(feed["shorts"]) == 2, str(len(feed["shorts"])))
check("단신 번호 s1·s2", [s["id"] for s in feed["shorts"]] == ["s1", "s2"],
      str([s["id"] for s in feed["shorts"]]))
check("지면 버전은 v1.3.0 그대로", feed["version"] == "1.3.0", feed["version"])

# 후보가 아주 많아도 3편을 넘지 않는다
many = [item(f, f"https://x/{f}{i}", f"{f} {i}") for f in ("sci", "world", "sport", "eco", "think")
        for i in range(5)]
feed = fn.build_feed(many, {}, True, [], [], prev={}, edited_links=set())
check("후보가 많아도 3편", len(feed["articles"]) == 3, str(len(feed["articles"])))

# 단신 후보가 많아도 2건을 넘지 않는다
few = fn.build_shorts([apod(f"2026-december-{d}", d) for d in range(10, 18)], [], use_gemini=False)
check("단신 후보가 많아도 2건", len(few) == 2, str(len(few)))

print("== 지난 호 하위 호환 ==")
archives = sorted((REPO / "data" / "archive").glob("20*.json"))
check("보관본이 있다", len(archives) >= 5, str(len(archives)))
old_shape, problems = 0, []
for path in archives:
    data = json.loads(path.read_text(encoding="utf-8"))
    arts = data.get("articles") or []
    shorts = data.get("shorts") or []
    ids = [a.get("id") for a in arts]
    if len(arts) > fn.MAX_TOTAL:
        old_shape += 1
    if not arts:
        problems.append(f"{path.name}: 기사 없음")
        continue
    if ids != [f"a{i}" for i in range(1, len(arts) + 1)]:
        problems.append(f"{path.name}: 기사 번호 {ids}")
    if data.get("leadId") not in ids:
        problems.append(f"{path.name}: leadId {data.get('leadId')} 가 기사에 없음")
    if [s.get("id") for s in shorts] != [f"s{i}" for i in range(1, len(shorts) + 1)]:
        problems.append(f"{path.name}: 단신 번호 {[s.get('id') for s in shorts]}")
check("모든 보관본이 그날 기사 수·번호 그대로", problems == [], str(problems[:3]))
check("예전 7편 지면도 그대로 남아 있다", old_shape >= 1, str(old_shape))

html = (REPO / "index.html").read_text(encoding="utf-8")
check("지면은 기사 수를 세어 그린다(lead 제외 전부 카드)",
      "feed.articles.filter(a => a !== lead)" in html)
check("지면은 단신 수를 세어 그린다", "const list = feed.shorts || [];" in html)

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
