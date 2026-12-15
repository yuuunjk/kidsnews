#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gemini 503·과부하 때 모델을 바꿔 다시 시도하는지 점검 (네트워크·API 키 없음).

  python3 scripts/test_gemini_fallback.py

2026-12-11 345호: `gemini-3.5-flash-lite` 가 503 으로 41번 막히자 문체·오타 다듬기 없이
'그대로 싣기'로 밀려 스포츠 2편만 실렸다. 그래서(r22)
  · /models 목록에서 쓸 수 있는 모델을 순서대로 들고 있고
  · 503 이면 기다리지 않고 다음 모델로 바로 옮겨 다시 부탁하며
  · 옮겨 간 모델이 되면 그 모델로 오늘 남은 기사도 이어서 쓴다.
이 동작을 가짜 응답으로 확인한다(진짜 API 는 부르지 않는다).
"""
import importlib.util
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("fetch_news", ROOT / "scripts" / "fetch_news.py")
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

FAILS = []
KEY = "test-key"


def check(name, condition, detail=""):
    ok = bool(condition)
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


class Response:
    """requests.Response 흉내 — 상태 코드·본문만 있으면 된다."""

    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text if text else json.dumps(payload or {})

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"{self.status_code} {self.text[:80]}")

    def json(self):
        return self._payload if self._payload is not None else {}


def models_response(names):
    return Response(200, {"models": [
        {"name": f"models/{name}", "supportedGenerationMethods": ["generateContent"]} for name in names]})


def reset(models=("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash")):
    """캐시·대기 시간을 테스트용으로 비운다 — 실제로 기다리지 않게."""
    fn.GEMINI_MODEL_CACHE.clear()
    fn.GEMINI_MODEL_LIST_CACHE.clear()
    fn.GEMINI_FAILS[0] = 0
    fn.GEMINI_LAST_CALL[0] = 0.0
    fn.GEMINI_MIN_INTERVAL = 0
    fn.GEMINI_RETRY_WAITS = ()
    fn.GEMINI_MAX_SWITCHES = 2
    if models is not None:
        fn.requests.get = lambda *a, **k: models_response(models)
        fn.GEMINI_MODEL_LIST_CACHE[KEY] = list(models)


real_get, real_post = fn.requests.get, fn.requests.post
saved_key = os.environ.get("GEMINI_API_KEY")

try:
    # --- 1) 쓸 수 있는 모델 목록·순서 -------------------------------------------
    print("== 모델 목록 ==")
    reset(models=None)
    fn.requests.get = lambda *a, **k: models_response([
        "gemini-2.5-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.5-pro", "embed-only"])
    got = fn.gemini_model_list(KEY)
    check("미리 정한 순서를 먼저 쓴다", got[:2] == ["gemini-3.5-flash-lite", "gemini-3.5-flash"], str(got))
    check("목록에 없는 나머지 gemini 도 뒤에 붙는다", "gemini-2.5-flash" in got and "gemini-3.5-pro" in got, str(got))
    check("generateContent 가 안 되는 모델은 뺀다", "embed-only" not in got, str(got))
    check("첫 모델이 기본 모델", fn.gemini_model(KEY) == "gemini-3.5-flash-lite", fn.gemini_model(KEY))

    reset(models=None)
    fn.GEMINI_MODEL_LIST_CACHE.clear()
    fn.GEMINI_MODEL_CACHE.clear()

    def boom(*a, **k):
        raise RuntimeError("network down")

    fn.requests.get = boom
    got = fn.gemini_model_list(KEY)
    check("모델 목록을 못 받아도 미리 정한 순서로 돈다",
          got == list(fn.GEMINI_MODEL_PREFERENCE), str(got[:3]))
    check("목록 확인이 실패해도 기본 모델이 있다", fn.gemini_model(KEY) == fn.GEMINI_MODEL_PREFERENCE[0])

    check("이미 써 본 모델은 건너뛴다",
          fn.gemini_next_model(KEY, ["gemini-3.5-flash-lite"]) == "gemini-3.5-flash",
          str(fn.gemini_next_model(KEY, ["gemini-3.5-flash-lite"])))
    check("다 써 버리면 다음 모델 없음", fn.gemini_next_model(KEY, fn.gemini_model_list(KEY)) is None)

    # --- 2) 503 이면 기다리지 않고 다음 모델로 --------------------------------
    print("== 503 모델 우회 ==")
    reset()
    calls = []

    def post_503_then_ok(url, params=None, json=None, timeout=None):
        model = url.split("/models/")[1].split(":")[0]
        calls.append(model)
        if model == "gemini-3.5-flash-lite":
            return Response(503, {"error": {"code": 503, "status": "UNAVAILABLE"}})
        return Response(200, {"candidates": [{"content": {"parts": [{"text": "{}"}]}}]})

    fn.requests.post = post_503_then_ok
    response = fn.gemini_send(KEY, "gemini-3.5-flash-lite", {"contents": []})
    check("503 이면 다음 모델로 다시 부탁", calls == ["gemini-3.5-flash-lite", "gemini-3.5-flash"], str(calls))
    check("두 번째 모델 응답을 돌려줌", response.status_code == 200, str(response.status_code))
    check("성공한 모델을 기억해 오늘 남은 기사도 그 모델로", fn.GEMINI_MODEL_CACHE.get(KEY) == "gemini-3.5-flash",
          str(fn.GEMINI_MODEL_CACHE.get(KEY)))

    # --- 3) 모든 모델이 503 이면 그만큼만 시도하고 끝냄 ------------------------
    print("== 모든 모델 503 ==")
    reset()
    calls = []
    fn.requests.post = lambda url, params=None, json=None, timeout=None: (
        calls.append(url.split("/models/")[1].split(":")[0]) or Response(503, {"error": "UNAVAILABLE"}))
    response = fn.gemini_send(KEY, "gemini-3.5-flash-lite", {"contents": []})
    check("1 + 우회 2회까지만 시도", len(calls) == 3, str(calls))
    check("같은 모델을 두 번 붙들지 않음", len(set(calls)) == 3, str(calls))
    check("끝까지 막히면 503 을 그대로 돌려줌", response.status_code == 503, str(response.status_code))

    # --- 4) 429(한도)도 기다린 뒤 다른 모델로 ---------------------------------
    print("== 429 모델 우회 ==")
    reset()
    calls = []

    def post_429_then_ok(url, params=None, json=None, timeout=None):
        model = url.split("/models/")[1].split(":")[0]
        calls.append(model)
        if model == "gemini-3.5-flash-lite":
            return Response(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}})
        return Response(200, {"candidates": []})

    fn.requests.post = post_429_then_ok
    response = fn.gemini_send(KEY, "gemini-3.5-flash-lite", {"contents": []})
    check("429 가 풀리지 않으면 다음 모델로", calls == ["gemini-3.5-flash-lite", "gemini-3.5-flash"], str(calls))
    check("그 응답을 살림", response.status_code == 200, str(response.status_code))

    # --- 5) 단신이 '그대로 싣기'로 밀리지 않는지 ------------------------------
    print("== 단신 문체 다듬기(503 우회) ==")
    reset()
    os.environ["GEMINI_API_KEY"] = KEY
    short_json = json.dumps({"title": "작은 새가 우주센터 습지에 돌아왔어요",
                             "lines": ["겨울이 되자 백로가 습지로 날아왔어요.",
                                       "이곳에는 새 330종이 살고 있어요."]}, ensure_ascii=False)
    calls = []

    def post_short(url, params=None, json=None, timeout=None):
        model = url.split("/models/")[1].split(":")[0]
        calls.append(model)
        if model == "gemini-3.5-flash-lite":
            return Response(503, {"error": "UNAVAILABLE"})
        return Response(200, {"candidates": [{"content": {"parts": [{"text": short_json}]}}]})

    fn.requests.post = post_short
    item = {"source": "NASA", "title": "Great Egret at NASA Kennedy",
            "description": "A great egret took flight at Merritt Island National Wildlife Refuge in Florida.",
            "link": "https://www.nasa.gov/image-article/great-egret-at-nasa-kennedy/", "english": True}
    made = fn.gemini_short(item)
    check("503 이어도 다른 모델이 써 준 단신을 씀", made is not None, str(made))
    check("제목·두 줄이 들어 있음",
          bool(made) and made["title"] and len(made["lines"]) == 2, str(made))
    check("모델을 바꿔서 받아 옴", calls == ["gemini-3.5-flash-lite", "gemini-3.5-flash"], str(calls))
    check("실패로 세지 않음", fn.GEMINI_FAILS[0] == 0, str(fn.GEMINI_FAILS[0]))
finally:
    fn.requests.get, fn.requests.post = real_get, real_post
    if saved_key is None:
        os.environ.pop("GEMINI_API_KEY", None)
    else:
        os.environ["GEMINI_API_KEY"] = saved_key

print()
if FAILS:
    print(f"실패 {len(FAILS)}건: {FAILS}")
    sys.exit(1)
print("전체 통과")
