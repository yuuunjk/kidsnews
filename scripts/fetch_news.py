#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
오늘의 신문 — 무료 뉴스 수집기 (v1.2.0)

검증된 공개 RSS 피드에서 기사를 모아
  · 금칙어 필터 (아이에게 부적절한 사건·사고·정치·전쟁 기사 제외)
  · 분야별 상한 (과학 2 · 경제 2 · 세상 2 · 스포츠 1 · 생각 1, 하루 최대 7건)
  · 최근 96시간 안의 기사만
으로 골라 data/feed.json 을 만든다.

GEMINI_API_KEY 가 있으면 gemini-2.5-flash 로 어린이 눈높이
4문단 장문 본문(약 830~980자) · 왜 그럴까 · 낱말 풀이 · 1분 퀴즈 2문제를 만든다.
NASA image-article·APOD 같은 2~3줄 단신은 필독 기사에서 빼고 `shorts`(사진·짧은 뉴스)로 보낸다.
1면 미션 기사는 스포츠를 뺀 sci·eco·world·think 에서 고르되, 직전 feed.json 의 1면 분야와
다른 분야를 먼저 보고(그 안에서 어제 없던 새 기사 → 사진 있는 기사 순), 이틀 연속 같은 분야가 나오지 않게 한다.
키가 없으면:
  · 이미 feed.json 에 편집된 내용이 있는 기사(같은 링크)는 body·why·words·quiz 를 그대로 살리고
  · 새 기사는 피드 요약문으로 body 한두 문단만 만들고 퀴즈는 비워 둔다(앱이 안전하게 처리).

사용:
  python scripts/fetch_news.py                 # data/feed.json 갱신
  python scripts/fetch_news.py --dry-run       # 파일을 쓰지 않고 결과만 출력
