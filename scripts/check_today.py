#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘 지면 점검 — 7일 지면과 겹치는 기사·분야 균형·장문 조건·별책부록 정합성."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import fetch_news as fn  # noqa: E402


def load(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return json.load(handle)


def main():
    feed = load("data/feed.json")
    date = feed.get("date")
    print(f"지면 {date} · 제 2026-{feed.get('edition')}호 · 1면 {feed.get('leadId')}")

    # 1) 최근 지면 중복
    rows = [r for r in fn.load_recent_articles(os.path.join(ROOT, "data/feed.json"))
            if r.get("date") != date]
    print(f"\n[1] 최근 지면 {len(rows)}줄과 대조")
    dup = 0
    for a in feed.get("articles") or []:
        hit = fn.find_recent_match(a.get("title", ""), a.get("link", ""), rows) if hasattr(fn, "find_recent_match") else None
        for row in rows:
            same = (fn.normalize_link(a.get("link", "")) == fn.normalize_link(row.get("link", ""))
                    and a.get("link"))
            if not same:
                same = any(fn.same_title(a.get("title", ""), t)
                           for t in [row.get("title") or ""] + list(row.get("titles") or []) if t)
            if same:
                hit = row
                break
        flag = "중복" if hit else "새 기사"
        if hit:
            dup += 1
        print(f"  {a['id']} [{a['field']}] {flag:5s} {a['title'][:44]}")
    print(f"  → 중복 {dup}편")

    # 2) 분야 균형
    counts = {}
    for a in feed.get("articles") or []:
        counts[a["field"]] = counts.get(a["field"], 0) + 1
    print(f"\n[2] 분야 균형 {counts}  (기대: 3편(1면 1 + 아래 2) · 세 편이 서로 다른 분야)")

    # 3) 장문 조건·퀴즈·낱말·사진
    print("\n[3] 기사 품질")
    for a in feed.get("articles") or []:
        body = a.get("body") or []
        chars = sum(len(p) for p in body)
        quiz = a.get("quiz") or []
        print(f"  {a['id']} {len(body)}문단 {chars}자 · 낱말 {len(a.get('words') or [])} · "
              f"퀴즈 {len(quiz)} · 사진 {'O' if a.get('image') else 'X'} · {a.get('source')}")

    # 4) 별책부록 정합성
    supp = load("data/supplement.json")
    week = (supp.get("currentWeek") or {})
    keys = {(w.get("date"), w.get("title")) for w in week.get("articles") or []}
    print(f"\n[4] 별책부록 이번 주 {len(week.get('articles') or [])}편 · 모은 날 {week.get('daysCollected')}")
    for a in feed.get("articles") or []:
        print(f"  {a['id']} {a['title'][:36]:38s} 주간누적 {'있음' if (date, a['title']) in keys else '없음'}")

    # 5) 링크
    links = [a.get("link") for a in feed.get("articles") or []]
    print(f"\n[5] 링크 {len([l for l in links if l])}/{len(links)} · 중복링크 "
          f"{len(links) - len(set(links))}")
    print(f"    단신 {len(feed.get('shorts') or [])}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
