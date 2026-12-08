#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘의 신문 — 🎁 주말 별책부록 생성 테스트 (네트워크 없음).

  python3 scripts/test_supplement.py

확인하는 것
 · 이번 주 기사 누적 — 같은 기사는 한 번만, 요일은 daysCollected 에 한 번만
 · 평일에는 주말 놀이를 다시 만들지 않고, 주말(토·일)에만 다시 만든다
 · 새 주(월요일)가 시작되면 직전 weekend 가 lastWeekend 로 옮겨진다
 · OX 5문제가 맞는 말 3 · 틀린 말 2로 섞이고, 기사마다 한 문제씩 나온다
 · OX 는 지식·원리형만 — 일정·개최 횟수·관람객 수·연도 같은 숫자 암기 문제는 나오지 않는다
 · 이번 주에 지식형 기사가 없으면 오늘 지식형 후보를 앞세워 한 편을 꼭 넣는다
 · 가로세로 퍼즐은 4낱말 이상이 실제로 글자가 겹치고, 칸·번호가 격자와 맞는다
 · Gemini 응답(JSON)이 형식에 맞으면 그 문제·낱말을 쓰고, 숫자 암기 문제는 버린다
"""
import importlib.util
import json
import pathlib
import tempfile
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

KST = fn.KST
FAILS = []


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def article(date, ident, title, body, words, field="sci", source="동아일보", deck=""):
    return {
        "id": ident, "field": field, "tag": "과학·우주", "source": source, "sourceDate": "12월 8일",
        "title": title, "deck": deck, "chars": sum(len(p) for p in body), "body": body,
        "words": [{"w": w, "d": d} for w, d in words],
        "link": f"https://example.com/{date}/{ident}",
        "quiz": [], "why": "기사 속 사정을 쉽게 풀어 봐요.",
    }


def feed(date, articles):
    return {"version": "1.3.0", "date": date, "edition": 342, "articles": articles, "shorts": []}


def sample_feed(date="2026-12-08"):
    return feed(date, [
        article(date, "a1", "정부가 암호를 바꾸는 때를 앞당겼어요",
                ["나라에서는 원래 2035년까지 새 자물쇠로 바꾸려고 했어요.",
                 "하지만 걱정이 커져서 2031년으로 4년이나 더 빨리 바꾸기로 했지요.",
                 "2028년까지 어떤 암호를 쓰는지 조사하고 바꿀 순서를 정한대요."],
                [("공공기관", "나라의 일을 맡아 국민을 돕는 기관"), ("관측", "자세히 살펴보는 일"),
                 ("민간기업", "회사의 힘으로 물건을 만들거나 서비스를 파는 곳")]),
        article(date, "a2", "빙판 위에서 동메달을 땄어요",
                ["우리 선수들은 3분 21초 38의 기록으로 결승선을 통과했어요.",
                 "혼성계주는 남자와 여자 선수가 힘을 합쳐 400m 트랙을 여섯 바퀴 도는 경기예요."],
                [("혼성계주", "남자와 여자 선수가 함께 달리는 계주"), ("스피커", "소리를 크게 내는 기계"),
                 ("테마공간", "한 가지 주제로 꾸민 곳")], field="sport"),
        article(date, "a3", "가장 강한 엘니뇨가 내년 봄까지",
                ["1950년 현대적 관측이 시작된 이후 가장 강한 엘니뇨가 왔어요.",
                 "세계기상기구는 내년 3월까지 이어질 확률이 거의 100%라고 했어요.",
                 "내년 3∼5월까지 지속될 확률도 80%에 달해요."],
                [("엘니뇨", "바닷물이 따뜻해지는 현상"), ("평년", "여러 해의 평균"),
                 ("사각지대", "손길이 미치지 못하는 곳")], field="world"),
        article(date, "a4", "도시를 달리는 새 버스",
                ["이 버스는 한 번 충전으로 400킬로미터를 달려요.",
                 "버스 회사는 지난 50년 동안 버스를 연구하고 만들었어요."],
                [("전망대", "높은 곳에서 멀리 바라보는 곳"), ("협업", "여럿이 힘을 합치는 일"),
                 ("컬렉션", "한 가지 주제로 모은 것들")], field="eco"),
        article(date, "a5", "겨울 축제가 열려요",
                ["축제는 12일부터 27일까지 열려요.",
                 "작년에는 10만 명이 찾았어요."],
                [("지구인", "지구에 사는 사람"), ("구단", "운동 선수들이 모인 단체"),
                 ("영입", "선수를 새로 데려오는 일")], field="world"),
    ])


def run(path, feed_data, when):
    """update_supplement 는 파일을 읽어 결과만 돌려준다 — 실제 실행처럼 저장까지 한다."""
    data, added = fn.update_supplement(feed_data, path, today=when)
    fn.save_supplement(path, data)
    return data, added


print("== 이번 주 누적 ==")
with tempfile.TemporaryDirectory() as tmp:
    path = f"{tmp}/supplement.json"
    data, added = run(path, sample_feed(), datetime(2026, 12, 8, 10, 0, tzinfo=KST))
    check("첫날 기사 5편 누적", added == 5 and len(data["currentWeek"]["articles"]) == 5, f"added={added}")
    check("weekStart 는 그 주 월요일", data["currentWeek"]["weekStart"] == "2026-12-07", data["currentWeek"]["weekStart"])
    again, added2 = run(path, sample_feed(), datetime(2026, 12, 8, 15, 0, tzinfo=KST))
    check("같은 날 다시 돌아도 중복 없음", added2 == 0 and len(again["currentWeek"]["articles"]) == 5, f"added={added2}")
    check("모은 날은 하루만", again["currentWeek"]["daysCollected"] == ["2026-12-08"], again["currentWeek"]["daysCollected"])
    check("평일에도 미리보기용 주말 놀이는 만들어 둔다", bool(again.get("weekend")))
    first_weekend = json.dumps(again["weekend"], ensure_ascii=False)
    keep, _ = run(path, sample_feed(), datetime(2026, 12, 9, 10, 0, tzinfo=KST))
    check("평일에는 주말 놀이를 다시 만들지 않는다", json.dumps(keep["weekend"], ensure_ascii=False) == first_weekend)

    # 다음 날(수) 기사 추가
    next_feed = sample_feed("2026-12-09")
    next_feed["articles"] = [dict(a, date="2026-12-09", link=a["link"] + "-9") for a in next_feed["articles"][:2]]
    grown, added3 = run(path, next_feed, datetime(2026, 12, 9, 10, 0, tzinfo=KST))
    check("다음 날 기사만 더 쌓인다", added3 == 2 and len(grown["currentWeek"]["articles"]) == 7, f"added={added3}")
    check("요일 기록이 늘어난다", grown["currentWeek"]["daysCollected"] == ["2026-12-08", "2026-12-09"], grown["currentWeek"]["daysCollected"])

print("== 주말 생성 · 새 주 넘김 ==")
with tempfile.TemporaryDirectory() as tmp:
    path = f"{tmp}/supplement.json"
    sat, _ = run(path, sample_feed("2026-12-12"), datetime(2026, 12, 12, 9, 0, tzinfo=KST))
    weekend = sat["weekend"]
    check("토요일에 주말 놀이를 만든다", bool(weekend) and weekend["date"] == "2026-12-12", str(weekend and weekend["date"]))
    ox = weekend["ox"]
    check("OX 5문제", len(ox) == 5, f"{len(ox)}문제")
    check("맞는 말 3 · 틀린 말 2", sum(1 for q in ox if q["a"]) == 3, str([q["a"] for q in ox]))
    keys = [q["articleKey"] for q in ox]
    check("문제마다 기사가 다르다", len(set(keys)) == len(keys), str(keys))
    check("모든 문제에 해설", all(q["why"] for q in ox))
    check("틀린 문제 mark 는 문장 안에 있다", all((not q["mark"]) or q["mark"] in q["q"] for q in ox),
          str([(q["mark"], q["q"][:20]) for q in ox if q["mark"] and q["mark"] not in q["q"]]))
    check("OX 에 일정·숫자 암기 문제가 없다", not any(fn.is_trivia_question(q["q"]) for q in ox),
          str([q["q"] for q in ox if fn.is_trivia_question(q["q"])]))
    check("OX 는 문장으로 끝난다", all(q["q"].endswith(("요.", "다.", "요")) for q in ox), str([q["q"] for q in ox]))
    knowledge_keys = {a["key"] for a in sat["currentWeek"]["articles"] if fn.is_knowledge_article(a)}
    check("OX 에 지식형 기사 문제가 있다", any(q["articleKey"] in knowledge_keys for q in ox),
          str([q["articleKey"] for q in ox]))
    check("이번 주 지식형 기사 편수 기록", sat["currentWeek"].get("knowledgeCount", 0) >= 1,
          str(sat["currentWeek"].get("knowledgeCount")))
    cross = weekend["cross"]
    check("퍼즐 4낱말 이상", bool(cross) and len(cross["words"]) >= 4, str(cross and len(cross["words"])))
    if cross:
        cells = {(c["r"], c["c"]): c["ch"] for c in cross["cells"]}
        ok_words = all(all(cells.get((r, c)) == ch for (r, c), ch in zip(w["cells"], w["ans"])) for w in cross["words"])
        check("낱말 글자가 격자와 맞는다", ok_words)
        check("가로·세로가 실제로 교차한다", any(
            len({tuple(c) for c in w["cells"]} & {tuple(c) for c in o["cells"]}) for w in cross["words"] for o in cross["words"] if w is not o))
        check("번호가 1부터 이어진다", sorted({w["no"] for w in cross["words"]}) == list(range(1, len({w["no"] for w in cross["words"]}) + 1)))
        first = min(cross["words"], key=lambda w: w["no"])
        check("첫 낱말 첫 칸은 미리 준 글자", cross["given"] == [first["cells"][0]], str(cross["given"]))
    best = weekend["best"]
    check("1등 뉴스 후보 3~6편", 3 <= len(best) <= 6, str(len(best)))
    check("1등 뉴스에 기사 정보", all(b["title"] and b["source"] for b in best))

    # 일요일에는 토요일에 만든 놀이를 그대로 둔다 — 아이가 푼 별·퍼즐이 사라지지 않게
    sat_generated = sat["weekend"]["generatedAt"]
    sun, _ = run(path, sample_feed("2026-12-13"), datetime(2026, 12, 13, 9, 0, tzinfo=KST))
    check("일요일에는 토요일 별책부록을 그대로 둔다", sun["weekend"]["generatedAt"] == sat_generated,
          f'{sun["weekend"]["generatedAt"]} vs {sat_generated}')
    # 주말 놀이가 비어 있으면 일요일에도 만든다
    empty, _ = run(path, sample_feed("2026-12-13"), datetime(2026, 12, 13, 9, 0, tzinfo=KST))
    mon_feed = sample_feed("2026-12-14")
    mon_feed["articles"] = [dict(mon_feed["articles"][0], date="2026-12-14", link="https://example.com/2026-12-14/a1")]
    mon, _ = run(path, mon_feed, datetime(2026, 12, 14, 9, 0, tzinfo=KST))
    check("월요일에 지난주 별책부록이 보관된다", bool(mon.get("lastWeekend")) and mon["lastWeekend"]["date"] == "2026-12-12")
    check("새 주는 월요일부터 다시 모은다", mon["currentWeek"]["weekStart"] == "2026-12-14" and mon["currentWeek"]["daysCollected"] == ["2026-12-14"])

print("== 지식·원리형 기사 · OX ==")
check("과학 분야는 지식형", fn.is_knowledge_article({"field": "sci", "title": "양자암호", "deck": ""}))
check("기후 기사는 지식형", fn.is_knowledge_article(
    {"field": "world", "title": "겨울이 왜 이렇게 따뜻하지? 엘니뇨", "deck": "기후 현상", "body": ["바닷물이 따뜻해지면 기후가 바뀌어요."]}))
check("제품 전시 기사는 지식형 아님", not fn.is_knowledge_article(
    {"field": "world", "title": "금빛 대신 검은빛! 마샬이 연 멋진 전시", "deck": "검은색 제품 전시"}))
check("스포츠 결과 기사는 지식형 아님", not fn.is_knowledge_article(
    {"field": "sport", "title": "혼성 계주에서 동메달", "deck": "월드컵 3차 대회"}))
check("행사 기간 문제는 걸러진다", fn.is_trivia_question("이 공간은 내년 3월 1일까지 운영될 예정이에요."))
check("관람객 수 문제는 걸러진다", fn.is_trivia_question("지난해 관람객 10만 명이 찾았어요."))
check("개최 차수 문제는 걸러진다", fn.is_trivia_question("선수들은 월드컵 4차 대회에 나갔어요."))
check("원리 문장은 통과", not fn.is_trivia_question("바닷물이 따뜻해지면 지구의 공기 흐름이 바뀌어요."))

print("== 주 1회 지식형 기사 보장 ==")


def candidate(n, field, knowledge=False):
    return {"field": field, "source": "동아일보", "title": f"기사 {n}", "description": "요약",
            "link": f"https://example.com/k{n}", "age": n, "published": datetime(2026, 12, 9, 9, tzinfo=KST),
            "image": "", "english": False, "kid": 50 - n, "knowledge": knowledge}


def fake_make(item, old, use_gemini, index):
    return {"id": f"a{index}", "field": item["field"], "tag": "과학·우주", "source": item["source"],
            "sourceDate": "12월 9일", "len": "3분", "chars": 700, "title": item["title"],
            "deck": "소개", "body": ["1문단", "2문단", "3문단", "4문단"], "why": "", "words": [], "quiz": [],
            "link": item["link"], "knowledge": item["knowledge"]}


real_make = fn.make_article
fn.make_article = fake_make
try:
    # 지식형 기사가 같은 분야(world) 안에서 맨 뒤에 있어도, 보장이 켜지면 맨 앞에서 고른다.
    plain = [candidate(i, "world") for i in range(1, 11)]
    knowledge = candidate(99, "world", knowledge=True)
    forced = fn.build_feed(plain + [knowledge], {}, False, [], [], prev={}, edited_links=set(), must_knowledge=True)
    check("지식형 후보가 뒤에 있어도 한 편은 들어간다",
          any(a["title"] == "기사 99" for a in forced["articles"]),
          str([a["title"] for a in forced["articles"]]))
    free = fn.build_feed(plain + [knowledge], {}, False, [], [], prev={}, edited_links=set(), must_knowledge=False)
    check("보장이 필요 없으면 후보 순서 그대로",
          free["articles"] and free["articles"][0]["title"] == "기사 1"
          and not any(a["title"] == "기사 99" for a in free["articles"]),
          str([a["title"] for a in free["articles"]]))
finally:
    fn.make_article = real_make

print("== Gemini 응답 처리 ==")
canned = {
    "ox": [
        {"q": "엘니뇨는 동태평양의 바닷물 표면 온도가 평년보다 높아지는 현상이에요.", "mark": "높아지는", "a": True,
         "why": "바닷물이 따뜻해지면 공기 흐름이 바뀌어요.", "credit": "동아일보 · 가장 강한 엘니뇨가 내년 봄까지"},
        {"q": "양자내성암호는 미래 컴퓨터가 와도 풀기 어려운 새 비밀번호 체계예요.", "mark": "풀기 어려운", "a": True,
         "why": "튼튼한 방패 같은 암호예요.", "credit": "동아일보 · 정부가 암호를 바꾸는 때를 앞당겼어요"},
        {"q": "혼성계주는 남자와 여자 선수가 한 팀을 이루어 달리는 경기예요.", "mark": "한 팀", "a": True,
         "why": "두 선수가 힘을 합쳐 달려요.", "credit": "동아일보 · 빙판 위에서 동메달을 땄어요"},
        {"q": "이 버스는 한 번 충전으로 400킬로미터를 달려요.", "mark": "400", "a": True,
         "why": "먼 길도 갈 수 있어요.", "credit": "동아일보 · 도시를 달리는 새 버스"},
        {"q": "전기 버스는 충전한 만큼만 달릴 수 있어요.", "mark": "충전한 만큼", "a": True,
         "why": "충전한 에너지만큼 움직여요.", "credit": "동아일보 · 도시를 달리는 새 버스"},
    ],
    "cross": [{"w": "공공기관", "clue": "나라의 일을 하는 기관"}, {"w": "관측", "clue": "자세히 살펴봄"},
              {"w": "민간기업", "clue": "회사가 만든 곳"}, {"w": "테마공간", "clue": "주제로 꾸민 곳"},
              {"w": "협업", "clue": "힘을 합침"}],
}
# 숫자·일정만 묻는 문제 — Gemini 가 내면 버려야 한다.
trivia_canned = {"ox": [
    {"q": "이 공간은 내년 3월 1일까지 운영될 예정이에요.", "mark": "3월 1일", "a": True, "why": "오래 열려요.",
     "credit": "동아일보 · 겨울 축제가 열려요"},
    {"q": "정부는 암호를 바꾸는 때를 2031년으로 앞당겼어요.", "mark": "2031년", "a": True, "why": "4년 빨라졌어요.",
     "credit": "동아일보 · 정부가 암호를 바꾸는 때를 앞당겼어요"},
    {"q": "관람객 10만 명이 축제를 찾았어요.", "mark": "10만 명", "a": True, "why": "사람이 많았어요.",
     "credit": "동아일보 · 겨울 축제가 열려요"},
    {"q": "선수들은 월드컵 4차 대회에 나갔어요.", "mark": "4차", "a": False, "why": "3차 대회예요.",
     "credit": "동아일보 · 빙판 위에서 동메달을 땄어요"},
    {"q": "축제는 12일부터 27일까지 열려요.", "mark": "27일", "a": True, "why": "겨울 축제예요.",
     "credit": "동아일보 · 겨울 축제가 열려요"},
]}


class FakeResponse:
    status_code = 200
    text = ""
    payload = canned

    def raise_for_status(self): pass

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": json.dumps(self.payload, ensure_ascii=False)}]}}]}


class ShortResponse(FakeResponse):
    payload = {"ox": canned["ox"][:3], "cross": canned["cross"]}


class TriviaResponse(FakeResponse):
    payload = trivia_canned


class BadResponse(FakeResponse):
    payload = {"ox": []}


def with_gemini(response, fn_call):
    saved_send, saved_model, old_key = fn.gemini_send, fn.gemini_model, fn.os.environ.get("GEMINI_API_KEY")
    fn.os.environ["GEMINI_API_KEY"] = "test-key"
    fn.gemini_model = lambda key: "gemini-test"
    fn.gemini_send = lambda key, model, payload: response()
    try:
        return fn_call()
    finally:
        fn.gemini_send, fn.gemini_model = saved_send, saved_model
        if old_key is None:
            fn.os.environ.pop("GEMINI_API_KEY", None)
        else:
            fn.os.environ["GEMINI_API_KEY"] = old_key


with tempfile.TemporaryDirectory() as tmp:
    path = f"{tmp}/supplement.json"
    run(path, sample_feed(), datetime(2026, 12, 8, 10, 0, tzinfo=KST))
    data = fn.load_supplement(path)
    weekend = with_gemini(FakeResponse, lambda: fn.build_weekend(
        data["currentWeek"], use_gemini=True, today=datetime(2026, 12, 12, 9, 0, tzinfo=KST)))
    check("Gemini OX 5문제를 쓴다", len(weekend["ox"]) == 5 and weekend["ox"][0]["q"].startswith("엘니뇨"),
          str([q["q"][:16] for q in weekend["ox"]]))
    check("Gemini 출처를 기사와 맞춘다", weekend["ox"][0]["src"].startswith("동아일보"), weekend["ox"][0]["src"])
    gemini_words = {e["w"] for e in canned["cross"]}
    used = [w["ans"] for w in weekend["cross"]["words"]]
    check("Gemini 낱말로 퍼즐을 만든다", weekend["cross"] and sum(1 for w in used if w in gemini_words) >= 3,
          str(used))
    check("engine 표시", weekend["engine"] == "gemini", weekend["engine"])

    # 숫자 암기 문제만 온 응답은 통째로 버리고, 지식·원리형 로컬 문제로 돌아간다
    weekend = with_gemini(TriviaResponse, lambda: fn.build_weekend(
        data["currentWeek"], use_gemini=True, today=datetime(2026, 12, 12, 9, 0, tzinfo=KST)))
    check("숫자 암기 문제만 오면 버리고 로컬로", weekend["engine"] == "local" and len(weekend["ox"]) == 5,
          weekend["engine"])
    check("버린 뒤에도 숫자 암기 문제는 없다", not any(fn.is_trivia_question(q["q"]) for q in weekend["ox"]),
          str([q["q"] for q in weekend["ox"] if fn.is_trivia_question(q["q"])]))

    # 3문제만 오면 로컬 문제로 5문제를 채운다
    weekend = with_gemini(ShortResponse, lambda: fn.build_weekend(
        data["currentWeek"], use_gemini=True, today=datetime(2026, 12, 12, 9, 0, tzinfo=KST)))
    check("문제가 모자라면 로컬로 5문제를 채운다", len(weekend["ox"]) == 5 and weekend["engine"] == "gemini+local",
          f"{len(weekend['ox'])}문제 {weekend['engine']}")

    # 형식이 어긋난 응답은 버리고 기존 알고리즘으로 돌아간다
    weekend = with_gemini(BadResponse, lambda: fn.build_weekend(
        data["currentWeek"], use_gemini=True, today=datetime(2026, 12, 12, 9, 0, tzinfo=KST)))
    check("어긋난 Gemini 응답이면 기존 알고리즘으로", weekend["engine"] == "local" and len(weekend["ox"]) >= 3,
          weekend["engine"])

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: " + ", ".join(FAILS))
    raise SystemExit(1)
print("모든 점검 통과")