"""
import argparse
import html
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import feedparser
import requests

KST = timezone(timedelta(hours=9))
UA = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")
}

# ---------------------------------------------------------------------------
# 검증된 피드 (work/kids-news-mock/research/sources.md, 2026-12-06 실측)
# ---------------------------------------------------------------------------
FEEDS = [
    ("sci",   "동아일보", "https://rss.donga.com/science.xml"),
    ("sci",   "NASA", "https://www.nasa.gov/feed/"),
    ("sci",   "Science News Explores", "https://www.snexplores.org/feed"),
    ("sci",   "헬로디디", "https://www.hellodd.com/rss/allArticle.xml"),
    ("eco",   "동아일보", "https://rss.donga.com/economy.xml"),
    ("eco",   "매일경제", "https://www.mk.co.kr/rss/30000001/"),
    ("world", "동아일보", "https://rss.donga.com/international.xml"),
    ("world", "동아일보", "https://rss.donga.com/culture.xml"),
    ("world", "BBC Newsround", "https://feeds.bbci.co.uk/newsround/rss.xml"),
    ("world", "BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("sport", "동아일보", "https://rss.donga.com/sports.xml"),
    ("sport", "BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml"),
    ("think", "TIME for Kids", "https://www.timeforkids.com/feed/"),
    ("think", "The Conversation", "https://theconversation.com/global/articles.atom"),
    ("think", "News for Kids", "https://newsforkids.net/feed/"),
]

# 아이에게 보여 주지 않을 말 — 제목에 하나라도 있으면 버린다
BANNED = [
    "사망", "숨져", "숨졌", "부상", "살해", "피살", "총살", "총격", "난사", "흉기",
    "시신", "사체", "검찰", "경찰", "재판", "구속", "기소", "마약", "음주", "과음",
    "술자리", "도박", "성폭력", "성추행", "선거", "정치", "탄핵", "전쟁", "공습",
    "드론", "미사일", "폭격", "사고", "화재", "폭행", "협박", "자살", "실종", "논란",
    "비리", "부패", "개인정보 유출", "유출", "시위", "테러", "감옥", "형량", "무죄",
    "유죄", "고소", "소송", "파산", "해고", "사기", "횡령",
    # 영문
    "killed", "dead", "death", "murder", "shooting", "attack", "war ", "missile",
    "prison", "trial", "guilty", "abuse", "crash", "fire ", "protest", "election",
]

FIELD_CAP = {"sci": 2, "eco": 2, "world": 2, "sport": 1, "think": 1}
MAX_TOTAL = 7
WINDOW_HOURS = 96
# 필독·1면에 싣는 기사는 장문(4문단)이어야 한다 — 단신·영상 소개·짧은 요약은 제외.
MIN_DESCRIPTION = 80   # 후보 단계: 이보다 짧은 피드 요약은 필독 후보로 쓰지 않는다
MIN_BODY_PARAS = 4     # 결과물 단계: 본문이 4문단 미만이면 1면·필독에서 배제
MIN_BODY_CHARS = 600   # 결과물 단계: 본문이 600자 미만이면 1면·필독에서 배제

FIELD_NAME = {"sci": "과학·우주", "eco": "생활·경제", "world": "세상·문화",
              "sport": "스포츠", "think": "생각거리"}


# ---------------------------------------------------------------------------
# 도우미
# ---------------------------------------------------------------------------
def clean_text(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text: str):
    text = clean_text(text)
    parts = re.split(r"(?<=[.!?。])\s+", text)
    return [p.strip() for p in parts if len(p.strip()) > 8]


def entry_time(entry):
    for key in ("published_parsed", "updated_parsed"):
        value = entry.get(key)
        if value:
            try:
                return datetime(*value[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    raw = entry.get("published") or entry.get("updated")
    if raw:
        try:
            return parsedate_to_datetime(raw).astimezone(timezone.utc)
        except Exception:
            pass
    return None


def entry_image(entry):
    value = ""
    for content in entry.get("content", []) or []:
        value = content.get("value", "") or ""
        if value:
            break
    match = re.search(r'<img[^>]+src="([^"]+)"', value)
    if match:
        return html.unescape(match.group(1))
    for thumb in entry.get("media_thumbnail", []) or []:
        if thumb.get("url"):
            return thumb["url"]
    return ""


def is_short_item(item):
    """NASA image-article·APOD처럼 사진 한 장과 2~3줄로 끝나는 단신인지."""
    link = normalize_link(item.get("link", ""))
    title = (item.get("title") or "").lower()
    if item.get("source") == "NASA":
        if "/image-article/" in link or "/apod-" in link or title.startswith("apod:"):
            return True
    return False


OG_CACHE = {}


def og_image(url: str) -> str:
    """원문 페이지의 og:image — NASA 공개 이미지 단신 썸네일용. 실패하면 빈 값."""
    url = (url or "").strip()
    if not url:
        return ""
    if url in OG_CACHE:
        return OG_CACHE[url]
    image = ""
    try:
        response = requests.get(url, headers=UA, timeout=20)
        response.raise_for_status()
        match = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', response.text)
        if not match:
            match = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', response.text)
        if match:
            image = html.unescape(match.group(1)).strip()
    except Exception:
        image = ""
    OG_CACHE[url] = image
    return image


def fetch_feed(url: str):
    last_error = None
    for attempt in range(3):
        try:
            response = requests.get(url, headers=UA, timeout=25)
            response.raise_for_status()
            return feedparser.parse(response.content), None
        except Exception as exc:  # noqa: BLE001
            last_error = f"{type(exc).__name__}: {exc}"
            time.sleep(1.5 * (attempt + 1))
    return None, last_error


def translate(text: str) -> str:
    """영문 → 한국어 (무료 공개 엔드포인트, 실패하면 원문)."""
    text = clean_text(text)[:1200]
    if not text:
        return ""
    try:
        response = requests.get(
            "https://clients5.google.com/translate_a/t",
            params={"client": "dict-chrome-ex", "sl": "en", "tl": "ko", "q": text},
            headers=UA, timeout=20,
        )
        data = response.json()
        if isinstance(data, dict):
            return clean_text(data.get("sentences", [{}])[0].get("trans", "")) or text
        if isinstance(data, list):
            if data and isinstance(data[0], list):
                return clean_text(" ".join(str(x[0]) for x in data if x)) or text
            return clean_text(" ".join(str(x) for x in data if isinstance(x, str))) or text
    except Exception:
        pass
    try:
        response = requests.get(
            "https://api.mymemory.translated.net/get",
            params={"q": text[:500], "langpair": "en|ko"},
            headers=UA, timeout=20,
        )
        return clean_text(response.json()["responseData"]["translatedText"]) or text
    except Exception:
        return text


def fallback_editorial(title: str, description: str, english: bool):
    """AI 없이 만들 수 있는 최소 편집 — 3줄 요약만."""
    body = translate(description) if english and description else description
    lines = sentences(body)[:3]
    if not lines:
        lines = [clean_text(title)]
    return {"sum": lines, "why": "", "words": [], "quiz": [], "deck": lines[0] if lines else ""}


# ---------------------------------------------------------------------------
# Gemini (무료 등급, 키가 있을 때만)
# ---------------------------------------------------------------------------
PROMPT = """너는 초등학교 6학년(만 11~12세)이 매일 아침 읽는 어린이 신문의 편집장이다.
아래 기사 제목과 요약을 바탕으로, 아이가 혼자 읽어도 이해되는 한국어 장문 기사를 JSON으로 만들어라.

