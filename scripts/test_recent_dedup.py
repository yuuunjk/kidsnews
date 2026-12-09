#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
최근 지면·읽은 기사 중복 거르기 점검 — 네트워크 없이 돈다.

  · 제목 비교(same_title)가 띄어쓰기·따옴표·기호만 달라진 같은 기사를 잡는지
  · 최근 7일 지면(data/archive)과 data/recent_used.json(14일)을 함께 읽는지
  · 시트(reads)를 못 읽으면 지난 지면 기사를 모두 빼는지(fallback)
  · 시트를 읽으면 '읽은 기사'만 빼고, 안 읽은 지난 기사는 다시 후보로 두는지
  · 발행 기록(data/recent_used.json)이 14일만 남기고 같은 날짜를 덮어쓰는지
"""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_news as fn  # noqa: E402

OK = 0
FAIL = 0


def check(name, cond, note=''):
    global OK, FAIL
    if cond:
        OK += 1
        print(f"  [OK ] {name}" + (f"  ({note})" if note else ''))
    else:
        FAIL += 1
        print(f"  [!! ] {name}" + (f"  ({note})" if note else ''))


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False)


def feed(date, titles, links=None):
    links = links or [""] * len(titles)
    return {"version": "1.3.0", "date": date, "leadId": "a1",
            "articles": [{"id": f"a{i + 1}", "title": t, "link": l}
                         for i, (t, l) in enumerate(zip(titles, links))],
            "shorts": []}


def main():
    today = fn.datetime(2026, 12, 10, 6, 0, tzinfo=fn.KST)
    root = tempfile.mkdtemp(prefix="kidsnews-dedup-")
    out = os.path.join(root, "feed.json")

    print("== 제목 비교 ==")
    check("띄어쓰기·따옴표만 다르면 같은 기사",
          fn.same_title("겨울이 왜 이렇게 따뜻하지? '역대 최강' 엘니뇨, 내년 봄까지",
                        "겨울이 왜 이렇게 따뜻하지? '역대 최강' 엘니뇨, 내년 봄까지"))
    check("기호가 빠져도 같은 기사",
          fn.same_title("4년 내리 세계 1등! 안세영, 배드민턴 새 역사 썼어요",
                        "4년 내리 세계 1등 안세영 배드민턴 새 역사 썼어요"))
    check("긴 제목이 들어 있으면 같은 기사",
          fn.same_title("빙판 위를 신나게 달린 우리 선수들, 혼성 계주에서 동메달을 땄어요!",
                        "빙판 위를 신나게 달린 우리 선수들, 혼성 계주에서 동메달"))
    check("핵심어가 겹치는 다른 기사는 다른 기사로",
          not fn.same_title("안세영, 배드민턴 새 역사", "배드민턴 동호회 회원 3천 명 모였어요"))
    check("전혀 다른 기사",
          not fn.same_title("일본 교토시 버스 요금 인상", "우주로 가는 유로파 클리퍼"))
    check("빈 제목은 같은 기사로 보지 않음", not fn.same_title("", ""))

    try:
        print("== 최근 지면 읽기 ==")
        write_json(out, feed("2026-12-10", ["오늘 다시 넣을 기사"]))
        write_json(os.path.join(root, "archive", "2026-12-09.json"),
                   feed("2026-12-09", ["어제 1면 기사"], ["https://ex.com/a?utm_source=rss"]))
        write_json(os.path.join(root, "archive", "2026-12-08.json"),
                   feed("2026-12-08", ["그제 기사"]))
        write_json(os.path.join(root, "archive", "2026-11-20.json"),
                   feed("2026-11-20", ["아주 오래된 기사"]))
        write_json(os.path.join(root, "recent_used.json"), {
            "version": 1, "updatedAt": "2026-12-09T05:09:00+09:00",
            "days": [
                {"date": "2026-12-09",
                 "articles": [{"title": "어제 1면 기사", "titles": ["어제 1면 기사", "original title"],
                               "link": "https://ex.com/a?utm_source=rss"}]},
                {"date": "2026-11-01", "articles": [{"title": "보관 기간 지난 기사", "titles": [], "link": ""}]},
            ]})
        rows = fn.load_recent_articles(out, today=today)
        titles = {r["title"] for r in rows}
        check("최근 지면 기사를 읽는다", "어제 1면 기사" in titles, str(len(rows)))
        check("7일이 지난 지면은 빼고 본다", "그제 기사" in titles and "아주 오래된 기사" not in titles)
        check("오늘 지면은 '지난 지면'에서 뺀다(다시 손볼 때 오늘 기사를 살린다)",
              all(r["date"] != "2026-12-10" for r in rows))
        check("최근 쓴 기사 기록도 함께 본다",
              any("original title" in r["titles"] for r in rows))
        check("14일이 지난 기록은 빼고 본다", "보관 기간 지난 기사" not in titles)

        print("== 시트를 못 읽을 때 (fallback) ==")
        fallback = fn.RecentFilter(rows, None)
        check("오늘 지면 기사는 다시 넣을 수 있다", fallback.reason("오늘 다시 넣을 기사", "") == "")
        check("지난 지면 기사는 뺀다", fallback.reason("어제 1면 기사", "") != "")
        check("최근 쓴 기사도 뺀다", fallback.reason("original title", "") != "")
        check("새 기사는 그대로", fallback.reason("처음 나오는 새 기사", "") == "")
        check("링크만 같아도 뺀다",
              fallback.reason("다른 제목", "https://ex.com/a/") != "")

        print("== 시트를 읽었을 때 (읽은 기사만 제외) ==")
        reads = ["어제 1면 기사"]
        sheet = fn.RecentFilter(rows, reads)
        check("읽은 기사는 뺀다", sheet.reason("어제 1면 기사", "") != "")
        check("안 읽은 지난 기사는 다시 허용", sheet.reason("그제 기사", "") == "")
        check("안 읽은 지난 기사(링크 같음)도 허용", sheet.reason("그제 기사", "https://ex.com/b") == "")
        check("새 기사는 그대로", sheet.reason("처음 나오는 새 기사", "") == "")
        check("읽은 기사와 제목이 겹치면 뺀다", sheet.reason("어제 1면 기사", "") != "")

        print("== 읽은 기사 목록 불러오기 ==")
        check("설정이 없으면 None(fallback)", fn.load_read_titles("", "") is None)

        class FakeRes:
            def __init__(self, payload, fail=False):
                self.payload, self.fail = payload, fail

            def raise_for_status(self):
                if self.fail:
                    raise RuntimeError("boom")

            def json(self):
                return self.payload

        def fake_post(payload=None, fail=False):
            def post(url, json=None, headers=None, timeout=None):
                return FakeRes(payload, fail)
            return post

        real_post = fn.requests.post
        try:
            fn.requests.post = fake_post({"ok": True, "reads": [
                {"title": "읽은 기사 하나", "date": "2026-12-09", "id": "a1"},
                {"title": "지운 기록", "date": "2026-12-09", "id": "a2", "deleted": True},
            ]})
            got = fn.load_read_titles("https://script.example/exec", "0808")
            check("읽은 기사 제목만 모은다", got == ["읽은 기사 하나"], str(got))

            fn.requests.post = fake_post({"ok": False, "error": "unauthorized"})
            check("인증 실패면 None(fallback)",
                  fn.load_read_titles("https://script.example/exec", "0000") is None)

            fn.requests.post = fake_post(None, fail=True)
            check("연결 실패면 None(fallback)",
                  fn.load_read_titles("https://script.example/exec", "0808") is None)
        finally:
            fn.requests.post = real_post

        print("== 발행 기록(recent_used.json) ==")
        used_out = os.path.join(root, "feed.json")
        write_json(os.path.join(root, "recent_used.json"), {
            "version": 1, "days": [
                {"date": "2026-12-10", "articles": [{"title": "고치기 전 제목"}]},
                {"date": "2026-12-09", "articles": [{"title": "어제 1면 기사"}]},
                {"date": "2026-11-01", "articles": [{"title": "아주 오래된 기사"}]},
            ]})
        saved = fn.save_recent_used(feed("2026-12-10", ["고친 제목"], ["https://ex.com/c"]),
                                    used_out,
                                    rss_titles={fn.normalize_link("https://ex.com/c"): "원문 제목"},
                                    today=today)
        with open(os.path.join(root, "recent_used.json"), encoding="utf-8") as handle:
            data = json.load(handle)
        days = {day["date"]: day for day in data["days"]}
        check("저장 경로", saved and saved[0].endswith("recent_used.json"))
        check("같은 날짜는 새 기록으로 덮어씀",
              [a["title"] for a in days["2026-12-10"]["articles"]] == ["고친 제목"],
              str(days.get("2026-12-10")))
        check("원문 제목도 함께 남김",
              days["2026-12-10"]["articles"][0]["titles"] == ["고친 제목", "원문 제목"])
        check("14일이 지난 기록은 정리", "2026-11-01" not in days, str(sorted(days)))
        check("어제 기록은 남김", "2026-12-09" in days)
        check("날짜 내림차순", [d["date"] for d in data["days"]] == sorted(days, reverse=True))
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print()
    if FAIL:
        print(f"실패 {FAIL}건 · 통과 {OK}건")
        return 1
    print(f"전체 통과 ({OK}건)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
