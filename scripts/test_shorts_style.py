#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사진·단신(shortS) 문체·표기 회귀 테스트 (네트워크·API 키 없음 — 가짜 응답 사용).

  python3 scripts/test_shorts_style.py

12-12 사용자(아침 브리핑 제안 → "개선해"):
- 단신이 기계 번역 그대로 실려 '~입니다', '통과 방법을 사용하여',
  '용골 성운 단지(Carina Nebula Complex)' 같은 직역 투가 남았다.
- 같은 망원경이 기사에서는 '낸시 그레이스 로먼', 단신에서는 '로만'/'로마'로 갈렸다.
→ 단신도 담백한 '~해요'체로 쓰고, 고유명사 표기를 기사와 맞추는지 확인한다.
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


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


# --- 1) 단신 프롬프트 -------------------------------------------------------
print("== SHORTS_PROMPT ==")
try:
    prompt = fn.SHORTS_PROMPT.format(title="Toward the Galactic Center with Roman",
                                     description="There are 300 million stars in this image.",
                                     source="NASA")
    check("프롬프트 포맷팅 통과", True)
except Exception as exc:  # noqa: BLE001
    prompt = ""
    check("프롬프트 포맷팅 통과", False, f"{type(exc).__name__}: {exc}")
check("담백한 '~해요'체 지시", "'~해요 / ~했어요 / ~이에요'체" in prompt)
check("딱딱한 말투 금지", "'~입니다 / ~합니다 / ~습니다'는 쓰지 않는다" in prompt)
check("질문·물음표 금지", "물음표 없음" in prompt)
check("영어 괄호 금지", "괄호로 영어 이름을 달지 않는다" in prompt)
check("번역투 금지", "번역투를 쓰지 않는다" in prompt and "통과 방법" not in prompt.replace(
    "'통과 방법을 사용하여' 같은 번역투", ""))
check("고유명사 표기 지시", "낸시 그레이스 로먼" in prompt and "가이아" in prompt)
check("'로만·로마' 금지 지시", "'로만·로마·게이아'로 적지 않는다" in prompt)
check("두 줄·길이 지시", "두 줄" in prompt and "40~70자" in prompt)
check("템플릿 자리표시자 미노출", "{title}" not in prompt and "{%" not in prompt)

# --- 2) 고유명사 표기 ------------------------------------------------------
print("== 고유명사 표기 ==")
check("'로만 우주 망원경' → '로먼 우주 망원경'",
      fn.fix_short_text("로만 우주 망원경이 은하를 찍었어요.") == "로먼 우주 망원경이 은하를 찍었어요.",
      fn.fix_short_text("로만 우주 망원경이 은하를 찍었어요."))
check("'로마 우주 망원경' → '로먼 우주 망원경'",
      fn.fix_short_text("로마 우주 망원경이 은하를 찍었어요.") == "로먼 우주 망원경이 은하를 찍었어요.",
      fn.fix_short_text("로마 우주 망원경이 은하를 찍었어요."))
check("'로만과 함께' → '로먼과 함께'",
      fn.fix_short_text("로만과 함께 은하 중심을 향하여") == "로먼과 함께 은하 중심을 향하여",
      fn.fix_short_text("로만과 함께 은하 중심을 향하여"))
check("'낸시 그레이스 로마' → '낸시 그레이스 로먼'",
      "낸시 그레이스 로먼" in fn.fix_short_text("낸시 그레이스 로마 우주 망원경이 찍었어요."),
      fn.fix_short_text("낸시 그레이스 로마 우주 망원경이 찍었어요."))
check("'Gaia' → '가이아'", "가이아" in fn.fix_short_text("ESA의 Gaia 임무가 찾았어요."),
      fn.fix_short_text("ESA의 Gaia 임무가 찾았어요."))
check("'게이아' → '가이아'", "가이아" in fn.fix_short_text("게이아 탐사선이 찾았어요."))
check("도시 '로마'는 그대로",
      fn.fix_short_text("이탈리아 로마에서 행사가 열렸어요.") == "이탈리아 로마에서 행사가 열렸어요.",
      fn.fix_short_text("이탈리아 로마에서 행사가 열렸어요."))
check("'가로만' 같은 낱말 속은 건드리지 않음", "가로만" in fn.fix_short_text("길을 가로만 지나도 돼요."))

# --- 3) 괄호 영어·말투 ------------------------------------------------------
print("== 괄호 영어·말투 ==")
check("영어 괄호 제거", fn.fix_short_text("용골 성운 단지(Carina Nebula Complex)를 찍었어요.")
      == "용골 성운 단지를 찍었어요.", fn.fix_short_text("용골 성운 단지(Carina Nebula Complex)를 찍었어요."))