규칙:
- 사실만 쓴다. 원문에 없는 내용을 지어내지 않는다. 숫자·이름·날짜는 원문 그대로.
- 무섭거나 자극적인 표현, 정치·전쟁·사건사고 이야기는 쓰지 않는다.
- 쉬운 말로 쓰되 유아 말투는 쓰지 않는다. 문장은 짧게.
- body 는 정확히 4문단이고, 공백을 포함해 830~980자로 쓴다(어린이동아일보 한 편 분량, 읽는 데 3~4분).
  첫 문단은 장면이나 궁금증으로 시작하고, 마지막 문단은 아이가 생각해 볼 거리로 끝낸다.
- why 는 2~3문장으로 '왜 그럴까?'를 풀어 준다.
- words 는 기사에 나온 어려운 낱말 3~4개와 쉬운 뜻.
- quiz 는 2문제: kind="content"는 기사 내용 확인, kind="word"는 낱말 뜻 확인.
  각 문제는 보기 3개, 정답 index(0~2).
- 제목은 아이가 읽기 좋게 40자 안에서 다시 쓴다.
- JSON 외의 말은 출력하지 않는다.

형식:
{{"title":"...", "deck":"한 줄 소개", "body":["1문단","2문단","3문단","4문단"], "why":"...",
 "words":[{{"w":"낱말","d":"뜻"}},{{"w":"...","d":"..."}},{{"w":"...","d":"..."}}],
 "quiz":[{{"kind":"content","q":"...","opts":["...","...","..."],"ans":0}},
         {{"kind":"word","q":"...","opts":["...","...","..."],"ans":0}}]}}

