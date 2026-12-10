#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_news.py PROMPT 포맷팅 회귀 테스트 (네트워크·API 키 없음).

  python3 scripts/test_prompt_format.py

- GEMINI_API_KEY 가 있어도 없어도 PROMPT.format(=build_prompt) 이 KeyError 없이 통과하는지
- JSON 예시의 중괄호가 이스케이프되어 결과 프롬프트에는 홑중괄호로 되살아나는지
- 기사 제목·요약·출처가 제자리에 들어가는지
를 확인한다. 예전 버그: PROMPT 안의 {"title":...} 를 format 이 필드명으로 읽어
KeyError: '"title"' 로 죽었다.
"""
import importlib.util
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

FAILS = []
ARTICLE = {
    "title": "화성에서 물 흔적 또 발견",
    "description": '요약문 "따옴표" 와 {중괄호} 가 섞인 설명',
    "source": "NASA",
}


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def run(label):
    print(f"== {label} ==")
    try:
        prompt = fn.build_prompt(ARTICLE)
    except Exception as exc:  # noqa: BLE001
        check("build_prompt 예외 없음", False, f"{type(exc).__name__}: {exc}")
        return
    check("build_prompt 예외 없음", True)
    check("제목 치환", '제목: 화성에서 물 흔적 또 발견' in prompt)
    check("요약 치환(따옴표·중괄호 그대로)", '요약: 요약문 "따옴표" 와 {중괄호} 가 섞인 설명' in prompt)
    check("출처 치환", '출처: NASA' in prompt)
    check("JSON 예시가 홑중괄호로 복원", '{"title":"...", "deck":"한 줄 소개"' in prompt)
    check("words 예시 복원", '[{"w":"낱말","d":"뜻"}' in prompt)
    check("quiz 예시 복원", '{"kind":"content","q":"...","opts":["...","...","..."],"ans":0}' in prompt)
    check("이중 중괄호가 남지 않음", "{{" not in prompt and "}}" not in prompt)
    check("템플릿 자리표시자 미노출", "{title}" not in prompt and "{description}" not in prompt
          and "{source}" not in prompt and "{voice}" not in prompt and "{style}" not in prompt)


print("== 404 응답의 대체 모델 힌트 ==")
ERR = ('{"error": {"code": 404, "message": "This model models/gemini-2.5-flash is no longer '
       'available to new users. Please update your code to use models/gemini-3.5-flash-lite for '
       'the latest features and improvements."}}')
check("힌트 모델 추출", fn.gemini_hint(ERR, "gemini-2.5-flash") == "gemini-3.5-flash-lite",
      str(fn.gemini_hint(ERR, "gemini-2.5-flash")))
check("자기 자신은 힌트로 쓰지 않음", fn.gemini_hint("models/gemini-2.5-flash is gone", "gemini-2.5-flash") is None)
check("힌트 없는 응답", fn.gemini_hint("some other error", "gemini-2.5-flash") is None)

before = os.environ.pop("GEMINI_API_KEY", None)
run("GEMINI_API_KEY 없음")
check("키 없으면 gemini_editorial 은 네트워크 없이 None", fn.gemini_editorial(ARTICLE) is None)

# --- 출처별 문체 지침 -----------------------------------------------------
print("== 출처별 프롬프트 ==")
DONGA = dict(ARTICLE, source="어린이동아")
donga_prompt = fn.build_prompt(DONGA)
default_prompt = fn.build_prompt(ARTICLE)
check("어린이동아 — 원문 흐름·표현 보존 지침", "문장 흐름·핵심 표현을 그대로 살려 다듬는다" in donga_prompt)
check("어린이동아 — 군더더기(기자 이름·캡션) 정리 지침", "기자 이름·사진 설명(캡션)" in donga_prompt)
check("어린이동아 — 4문단 650~800자 규격", "4문단으로 정리하고, 공백을 포함해 650~800자" in donga_prompt)
check("분량 규칙 — 두 프롬프트 모두 650~800자·문단 150~190자",
      all("650~800자" in p and "150~190자" in p and "단신처럼 짧게 줄이지 않는다" in p
          for p in (donga_prompt, default_prompt)))
check("어린이동아 — 낱말 3개·퀴즈 2개 규격", "어려운 낱말 3개" in donga_prompt and "quiz 는 2문제" in donga_prompt)
check("어린이동아 — 쉬운 말로 고쳐 쓰는 지침은 빠짐", "초등 2~3학년이 읽을 수 있게 다시 쓰되" not in donga_prompt)
check("다른 매체 — 기존 초2~3 쉽게 쓰기 유지", "초등 2~3학년이 읽을 수 있게 다시 쓰되" in default_prompt)
check("다른 매체 — 어린이동아 지침 없음", "원문의 문체·문장 흐름" not in default_prompt)
check("두 프롬프트 모두 치환 잔여물 없음",
      all("{style}" not in p and "{{" not in p for p in (donga_prompt, default_prompt)))

# --- 고유명사(뜻풀이 번역 금지) 규칙 --------------------------------------
print("== 고유명사 규칙 ==")
check("기사 프롬프트 — 고유명사 뜻풀이 번역 금지",
      "고유명사는 절대 뜻을 풀어 번역하지 않는다" in default_prompt)
check("기사 프롬프트 — Curiosity/'호기심이' 예시",
      "큐리오시티" in default_prompt and "호기심이" in default_prompt)
check("다른 매체 — 고유명사는 쉬운 말로 바꾸지 않음",
      "고유명사는 쉬운 말로 바꾸지 않는다" in default_prompt)
check("어린이동아 — 고유명사 원문 표기 유지",
      "고유명사(우주선·탐사 로봇·인물·지명·기관·대회 이름)는 원문의 한국어 표기를 그대로" in donga_prompt)
check("별책부록 — 고유명사 외래어 표기 유지",
      "고유명사는 기사에 나온 한국어 외래어 표기 그대로" in fn.SUPP_PROMPT)

os.environ["GEMINI_API_KEY"] = "dummy-key-for-format-only"
run("GEMINI_API_KEY 있음(포맷만 확인, 호출 안 함)")
if before is not None:
    os.environ["GEMINI_API_KEY"] = before
else:
    os.environ.pop("GEMINI_API_KEY", None)

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