check("한글 괄호는 그대로",
      fn.fix_short_text("큐리오시티(호기심이라는 뜻)가 찾았어요.") == "큐리오시티(호기심이라는 뜻)가 찾았어요.",
      fn.fix_short_text("큐리오시티(호기심이라는 뜻)가 찾았어요."))
for source, want in (("이 사진에는 별이 3억 개 있습니다.", "이 사진에는 별이 3억 개 있어요."),
                     ("이것은 처음 찍은 사진 중 하나입니다.", "이것은 처음 찍은 사진 중 하나예요."),
                     ("이 사진은 우주 망원경이 촬영한 것입니다.", "이 사진은 우주 망원경이 촬영한 것이에요."),
                     ("가이아는 행성을 발견합니다.", "가이아는 행성을 발견해요."),
                     ("망원경은 우주에 배치되었습니다.", "망원경은 우주에 배치되었어요."),
                     ("빛을 비춥니다.", "빛을 비춰요."),
                     ("학교에 다닙니다.", "학교에 다녀요."),
                     ("행성을 찾아냅니다.", "행성을 찾아내요."),
                     # '만들다→만듭니다'와 '쓰다→씁니다'는 어긋나는 활용이라 건드리지 않는다(틀린 말을 만들지 않는다).
                     ("배를 만듭니다.", "배를 만듭니다."),
                     ("이야기를 씁니다.", "이야기를 씁니다.")):
    check(f"'{source[-8:]}' → 담백한 말투", fn.fix_short_text(source) == want, fn.fix_short_text(source))

# --- 4) 문체 검사 -----------------------------------------------------------
print("== short_style_report ==")
BAD_TITLE = "로마 우주 망원경으로 본 용골 성운 복합체"
BAD_LINES = ["별은 어떻게 형성되고 죽는가?",
             "NASA의 새로운 낸시 그레이스 로마 우주 망원경(Nancy Grace Roman Space Telescope)이 "
             "용골 성운 단지(Carina Nebula Complex)의 이미지를 촬영하기 위해 배치되었습니다."]
hits = fn.short_style_report(BAD_TITLE, BAD_LINES)
names = [name for name, _words in hits]
check("딱딱한 말투를 잡음", "딱딱한 말투" in names, str(hits))
check("영어 괄호를 잡음", "영어 괄호" in names, str(hits))
check("질문을 잡음", "질문·되묻기" in names, str(hits))
check("고유명사 표기 갈림을 잡음", "고유명사 표기" in names, str(hits))
check("긴 줄을 잡음", "긴 줄" in names, str(hits))
GOOD_TITLE = "로먼이 찍은 은하 중심, 별 3억 개"
GOOD_LINES = ["미국 항공우주국의 새 우주 망원경 로먼이 은하 중심을 찍었어요.",
              "사진을 크게 보면 별이 3억 개나 되고, 로먼이 처음 공개한 사진 가운데 한 장이에요."]
check("다듬은 단신은 통과", fn.short_style_report(GOOD_TITLE, GOOD_LINES) == [],
      str(fn.short_style_report(GOOD_TITLE, GOOD_LINES)))

# --- 5) build_shorts: 지난 단신을 다시 쓸 때도 표기·말투를 맞춤 --------------
print("== build_shorts (지난 단신 다듬기) ==")
old_short = {"id": "s1", "kind": "사진", "source": "NASA", "sourceDate": "12월 10일",
             "title": "로만과 함께 은하 중심을 향하여",
             "lines": ["은하계 센터에서 찍은 이 이미지의 전체 해상도 버전에는 3억 개의 별이 있습니다.",
                       "이것은 NASA의 로마 우주 망원경이 촬영한 처음 7개의 이미지 중 하나입니다."],
             "img": "https://img.test/a.jpg", "imageCredit": "사진 NASA",
             "link": "https://science.nasa.gov/image-article/apod-2026-december-10-toward-the-galactic-center-with-roman/"}
reused = fn.build_shorts([], [old_short], use_gemini=False)
check("지난 단신 1건", len(reused) == 1, str(len(reused)))
if reused:
    check("제목 '로만' → '로먼'", reused[0]["title"] == "로먼과 함께 은하 중심을 향하여",
          reused[0]["title"])
    joined = " ".join(reused[0]["lines"])
    check("'로마 우주 망원경' → '로먼 우주 망원경'", "로먼 우주 망원경" in joined, joined)
    check("'~입니다' → '~해요'체", "입니다" not in joined and "있어요" in joined, joined)


# --- 6) build_shorts: Gemini 없이 번역만 하는 날의 안전망 -------------------
print("== build_shorts (번역 폴백) ==")


def apod_item(title, desc, english=True, link="https://science.nasa.gov/image-article/apod-2026-december-9-gaia/"):
    from datetime import datetime
    return {"field": "sci", "source": "NASA", "title": title, "description": desc, "link": link,
            "age": 1.0, "published": datetime.now(fn.KST), "image": "https://img.test/apod.jpg",
            "english": english}