기사:
제목: {title}
요약: {description}
출처: {source}
"""
# 주의: 위 PROMPT 는 str.format 의 템플릿이다. JSON 예시의 중괄호는 반드시 {{ }} 로
# 이스케이프하고, 실제로 채울 자리만 {title} {description} {source} 로 둔다.


def build_prompt(article):
    """PROMPT 템플릿에 기사 한 건을 채워 넣는다 (네트워크·API 키 불필요)."""
    return PROMPT.format(title=article["title"], description=(article.get("description") or "")[:1500],
                         source=article["source"])


GEMINI_API = "https://generativelanguage.googleapis.com/v1beta"
# 이 순서로 먼저 쓰고, 키가 쓸 수 없는 모델이면 목록에서 찾아 쓴다.
# 2026-12 기준: 새 키에는 gemini-2.5-flash 가 404("no longer available to new users")로 막혀 있다.
# 목록에서 못 찾아도, 404 응답이 알려 주는 대체 모델로 한 번 더 시도한다(gemini_hint).
GEMINI_MODEL_PREFERENCE = ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash",
                           "gemini-flash-lite-latest", "gemini-flash-latest",
                           "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash")
GEMINI_MODEL_CACHE = {}


def gemini_model(key):
    """이 키로 실제 쓸 수 있는 generateContent 모델 이름을 찾는다. 없으면 None.

    모델 이름이 맞지 않으면 generateContent 가 404 Not Found 로 떨어지므로,
    고정 이름 하나를 밀어붙이지 않고 /models 목록에서 고른다(생성 토큰은 쓰지 않는다).
    """
    if key in GEMINI_MODEL_CACHE:
        return GEMINI_MODEL_CACHE[key]
    model = None
    try:
        response = requests.get(f"{GEMINI_API}/models", params={"key": key, "pageSize": 200},
                                headers=UA, timeout=30)
        response.raise_for_status()
        available = set()
        for item in response.json().get("models", []):
            methods = item.get("supportedGenerationMethods") or []
            if "generateContent" in methods:
                available.add((item.get("name") or "").split("/")[-1])
        model = next((m for m in GEMINI_MODEL_PREFERENCE if m in available), None)
        if model is None:
            loose = sorted(m for m in available if m.startswith("gemini")
                           and "tts" not in m and "image" not in m and "embedding" not in m)
            model = loose[0] if loose else None
        print(f"  · Gemini 모델: {model or '없음'} (generateContent 가능 {len(available)}개)", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        body = ""
        if getattr(exc, "response", None) is not None:
            body = exc.response.text[:200].replace("\n", " ")
        print(f"  ! Gemini 모델 목록 확인 실패: {type(exc).__name__}: {exc} {body}", file=sys.stderr)
        model = GEMINI_MODEL_PREFERENCE[0]
    GEMINI_MODEL_CACHE[key] = model
    return model


def gemini_send(key, model, payload):
    return requests.post(f"{GEMINI_API}/models/{model}:generateContent",
                         params={"key": key}, json=payload, timeout=90)


def gemini_hint(text, current):
    """404 응답문에서 'use models/X' 처럼 알려 주는 대체 모델 이름을 꺼낸다."""
    names = re.findall(r"models/([A-Za-z0-9.\-]+)", text or "")
    return next((n for n in names if n != current and n.startswith("gemini")), None)


def gemini_parse(text):
    """응답 문자열을 편집본 dict 로. 조건 미달이면 (None, 이유)."""
    text = re.sub(r"^```(?:json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None, f"JSON 아님: {text[:120]!r}"
    body = data.get("body")
    if not (isinstance(body, list) and len(body) >= 1):
        return None, f"body 없음: {text[:120]!r}"
    data["body"] = [clean_text(x) for x in body if clean_text(x)]
    if len(data["body"]) < MIN_BODY_PARAS:
        return None, f"문단 {len(data['body'])}개"
    data.setdefault("deck", data["body"][0][:120] if data["body"] else "")
    data.pop("sum", None)
    data.setdefault("why", "")
    data.setdefault("words", [])
    data.setdefault("quiz", [])
    return data, ""


def gemini_editorial(article):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    model = gemini_model(key)
    if not model:
        return None
    prompt = build_prompt(article)
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json",
                             "maxOutputTokens": 4096},
    }
    # 3문단 이하로 돌아오면 한 번만 "반드시 4문단"을 붙여 다시 부탁한다.
    for attempt in range(2):
        try:
            response = gemini_send(key, model, payload)
            if response.status_code == 404:
                # 모델이 단종됐으면 응답이 알려 주는 대체 모델로 한 번만 바꿔 시도하고, 그 이름을 기억한다.
                hint = gemini_hint(response.text, model)
                if hint:
                    print(f"  · Gemini 모델 교체: {model} → {hint}", file=sys.stderr)
                    model = hint
                    GEMINI_MODEL_CACHE[key] = hint
                    response = gemini_send(key, model, payload)
            response.raise_for_status()
            result = response.json()
            candidate = (result.get("candidates") or [{}])[0]
            text = "".join(part.get("text", "")
                           for part in candidate.get("content", {}).get("parts", []))
            data, reason = gemini_parse(text)
            if data is not None:
                return data
            print(f"  · Gemini 편집 미달({model}, {reason}, finish={candidate.get('finishReason')}) "
                  f"{article['title'][:30]}", file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            body = ""
            if getattr(exc, "response", None) is not None:
                body = exc.response.text[:300].replace("\n", " ")
            print(f"  ! Gemini 실패({model}): {type(exc).__name__}: {exc} {body}", file=sys.stderr)
            return None
        payload["contents"][0]["parts"][0]["text"] = prompt + (
            "\n\n고쳐 쓰기: body 는 반드시 4개의 문단으로 나눈 배열이어야 한다(3문단 이하 안 됨)."
            " 각 문단은 180자 이상이고, 마지막 문단은 아이가 생각해 볼 거리로 끝낸다.")
    return None


# ---------------------------------------------------------------------------
# 수집
# ---------------------------------------------------------------------------
LEAD_POOL = ("sci", "eco", "world", "think")


def pick_lead(picked, edited_links=None, prev=None):
    """1면 미션 기사 고르기 (스포츠 제외 — sci·eco·world·think).

    직전 1면과 같은 분야가 이틀 연속 나오지 않도록 분야를 먼저 보고,
    같은 분야 안에서는 어제 피드에 없던 새 기사 → 사진 있는 기사 순으로 본다.
    """
    edited = set(edited_links or ())
    prev = prev or {}
    prev_field = prev.get("lead_field")
    prev_lead = normalize_link(prev.get("lead_link") or "")
    prev_links = set(prev.get("links") or ())
    pool = [i for i in picked if i["field"] in LEAD_POOL]
    if not pool:
        return picked[0] if picked else None

    def is_edited(item):
        return normalize_link(item["link"]) in edited

    def is_fresh(item):
        return normalize_link(item["link"]) not in prev_links

    def not_prev_lead(item):
        return not prev_lead or normalize_link(item["link"]) != prev_lead

    def other_field(item):
        return not prev_field or item["field"] != prev_field

    tiers = (
        lambda i: other_field(i) and is_fresh(i) and i["image"],
        lambda i: other_field(i) and not_prev_lead(i) and i["image"],
        lambda i: other_field(i),
        lambda i: not_prev_lead(i),
    )

    # 같은 순위 안에서는 직전 분야 다음 분야부터(순환) 고른다 — 4분야가 돌아가며 1면에 온다.
    if prev_field in LEAD_POOL:
        start = LEAD_POOL.index(prev_field)

        def rank(item):
            return (LEAD_POOL.index(item["field"]) - start) % len(LEAD_POOL)
    else:
        def rank(item):
            return 0
    ordered = sorted(pool, key=lambda i: (rank(i), 0 if is_edited(i) else 1))

    for test in tiers:
        lead = next((i for i in ordered if test(i)), None)
        if lead is not None:
            return lead

    # 예전 규칙(편집본·사진 우선) — 위 우선순위가 모두 비었을 때만
    lead = next((i for i in pool if i["image"] and is_edited(i)), None)
    if lead is None:
        lead = next((i for i in pool if i["image"]), None)
    return lead or pool[0]


def load_prev_context(path):
    """직전 feed.json 에서 1면 분야·링크와 피드에 실렸던 링크를 읽는다."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:
        return {}
    articles = data.get("articles") or []
    by_id = {a.get("id"): a for a in articles}
    lead_article = by_id.get(data.get("leadId")) or (articles[0] if articles else {})
    links = [a.get("link") for a in articles if a.get("link")]
    links += [s.get("link") for s in (data.get("shorts") or []) if s.get("link")]
    return {
        "lead_field": lead_article.get("field"),
        "lead_link": lead_article.get("link", ""),
        "links": [normalize_link(l) for l in links],
    }


