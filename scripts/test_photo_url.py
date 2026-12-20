#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""오늘의 신문 — 사진 주소 HTML 엔티티 정리 · 기사 읽기 창 본문 위 사진(r28) 점검 (네트워크 없음).

  python3 scripts/test_photo_url.py

· TIME for Kids RSS 의 media:thumbnail 은 `?w=150&#038;h=150&#038;crop=1` 처럼
  숫자 엔티티가 그대로 온다. 수집기가 사진 주소를 꺼낼 때 html.unescape 로 `&` 로
  되돌리는지(두 번 감싸 온 경우까지) 본다.
· 기사 읽기 창(index.html)에 본문 위 사진(#m-photo)이 있고, 사진이 없거나 못 불러오면
  숨기는지, referrerpolicy="no-referrer" 가 유지되는지 본다.
· 이미 실린 지면·지난 호 보관본에 남은 엔티티도 화면(imgUrl)에서 안전하게 풀린다.
"""
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
spec = importlib.util.spec_from_file_location("fetch_news", os.path.join(ROOT, "fetch_news.py"))
fn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fn)

OK = 0
FAIL = 0


def check(name, cond, note=""):
    global OK, FAIL
    if cond:
        OK += 1
        print(f"  [OK ] {name}")
    else:
        FAIL += 1
        print(f"  [!! ] {name}" + (f"  ({note})" if note else ""))


print("== 1. clean_image_url — HTML 엔티티 복원")
check("&#038; → &",
      fn.clean_image_url("https://www.timeforkids.com/a.jpg?w=150&#038;h=150&#038;crop=1")
      == "https://www.timeforkids.com/a.jpg?w=150&h=150&crop=1",
      fn.clean_image_url("https://www.timeforkids.com/a.jpg?w=150&#038;h=150&#038;crop=1"))
check("&amp; → &",
      fn.clean_image_url("https://x.test/a.jpg?w=150&amp;h=150")
      == "https://x.test/a.jpg?w=150&h=150")
check("두 번 감싼 &amp;#038; 도 복원",
      fn.clean_image_url("https://x.test/a.jpg?w=150&amp;#038;h=150")
      == "https://x.test/a.jpg?w=150&h=150")
check("&#x26; 도 복원",
      fn.clean_image_url("https://x.test/a.jpg?w=150&#x26;h=150")
      == "https://x.test/a.jpg?w=150&h=150")
check("평범한 주소는 그대로", fn.clean_image_url(" https://x.test/a.jpg?w=1&h=2 ")
      == "https://x.test/a.jpg?w=1&h=2")
check("빈 값은 빈 문자열", fn.clean_image_url(None) == "" and fn.clean_image_url("  ") == "")

print("== 2. 수집기 — 피드에서 사진 주소를 꺼낼 때")
tfk = {"media_thumbnail": [{"url": "https://www.timeforkids.com/wp-content/uploads/2025/08/RESOURCE-RaiseMoney-Hero.jpg?w=150&#038;h=150&#038;crop=1"}]}
check("entry_image media:thumbnail 의 &#038; 복원",
      fn.entry_image(tfk) == "https://www.timeforkids.com/wp-content/uploads/2025/08/RESOURCE-RaiseMoney-Hero.jpg?w=150&h=150&crop=1",
      fn.entry_image(tfk))
content = {"content": [{"value": '<p><img src="https://x.test/a.jpg?w=100&amp;h=100"></p>'}]}
check("entry_image 본문 img 의 &amp; 복원",
      fn.entry_image(content) == "https://x.test/a.jpg?w=100&h=100", fn.entry_image(content))
check("valid_photo 도 엔티티를 풀어 돌려준다",
      fn.valid_photo("https://x.test/a.jpg?w=150&#038;h=150") == "https://x.test/a.jpg?w=150&h=150")
check("valid_photo — 로고·svg·비http 는 그대로 거름",
      fn.valid_photo("https://x.test/logo.png") == ""
      and fn.valid_photo("https://x.test/a.svg") == ""
      and fn.valid_photo("ftp://x.test/a.jpg") == "")
check("article_photo — 피드 사진의 엔티티를 풀어 고른다",
      fn.article_photo({"image": "https://x.test/pic.jpg?w=150&#038;h=150", "link": ""})
      == "https://x.test/pic.jpg?w=150&h=150")
check("article_photo — 편집본 사진의 엔티티도 푼다",
      fn.article_photo({"image": "", "link": ""}, {"image": "https://x.test/pic2.jpg?w=150&amp;h=150"})
      == "https://x.test/pic2.jpg?w=150&h=150")
check("article_photo — 사진 없으면 빈 값",
      fn.article_photo({"image": "", "link": ""}) == "")
html_list = ('<a href="/ko/news/123">'
             '<h3>제목</h3><p class="leading-[150%]">요약</p><span>2026.12.18</span>'
             '<img src="https://img.test/a.jpg?w=1&#038;h=2"></a>')
entries = fn.parse_dongascience_list(html_list)
check("동아사이언스 목록 사진의 엔티티 복원",
      entries and entries[0]["media_thumbnail"][0]["url"] == "https://img.test/a.jpg?w=1&h=2",
      str(entries[:1]))

print("== 3. 기사 읽기 창(index.html) 본문 위 사진")
html = open(os.path.join(REPO, "index.html"), encoding="utf-8").read()
check("imgUrl 헬퍼 — &#038; · &amp; 를 & 로 되돌린다",
      "const imgUrl =" in html and ".replace(/&#0*38;/g, '&')" in html and ".replace(/&amp;/g, '&')" in html)
modal = re.search(r'<figure class="mphoto" id="m-photo" hidden>[\s\S]*?</figure>', html)
check("기사 읽기 창에 #m-photo figure", bool(modal))
if modal:
    tag = modal.group(0)
    check("사진은 기본 숨김(hidden) — 빈 틀 없이 패스", 'hidden' in tag.split(">")[0])
    check("referrerpolicy=\"no-referrer\" 유지", 'referrerpolicy="no-referrer"' in tag)
    check("출처 표시 칸(#m-photo-credit)", 'id="m-photo-credit"' in tag)
    body_at = html.find('id="m-paras"')
    check("#m-photo 가 본문(#m-paras) 바로 위, 제목·요약 아래", 0 < html.find('id="m-photo"') < body_at)
    check("제목·요약(#m-deck) 아래에 놓임", html.find('id="m-deck"') < html.find('id="m-photo"'))
check("paintModalPhoto — onerror 때 숨긴다", "img.onerror = () => { fig.hidden = true;" in html)
check("paintModalPhoto — 불러오기 전·사진 없는 기사는 hidden", "fig.hidden = true;" in html
      and "if (!isPhotoUrl(src)) return;" in html)
check("paintModalPhoto — openArticle 에서 부른다",
      "paintModalPhoto(a);" in html and "function paintModalPhoto(a){" in html)
check("CSS — .mphoto[hidden]{display:none}", ".mphoto[hidden]{display:none}" in html)
check("사진·단신 팝업에서도 엔티티 복원·onerror 숨김",
      "const src = imgUrl(s.img);" in html and "img.onerror = () => { img.style.display = 'none';" in html)
check("1면 사진·단신 썸네일·별책부록 사진도 imgUrl 을 거친다",
      "const leadPic = imgUrl(a.image);" in html
      and "const shortPic = imgUrl(s.img);" in html
      and "const bestPic = imgUrl(b.img);" in html)
check("스크랩 사본에 정리된 사진 주소를 담는다", "image: imgUrl(a.image || a.img || '')" in html)

print("== 4. sw.js 캐시 · 버전 · 회전")
sw = open(os.path.join(REPO, "sw.js"), encoding="utf-8").read()
check("sw 캐시 kidsnews-v1.3.0-r28", "const VERSION = 'kidsnews-v1.3.0-r28';" in sw)
manifest = json.load(open(os.path.join(REPO, "manifest.webmanifest"), encoding="utf-8"))
check("manifest 에 orientation 없음(기기 OS 회전)", "orientation" not in manifest)

print("== 5. 이미 실린 지면·보관본의 엔티티도 화면에서 안전")
bad = []
for base in ("data",):
    for folder, _dirs, files in os.walk(os.path.join(REPO, base)):
        for name in files:
            if not name.endswith(".json"):
                continue
            path = os.path.join(folder, name)
            data = json.load(open(path, encoding="utf-8"))

            def visit(node):
                if isinstance(node, dict):
                    for key, value in node.items():
                        if key in ("image", "img") and isinstance(value, str) and value:
                            cleaned = fn.clean_image_url(value)
                            if "&#" in cleaned or "&amp;" in cleaned:
                                bad.append((path, value))
                        visit(value)
                elif isinstance(node, list):
                    for item in node:
                        visit(item)
            visit(data)
check("수집기 정리 후 모든 지면 사진 주소에 엔티티가 남지 않는다", not bad, str(bad[:3]))

print()
print(f"통과 {OK}건 · 실패 {FAIL}건")
sys.exit(1 if FAIL else 0)