saved_key = os.environ.pop("GEMINI_API_KEY", None)
saved_translate = fn.translate
fn.translate = lambda text: text            # 번역은 이미 한국어라고 두고 후처리만 본다
try:
    made = fn.build_shorts(
        [apod_item("APOD: 2026 December 9 – Gaia Discovers Thousands of Potential Exoplanets",
                   "누군가 은하수를 가로질러 크리스마스 조명을 걸어 놓은 적이 있나요? "
                   "가이아 임무는 별 앞을 지나가는 행성을 찾아냅니다.")],
        [], use_gemini=False)
finally:
    fn.translate = saved_translate
    if saved_key is not None:
        os.environ["GEMINI_API_KEY"] = saved_key
check("번역 폴백 1건", len(made) == 1, str(len(made)))
if made:
    joined = " ".join(made[0]["lines"])
    check("도입 질문 줄은 다른 줄이 있으면 뺌", "조명을 걸어" not in joined, joined)
    check("폴백 줄은 담백한 말투", "찾아냅니다" not in joined, joined)


# --- 7) gemini_short: 다시 다듬기 -------------------------------------------
print("== gemini_short ==")


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status
        self.text = str(payload)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._payload


def response_with(text):
    return FakeResponse({"candidates": [{"content": {"parts": [{"text": text}]}}]})


SAMPLE_ITEM = apod_item("APOD: 2026 December 8 – Carina Nebula Complex from Roman Space Telescope",
                        "How do stars form and die? NASA's Roman Space Telescope imaged the "
                        "Carina Nebula Complex.")
BAD_JSON = ('{"title":"로마 우주 망원경으로 본 용골 성운",'
            '"lines":["별은 어떻게 형성되고 죽는가?",'
            '"이 사진은 로만 우주 망원경(Nancy Grace Roman Space Telescope)이 찍은 첫 사진입니다."]}')
GOOD_JSON = ('{"title":"로먼이 찍은 용골 성운",'
             '"lines":["로먼 우주 망원경이 별이 많이 태어나는 용골 성운을 찍었어요.",'
             '"이 사진은 로먼이 처음 공개한 사진 가운데 하나예요."]}')

calls = []
saved_send, saved_model, saved_key = fn.gemini_send, fn.gemini_model, os.environ.get("GEMINI_API_KEY")
os.environ["GEMINI_API_KEY"] = "test-key"
fn.gemini_model = lambda key: "fake-model"
fn.GEMINI_FAILS[0] = 0
try:
    fn.gemini_send = lambda key, model, payload: calls.append(payload["contents"][0]["parts"][0]["text"]) or response_with(GOOD_JSON)
    got = fn.gemini_short(SAMPLE_ITEM)
    check("Gemini 단신을 그대로 받아들임",
          got and got["title"] == "로먼이 찍은 용골 성운" and len(got["lines"]) == 2, str(got))
    check("첫 요청 한 번", len(calls) == 1, str(len(calls)))

    calls.clear()
    answers = [response_with(BAD_JSON), response_with(GOOD_JSON)]
    fn.gemini_send = lambda key, model, payload: calls.append(payload["contents"][0]["parts"][0]["text"]) or answers.pop(0)
    got = fn.gemini_short(SAMPLE_ITEM)
    check("걸린 단신은 한 번 더 다듬기를 부탁", len(calls) == 2, str(len(calls)))
    check("두 번째 지시문에 고칠 곳을 짚어 줌",
          len(calls) == 2 and "고쳐 쓰기" in calls[1] and "물음표를 쓰지 않는다" in calls[1],
          calls[1][-200:] if len(calls) == 2 else "")
    check("다듬은 두 번째 답을 씀", got and got["title"] == "로먼이 찍은 용골 성운", str(got))

    calls.clear()
    answers = [response_with(BAD_JSON), response_with(BAD_JSON)]
    fn.gemini_send = lambda key, model, payload: calls.append(1) or answers.pop(0)
    got = fn.gemini_short(SAMPLE_ITEM)
    check("두 번 다 걸려도 단신을 잃지 않음", got and got["lines"], str(got))
    check("두 번 다 걸리면 후처리로 말투를 다듬음",
          got and all("입니다" not in line for line in got["lines"]), str(got))
finally:
    fn.gemini_send, fn.gemini_model = saved_send, saved_model
    if saved_key is None:
        os.environ.pop("GEMINI_API_KEY", None)
    else:
        os.environ["GEMINI_API_KEY"] = saved_key

os.environ.pop("GEMINI_API_KEY", None)
check("키가 없으면 None(번역 폴백으로)", fn.gemini_short(SAMPLE_ITEM) is None)

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