def is_brief_candidate(source, link, title, description):
    """필독·1면에 쓸 수 없는 단신·영상·한 줄 요약 후보인지.

    NASA image-article·APOD 같은 사진 단신은 False 를 돌려줘 shorts 로 살린다.
    """
    if is_short_item({"source": source, "link": link, "title": title}):
        return False
    if len(description or "") < MIN_DESCRIPTION:
        return True
    return "/videos/" in (link or "") or "/video/" in (link or "")


def collect(edited_links=None, prefer_fresh=False, prev=None):
    edited_links = edited_links or set()
    now = datetime.now(timezone.utc)
    seen_titles, seen_links = set(), set()
    candidates = []
    status = []

    for field, source, url in FEEDS:
        parsed, error = fetch_feed(url)
        if parsed is None:
            status.append((source, url, "FAIL", 0, error))
            continue
        kept = 0
        for entry in parsed.entries:
            title = clean_text(entry.get("title", ""))
            if not title:
                continue
            description = clean_text(entry.get("summary", entry.get("description", "")))
            lowered = title.lower()
            if any(bad.lower() in lowered for bad in BANNED):
                continue
            published = entry_time(entry)
            age_hours = (now - published).total_seconds() / 3600 if published else 999
            if age_hours > WINDOW_HOURS or age_hours < -6:
                continue
            link = (entry.get("link") or "").strip()
            # 필독·1면 후보는 영상 소개·한 줄 요약을 빼고, 사진 단신만 shorts 로 보낸다.
            if is_brief_candidate(source, link, title, description):
                continue
            key_title = re.sub(r"[^0-9a-z가-힣]", "", lowered)[:40]
            if key_title in seen_titles or (link and link in seen_links):
                continue
            seen_titles.add(key_title)
            if link:
                seen_links.add(link)
            candidates.append({
                "field": field,
                "source": source,
                "title": title,
                "description": description,
                "link": link,
                "age": age_hours,
                "published": published.astimezone(KST) if published else now.astimezone(KST),
                "image": entry_image(entry),
                "english": not re.search(r"[가-힣]", title),
            })
            kept += 1
        status.append((source, url, "OK", len(parsed.entries), f"{kept}건 후보"))

    # NASA image-article·APOD 같은 사진 단신은 필독 기사에서 빼고 shorts 로 보낸다.
    shorts_pool = [c for c in candidates if is_short_item(c)]
    main_candidates = [c for c in candidates if not is_short_item(c)]

    # 편집본이 이미 있는 기사는 새 기사보다 먼저 고른다(품질 유지).
    # Gemini 로 새로 편집할 수 있을 때는 최신 기사를 먼저 본다.
    if prefer_fresh:
        main_candidates.sort(key=lambda c: c["age"])
    else:
        main_candidates.sort(key=lambda c: (0 if normalize_link(c["link"]) in edited_links else 1, c["age"]))

    shorts_pool.sort(key=lambda c: c["age"])
    return main_candidates, status, shorts_pool


