#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI·번역체 문체 검사 회귀 테스트 (네트워크·API 키 없음).

  python3 scripts/test_ai_style.py

12-11 사용자 지적: "기사문 ai번역 및 4문단 내외 기사 수정할 때 너무 ai문체인 경우가 있어. 신문이 잘 안 읽혀"
- 프롬프트에 금지 문체(구연체·마무리 되묻기·교훈·미사여구·번역투)가 이름 붙어 들어 있는지
- ai_style_report() 가 AI 문체 본문을 잡아내고, 담백한 본문은 통과시키는지
- 걸린 본문이 오면 gemini_editorial() 이 한 번 더 다듬기를 부탁하고 두 번째 답을 쓰는지
  (gemini_send 를 가짜로 바꿔 호출 횟수·지시문을 본다)
"""
import importlib.util
import json
import os
import pathlib
import sys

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


# --- 1) 프롬프트에 금지 문체가 이름 붙어 있는지 --------------------------------
print("== 프롬프트 문체 지침 ==")
NASA = {"title": "Milky Way over the desert", "description": "A photo of the galaxy.", "source": "NASA"}
DONGA = {"title": "겨울 방학에 무엇을 할까", "description": "겨울 방학 계획을 세우는 아이들 이야기.", "source": "어린이동아"}
nasa_prompt = fn.build_prompt(NASA)
donga_prompt = fn.build_prompt(DONGA)
for label, prompt in (("성인 매체", nasa_prompt), ("어린이동아", donga_prompt)):
    check(f"{label} — 구연체 금지", "동화 구연체" in prompt and "~답니다" in prompt)
    check(f"{label} — 마무리 되묻기 금지", "마무리 되묻기" in prompt and "물음표를 쓰지 않는다" in prompt)
    check(f"{label} — 교훈·권유 금지", "교훈·권유" in prompt and "어떨까요" in prompt)
    check(f"{label} — 미사여구 금지", "미사여구" in prompt and "아주 특별한" in prompt)
    check(f"{label} — 번역투 금지", "번역투" in prompt and "에 의해" in prompt)
    check(f"{label} — 도입 질문 대신 사실로 시작", "첫 문단 첫 문장에서 가장 흥미로운 사실부터" in prompt)
    check(f"{label} — 40~50자 문장 규칙", "한 문장은 40~50자" in prompt)
    check(f"{label} — 담백한 '~해요'체", "끝맺음은 '~해요" in prompt)
    check(f"{label} — 템플릿 자리표시자 미노출",
          "{voice}" not in prompt and "{style}" not in prompt and "{{" not in prompt)
check("옛 지침(질문으로 시작·생각해 볼 거리로 끝)이 사라짐",
      "생각해 볼 거리로 끝낸다" not in nasa_prompt and "궁금해할 장면이나 질문으로 시작" not in nasa_prompt)
check("어린이동아 — 원문 흐름은 살린다", "문장 흐름·핵심 표현을 그대로 살려 다듬는다" in donga_prompt)
check("어린이동아 — 구연체는 '~해요'체로 고침", "구연체('~답니다', '~지요')나 마무리 되묻기가 있어도" in donga_prompt)
check("별책부록 why 도 담백체", "'~해요'체로 담백하게 쓴다" in fn.SUPP_PROMPT)

# --- 2) 검사기: AI 문체 본문은 잡고, 담백한 본문은 통과 -------------------------
print("== ai_style_report ==")
AI_SAMPLE = {
    "deck": "기억을 품은 신비로운 도서관 이야기",
    "body": [
        "어린이 기자 로잘리 바햄이 아주 특별한 책을 읽고 작가 앨리 밀링턴을 만났다고 해요.",
        "이들은 옛주인의 추억이 담긴 물건들이 모여 있는 도서관인 레퍼토리움에서 지내고 있답니다."
        " 물건마다 저마다의 소중한 기억과 사연이 스며들어 있는 신비로운 도서관이지요.",
        "작가는 이 특별한 공간을 통해 독자들이 기억의 소중함을 느끼기를 바랐던 것이랍니다.",
        "여러분도 아주 아끼는 물건이 있나요? 그 물건에는 어떤 추억이 담겨 있나요?",
    ],
    "why": "기억은 물건과 함께 남는다고 해요.",
}
PLAIN_SAMPLE = {
    "deck": "250만 년 전 코끼리 뼈에서 사람의 흔적이 나왔어요",
    "body": [
        "아프리카 에티오피아 언덕에서 250만 년 전 코끼리 뼈가 나왔어요. 과학자들이 흙을 조심히 파내 "
        "뼈 조각을 맞췄어요. 자동차 여섯 대를 쌓은 것만큼 무거운 동물이에요.",
        "뼈에는 날카로운 돌로 고기를 오린 자국이 남아 있었어요. 둥글고 무거운 돌로 두드린 자국도 있었어요. "
        "주변에서 돌 도구 수백 개가 함께 나왔어요.",
        "당시 사람은 지금보다 몸집이 작았어요. 그래서 코끼리를 나누려면 여럿이 힘을 모아야 했어요. "
        "뼈에는 악어와 하이에나 이빨 자국도 있어요.",
        "코끼리 한 마리에서 나온 고기와 골수는 여러 사람이 몇 주 동안 먹을 양이었어요. "
        "뼈는 에티오피아 국립박물관에서 맞춰 보관하고 있어요.",
    ],
    "why": "힘이 되는 음식을 먹은 덕분에 사람들이 더 멀리 이동할 수 있었어요.",
}
ai_hits, ai_weight = fn.ai_style_report(AI_SAMPLE)
plain_hits, plain_weight = fn.ai_style_report(PLAIN_SAMPLE)
print(f"  · AI 문체 본문 → {fn.ai_style_note(ai_hits)} (무게 {ai_weight})")
print(f"  · 담백한 본문 → {fn.ai_style_note(plain_hits) or '표시 없음'} (무게 {plain_weight})")
check("AI 문체 본문 — 표시를 잡음", bool(ai_hits))
check("AI 문체 본문 — 구연체 걸림", any(n == "동화 구연체" for n, _ in ai_hits))
check("AI 문체 본문 — 마무리 되묻기 걸림", any(n == "마무리 되묻기" for n, _ in ai_hits))
check("AI 문체 본문 — 미사여구 걸림", any(n == "미사여구" for n, _ in ai_hits))
check("AI 문체 본문 — 다시 쓰게 함", fn.ai_style_wanted(ai_hits, ai_weight))
check("담백한 본문 — 다시 쓰게 하지 않음", not fn.ai_style_wanted(plain_hits, plain_weight),
      fn.ai_style_note(plain_hits))
check("빈 편집본은 조용히 통과", fn.ai_style_report({}) == ([], 0))
check("지적문에 걸린 표현이 들어감", "동화 구연체" in fn.ai_style_hint(ai_hits))

# --- 3) gemini_editorial: 걸리면 한 번 더 다듬게 하는지 -------------------------
print("== 다시 다듬기 요청 ==")


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status
        self.text = json.dumps(payload, ensure_ascii=False)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._payload


def gemini_body(paragraphs):
    return {"candidates": [{"content": {"parts": [{"text": json.dumps(
        {"title": "제목", "deck": "한 줄 소개", "body": paragraphs, "why": "왜 그럴까요 설명이에요.",
         "words": [{"w": "낱말", "d": "뜻"}],
         "quiz": [{"kind": "content", "q": "질문", "opts": ["가", "나", "다"], "ans": 0}]},
        ensure_ascii=False)}]}}]}


CALLS = []


def fake_send(key, model, payload):
    CALLS.append(payload["contents"][0]["parts"][0]["text"])
    if len(CALLS) == 1:
        return FakeResponse(gemini_body(AI_SAMPLE["body"]))
    return FakeResponse(gemini_body(PLAIN_SAMPLE["body"]))


before_key = os.environ.get("GEMINI_API_KEY")
os.environ["GEMINI_API_KEY"] = "dummy"
real_model, real_send = fn.gemini_model, fn.gemini_send
fn.gemini_model = lambda key: "fake-model"
fn.gemini_send = fake_send
fn.GEMINI_FAILS[0] = 0
try:
    result = fn.gemini_editorial(dict(NASA, title="테스트 기사", description="설명 " * 40))
    check("두 번 불렀음(첫 답이 AI 문체)", len(CALLS) == 2, f"호출 {len(CALLS)}회")
    check("두 번째 요청에 '고쳐 쓰기' 지적", len(CALLS) > 1 and "고쳐 쓰기" in CALLS[1])
    check("두 번째 요청에 걸린 표현 명시", len(CALLS) > 1 and "동화 구연체" in CALLS[1])
    check("두 번째 답을 씀", result is not None and result["body"] == PLAIN_SAMPLE["body"])
    CALLS.clear()

    fn.gemini_send = lambda key, model, payload: (CALLS.append(1) or
                                                  FakeResponse(gemini_body(PLAIN_SAMPLE["body"])))
    clean = fn.gemini_editorial(dict(NASA, title="테스트 기사", description="설명 " * 40))
    check("담백한 답은 한 번에 씀", len(CALLS) == 1 and clean is not None)
    CALLS.clear()

    # 다시 쓴 글이 3문단으로 돌아오면 처음 받은 편집본으로 기사를 살린다(기사가 통째로 빠지지 않게).
    answers = [gemini_body(AI_SAMPLE["body"]), gemini_body(AI_SAMPLE["body"][:3])]
    fn.gemini_send = lambda key, model, payload: (CALLS.append(1) or
                                                  FakeResponse(answers[min(len(CALLS), 2) - 1]))
    kept = fn.gemini_editorial(dict(NASA, title="테스트 기사", description="설명 " * 40))
    check("다시 쓴 글이 어긋나면 처음 편집본 유지", kept is not None and kept["body"] == AI_SAMPLE["body"])
    CALLS.clear()

    # 다시 쓸 때 Gemini 가 죽어도(429·503) 처음 받은 편집본을 쓴다.
    def boom(key, model, payload):
        CALLS.append(1)
        if len(CALLS) == 1:
            return FakeResponse(gemini_body(AI_SAMPLE["body"]))
        raise RuntimeError("429 rate limited")

    fn.gemini_send = boom
    saved = fn.gemini_editorial(dict(NASA, title="테스트 기사", description="설명 " * 40))
    check("다시 다듬기 실패해도 처음 편집본 유지", saved is not None and saved["body"] == AI_SAMPLE["body"])
    check("실패는 세어 둠(GEMINI_FAILS)", fn.GEMINI_FAILS[0] == 1, fn.GEMINI_FAILS[0])
finally:
    fn.gemini_model, fn.gemini_send = real_model, real_send
    if before_key is not None:
        os.environ["GEMINI_API_KEY"] = before_key
    else:
        os.environ.pop("GEMINI_API_KEY", None)

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
