#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""347호(2026-12-13) 오류 재발 방지 회귀 테스트 (네트워크·API 키 없음).

  python3 scripts/test_quiz_safety.py

사용자 지적(r17):
- a2 낱말 퀴즈가 문제 문장을 q 가 아니라 d 키로 받아 화면에 '1. '만 나왔다.
- a2 의 why 가 '…해야 한답니다.' 로 남았다(구연체).
- a5 는 제목 '2천만 원'·본문 '3천만 원' 으로 금액이 어긋났다.
→ 편집본이 실리기 전에 ① 문제 문장을 q 로 옮기고 ② why·deck·body 의 구연체를 걷어 내고
  ③ 화면·인쇄 렌더러도 q.d 로 방어하는지 본다.
"""
import importlib.util
import json
import pathlib
import re
import sys
from datetime import datetime, timedelta

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "scripts" / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

FAILS = []


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


# --- 1) 퀴즈 문제 문장: d·question·prompt 로 와도 q 로 -------------------------
print("== 퀴즈 문제 문장 정규화 ==")
D_QUIZ = [{"kind": "word", "d": "끌어당기는 힘이 거의 느껴지지 않는 상태를 뜻하는 낱말은 무엇인가요?",
           "opts": ["무중력", "중력장", "인공위성"], "ans": 0}]
fixed = fn.normalize_quiz(D_QUIZ)
check("d 키 문제 문장이 q 로 이동", fixed[0].get("q", "").startswith("끌어당기는 힘"), str(fixed[0]))
check("d 키는 남지 않음", "d" not in fixed[0], str(fixed[0]))
check("열쇠 순서 kind·q·opts·ans", list(fixed[0]) == ["kind", "q", "opts", "ans"], str(list(fixed[0])))
check("보기·정답은 그대로", fixed[0]["opts"] == D_QUIZ[0]["opts"] and fixed[0]["ans"] == 0)
for key in ("question", "prompt", "text"):
    moved = fn.normalize_quiz([{"kind": "content", key: "영문 열쇠 문제?", "opts": ["가"], "ans": 1}])
    check(f"{key} 키도 q 로 이동", moved[0].get("q") == "영문 열쇠 문제?" and key not in moved[0], str(moved[0]))
already = fn.normalize_quiz([{"kind": "content", "q": "정상 문제?", "opts": ["가"], "ans": 0}])
check("정상 q 는 그대로", already[0]["q"] == "정상 문제?", str(already[0]))
check("정규화는 두 번 해도 같음", fn.normalize_quiz(fixed) == fixed)
kept = fn.normalize_quiz([{"kind": "word", "opts": [], "ans": 0}])
check("문제 문장이 아예 없으면 버리지 않고 둠", kept == [{"kind": "word", "opts": [], "ans": 0}], str(kept))
check("빈 목록·None 안전", fn.normalize_quiz(None) == [] and fn.normalize_quiz([]) == [])

# --- 2) why 구연체 검사 + 후처리 ---------------------------------------------
print("== why 구연체 ==")
A2_WHY = ("우주에는 중력이 아주 적어서 몸을 움직이지 않으면 근육과 뼈가 약해져요. "
          "그래서 우주 비행사들은 건강을 지키려고 매일 운동을 해야 한답니다.")
hits, weight = fn.ai_style_report({"deck": "한 줄", "body": ["가" * 40, "나" * 40], "why": A2_WHY})
check("why 만 걸려도 구연체로 잡힘", any(n == "동화 구연체" for n, _ in hits), fn.ai_style_note(hits))
check("why 만 걸려도 다시 쓰게 함", fn.ai_style_wanted(hits, weight))
plain = fn.to_plain_style(A2_WHY)
check("'해야 한답니다' → '해야 해요'", plain.endswith("매일 운동을 해야 해요."), plain)
check("이미 담백한 글은 그대로", fn.to_plain_style("오늘은 날씨가 좋아요.") == "오늘은 날씨가 좋아요.")
for src, want in (("신비로운 도서관이지요.", "신비로운 도서관이에요."),
                  ("도서관에서 지내고 있답니다.", "도서관에서 지내고 있어요."),
                  ("위험을 빨리 알아차렸답니다.", "위험을 빨리 알아차렸어요."),
                  ("겨울 방학이 곧 시작된답니다.", "겨울 방학이 곧 시작돼요."),
                  ("비가 내립니다.", "비가 내려요.")):
    got = fn.to_plain_style(src)
    check(f"'{src}' → '{want}'", got == want, got)
check("후처리는 두 번 해도 같음", fn.to_plain_style(plain) == plain)

# --- 3) polish_editorial: 실리기 전 마지막 안전망 -----------------------------
print("== polish_editorial ==")
ed = {"deck": "숲에서 보석을 찾았답니다.", "why": A2_WHY,
      "body": ["가" * 40 + " 했습니다.", "나" * 40],
      "quiz": D_QUIZ}
out = fn.polish_editorial(ed, "테스트 기사")
check("deck 구연체 제거", out["deck"] == "숲에서 보석을 찾았어요.", out["deck"])
check("why 구연체 제거", out["why"].endswith("해야 해요."), out["why"][-20:])
check("body 딱딱한 말투 제거", out["body"][0].endswith("했어요."), out["body"][0][-10:])
check("quiz 문제 문장 q 로", out["quiz"][0].get("q", "").startswith("끌어당기는"), str(out["quiz"][0]))
untouched = {"deck": "담백한 소개예요.", "why": "왜 그럴까요.", "body": ["가" * 40], "quiz": []}
check("고칠 것이 없으면 그대로", fn.polish_editorial(dict(untouched)) == untouched)

# --- 4) make_article: 오늘 a2 와 같은 응답이 실려도 고쳐서 나감 ----------------
print("== make_article ==")
LONG = ["가" * 200, "나" * 200, "다" * 200, "라" * 200]
original = fn.gemini_editorial
fn.gemini_editorial = lambda article: {
    "title": "다시 쓴 " + article["title"], "deck": "한 줄 소개랍니다.", "body": list(LONG),
    "why": A2_WHY, "words": [{"w": "무중력", "d": "힘이 거의 느껴지지 않는 상태"}],
    "quiz": [{"kind": "content", "q": "기사 내용 확인?", "opts": ["가", "나", "다"], "ans": 0},
             dict(D_QUIZ[0])],
}
try:
    item = {"field": "world", "source": "테스트통신", "title": "테스트 기사",
            "description": "설명 " * 40, "link": "https://x/r17-a2",
            "age": 1.0, "published": datetime.now(fn.KST) - timedelta(hours=1),
            "image": "", "english": False}
    article = fn.make_article(item, None, True, index=2)
    check("기사를 만든다", article is not None)
    if article:
        check("낱말 퀴즈에 q 가 있다", all("q" in q for q in article["quiz"]), str(article["quiz"]))
        check("낱말 퀴즈에 d 가 없다", all("d" not in q for q in article["quiz"]), str(article["quiz"]))
        check("why 가 담백체", article["why"].endswith("해야 해요."), article["why"][-16:])
        check("deck 도 담백체", article["deck"] == "한 줄 소개예요.", article["deck"])
finally:
    fn.gemini_editorial = original

# --- 5) 화면·인쇄 렌더러 방어 · 캐시 버전 --------------------------------------
print("== 화면·인쇄 방어 ==")
html = (ROOT / "index.html").read_text(encoding="utf-8")
check("화면 퀴즈가 q.q || q.d 로 방어", html.count("esc(q.q || q.d || '')") >= 2,
      str(html.count("esc(q.q || q.d || '')")))
check("스크랩 사본도 q.d 로 방어", "q:(q.q || q.d || '')" in html)
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
match = re.search(r"const VERSION = 'kidsnews-v1\.3\.0-r(\d+)';", sw)
check("캐시 버전은 v1.3.0-r17 이후", bool(match) and int(match.group(1)) >= 17,
      match.group(0) if match else "VERSION 없음")
check("화면 표기 v1.3.0 유지", 'id="f-version">v1.3.0<' in html and "const APP_VERSION = '1.3.0';" in html)

# --- 6) 347호 지면 데이터 (지면이 날마다 바뀌므로 보관본을 본다) -------------------
print("== 347호 지면 ==")
feed = json.loads((ROOT / "data" / "archive" / "2026-12-13.json").read_text(encoding="utf-8"))
archive = feed
live = json.loads((ROOT / "data" / "feed.json").read_text(encoding="utf-8"))
supp = json.loads((ROOT / "data" / "supplement.json").read_text(encoding="utf-8"))
by_id = {a["id"]: a for a in feed["articles"]}
check("347호 12-13 지면", feed.get("edition") == 347 and feed.get("date") == "2026-12-13",
      f"{feed.get('edition')} {feed.get('date')}")
check("a2 퀴즈 모두 q", all(q.get("q") for q in by_id["a2"]["quiz"]))
check("a2 why 담백체", "한답니다" not in by_id["a2"]["why"])
check("a4 무리 뜻", by_id["a4"]["words"][2]["d"] == "여러 사람이나 동물 등이 한데 모여 있는 집단이에요.",
      by_id["a4"]["words"][2]["d"])
check("a5 제목 3천만 원", "3천만 원" in by_id["a5"]["title"], by_id["a5"]["title"])
check("a5 본문 독일", "독일 숲속에서" in by_id["a5"]["body"][0] and "영국 숲속" not in by_id["a5"]["body"][0])
check("a5 법 독일", "독일 법에 따르면" in by_id["a5"]["body"][2] and "영국 법" not in " ".join(by_id["a5"]["body"]))
check("보관본이 지면과 같음", archive["articles"] == feed["articles"])
check("지면에 구연체·d 퀴즈 없음",
      "한답니다" not in json.dumps(feed, ensure_ascii=False)
      and not any(q.get("d") and not q.get("q") for a in feed["articles"] for q in a.get("quiz") or []))
check("오늘 지면(라이브)도 같은 규칙",
      not any(q.get("d") and not q.get("q") for a in live["articles"] for q in a.get("quiz") or []))
week = [a for a in (supp.get("currentWeek") or {}).get("articles") or [] if a.get("date") == "2026-12-13"]
sby = {a["id"]: a for a in week}
if sby:
    check("별책부록 a2 why 담백체", "한답니다" not in sby["a2"]["why"], sby["a2"]["why"][-16:])
    check("별책부록 a5 제목·본문 동기",
          "3천만 원" in sby["a5"]["title"] and "독일 숲속에서" in sby["a5"]["body"][0]
          and "독일 법에 따르면" in sby["a5"]["body"][2])
else:
    print("  [SKIP] 이번 주 누적본에 12-13 지면이 없습니다(주가 바뀌어 리셋됨)")

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