def load_existing(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return {normalize_link(a.get("link", "")): a for a in data.get("articles", []) if a.get("link")}
    except Exception:
        return {}


def load_existing_shorts(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        shorts = data.get("shorts")
        return shorts if isinstance(shorts, list) else []
    except Exception:
        return []


def normalize_link(link: str) -> str:
    return re.sub(r"[?#].*$", "", (link or "").strip()).rstrip("/")


EDITORIAL_KEYS = ("title", "deck", "body", "sum", "why", "words", "quiz", "image", "imageCredit", "len", "chars", "sourceDate")


def build_shorts(pool, existing_shorts):
    """NASA 오늘의 사진·APOD 같은 단신을 사진·짧은 뉴스 카드로 만든다."""
    by_link = {normalize_link(s.get("link", "")): s for s in (existing_shorts or []) if s.get("link")}
    out = []
    for item in pool[:3]:
        key = normalize_link(item["link"])
        old = by_link.get(key)
        if old:
            short = dict(old)
            short["sourceDate"] = old.get("sourceDate") or f"{item['published'].month}월 {item['published'].day}일"
            out.append(short)
            continue
        title = item["title"]
        title = re.sub(r"^APOD:\s*\d{4}\s+\w+\s+\d+[:\s-]*", "", title, flags=re.I).strip() or title
        description = item["description"]
        if item["english"]:
            title = translate(title)
            description = translate(description)
        lines = sentences(description)[:2] or [clean_text(description) or title]
        image = item.get("image") or og_image(item["link"])
        out.append({
            "id": f"s{len(out) + 1}",
            "kind": "사진" if image else "단신",
            "source": item["source"],
            "sourceDate": f"{item['published'].month}월 {item['published'].day}일",
            "title": title[:70],
            "lines": [line[:180] for line in lines],
            "img": image,
            "imageCredit": f"사진 {item['source']}" if image else "",
            "link": item["link"],
        })
    if not out and existing_shorts:
        out = list(existing_shorts)[:3]
    for i, short in enumerate(out, start=1):
        short["id"] = f"s{i}"
    return out


def make_article(item, old, use_gemini, index):
    """후보 하나를 기사로 만든다. 4문단·600자 미만이면 None(필독·1면 탈락)."""
    editorial = None
    source_date = f"{item['published'].month}월 {item['published'].day}일"
    if old and (old.get("body") or old.get("sum")):
        editorial = {k: old[k] for k in EDITORIAL_KEYS if k in old}
    elif use_gemini:
        editorial = gemini_editorial(item)
    if editorial is None:
        editorial = fallback_editorial(item["title"], item["description"], item["english"])

    title = editorial.get("title") or item["title"]
    if not old and not re.search(r"[가-힣]", title):
        title = translate(item["title"])
    if not old and not re.search(r"[가-힣]", editorial.get("deck", "")):
        editorial["deck"] = translate(editorial.get("deck") or item["description"])

    body = editorial.get("body") or []
    if not body and editorial.get("sum"):
        body = list(editorial["sum"])
    if not body:
        fallback = fallback_editorial(item["title"], item["description"], item["english"])
        body = list(fallback.get("sum") or [item["title"]])
    body = [p for p in body if p]
    chars = sum(len(p) for p in body)

    # 오늘의 미션 기사·필독 장문은 4문단 이상, 600자 이상만.
    if len(body) < MIN_BODY_PARAS or chars < MIN_BODY_CHARS:
        print(f"  · 본문 미달로 제외({len(body)}문단 {chars}자 · {item['source']}): {title[:36]}",
              file=sys.stderr)
        return None

    article = {
        "id": f"a{index}",
        "field": item["field"],
        "tag": FIELD_NAME[item["field"]],
        "source": item["source"],
        "sourceDate": editorial.get("sourceDate") or source_date,
        "len": "4분" if chars >= 880 else "3분",
        "chars": chars,
        "title": title,
        "deck": editorial.get("deck") or (body[0][:120] if body else ""),
        "body": body,
        "why": editorial.get("why", ""),
        "words": editorial.get("words", []),
        "quiz": editorial.get("quiz", []),
        "link": item["link"],
    }
    image = editorial.get("image") or (item["image"] if item["source"] == "NASA" else "")
    if image:
        article["image"] = image
        article["imageCredit"] = editorial.get("imageCredit") or f"사진 {item['source']}"
    return article


def build_feed(candidates, existing, use_gemini, shorts_pool=None, existing_shorts=None,
               prev=None, edited_links=None):
    """장문 조건을 통과한 기사만 모으고, 그중에서 1면 미션 기사를 고른다.

    편집이 모자라 탈락한 후보는 다음 후보로 계속 매꿔 최대 7편을 노린다.
    """
    today = datetime.now(KST)
    articles, counts = [], {f: 0 for f in FIELD_CAP}
    for item in candidates:
        if len(articles) >= MAX_TOTAL:
            break
        field = item["field"]
        if counts[field] >= FIELD_CAP[field]:
            continue
        article = make_article(item, existing.get(normalize_link(item["link"])), use_gemini,
                               index=len(articles) + 1)
        if article is None:
            continue
        articles.append(article)
        counts[field] += 1

    if articles:
        # 1면 후보는 이미 장문 검사를 통과한 기사들뿐이다.
        lead = pick_lead([{"field": a["field"], "link": a["link"], "image": a.get("image", "")}
                          for a in articles], edited_links or set(), prev)
        if lead is not None:
            index = next(i for i, a in enumerate(articles)
                         if normalize_link(a["link"]) == normalize_link(lead["link"]))
            articles.insert(0, articles.pop(index))
    for index, article in enumerate(articles, start=1):
        article["id"] = f"a{index}"
    lead_id = articles[0]["id"] if articles else ""

    return {
        "version": "1.2.0",
        "date": today.strftime("%Y-%m-%d"),
        "generatedAt": today.isoformat(timespec="seconds"),
        "edition": today.timetuple().tm_yday,
        "greeting": f"{today.month}월 {today.day}일, 오늘은 어떤 이야기가 궁금한가요?",
        "leadId": lead_id,
        "articles": articles,
        "shorts": build_shorts(shorts_pool or [], (existing_shorts or [])),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/feed.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    print("오늘의 신문 — 뉴스 수집 시작")
    existing = load_existing(args.out)
    prev = load_prev_context(args.out)
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    gemini = gemini_model(gemini_key) if gemini_key else None
    # 모델을 실제로 못 찾으면 키가 있어도 예전처럼 편집본을 살리는 쪽으로 돈다.
    use_gemini = bool(gemini)
    if prev.get("lead_field"):
        print(f"직전 1면 분야: {FIELD_NAME.get(prev['lead_field'], prev['lead_field'])}")
    candidates, status, shorts_pool = collect(set(existing.keys()), prefer_fresh=use_gemini, prev=prev)

    print("\n소스별 상태")
    for source, url, state, total, note in status:
        print(f"  [{state}] {source:<24} {total:>3}건  {note}")

    gemini_now = GEMINI_MODEL_CACHE.get(gemini_key) or gemini
    print(f"\n편집 모드: {'Gemini ' + gemini_now if use_gemini else '기존 편집본 유지 + 요약문 폴백'}")
    feed = build_feed(candidates, existing, use_gemini, shorts_pool, load_existing_shorts(args.out),
                      prev=prev, edited_links=set(existing.keys()))
    print(f"선별: 필독 {len(feed['articles'])}건 · 사진·단신 {len(feed['shorts'])}건 · 1면 {feed['leadId']}")

    if not feed["articles"]:
        print("! 장문 조건을 통과한 기사가 없어 feed.json 을 그대로 둔다.", file=sys.stderr)
        sys.exit(1)

    if args.dry_run:
        print(json.dumps(feed, ensure_ascii=False, indent=1)[:2000])
        return
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(feed, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    print(f"저장: {args.out}")


if __name__ == "__main__":
    main()
