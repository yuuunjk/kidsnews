#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
지난 호 보관(data/archive) 점검 — 네트워크 없이 돈다.

  · data/archive/{YYYY-MM-DD}.json 에 그날 지면이 그대로 남는지
  · data/archive/index.json 이 날짜 내림차순 {date, issue, leadTitle} 로 갱신되는지
  · 같은 날짜를 다시 저장하면 최신 지면으로 덮어쓰고 목록에 한 번만 남는지
  · --archive-only 처럼 이미 있는 feed.json 만 보관하는 길이 도는지
"""
import json
import os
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


def feed_on(date, edition, lead='1면 머리기사'):
    return {
        "version": "1.3.0",
        "date": date,
        "edition": edition,
        "leadId": "a1",
        "articles": [{"id": "a1", "title": lead, "field": "sci"},
                     {"id": "a2", "title": "둘째 기사", "field": "eco"}],
        "shorts": [{"id": "s1", "title": "단신", "kind": "사진"}],
    }


def main():
    print("지난 호 보관 점검")
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "feed.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(feed_on("2026-12-08", 342, "어제 1면"), handle, ensure_ascii=False)

    # 1) 이미 있는 지면만 보관하는 길 (워크플로가 오늘 지면이 있을 때 부르는 길)
    code = fn.archive_existing(out)
    issue = os.path.join(tmp, "archive", "2026-12-08.json")
    index = os.path.join(tmp, "archive", "index.json")
    check("archive-only 성공", code == 0, f"exit={code}")
    check("그날 지면 파일", os.path.exists(issue))
    saved = json.load(open(issue, encoding="utf-8"))
    check("지면 내용 그대로", saved == feed_on("2026-12-08", 342, "어제 1면"))
    rows = json.load(open(index, encoding="utf-8"))
    check("목록 한 줄", isinstance(rows, list) and len(rows) == 1, str(rows))
    check("호수 형식", rows and rows[0]["issue"] == "제 2026-342호", str(rows[0]["issue"]))
    check("1면 제목", rows and rows[0]["leadTitle"] == "어제 1면", str(rows[0].get("leadTitle")))

    # 2) 다음 날 지면을 더하면 날짜 내림차순
    fn.save_archive(feed_on("2026-12-09", 343, "오늘 1면"), out)
    fn.save_archive(feed_on("2026-12-06", 340, "그저께 1면"), out)
    rows = json.load(open(index, encoding="utf-8"))
    check("내림차순 목록", [r["date"] for r in rows] == ["2026-12-09", "2026-12-08", "2026-12-06"],
          str([r["date"] for r in rows]))

    # 3) 같은 날짜를 다시 발행하면 최신 지면으로 덮어쓰고 한 번만
    fn.save_archive(feed_on("2026-12-08", 342, "고친 1면"), out)
    rows = json.load(open(index, encoding="utf-8"))
    check("중복 없음", [r["date"] for r in rows].count("2026-12-08") == 1, str(len(rows)))
    saved = json.load(open(issue, encoding="utf-8"))
    check("최신 수정본", saved["articles"][0]["title"] == "고친 1면", saved["articles"][0]["title"])
    check("목록도 최신", [r for r in rows if r["date"] == "2026-12-08"][0]["leadTitle"] == "고친 1면")

    # 4) 날짜가 어긋난 지면은 보관하지 않는다
    bad = os.path.join(tmp, "feed.json")
    with open(bad, "w", encoding="utf-8") as handle:
        json.dump(feed_on("오늘", 0), handle, ensure_ascii=False)
    check("날짜 없으면 건너뜀", fn.save_archive(feed_on("오늘", 0), bad) is None)

    # 5) 기사가 없는 feed.json 은 보관하지 않는다
    empty = os.path.join(tmp, "empty.json")
    with open(empty, "w", encoding="utf-8") as handle:
        json.dump({"date": "2026-12-10", "articles": []}, handle)
    check("기사 없으면 건너뜀", fn.archive_existing(empty) == 1)

    print()
    if FAIL:
        print(f"실패 {FAIL}건 · 통과 {OK}건")
        return 1
    print("모든 점검 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
