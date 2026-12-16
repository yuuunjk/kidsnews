#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
사진·단신 재사용 줄이기 점검 — 네트워크 없이 돈다 (r24).

12-09 s2「딥 안드로메다」가 8일 뒤 12-17 s3 으로 같은 사진·같은 문구
(안드로메다 은하를 둘러싸고 있는 구름은 무엇입니까? …)로 다시 나왔다.
7일 창만 보던 검사가 8일 된 지면을 그대로 지나쳤기 때문이다.

  · 7~30일 지난 지면의 같은 소스 기사·같은 사진·같은 제목은 후보에서 빼는지
  · 최근 7일 지면 사진은 사진 주소가 같기만 해도 빼는지
  · 사진이 모자란 날 지난 지면 사진을 쓸 때, 문구는 예전 판을 옮기지 않고 새로 쓰는지
  · 예전 판에 남은 도입 질문(무엇입니까?)을 걷어 내는지
  · 지난 지면에 안 쓴 '새' 단신을 찾는 창이 7일보다 넓은지
"""
import importlib.util
import json
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "scripts" / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

FAILS = []
KST = fn.KST
today = fn.datetime(2026, 12, 17, 6, 0, tzinfo=KST)

ANDROMEDA_LINK = "https://science.nasa.gov/image-article/apod-2026-december-7-deep-andromeda/"
ANDROMEDA_IMG = "https://assets.science.nasa.gov/dynamicimage/assets/science/cds/apod/2013/october/n891_block.jpg"


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def short(key, title, link, img, lines):
    return {"id": key, "kind": "사진", "source": "NASA", "sourceDate": "12월 7일",
            "title": title, "lines": lines, "img": img, "imageCredit": "사진 NASA", "link": link}


def item(slug, title, description, img, published=None):
    return {"source": "NASA", "title": title, "description": description,
            "link": f"https://science.nasa.gov/image-article/{slug}/",
            "published": published or fn.datetime(2026, 12, 16, 14, 0, tzinfo=KST),
            "image": img, "english": False, "age": 1.0}


OLD_SHORT = short("s2", "딥 안드로메다", ANDROMEDA_LINK, ANDROMEDA_IMG,
                  ["안드로메다 은하를 둘러싸고 있는 구름은 무엇입니까?",
                   "이 은하는 가장 가까운 대형 나선 은하이기 때문에 천문학자들에 의해 종종 이미지화됩니다."])
FRESH_SHORTS = [
    short("s1", "오리온 우주선", "https://www.nasa.gov/image-article/orion-test/",
          "https://www.nasa.gov/wp-content/uploads/2026/12/orion.png", ["오리온 우주선을 살폈어요."]),
    short("s2", "캘리포니아 바다", "https://science.nasa.gov/earth/record-heat/",
          "https://science.nasa.gov/img/marine.png", ["바닷물이 따뜻해졌어요."]),
]

tmp = tempfile.mkdtemp(prefix="kidsnews-short-")
root = pathlib.Path(tmp)
out_path = root / "feed.json"
archive = root / "archive"
write(out_path, {"date": "2026-12-17", "articles": [], "shorts": []})
# 12-09 (8일 전) — 30일 안, 되도록 다시 쓰지 않는 지대
write(archive / "2026-12-09.json", {"date": "2026-12-09", "shorts": [OLD_SHORT]})
# 12-05 (12일 전) — 사진만 빌려 쓰는 폴백 후보
write(archive / "2026-12-05.json", {"date": "2026-12-05", "shorts": [
    short("s1", "달 뒤로 지나간 지구 그림자", "https://example.com/old-shadow",
          "https://example.com/old.jpg", ["지구 그림자가 달을 가로질렀습니다."])]})
# 12-15 (2일 전) — 최근 7일, 절대 다시 쓰지 않는 지대
write(archive / "2026-12-15.json", {"date": "2026-12-15", "shorts": [
    short("s2", "갈매기 성운", "https://science.nasa.gov/seagull/",
          "https://science.nasa.gov/img/seagull.jpg", ["갈매기 성운이 날개를 펼쳤어요."])]})
# 12-17 (오늘) — 중복 검사에서 빼야 한다
write(archive / "2026-12-17.json", {"date": "2026-12-17", "shorts": [
    short("s1", "오늘 지면 단신", "https://example.com/today", "https://example.com/today.jpg", ["오늘 실린 단신이에요."])]})

try:
    print("== 최근 사진·단신 목록 ==")
    recent = fn.load_recent_shorts(str(out_path), today=today)
    check("최근 7일 목록은 12-15 만", [d for _t, d in recent["titles"]] == ["2026-12-15"],
          str(recent["titles"]))
    check("오늘 지면 단신은 빼고 봄", "https://example.com/today" not in recent["links"]
          and not any(t == "오늘 지면 단신" for t, _d in recent["titles"]))
    check("7~30일 목록을 따로 읽음",
          sorted({d for _t, d in recent["old_titles"]}) == ["2026-12-05", "2026-12-09"],
          str(recent["old_titles"]))
    check("사진 주소도 함께 읽음", recent["old_imgs"].get(ANDROMEDA_IMG) == "2026-12-09",
          str(recent["old_imgs"]))

    print("== 30일 안 재사용 피하기 ==")
    check("8일 만에 같은 단신 소스(링크)는 다시 안 씀",
          fn.short_reuse_reason({"title": "다른 제목", "link": ANDROMEDA_LINK}, recent) == "2026-12-09")
    check("8일 만에 같은 사진(주소)도 다시 안 씀",
          fn.short_reuse_reason({"title": "다른 제목", "link": "https://example.com/other",
                                 "img": ANDROMEDA_IMG}, recent) == "2026-12-09")
    check("8일 만에 같은 제목도 다시 안 씀",
          fn.short_reuse_reason({"title": "딥 안드로메다", "link": "", "img": ""}, recent) == "2026-12-09")
    check("최근 7일 사진은 사진 주소가 같기만 해도 중복",
          fn.short_repeat_reason({"title": "다른 제목", "link": "",
                                  "img": "https://science.nasa.gov/img/seagull.jpg"}, recent) == "2026-12-15")
    check("처음 보는 사진은 통과",
          fn.short_reuse_reason({"title": "새 사진", "link": "https://example.com/new",
                                 "img": "https://example.com/new.jpg"}, recent) == "")
    check("정보가 없으면 모두 통과", fn.short_reuse_reason({"title": "가", "link": "나"}, None) == "")
    check("새 단신을 찾는 창이 7일보다 넓음", fn.SHORT_WINDOW_HOURS >= 10 * 24,
          str(fn.SHORT_WINDOW_HOURS))

    print("== build_shorts: 8일 된 딥 안드로메다를 다시 싣지 않음 ==")
    pool = [item("apod-2026-december-7-deep-andromeda", "딥 안드로메다",
                 "안드로메다 은하를 둘러싼 구름을 찍었어요.", ANDROMEDA_IMG),
            item("apod-2026-december-16-lbn-777", "아기 독수리 성운",
                 "아기 별이 태어나는 성운을 찍었어요.", "https://example.com/new1.jpg"),
            item("nasa-2026-december-15-filaments", "회전하는 태양",
                 "태양 표면의 실 같은 모습을 찍었어요.", "https://example.com/new2.jpg")]
    made = fn.build_shorts(pool, [], use_gemini=False, recent_shorts=recent)
    check("같은 소스 단신은 빠지고 새 소스로 채움", len(made) == 2, str([s["title"] for s in made]))
    check("딥 안드로메다는 어느 자리에도 없음",
          all("deep-andromeda" not in (s["link"] or "") for s in made), str([s["link"] for s in made]))

    print("== build_shorts: 지난 사진은 '사진만' 빌리고 문구는 새로 ==")
    thin_pool = [item("apod-2026-december-16-lbn-777", "아기 독수리 성운",
                      "아기 별이 태어나는 성운을 찍었어요.", "https://example.com/new1.jpg")]
    older = fn.load_older_shorts(str(out_path), today=today)
    check("폴백 사진은 10일 넘게 지난 것만 고름(8일 된 딥 안드로메다는 제외)",
          [d for d, _s in older] == ["2026-12-05"], str([d for d, _s in older]))
    plain = fn.build_shorts(thin_pool, [], use_gemini=False, recent_shorts=recent, older_shorts=older)
    check("사진이 모자라면 지난 사진으로 채움(자리 2건)", len(plain) == 2,
          str([s["title"] for s in plain]))
    check("Gemini 가 없는 날은 다듬은 글을 씀(부득이한 폴백)", "지구 그림자" in plain[-1]["lines"][0]
          or "달" in plain[-1]["lines"][0], str(plain[-1]["lines"]))

    calls = []

    def fake_gemini_short(old):
        calls.append(old.get("title"))
        return {"title": "달을 스친 지구의 그림자",
                "lines": ["지구의 그림자가 달 표면을 가로질렀어요.",
                          "우주에서 본 달이 붉게 물들었어요."]}

    saved_short = fn.gemini_short
    fn.gemini_short = fake_gemini_short
    try:
        fresh = fn.build_shorts(thin_pool, [], use_gemini=True, recent_shorts=recent,
                                older_shorts=older)
    finally:
        fn.gemini_short = saved_short
    check("Gemini 가 있으면 예전 문구를 새로 씀", bool(calls), str(calls))
    check("새로 쓴 제목이 실림", fresh and fresh[-1]["title"] == "달을 스친 지구의 그림자",
          str([s["title"] for s in fresh]))
    check("예전 문구를 그대로 옮기지 않음",
          fresh and "가로질렀습니다" not in " ".join(fresh[-1]["lines"]),
          str(fresh[-1]["lines"]) if fresh else "")

    print("== 이미 여러 번 쓴 사진은 폴백에서도 안 씀 ==")
    check("한 번만 쓴 사진은 통과",
          fn.short_used_twice({"title": "달 그림자", "link": "https://example.com/old-shadow",
                               "img": "https://example.com/old.jpg"}, recent) == "")
    twice = dict(recent)
    twice["img_counts"] = dict(recent["img_counts"], **{"https://example.com/old.jpg": 3})
    check("사흘 내리 나온 사진(오리온 같은)은 폴백에서도 빼낸다",
          fn.short_used_twice({"title": "달 그림자", "link": "https://example.com/old-shadow",
                               "img": "https://example.com/old.jpg"}, twice) != "")

    print("== 예전 판의 도입 질문 걷어 내기 ==")
    clean = fn._sanitize_short(OLD_SHORT)
    check("물음표로 끝나는 도입 질문은 뺌",
          clean and all("?" not in line for line in clean["lines"]), str(clean and clean["lines"]))
    check("다른 줄은 남김", clean and any("나선 은하" in line for line in clean["lines"]),
          str(clean and clean["lines"]))
    only_question = dict(OLD_SHORT, lines=["안드로메다 은하를 둘러싼 구름은 무엇입니까?"])
    check("질문 하나뿐이면 그대로 둠",
          fn._sanitize_short(only_question)["lines"] == ["안드로메다 은하를 둘러싼 구름은 무엇입니까?"],
          str(fn._sanitize_short(only_question)["lines"]))
finally:
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
