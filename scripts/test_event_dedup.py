#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
같은 사건 중복 거르기 점검 — 네트워크 없이 돈다 (r24).

12-15 a6「고교 마라톤 꿈나무 15명에게 장학금을 주었어요」(동아일보 135196152)와
12-17 a7「달리기 꿈나무 15명에게 장학금을 주었어요」(동아일보 135199980)는
같은 재단이 같은 행사를 쓴 기사인데 링크가 달라 그대로 실렸다.

  · 링크가 달라도 기관·인물·수(금액)까지 겹치면 같은 사건으로 빼는지
  · 사람 이름만 겹치는 다른 경기(안세영), 다른 종목·다른 선수(김민선·이상호)는
    같은 사건으로 보지 않는지(오탐 방지)
  · 같은 링크·제목인데 아이가 안 읽은 지난 기사는 지금처럼 다시 실을 수 있는지
  · 시트를 못 읽는 날(read_titles=None)에도 지난 지면 기사는 그대로 빠지는지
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


def feed(date, rows):
    return {"version": "1.3.0", "date": date, "leadId": "a1",
            "articles": [{"id": f"a{i + 1}", "title": t, "link": l}
                         for i, (t, l) in enumerate(rows)],
            "shorts": []}


MARATHON_OLD = ("고교 마라톤 꿈나무 15명에게 장학금을 주었어요",
                "https://www.donga.com/news/Sports/article/all/20261214/135196152/1")
MARATHON_OLD_RSS = "동아마라톤꿈나무재단, 고교 유망주 15명에 장학금 수여"
MARATHON_NEW = "달리기 꿈나무 15명에게 장학금을 주었어요"
MARATHON_NEW_LINK = "https://www.donga.com/news/People/article/all/20261215/135199980/2"
MARATHON_NEW_RSS = "동아마라톤꿈나무 15명에 장학금"


def main():
    today = fn.datetime(2026, 12, 17, 6, 0, tzinfo=fn.KST)
    root = tempfile.mkdtemp(prefix="kidsnews-event-")
    out = os.path.join(root, "feed.json")

    try:
        write_json(out, feed("2026-12-17", []))
        write_json(os.path.join(root, "archive", "2026-12-15.json"), feed("2026-12-15", [
            MARATHON_OLD,
            ("이상호 선수, 스노보드 월드컵 대회에서 첫 우승",
             "https://www.donga.com/news/Sports/article/all/20261214/135192496/2"),
        ]))
        write_json(os.path.join(root, "archive", "2026-12-13.json"), feed("2026-12-13", [
            ("배드민턴 안세영 선수, 왕중왕전 조별리그에서 탈락했어요", "https://ex.com/ans1"),
            ("빙속 선수 김민선, 월드컵 4차 대회 500m 9위 기록", "https://ex.com/kim"),
        ]))
        write_json(os.path.join(root, "archive", "2026-12-11.json"), feed("2026-12-11", [
            ("배드민턴 안세영 선수, 57연승 달리며 한 시즌 최다 연승 눈앞에", "https://ex.com/ans0"),
        ]))
        write_json(os.path.join(root, "recent_used.json"), {
            "version": 1, "updatedAt": "2026-12-15T06:00:00+09:00",
            "days": [{"date": "2026-12-15", "articles": [
                {"title": MARATHON_OLD[0], "titles": [MARATHON_OLD[0], MARATHON_OLD_RSS],
                 "link": MARATHON_OLD[1]}]}]})

        rows = fn.load_recent_articles(out, today=today)
        check("지난 지면 3일치를 읽는다", len(rows) >= 4, str(len(rows)))

        print("== 같은 사건 (링크가 달라도) ==")
        # 시트를 읽어 '안 읽은 기사'라도 다시 실을 수 있는 상태(read_titles 리스트)
        sheet = fn.RecentFilter(rows, ["어제 읽은 다른 기사"])
        why = sheet.reason(MARATHON_NEW, MARATHON_NEW_LINK)
        check("12-15 a6 과 12-17 a7 은 같은 사건으로 뺀다", why != "", why)
        check("까닭에 '같은 사건'과 지난 날짜를 남긴다",
              "같은 사건" in why and "2026-12-15" in why, why)
        why_rss = sheet.reason(MARATHON_NEW_RSS, MARATHON_NEW_LINK)
        check("원문 제목(다른 매체 표기)만 겹쳐도 같은 사건으로 뺀다", why_rss != "", why_rss)

        fallback = fn.RecentFilter(rows, None)
        check("시트를 못 읽는 날에도 같은 사건은 뺀다",
              fallback.reason(MARATHON_NEW, MARATHON_NEW_LINK) != "")

        print("== 오탐 방지 ==")
        why = sheet.reason("컬링 대표팀, 월드컵 대회에서 은메달을 땄어요", "https://ex.com/curling")
        check("다른 종목·다른 선수의 월드컵 소식은 그대로", why == "", why)
        why = sheet.reason("배드민턴 안세영 선수, 왕중왕전 조별리그에서 탈락했어요", "https://ex.com/ans1")
        check("같은 링크·제목이라 다시 실어도 되는 줄은 그대로(안 읽음)", why == "", why)
        why = sheet.reason("배드민턴 안세영 선수, 세계선수권 결승에 올랐어요", "https://ex.com/ans2")
        check("사람 이름만 겹치는 다른 경기는 같은 사건이 아님", why == "", why)
        why = sheet.reason("일본 교토시 버스 요금이 올랐어요", "https://ex.com/kyoto")
        check("겹치는 낱말이 없는 새 기사는 그대로", why == "", why)

        print("== 읽은 기사는 늘 뺀다 ==")
        read = fn.RecentFilter(rows, [MARATHON_OLD[0]])
        why = read.reason(MARATHON_OLD[0], MARATHON_OLD[1])
        check("읽은 기사는 '읽은 기사'로 뺀다", why.startswith("읽은 기사"), why)

        print("== same_event_reason 단위 ==")
        table = fn.same_event_rows([(0, "2026-12-15", {"title": MARATHON_OLD[0], "titles": [MARATHON_OLD_RSS]})])
        check("같은 사건이면 까닭을 돌려준다",
              fn.same_event_reason(MARATHON_NEW, table) != "")
        check("표가 비면 빈 글자", fn.same_event_reason(MARATHON_NEW, []) == "")
        check("빈 글이면 빈 글자", fn.same_event_reason("", table) == "")
        year_only = fn.same_event_rows([(0, "2026-12-15", {"title": "2026년 겨울 날씨가 따뜻해요"})])
        check("연도(2026)만 겹친 것은 같은 사건으로 보지 않음",
              fn.same_event_reason("2026년 겨울 방학이 길어졌어요", year_only) == "",
              fn.same_event_reason("2026년 겨울 방학이 길어졌어요", year_only))
        skip = fn.same_event_rows([(0, "2026-12-15", {"title": MARATHON_OLD[0]})])
        check("건너뛸 행(skip_ids)은 보지 않는다",
              fn.same_event_reason(MARATHON_NEW, skip, skip_ids={0}) == "")
        check("이름·기관·수 판정 함수가 수·금액을 알아본다",
              fn._strong_topic_token("15명") and fn._strong_topic_token("동아마라톤꿈나무재단")
              and fn._strong_topic_token("3억원") and not fn._strong_topic_token("선수")
              and not fn._strong_topic_token("2026"))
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
