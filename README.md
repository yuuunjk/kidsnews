# 오늘의 신문 (kidsnews)

루카가 매일 아침 읽는 어린이 신문 웹앱입니다. **https://yuuunjk.github.io/kidsnews/**

- 제호 **오늘의 신문** · 조선일보명조 제호/제목 · 종이색 `#FAF6EC` 지면
- 1면 **⭐ 오늘의 추천 기사** + 분야별 카드 (과학·우주 / 생활·경제 / 세상·문화 / 스포츠 / 생각거리)
- 기사마다 **3줄 요약 · 💡 왜 그럴까? · 📖 낱말 풀이 · ❓ 1분 퀴즈 2문제**(기사 내용 + 낱말) · 원문 출처
- 퀴즈 2문제를 다 풀거나 완료 버튼을 누르면 오늘 날짜와 읽은 기사가 `localStorage['luka.kidsnews.done.v1']` 에 저장됩니다.
- 같은 `yuuunjk.github.io` 도메인의 **루틴 앱**이 이 값을 읽어 포켓몬센터 미션 `📰 신문 1편 읽기` 를 자동으로 체크합니다.

## 구조

```
index.html                 앱 (정적 한 장, data/feed.json 을 읽음)
data/feed.json             오늘의 기사 (1면 추천 + 7건)
assets/lead_orion.jpg      1면 사진 (NASA 공개 이미지)
scripts/fetch_news.py      무료 RSS 수집 · 금칙어 필터 · 분야 상한 · Gemini 요약
scripts/requirements.txt
.github/workflows/update-news.yml   매일 06:30 KST 자동 갱신
```

## 자동 갱신

GitHub Actions 가 매일 06:30 KST 에 `scripts/fetch_news.py` 를 돌려 `data/feed.json` 을 커밋합니다.
저장소 **Settings → Secrets and variables → Actions** 에 `GEMINI_API_KEY` 를 넣으면
`gemini-2.5-flash` 가 3줄 요약·왜 그럴까·낱말·퀴즈를 만듭니다(무료 등급).
키가 없어도 동작하며, 그때는 이미 편집된 기사를 그대로 살리고 새 기사는 피드 요약문으로 채웁니다.

수동으로 한 번 돌리려면 **Actions → Update today's news → Run workflow**.

## 검증된 출처

`scripts/fetch_news.py` 의 FEEDS 는 2026-12-06 실측으로 살아 있는 피드만 넣었습니다.
(동아일보 섹션 · NASA · Science News Explores · BBC Newsround/World/Sport · TIME for Kids ·
News for Kids · The Conversation · 매일경제 · 헬로디디)
공공기관·어린이 매체 RSS 는 닫힌 곳이 많아 제외했습니다.

## 저작권

RSS 제목 + 출처 표기 + 원문 링크, 그리고 원문을 어린이 눈높이로 **다시 쓴** 요약만 씁니다.
본문 전체 복제·전체 번역은 하지 않습니다. 사진은 NASA 공개 이미지만 사용합니다.
