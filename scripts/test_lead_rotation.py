#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1면 미션 기사 분야 다양화·전날 중복 회피 테스트 (네트워크 없음).

  python3 scripts/test_lead_rotation.py

- pick_lead 우선순위 1~4 단위 검증
- 모의 prev_feed 로테이션: 30일 연속 돌려 2일 연속 같은 분야가 1면에 나오지 않는지 확인
"""
import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

FAILS = []


def check(name, got, want):
    ok = got == want
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}: got={got!r} want={want!r}")
    if not ok:
        FAILS.append(name)


def art(field, link, image=True):
    return {"field": field, "link": link, "image": "https://img/" + link if image else "", "title": link}


def pick(picked, prev=None, edited=None):
    return fn.pick_lead(picked, edited or set(), prev)


print("== 우선순위 단위 ==")

# 1순위: 직전 1면과 다른 분야 + 어제 피드에 없던 새 기사 + 사진
prev = {"lead_field": "sci", "lead_link": "https://x/sci-old",
        "links": [fn.normalize_link("https://x/sci-old"), fn.normalize_link("https://x/eco-old")]}
picked = [art("sci", "https://x/sci-old"), art("eco", "https://x/eco-old"), art("world", "https://x/world-new")]
check("1순위 — 다른 분야 + 새 기사 + 사진", pick(picked, prev)["link"], "https://x/world-new")

# 2순위: 다른 분야·사진은 있으나 어제 피드에 있던 기사뿐
picked = [art("sci", "https://x/sci-old"), art("eco", "https://x/eco-old")]
check("2순위 — 다른 분야 + 사진(어제 피드 기사)", pick(picked, prev)["link"], "https://x/eco-old")

# 3순위: 다른 분야지만 사진 없음
picked = [art("sci", "https://x/sci-old"), art("eco", "https://x/eco-noimg", image=False)]
check("3순위 — 다른 분야(사진 없어도)", pick(picked, prev)["link"], "https://x/eco-noimg")

# 4순위: 4분야가 모두 직전 1면과 같은 분야 → 직전 1면 기사만 아니면 됨
picked = [art("sci", "https://x/sci-old"), art("sci", "https://x/sci-new")]
check("4순위 — 같은 분야라도 직전 1면 기사는 피함", pick(picked, prev)["link"], "https://x/sci-new")

# 풀에 sci·eco·world·think 만 있고 스포츠는 1면 후보가 아님
picked = [art("sport", "https://x/sport-lead"), art("world", "https://x/world-new")]
check("스포츠 제외", pick(picked, prev)["link"], "https://x/world-new")

# 같은 순위 안에서 편집본이 있는 기사를 우선 (같은 분야끼리 비교)
check("같은 분야 안 편집본 우선",
      pick([art("eco", "https://x/eco-new"), art("eco", "https://x/eco-edited")], prev,
           {fn.normalize_link("https://x/eco-edited")})["link"], "https://x/eco-edited")

# 분야 다양성이 편집본보다 먼저 — 직전 sci 뒤에는 eco 가 world 보다 먼저
check("순위가 같을 때 직전 분야 다음 분야부터",
      pick([art("world", "https://x/world-new"), art("eco", "https://x/eco-new")], prev,
           {fn.normalize_link("https://x/world-new")})["link"], "https://x/eco-new")

# 직전 정보가 없으면 기존 규칙(편집본·사진 우선)
picked = [art("think", "https://x/think-new", image=False), art("sci", "https://x/sci-new")]
check("직전 정보 없음 — 편집본·사진 우선", pick(picked, {}, {fn.normalize_link("https://x/sci-new")})["link"],
      "https://x/sci-new")


print("== 모의 prev_feed 로테이션 (30일) ==")

FIELDS = ["sci", "eco", "world", "think", "sport"]
prev_feed = None
history = []
for day in range(1, 31):
    # 하루 7건: 분야별로 1~2건, 링크는 날짜+분야로 고유. 짝수 날은 sci 기사가 편집본.
    picked = []
    for f in FIELDS:
        picked.append(art(f, f"https://x/{f}-d{day}-a", image=True))
        if f in ("sci", "eco"):
            picked.append(art(f, f"https://x/{f}-d{day}-b", image=(day % 3 != 0)))
    edited = {fn.normalize_link(f"https://x/sci-d{day}-a")} if day % 2 == 0 else set()
    processed = list(picked)
    lead = fn.pick_lead(processed, edited, prev_feed or {})
    processed.remove(lead)
    processed.insert(0, lead)
    field = lead["field"]
    history.append((day, field, lead["link"]))
    # 오늘 feed.json 을 만든 것처럼 다음 날 prev 로 넘긴다
    prev_feed = {
        "lead_field": field,
        "lead_link": lead["link"],
        "links": [fn.normalize_link(p["link"]) for p in processed],
    }

for day, field, link in history:
    print(f"  day {day:02d}  1면 {field:<5} {link}")

consec = [(d1, d2) for (d1, f1, _), (d2, f2, _) in zip(history, history[1:]) if f1 == f2]
check("2일 연속 같은 분야 없음", consec, [])
dup = [(h1, h2) for h1, h2 in zip(history, history[1:]) if h1[2] == h2[2]]
check("2일 연속 같은 기사 없음", dup, [])

cycle = [f for _, f, _ in history]
check("4일 주기로 4분야 순환", cycle[:8], ["sci", "eco", "world", "think", "sci", "eco", "world", "think"])

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
