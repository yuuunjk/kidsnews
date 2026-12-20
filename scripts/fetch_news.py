#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
오늘의 신문 — 무료 뉴스 수집기 (v1.3.0 · 2026-12-08 주말 별책부록 누적)

검증된 공개 RSS 피드에서 기사를 모아
  · 어른 주제 필터 (주식·코스피·환율·금리·부동산·정치·전쟁·강력 사건·연예 가십 제외,
    아이 눈높이의 생활·경제는 남긴다 — 용돈·저축·은행·마트·장바구니·물가 등)
  · 초2~3이 재미있게 읽을 주제 가점 (동물·자연·우주·과학·발명·로봇·환경·역사·문화·예술·
    스포츠·책·어린이 생활·세계 흥미 소식) + 어린이 매체 가점, 보도자료(PR) 감점
  · 기업 홍보성 기사는 후보에서 뺀다 — 제품·컬렉션 출시, 브랜드 협업 테마공간·전시,
    단순 성금·기부, 할인·경품 판촉. (박물관·과학관·국립기관의 전시처럼 아이가 배울 것이
    있는 기사는 남긴다.)
  · 지면 구성 (2026-12-18 사용자 확정) — 1면 미션 기사 1편 + 아래 기사 2편 = 하루 3편,
    사진·단신 2건. 세 편이 같은 분야로 몰리지 않게 한 분야에 한 편씩 고른다.
  · 최근 96시간 안의 기사만
으로 골라 data/feed.json 을 만든다.
같은 지면을 data/archive/{YYYY-MM-DD}.json 에도 남기고, data/archive/index.json 에
날짜 내림차순 {"date", "issue", "leadTitle"} 목록을 적어 앱의 '지난 호 다시 보기'가 읽게 한다.

GEMINI_API_KEY 가 있으면 gemini-2.5-flash 로 어린이 눈높이
4문단 장문 본문(약 830~980자) · 왜 그럴까 · 낱말 풀이 · 1분 퀴즈 2문제를 만든다.
본문은 실제 어린이 신문 기자처럼 담백한 '~해요'체로 쓴다 — 동화 구연체('~답니다·~지요'),
마무리 되묻기('여러분은 ~?'), 교훈·권유('~해 보는 건 어떨까요?'), 미사여구, 번역투를 금지하고
(2026-12-11 사용자: "너무 ai문체인 경우가 있어. 신문이 잘 안 읽혀"), 답이 그래도 그런 문체면
ai_style_report() 가 걸린 표현을 짚어 한 번 더 다듬게 한다.
NASA image-article·APOD 같은 2~3줄 단신은 필독 기사에서 빼고 `shorts`(사진·짧은 뉴스)로 보낸다.
같은 지면에 같은 사안(같은 회사·인물) 기사가 두 번 실리지 않게 후보 단계에서 거르고,
낱말 풀이도 한 지면에서 낱말·뜻풀이가 겹치지 않게 마지막에 다듬는다(2026-12-15 349호:
a1·a4 가 같은 인공지능 소식, 사진 단신은 12-12 지면과 같은 사진, 낱말 '통제'도 겹쳤다).
사진 단신 중복은 최근 7일 지면(archive 7개)의 링크·제목과 견준다.
어린이동아 '사진' 지면(AP 통신 사진 한 장 + 짧은 설명)도 같은 단신 후보로 쓴다(2026-12-14 사용자: "열어둬") —
사진이 실제로 있는 것만, 최근 7일 단신·오늘 필독 기사와 겹치지 않는 것만 싣는다.
APOD 단신은 깨끗한 APOD 피드(science.nasa.gov/feed/apod-basic)의 제목·설명을 먼저 쓰고,
NASA 메인 피드 요약에 섞여 오는 홈페이지 메뉴 찌꺼기(Archive·Index·RSS…)와
제목 앞의 `-` `–` `:` 같은 군더더기는 걷어 낸 뒤 천문 설명 문장만 남긴다.
단신도 기사와 같은 담백한 '~해요'체로 쓴다 — Gemini 가 있으면 SHORTS_PROMPT 로 다시 쓰고,
없으면 번역문에 표기·말투 후처리(fix_short_text)를 건다(2026-12-12 사용자: "개선해").
고유명사는 본지 기사와 같은 표기로 맞춘다 — 낸시 그레이스 로먼(줄여 쓸 때 '로먼'), 가이아.
'로만'·'로마'로 갈리거나, '용골 성운 단지(Carina Nebula Complex)'처럼 영어를 괄호로 달지 않는다.
1면 미션 기사는 스포츠를 뺀 sci·eco·world·think 에서 고르되, 직전 feed.json 의 1면 분야와
다른 분야를 먼저 보고(그 안에서 어제 없던 새 기사 → 사진 있는 기사 순), 이틀 연속 같은 분야가 나오지 않게 한다.
최근 7일 지면(data/archive/*.json)·data/recent_used.json(14일)에 실린 기사는 다시 뽑지 않되,
구글 시트 reads(KIDSNEWS_SYNC_URL·KIDSNEWS_SYNC_PASS)를 읽을 수 있으면 루카가 읽은 기사만 뺀다.
키가 없으면:
  · 이미 feed.json 에 편집된 내용이 있는 기사(같은 링크)는 body·why·words·quiz 를 그대로 살리고
  · 새 기사는 피드 요약문으로 body 한두 문단만 만들고 퀴즈는 비워 둔다(앱이 안전하게 처리).

2026-12-18 공신력 있는 어린이 매체 소스 반영:
  · 추가 — 어린이경제신문(econoi.com RSS) · KISTI 과학향기 for Kids(RSS) · 뉴스펭귄(RSS) ·
    동아사이언스 닷컴(RSS 가 없어 /ko/news 목록 HTML 을 parse_dongascience_list 로 읽는다)
  · 어린이 매체(어린이동아·어린이경제신문·과학향기 for Kids)는 가점과 '원문 흐름 살리기' 문체 지침을 받는다
  · [공지]·[마감] 알림 글은 거르고, 시간대 없는 국내 피드 날짜는 KST 로 읽는다
  · 과학동아·수학동아·시사원정대·독서평설·개똥이네놀이터는 유료 구독/대여라 넣지 않았다(README 참고)

사용:
  python scripts/fetch_news.py                 # data/feed.json 갱신
  python scripts/fetch_news.py --dry-run       # 파일을 쓰지 않고 결과만 출력
"""
import argparse
import difflib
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
# `auto` 는 어린이 매체처럼 한 피드에 여러 분야가 섞인 곳 — 제목·요약으로 분야를 정한다.
# 어린이동아(kids.donga.com/rss/allArticle.xml)는 2026-12-07 200 OK·50건·본문 수집 확인 후 추가.
# ---------------------------------------------------------------------------
FEEDS = [
    ("sci",   "동아일보", "https://rss.donga.com/science.xml"),
    ("auto",  "어린이동아", "https://kids.donga.com/rss/allArticle.xml"),
    # 어린이경제신문(2026-12-18 실측) — 어린이 눈높이 경제 주간지. 전체기사 RSS 200 OK · 50건 · 요약 300자.
    ("auto",  "어린이경제신문", "https://www.econoi.com/rss/allArticle.xml"),
    # APOD은 홈페이지 메뉴가 섞이지 않은 전용 피드를 먼저 본다(둘 다 NASA · 같은 링크는 먼저 온 것을 쓴다).
    ("sci",   "NASA", "https://science.nasa.gov/feed/apod-basic/"),
    ("sci",   "NASA", "https://www.nasa.gov/feed/"),
    ("sci",   "Science News Explores", "https://www.snexplores.org/feed"),
    # KISTI 과학향기 for Kids(2026-12-18 실측) — 어린이 눈높이 과학 에피소드(격주 월요일). RSS 200 OK · 20건 · 요약 200자.
    ("sci",   "과학향기 for Kids", "https://scent.kisti.re.kr/site/main/feed/rss/kidsepisode"),
    ("sci",   "헬로디디", "https://www.hellodd.com/rss/allArticle.xml"),
    # 동아사이언스 닷컴(2026-12-18 실측) — 과학동아·수학동아 발행사(동아사이언스)의 무료 과학 뉴스. RSS 가 없어
    # HTML_FEEDS 의 목록 파서로 읽는다.
    ("sci",   "동아사이언스", "https://www.dongascience.com/ko/news"),
    # 뉴스펭귄(2026-12-18 실측) — 기후·환경·멸종위기 동물 전문 매체. RSS 200 OK · 50건 · 요약 300자.
    ("auto",  "뉴스펭귄", "https://cdn.newspenguin.com/rss/gn_rss_allArticle.xml"),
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

# ---------------------------------------------------------------------------
# 초2~3 눈높이 필터 — 어른 주제는 빼고, 아이가 읽을 주제를 앞세운다 (2026-12-07)
# ---------------------------------------------------------------------------
# 1) 어른 주제 — 제목이나 요약에 걸리면 그 기사는 후보에서 버린다.
#    (경제 자체를 막지 않는다: 용돈·저축·은행·화폐·마트·장바구니·과일·채소·물가처럼
#     아이가 겪어 보는 생활 경제는 통과시키고, 주식·환율·금리·부동산 같은 어른 경제만 막는다.)
ADULT_RULES = (
    ("돈·주식", r"주식|주가|증시|코스피|코스닥|나스닥|다우|S&P|시가총액|공모주|상장폐지|배당|공매도|주주|"
                 r"펀드|채권|국채|환율|금리|기준금리|한국은행|연준|FOMC|비트코인|가상화폐|가상자산|암호화폐|"
                 r"이더리움|코인|부동산|집값|전셋?값|전세|월세|청약|분양|재건축|재개발|아파트\s*값|"
                 r"대출|이자율|세금|세율|연말정산|종합소득세|재테크|투자|연봉|월급|급여|퇴직금|주담대|소득세|"
                 r"연차|승진|재력|부업|투잡"),
    ("회사·노동", r"임금|최저임금|노조|노동조합|파업|근로계약|계약직|비정규직|정규직|산재|산업재해|해고|실업|"
                  r"구인난|채용|3\.3\s*계약|고용창출|일자리|수출|무역|관세|영업이익|매출|수익|(?<!사)실적|"
                  r"급락|급등|폭등|폭락|칩플레이션|인플레이션|물가\s*상승률|R&D|스타트업|벤처"),
    ("정치", r"정치|국회|정당|여당|야당|대통령|대선|총선|지방선거|투표|개표|탄핵|연정|실각|개각|내각|총리|"
             r"장관(?!을)|의회|공천|당대표|원내대표|국정|청문회|특검|검찰|기소|구속|영장|재판|판결|유죄|무죄|"
             r"소송|고소|고발|계엄|정쟁|규탄|파면|사퇴|출마|후보|법원|법정|사설|북한|평양|핵실험|북핵|"
             r"방위상|국방|외교|대사관|영사|정상회담|국정원|합참|장병|트럼프|푸틴|시진핑|네타냐후|젤렌스키"),
    ("전쟁·분쟁", r"전쟁|공습|미사일|폭격|무기|군사|핵무기|휴전|분쟁|테러|쿠데타|난민|제재|"
                  r"드론\s*(?:공격|폭격)|무인기|추락|학살|집단학살"),
    ("사건·재해", r"살인|살해|피살|총격|총기|흉기|시신|사체|성폭력|성추행|성범죄|마약|도박|자살|실종|방화|화재|"
                  r"폭행|폭언|협박|사기|횡령|감옥|형량|구치소|교도소|사망|숨져|숨졌|숨진|부상|교통사고|사고사|사고로|"
                  r"사고가|참사|강타|휩쓸|파괴|붕괴|매몰|대피|폭탄|흉악|경찰|절도|도난|강도|훔친|"
                  r"들이\s*받|들이받|치여|치어|깔려|중태|위독|심정지|피해|침수|낙뢰|우박|덮치"),
    ("연예·가십", r"열애|결별|이혼|스캔들|루머|음주운전|논란|구설|폭로|별세|부고|빈소|장례|유족|영면|"
                  r"가수|아이돌|연예인|걸그룹|보이그룹|오스카|영화제|주연상|각본상|드라마|예능|출연료|"
                  r"앨범|신곡|팬미팅|팬사인회|콘서트|시상식"),
    ("칼럼·인터뷰", r"칼럼|사설|논설|오피니언|초대석|인터뷰|르포|서평|책의\s*향기|베이스볼\s*비키니|"
                  r"발리볼\s*비키니|운세|사주\s*팔자|사주(?:를|로)?\s*(?:봐|보|점)|궁합"),
    ("건강·의학", r"질환|질병|혈압|당뇨|암세포|수술|처방|건강검진|건강법|건강팩트|다이어트|비만|탈모|성형|"
                  r"치아|치과|영구치|소아교정|노화|슬림|몸매|체중|감량|섭취|영양제"),
    ("연애·성인", r"여친|남친|연애|결혼|맞선|소개팅|성인|19금|음주|과음|술자리|숨연|담배"),
    ("산업·시장", r"업계|산업계|시장\s*규모|판매량|최다판매|점유율|출시|브랜드|마케팅|광고|구독|유료화|요금제|"
                  r"수주|납품|공급계약|사업화|시장\s*진출|공장\s*건립|투자\s*유치"),
    ("교육·입시", r"유치원|어린이집|학부모|입시|학종|생기부|설명회|학원|과외|사교육|유아"),
    ("English", r"\b(?:killed|kills?|dead|death|dies|died|dying|murder|shooting|stabbed|attack(?:er|s)?|war|missile|bomb|"
                r"prison|trial|guilty|abuse|crash|protest|election|voters|president|senator|congress|parliament|"
                r"prime\s+minister|refugee|hostage|kidnap|stocks?|nasdaq|inflation|interest\s+rate|bitcoin|crypto|"
                r"real\s+estate|mortgage|tariff|layoff|unemployment|wage|strike|lawsuit|court|senate|retire|appointed|"
                r"nominee|resigns?|appoints|injured|injuries|fire|jailed|charged|convicted|verdict|execut\w*|"
                r"firing\s+squad|violence|ebola|outbreak|dispute|hijab|hezbollah|hamas|white\s+house|military|"
                r"fighter\s+jet|downed|dramas?|suspect|arrest\w*|police|prosecutors?|sanctions?|boxing|boxer|"
                r"cruiserweight|heavyweight|trump|biden|putin|netanyahu|zelensky|modi)\b"),
)
ADULT_RE = [(name, re.compile(rx, re.I)) for name, rx in ADULT_RULES]

# 2) 초2~3이 재미있고 유익하게 읽을 주제 — 걸린 주제마다 가점한다.
KID_GROUPS = (
    ("동물·자연", 12, r"동물|고양이|강아지|새끼|멸종|서식지|숲|바다|산호|꿀벌|나비|공룡|화석|식물|꽃|나무|"
                     r"반려|펭귄|고래|거북|판다|늑대|곤충|개구리|원숭이|사막|빙하|정글|열대|"
                     r"국립공원|야생|물고기|상어|코끼리|기린|다람쥐|조류|부화|알을"),
    ("우주", 12, r"우주|화성(?!시)|태양|행성|은하|망원경|로켓|위성|소행성|혜성|외계|우주인|(?<![A-Za-z])ISS(?![A-Za-z])|"
               r"누리호|다누리|NASA|우주정거장|항성|별자리|탐사선"),
    ("과학·발명", 10, r"과학|실험|발명|연구|로봇|인공지능|(?<![A-Za-z])AI(?![A-Za-z])|반도체|배터리|신기술|"
                    r"(?<![A-Za-z0-9])3D(?![A-Za-z])|자율주행|드론|신소재|전기차|에너지|박사|화학|물리|생물"),
    ("환경·기후", 12, r"기후|환경|재활용|분리수거|태양광|풍력|탄소|온난화|미세먼지|친환경|"
                    r"에너지\s*절약|폭염|한파|가뭄"),
    ("역사·문화·예술", 10, r"역사|유물|박물관|문화재|발굴|조선|고구려|신라|백제|전통|미술|예술|그림|음악|"
                        r"공연|전시|축제|도서관|동화|그림책|작가|한글|유네스코"),
    ("스포츠", 8, r"축구|야구|농구|배구|올림픽|패럴림픽|수영|마라톤|신기록|우승|결승|월드컵|챔피언|선수|경기장|체조|"
               r"유도|바둑|핸드볼|배드민턴|탁구|양궁|펜싱|피겨|씨름"),
    ("아이 생활·경제", 12, r"용돈|저축|(?<![가-힣])은행|화폐|동전|지폐|(?<![가-힣])마트|장보기|장바구니|물가|과일|채소|"
                        r"우유|간식|급식|가게|견학|놀이|장난감|식품|요리|재래시장|전통시장|장터"),
    ("어린이·학교", 14, r"어린이|초등|(?<![대중고])학생|(?<!대)학교|방학|숙제|선생님|친구|독서|책\s*읽기|교실|수업"),
    ("세계·흥미", 8, r"기네스|신기하|놀라운|비밀|가장\s*빠른|가장\s*큰|가장\s*작은|세계\s*최초|이색"),
)
KID_RE = [(name, weight, re.compile(rx, re.I)) for name, weight, rx in KID_GROUPS]
# 영문 제목·요약용 (BBC Newsround·TIME for Kids 같은 영문 어린이 매체)
KID_GROUPS_EN = (
    ("동물·자연", 12, r"\b(?:animals?|penguins?|whales?|dogs?|cats?|dolphins?|giraffes?|tigers?|pandas?|bees?|"
                     r"sharks?|wildlife|species|habitat|fossils?|dinosaurs?|plants?|trees?|nature|birds?|insects?)\b"),
    ("우주", 12, r"\b(?:space|nasa|moon|mars|planet|astronaut|rocket|telescope|satellites?|galaxy|asteroids?|comet|eclipse)\b"),
    ("과학·발명", 10, r"\b(?:science|scientists?|experiment|inventions?|robots?|AI|technology|engineers?|3D|drone|drones)\b"),
    ("환경·기후", 12, r"\b(?:climate|environment|recycl\w*|solar|carbon|pollution|endangered|conservation|weather)\b"),
    ("역사·문화·예술", 10, r"\b(?:history|museum|art|music|festival|library|author|theatre|theater|dance|paintings?)\b"),
    ("스포츠", 8, r"\b(?:football|soccer|baseball|basketball|volleyball|olympic|olympics|swimming|marathon|champion|world cup)\b"),
    ("아이 생활·경제", 12, r"\b(?:pocket money|savings?|banks?|coins?|shops?|market|fruit|vegetables?|snacks?|lunch|toys?|money)\b"),
    ("어린이·학교", 14, r"\b(?:kids?|children|schools?|pupils?|students?|holidays?|homework|teacher|reading|books?)\b"),
)
KID_RE_EN = [(name, weight, re.compile(rx, re.I)) for name, weight, rx in KID_GROUPS_EN]
# 어린이를 위해 만든 매체는 기본 가점
KID_SOURCE_BONUS = {"어린이동아": 26, "어린이경제신문": 26, "과학향기 for Kids": 20,
                    "TIME for Kids": 22, "BBC Newsround": 22,
                    "Science News Explores": 16, "News for Kids": 22}
# 기업·기관 보도자료(PR)는 아이가 읽을 뉴스가 아니므로 감점
PR_RE = re.compile(r"㈜|\(주\)|주식회사|대표이사|원장|협회|장학지원|업무협약|밝혔다|진행했다|지원한다|모집|"
                   r"보도자료|입주|분양|할인|이벤트|홍보|캠페인|자격증|교육과정|클래스", re.I)

# 3) 기업 홍보성 기사 — 회사가 자기 소식을 알리는 글은 아이 신문에 싣지 않는다 (2026-12-08).
#    제목·요약에 아래 모양이 보이면 후보에서 아예 뺀다.
#    구분해 둔 기준: 홍보는 '회사·브랜드가 무엇을 내놓고 무엇을 열었다'는 말로 나타난다.
#    (반대로 박물관·과학관·국립기관이 여는 전시는 '개최한다'만으로는 홍보로 보지 않는다 —
#     아이가 배울 것이 있는 기사까지 걷어 내면 안 되기 때문.)
PROMO_HARD = (
    ("단순 성금·기부",
     r"(?:성금|기탁|기부금|후원금|장학금)[^.]{0,20}\d[\d,\.]*\s*(?:억|만)\s*원?"
     r"|\d[\d,\.]*\s*(?:억|만)\s*원[^.]{0,20}(?:성금|기탁|기부금|후원금)"
     r"|(?:이웃사랑|사랑의\s*나눔|희망\s*\d{4}\s*나눔)\s*(?:성금|나눔|캠페인)"),
    ("브랜드 협업·테마 행사",
     r"(?:협업|콜라보|컬래버|제휴)[^.]{0,20}(?:테마|공간|전시|행사|상품|프로모션|이벤트|체험)"),
    ("제품·컬렉션 홍보",
     r"컬렉션|신제품|신상품|한정판|리미티드|팝업\s*스토어|플래그십|브랜드\s*(?:전시|체험|행사|매장)"),
    ("할인·판촉 행사",
     r"할인|경품|사은품|프로모션|쿠폰|덤증정|무료\s*증정"),
    ("신제품 출시",
     r"(?:출시|론칭|런칭)\s*(?:한다|했다|할\s*예정|를\s*앞두고|기념)"),
)
PROMO_HARD_RE = [(name, re.compile(rx, re.I)) for name, rx in PROMO_HARD]
# 아이들이 모은 성금·기부는 나눔 소식으로 남긴다 (회사 성금만 걷어 낸다).
KIDS_GIVING_RE = re.compile(
    r"(?:어린이|초등학생|초등학교|학생|학교|동아리|반)[\s\S]{0,25}?(?:성금|기부|모금)", re.I)
# 홍보 색이 짙지만 그 자체로는 뉴스일 수도 있는 모양 — 점수만 깎는다.
PROMO_SOFT_RE = (
    re.compile(r"(?:㈜|\(주\)|주식회사|그룹|백화점|면세점|아울렛|호텔|리조트|전망대|타워|브랜드|기업)"
               r"[^.]{0,30}(?:개최|운영|진행|선보|마련|기념|오픈)", re.I),
    re.compile(r"공동기획|협찬|체험단|서포터즈|이벤트|기념품|굿즈", re.I),
)
# `auto` 피드의 기사를 분야로 나눌 때 보는 말 (점수가 같으면 이 순서로 정한다)
FIELD_HINTS = (
    ("sport", r"축구|야구|농구|배구|올림픽|패럴림픽|마라톤|수영|신기록|우승|결승|월드컵|챔피언|선수"),
    ("sci", r"우주|화성(?!시)|태양|행성|로켓|위성|망원경|과학|실험|발명|연구|로봇|인공지능|(?<![A-Za-z])AI(?![A-Za-z])|"
            r"동물|식물|멸종|공룡|화석|바다|숲|기후|환경|재활용|에너지|반도체|배터리"),
    ("eco", r"용돈|저축|(?<![가-힣])은행|화폐|동전|(?<![가-힣])마트|장보기|물가|과일|채소|급식|가격|경제|재래시장"),
    ("world", r"역사|유물|박물관|문화재|미술|음악|축제|그림책|동화|도서관|공연"),
)
FIELD_HINT_RE = {field: re.compile(rx, re.I) for field, rx in FIELD_HINTS}
# 제목이 분야를 말해 주지 않는 '책 소개' 기사 — '과학동화'라는 한 마디로 과학·우주가 되지 않게.
BOOK_INTRO_RE = re.compile(r"동화|그림책|출간|펴냈|출판|신간|시리즈|작가|보고서|동시집|이야기책|책을")


def adult_reason(title: str, description: str = ""):
    """어른 주제면 (분류, 걸린 말), 아니면 ('', '')."""
    for name, rx in ADULT_RE:
        match = rx.search(title or "") or rx.search(description or "")
        if match:
            return name, match.group(0)
    return "", ""


# 공지·안내·마감 글 — 매체가 독자에게 남기는 알림은 기사가 아니다(예: 어린이경제신문 `[공지] …도서 발송 명단`).
NOTICE_TITLE_RE = re.compile(
    r"^\s*[\[\(（]\s*(?:공지|알림|안내|마감|이벤트|당첨자?|정정)\s*[\]\)）]|^\s*(?:공지|알림)\s*[:·]")


def promo_reason(title: str, description: str = ""):
    """기업 홍보성 기사면 (분류, 걸린 말), 아니면 ('', '').

    아이가 읽을 뉴스가 아닌 '회사 소식'을 후보에서 떼어 내는 자리다.
    제목을 먼저 보고, 없으면 요약문까지 본다(제목이 주제를 가장 잘 보여 준다).
    단, 아이들이 모은 성금을 전하는 기사처럼 아이가 주인공인 나눔 소식은 남긴다.
    """
    notice = NOTICE_TITLE_RE.search(title or "")
    if notice:
        return "공지·안내", notice.group(0)
    for text in (title or "", description or ""):
        for name, rx in PROMO_HARD_RE:
            match = rx.search(text)
            if not match:
                continue
            if name == "단순 성금·기부" and KIDS_GIVING_RE.search(f"{title} {description}"):
                continue
            return name, match.group(0)
    return "", ""


def blocked_reason(title: str, description: str = ""):
    """후보에서 빼야 할 기사인지 — 어른 주제거나 기업 홍보성이면 이유를 준다."""
    reason = adult_reason(title, description)
    if reason[0]:
        return reason
    return promo_reason(title, description)


# 3) 지식·원리형 기사 — 과학·자연·기술·사회의 '왜·어떻게'를 다루는 기사.
#    주말 OX 가 일정·숫자 암기가 아니라 원리 문제가 되려면, 이번 주 기사에 이런 기사가
#    최소 한 편은 있어야 한다. collect() 가 매일 이 여부를 보고 지식형 후보를 앞세운다.
KNOWLEDGE_STRONG = re.compile(
    r"원리|현상|기후|온난화|엘니뇨|우주|천문|과학|기술|발명|연구|실험|뇌|심리|생태|진화|"
    r"화학|물리|생물|에너지|양자|암호|인공지능|(?<![A-Za-z])AI(?![A-Za-z])|로봇|반도체|배터리|"
    r"면역|유전|중력|전기|엔진|자동차|우정|감정|기억|수면|소화|광합성|진공|부력|마찰|"
    r"동물|식물|숲|바다|멸종|서식지")
KNOWLEDGE_SOCIAL = re.compile(
    r"법|제도|규정|경제|화폐|역사|문화|환경|사회|시민|권리|면허|세금|은행|저축")
KNOWLEDGE_SOCIAL_HITS = 2


def is_knowledge_article(article) -> bool:
    """과학·자연·기술·사회의 원리·개념을 풀어 주는 '지식형' 기사인가.

    과학 분야는 그대로 지식형으로 보고, 다른 분야는 제목·소개·낱말에 과학·기술 말이
    한 번이라도 나오거나, 법·제도·경제 같은 사회 개념 말이 두 번 이상 나오면 지식형으로 본다.
    (스포츠는 경기 결과가 중심이라 원리 문제가 나오기 어려워 제외한다.)
    """
    if (article.get("field") or "") == "sci":
        return True
    if (article.get("field") or "") == "sport":
        return False
    text = " ".join([
        article.get("title") or "",
        article.get("deck") or article.get("description") or "",
        " ".join(w.get("w", "") for w in (article.get("words") or [])),
        " ".join((article.get("body") or [])[:2]),
    ])
    if KNOWLEDGE_STRONG.search(text):
        return True
    return len(set(KNOWLEDGE_SOCIAL.findall(text))) >= KNOWLEDGE_SOCIAL_HITS


def kid_score(title: str, description: str = "", source: str = "") -> int:
    """초2~3이 읽을 만한 주제일수록 높은 점수. 어른 주제는 collect() 에서 이미 걸러진다.

    제목에 있는 말이 그 기사의 주제를 가장 잘 보여 주므로 제목 가중치를 높게 준다.
    요약에만 스쳐 나온 말(예: 협찬사 ‘하나은행’, ‘스마트워치’, ‘화성시청’)은 점수를 조금만 준다.
    """
    title, description = title or "", description or ""
    score = 0
    for group in (KID_RE, KID_RE_EN):
        for _name, weight, rx in group:
            t_hits = len(set(rx.findall(title)))
            d_hits = len(set(rx.findall(description)))
            if t_hits:
                score += weight + min(t_hits - 1, 2) * 2
                if d_hits:
                    score += 2
            elif d_hits >= 2:      # 제목엔 없어도 요약에 두 번 나오면 주제로 본다
                score += weight // 2
    score += KID_SOURCE_BONUS.get(source, 0)
    text = f"{title} {description}"
    pr = len(set(PR_RE.findall(text)))
    if pr:
        score -= 10 + min(pr - 1, 3) * 6
    soft = {m.group(0) for rx in PROMO_SOFT_RE for m in [rx.search(text)] if m}
    if soft:                      # 기업 행사·판촉 색이 짙으면 점수를 더 깎는다
        score -= min(15 + 5 * (len(soft) - 1), 30)
    return score


def _field_words(field: str, text: str):
    """그 분야 낱말이 글에 몇 가지로 나왔는지(같은 낱말은 한 번만)."""
    return {match.group(0) for match in FIELD_HINT_RE[field].finditer(text or "")}


def guess_field(title: str, description: str = "") -> str:
    """여러 분야가 섞인 피드(어린이동아)의 기사 하나에 분야를 붙인다.

    제목에 나온 말을 세 배로 세고, 요약에만 스쳐 나온 말은 한 번으로 센다. 요약에서
    설명을 덧붙이다 나온 말 한 마디(‘뇌과학’의 ‘과학’)로 분야가 정해지지 않게 하려는 것이다.
    제목이 분야를 말해 주지 않는 책·동화 소개 기사는 세상·문화(책 이야기)로 본다.
    """
    title, description = title or "", description or ""
    scores = {}
    for field, _rx in FIELD_HINTS:
        in_title = _field_words(field, title)
        in_desc = _field_words(field, description) - in_title
        score = 3 * min(len(in_title), 3) + min(len(in_desc), 3)
        if score:
            scores[field] = score
    if not scores:
        return "world"
    if BOOK_INTRO_RE.search(title) and not any(_field_words(f, title) for f, _ in FIELD_HINTS):
        return "world"
    best = max(scores.values())
    for field, _rx in FIELD_HINTS:          # 점수가 같으면 위에 있는 분야로
        if scores.get(field) == best:
            return field
    return "world"


# 지면 구성 (2026-12-18 사용자 확정): 1면 미션 기사 1편 + 아래 기사 2편 = 하루 3편.
#   · 세 편이 같은 분야로 몰리지 않게 먼저 한 분야에 한 편씩 고른다
#     (1면은 sci·eco·world·think 를 돌아가며, 스포츠는 아래 기사로만 들어간다).
#   · 정말 모자란 날에만 한 분야 2편까지 열고, 그래도 안 되면 상한을 푼다.
FIELD_CAP = {"sci": 1, "world": 1, "sport": 1, "eco": 1, "think": 1}
FIELD_CAP_RELAXED = {f: 2 for f in FIELD_CAP}
# 함께 쓰는 칸 — 지금은 없다(분야마다 따로 센다). 예전 규칙과 같은 자리를 비워 둔다.
FIELD_SHARED_CAP = ()
FIELD_SHARED_CAP_RELAXED = ()
MAX_TOTAL = 3                 # 1면 1편 + 아래 기사 2편
# 장문 기사가 정말 모자란 날에만 쓰는 마지막 상한(이때는 분야가 겹쳐도 3편을 채운다)
FIELD_CAP_LAST = {f: MAX_TOTAL for f in FIELD_CAP}
# 이번 주에 지식·원리형 기사가 아직 없을 때 과학·기술·상식 후보에 더하는 점수
KNOWLEDGE_PICK_BONUS = 45
MAX_SHORTS = 2                # 사진·단신 2건(2026-12-18 사용자 확정)
WINDOW_HOURS = 96
SHORT_WINDOW_HOURS = 10 * 24  # 사진·단신(APOD)은 하루 한 장뿐이라 96시간 창을 넘겨도 후보로 남긴다(r18)
                              # r24 — 지난 지면에 안 쓴 '새' 단신 소스를 찾는 창을 7일에서 10일로 넓혔다
SHORT_REPEAT_DAYS = 7         # 최근 7일 지면(archive 7개)에 실린 사진·단신은 다시 싣지 않는다(r20)
SHORT_AVOID_DAYS = 30         # 7일이 지난 사진·단신도 30일 안에는 같은 사진·같은 소스로 다시 쓰지 않는다(r24)
SHORT_ARCHIVE_DAYS = 30       # 최근 7일 밖에서 다시 쓸 수 있는 지난 사진을 찾는 범위(r22)
SHORT_FALLBACK_MIN_DAYS = 10  # 폴백 사진도 이만큼은 지난 것만 — 8일 만에 돌아온 '딥 안드로메다'를 막는다(r24)
SHORT_SOURCE_MAX = 1          # 사진·단신 2건이 한 매체 사진으로만 채워지지 않게 매체당 1건까지
                              # (그 매체 사진뿐인 날은 아래에서 상한을 풀고 채운다 — r19 규칙을 2건에 맞춤)
# 필독·1면에 싣는 기사는 장문(4문단)이어야 한다 — 단신·영상 소개·짧은 요약은 제외.
MIN_DESCRIPTION = 80   # 후보 단계: 이보다 짧은 피드 요약은 필독 후보로 쓰지 않는다
MIN_BODY_PARAS = 4     # 결과물 단계: 본문이 4문단 미만이면 1면·필독에서 배제
MIN_BODY_CHARS = 450   # 결과물 단계: 본문이 450자 미만이면 1면·필독에서 배제
# (2026-12-11 사용자 확정: 600자는 너무 높아 345호가 2편으로 줄었다. 편집 모델이 450~600자로
#  쓴 날에도 지면이 비지 않게 하한을 450자로 낮추되, 프롬프트의 목표 분량은 650~800자로 둔다.)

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


# 시간대 표기가 없는 국내 피드 날짜(`2026-12-18 08:00:00`) — feedparser 는 이런 날짜를 UTC 로 잡아
# 9시간 뒤로 밀어 둔다. 어린이동아·헬로디디·어린이경제신문이 이 꼴이라 KST 로 읽는다(2026-12-18).
# (어린이동아 아침 8시 기사가 늘 '미래' 기사가 되어 그날 지면에서 빠지던 것도 이 때문이다.)
NAIVE_KST_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?$")


def entry_time(entry):
    raw = (entry.get("published") or entry.get("updated") or "").strip()
    if raw and NAIVE_KST_DATE_RE.match(raw):
        try:
            return datetime.fromisoformat(raw.replace("T", " ")).replace(tzinfo=KST).astimezone(timezone.utc)
        except ValueError:
            pass
    for key in ("published_parsed", "updated_parsed"):
        value = entry.get(key)
        if value:
            try:
                return datetime(*value[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    if raw:
        try:
            return parsedate_to_datetime(raw).astimezone(timezone.utc)
        except Exception:
            pass
    return None


def clean_image_url(url: str) -> str:
    """사진 주소에 섞여 온 HTML 엔티티(&#038; · &amp;)를 & 로 되돌린다.

    TIME for Kids RSS 의 media:thumbnail 은 `?w=150&#038;h=150&#038;crop=1` 처럼
    숫자 엔티티가 그대로 온다(r28). 그대로 두면 주소의 쿼리가 `w=150&amp;#038;h=150`
    으로 깨져 사진 크기·자르기 파라미터가 먹지 않는다. 두 번 감싸 온 경우까지
    풀도록 값이 그대로일 때까지 몇 번 돌린다.
    """
    text = str(url or "").strip()
    for _ in range(3):
        fixed = html.unescape(text)
        if fixed == text:
            break
        text = fixed
    return text.strip()


def entry_image(entry):
    value = ""
    for content in entry.get("content", []) or []:
        value = content.get("value", "") or ""
        if value:
            break
    match = re.search(r'<img[^>]+src="([^"]+)"', value)
    if match:
        return clean_image_url(match.group(1))
    for thumb in entry.get("media_thumbnail", []) or []:
        if thumb.get("url"):
            return clean_image_url(thumb["url"])
    return ""


# ---------------------------------------------------------------------------
# 어린이동아 사진 단신 (2026-12-14 사용자 승인: "열어둬")
#   어린이동아 '사진' 지면은 AP 통신 사진 한 장에 두어 문장 설명을 붙인 단신이다.
#   피드 요약은 영어 사진 설명 + `지역=AP뉴시스 >> 날짜 지역.` 데이터라인으로 시작하고
#   한국어 설명은 300자에서 잘려 온다. → 원문 페이지에서 사진(og:image)과 한국어 설명
#   (articleBody)을 한 번에 받아 단신 후보로 쓴다. 사진이 없으면 단신으로 싣지 않는다.
DONGA_PHOTO_SOURCE = "어린이동아"
DONGA_PHOTO_MARK_RE = re.compile(
    r"=\s*(?:AP\s*뉴시스|AP\s*뉴스|AP|로이터|신화사?|AFP|EPA)\s*>>")
DONGA_DETAIL_CACHE = {}
# '9일 (미국 콜로라도 주) 덴버.' 처럼 사진 설명 앞에 붙는 데이터라인 — 단신 줄에서는 뺀다.
# ('7일 (영국) 런던 중심부 화이트홀에 있는 그위디르 하우스 벽면.' 처럼 길게 붙는 날도 있다)
DATELINE_RE = re.compile(r"^\d{1,2}일\s")


def is_donga_photo_brief(source, description=""):
    """어린이동아 '사진' 지면의 사진 단신인지.

    어린이동아 사진 단신은 AP 통신 사진 한 장에 두어 문장 설명을 붙인 기사라, 피드 요약이
    영어 사진 설명으로 시작하고 `지역=AP뉴시스 >> 날짜 지역.` 데이터라인이 뒤따른다.
    (예: 'A couple looks at a display … 2026. Denver=AP뉴시스>> 9일 (미국 콜로라도 주) 덴버.')
    같은 매체의 보통 기사는 한국어로 시작하므로, 이 두 신호로 사진 단신만 골라낸다.
    """
    if (source or "") != DONGA_PHOTO_SOURCE:
        return False
    text = clean_text(description or "")
    if not text or not re.match(r"[A-Za-z]", text):
        return False
    if DONGA_PHOTO_MARK_RE.search(text[:600]):
        return True
    # 사진 설명이 길어 요약에서 데이터라인이 잘려 온 날 — 첫 한글 앞까지가 영어 문장이면 사진 단신으로 본다.
    head = re.split(r"[가-힣]", text, maxsplit=1)[0]
    return len(re.findall(r"[A-Za-z][A-Za-z'’-]+", head)) >= 12


def is_short_item(item):
    """NASA image-article·APOD, 어린이동아 사진처럼 사진 한 장과 2~3줄로 끝나는 단신인지."""
    link = normalize_link(item.get("link", ""))
    title = (item.get("title") or "").lower()
    if item.get("source") == "NASA":
        if "/image-article/" in link or "/apod-" in link or title.startswith("apod:"):
            return True
    if item.get("photo_brief") and item.get("source") == DONGA_PHOTO_SOURCE:
        return True
    return is_donga_photo_brief(item.get("source"), item.get("description"))


# ---------------------------------------------------------------------------
# NASA APOD 정리 (2026-12-08)
#   NASA 메인 피드의 APOD 요약에는 science.nasa.gov 홈페이지 메뉴(APOD·Archive·제출·검색·달력·RSS…)와
#   "Astronomy Picture of the Day" 소개 문구가 함께 딸려 오고, 정작 천문 설명은 잘려 있다.
#   → 홈페이지 메뉴·소개 문구·'Explanation:' 머리말·'내일의 사진' 꼬리를 걷어 내고,
#     설명은 깨끗한 APOD 피드(apod-basic)에서 가져온다.
# ---------------------------------------------------------------------------
BLOCK_TAG_RE = re.compile(
    r"</?(?:p|div|br|li|ul|ol|h[1-6]|tr|td|table|section|figure|figcaption|blockquote)\b[^>]*>",
    re.I,
)
APOD_NAV_EN = re.compile(
    r"(?:Today['’]?s\s+APOD\s+)?Archive\s+Submissions\s+Index\s+Search(?:\s+Calendar)?"
    r"\s+RSS\s+Education(?:\s+About)?\s+Discuss", re.I)
APOD_NAV_KO = re.compile(
    r"아카이브\s*제출(?:\s*색인)?\s*검색(?:\s*달력)?\s*RSS(?:\s*교육)?(?:\s*정보)?\s*(?:소개\s*)?(?:토론)?")
APOD_INTRO_RE = re.compile(
    r"(?:Discover\s+the\s+cosmos!\s*)?(?:Each\s+day\s+a\s+different\s+image\s+or\s+photograph"
    r"[\s\S]{0,220}?professional\s+astronomer\.?"
    r"|Discover\s+the\s+cosmos!"
    r"|우주를\s*발견하세요!"
    r"|(?:매일매일|매일\s*매일)[\s\S]{0,200}?소개됩니다\.?)", re.I)
APOD_TAIL_RE = re.compile(r"(?:Tomorrow['’]?s\s+[Pp]icture|내일의\s*사진)\s*[:：].*$", re.S)
# 'APOD: 2026 December 5 –', 'APOD: 2026년 12월 6일:' 같은 머리표
APOD_DATE_RE = re.compile(
    r"APOD\s*[:：]?\s*(?:\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일"
    r"|\d{4}\s+(?:January|February|March|April|May|June|July|August|September|October|November|"
    r"December)\s+\d{1,2})\s*[:：–\-—]?\s*",
    re.I)
# 남은 메뉴 토막을 가려내는 말들 — 설명 문장에서는 나타나지 않는다.
APOD_JUNK_WORDS_RE = re.compile(
    r"(?:APOD|Science|Today'?s|Archive|Submissions|Index|Search|Calendar|RSS|Education|About|"
    r"Discuss|Astronomy\s+Picture|Picture\s+of\s+the\s+Day|아카이브|제출|색인|검색|달력|교육|정보|소개|토론|"
    r"천문학|오늘의|사진)", re.I)
APOD_FEED = "https://science.nasa.gov/feed/apod-basic/"
APOD_INDEX = {}


def strip_html(raw: str) -> str:
    """태그를 걷어 낸다. 문단·줄바꿈 태그는 띄어쓰기로, 글자 꾸밈 태그는 붙여서.

    APOD 설명은 <a>…</a>로 낱말이 이어지므로 'Earth -based'처럼 틈이 생기지 않게 한다.
    """
    text = BLOCK_TAG_RE.sub(" ", raw or "")
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text)


def tidy_text(text: str) -> str:
    """공백·구두점 주변을 정리한다."""
    text = re.sub(r"\s+", " ", text or "")
    text = re.sub(r"\s+([,.;:!?…])", r"\1", text)
    text = re.sub(r"([(\[])\s+", r"\1", text)
    text = re.sub(r"\s+([)\]])", r"\1", text)
    return text.strip()


def is_apod(item) -> bool:
    """NASA 오늘의 천문사진(APOD) 기사인지."""
    link = normalize_link(item.get("link", ""))
    title = (item.get("title") or "").lower()
    return "/apod-" in link or title.startswith("apod:")


def clean_apod_title(title: str) -> str:
    """APOD 제목에서 'APOD:', 날짜, 앞뒤의 대시·콜론 같은 군더더기를 걷어 낸다.

    'APOD: 2026 December 5 – MESSENGER’s First Day' → 'MESSENGER’s First Day'
    '– 메신저의 첫날' → '메신저의 첫날'
    """
    text = tidy_text(clean_text(title))
    text = re.sub(r"^\s*APOD\s*[:：]?\s*", "", text, flags=re.I)
    text = APOD_DATE_RE.sub(" ", text).strip()
    text = re.sub(r"^\s*\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일\s*", "", text)
    text = re.sub(r"^\s*\d{4}\s+[A-Za-z]{3,9}\s+\d{1,2}\s*", "", text)
    text = re.sub(r"^[\s\-–—−:~·•|,、.…]+", "", text)
    text = re.sub(r"[\s\-–—−:~·•|,、…]+$", "", text)
    return text.strip()


def _is_apod_junk_line(line: str) -> bool:
    """홈페이지 메뉴가 남긴 토막인지 — 메뉴 낱말을 걷어 내면 쓸 말이 거의 없다."""
    stripped = APOD_JUNK_WORDS_RE.sub(" ", line or "")
    words = re.findall(r"[0-9A-Za-z가-힣]+", stripped)
    return len(words) < 4


def clean_apod_description(text: str) -> str:
    """APOD 요약에서 홈페이지 메뉴·소개 문구를 걷어 내고 천문 설명 문장만 남긴다."""
    text = strip_html(text)
    # 피드가 잘린 자리(…) 앞의 제목·메뉴 토막을 먼저 날린다.
    cut = re.match(r"^.{0,300}?(?:…|\.\.\.)(?=\s|$)", text)
    if cut and not re.search(r"[.!?。]", cut.group(0)[:-1]):
        text = text[cut.end():]
    text = APOD_NAV_EN.sub(" ", text)
    text = APOD_NAV_KO.sub(" ", text)
    text = re.sub(r"(?:Today['’]?s\s+APOD|오늘의\s*APOD)", " ", text, flags=re.I)
    text = re.sub(r"(?:APOD\s*)?Astronomy\s*Picture\s*of\s*the\s*Day", " ", text, flags=re.I)
    text = re.sub(r"(?:APOD\s*)?천문학\s*오늘의\s*사진", " ", text)
    text = APOD_INTRO_RE.sub(" ", text)
    text = APOD_TAIL_RE.sub(" ", text)
    text = re.sub(r"(?:Explanation|설명)\s*[:：]", " ", text, flags=re.I)
    text = APOD_DATE_RE.sub(" ", text)
    text = tidy_text(text)
    lines = [line for line in sentences(text) if not _is_apod_junk_line(line)]
    return tidy_text(" ".join(lines))


def apod_index():
    """깨끗한 APOD 피드에서 링크별 (제목, 설명)을 모아 둔다. 실패하면 지금까지 모은 것만."""
    if APOD_INDEX:
        return APOD_INDEX
    parsed, _error = fetch_feed(APOD_FEED)
    if parsed is None:
        return APOD_INDEX
    for entry in parsed.entries:
        link = normalize_link(entry.get("link", ""))
        if not link:
            continue
        APOD_INDEX[link] = {
            "title": clean_apod_title(entry.get("title", "")),
            "description": clean_apod_description(entry.get("summary", "")),
        }
    print(f"  · APOD 설명 {len(APOD_INDEX)}건 확보", file=sys.stderr)
    return APOD_INDEX


def enrich_apod(item, index=None):
    """APOD 후보의 제목·설명을 깨끗한 피드의 것으로 바꾸고, 남은 군더더기를 걷어 낸다."""
    fresh = (index or {}).get(normalize_link(item.get("link", ""))) or {}
    if fresh.get("title"):
        item["title"] = fresh["title"]
    if fresh.get("description"):
        item["description"] = fresh["description"]
    item["title"] = clean_apod_title(item.get("title", "")) or item.get("title", "")
    item["description"] = clean_apod_description(item.get("description", ""))
    if re.search(r"[가-힣]", item["title"]):
        item["english"] = False
    return item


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
            image = clean_image_url(match.group(1))
    except Exception:
        image = ""
    OG_CACHE[url] = image
    return image


# ---------------------------------------------------------------------------
# HTML 기사 목록 피드 (RSS 가 없는 매체 — 목록 페이지의 기사 카드를 직접 읽는다)
#   동아사이언스 닷컴(과학동아·수학동아 발행사)은 RSS 가 없다. /ko/news 첫 페이지의
#   기사 카드에서 제목·요약·날짜·사진을 읽어 feedparser 결과와 같은 모양(entries)으로 돌려준다.
#   (2026-12-18 실측: 200 OK · 카드 20건 · 요약 130~150자 · 날짜 YYYY.MM.DD · 기사 본문 공개)
# ---------------------------------------------------------------------------
DONGASCIENCE_NEWS = "https://www.dongascience.com/ko/news"
DONGASCIENCE_DEFAULT_IMAGE = "news-og.jpg"      # 기사 사진이 없을 때 붙는 자리표시 그림


class ParsedFeed:
    """feedparser 결과처럼 `.entries` 만 있는 최소 껍데기."""

    def __init__(self, entries):
        self.entries = entries


def parse_dongascience_list(page: str):
    """동아사이언스 닷컴 /ko/news 목록 HTML → feedparser entry 모양의 목록."""
    entries = []
    parts = re.split(r'<a href="(/ko/news/\d+)"', page or "")
    for i in range(1, len(parts) - 1, 2):
        link = "https://www.dongascience.com" + parts[i]
        seg = parts[i + 1]
        title_tag = re.search(r"<h3[^>]*>(.*?)</h3>", seg, re.S)
        date_tag = re.search(r">\s*(\d{4})\.(\d{2})\.(\d{2})\s*<", seg)
        if not title_tag or not date_tag:
            continue
        title = clean_text(title_tag.group(1))
        if not title:
            continue
        desc_tag = re.search(r'<p[^>]*class="[^"]*leading-\[150%\][^"]*"[^>]*>(.*?)</p>', seg, re.S)
        description = clean_text(desc_tag.group(1)) if desc_tag else ""
        try:
            published = datetime(int(date_tag.group(1)), int(date_tag.group(2)), int(date_tag.group(3)),
                                 tzinfo=KST).astimezone(timezone.utc)
        except ValueError:
            continue
        image_tag = re.search(r'<img[^>]+src="([^"]+)"', seg)
        image = clean_image_url(image_tag.group(1)) if image_tag else ""
        if DONGASCIENCE_DEFAULT_IMAGE in image:
            image = ""
        entries.append({
            "title": title,
            "link": link,
            "summary": description,
            "published_parsed": published.timetuple()[:6],
            "media_thumbnail": [{"url": image}] if image else [],
        })
    return entries


HTML_FEEDS = {DONGASCIENCE_NEWS: parse_dongascience_list}


def fetch_feed(url: str):
    last_error = None
    html_parser = HTML_FEEDS.get(url)
    for attempt in range(3):
        try:
            response = requests.get(url, headers=UA, timeout=25)
            response.raise_for_status()
            if html_parser:
                return ParsedFeed(html_parser(response.text)), None
            return feedparser.parse(response.content), None
        except Exception as exc:  # noqa: BLE001
            last_error = f"{type(exc).__name__}: {exc}"
            time.sleep(1.5 * (attempt + 1))
    return None, last_error


# 번역 API 가 한도를 넘기면 원문 대신 경고문을 돌려준다(예: MyMemory `MYMEMORY WARNING: …`).
# 그런 응답은 번역이 아니므로 버리고 원문을 그대로 쓴다.
BAD_TRANSLATION_RE = re.compile(
    r"MYMEMORY WARNING|USED ALL AVAILABLE FREE TRANSLATIONS|QUERY LENGTH LIMIT|INVALID (?:LANGUAGE )?PAIR", re.I)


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
        response.raise_for_status()
        data = response.json()
        out = ""
        if isinstance(data, dict):
            out = clean_text(data.get("sentences", [{}])[0].get("trans", ""))
        elif isinstance(data, list):
            if data and isinstance(data[0], list):
                out = clean_text(" ".join(str(x[0]) for x in data if x))
            else:
                out = clean_text(" ".join(str(x) for x in data if isinstance(x, str)))
        if out and not BAD_TRANSLATION_RE.search(out):
            return out
    except Exception:
        pass
    try:
        response = requests.get(
            "https://api.mymemory.translated.net/get",
            params={"q": text[:500], "langpair": "en|ko"},
            headers=UA, timeout=20,
        )
        response.raise_for_status()
        out = clean_text(response.json()["responseData"]["translatedText"])
        if out and not BAD_TRANSLATION_RE.search(out):
            return out
    except Exception:
        pass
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
PROMPT = """너는 초등학교 2~3학년(만 8~9세)이 매일 아침 읽는 어린이 신문의 편집장이다.
아래 기사 제목과 요약을 바탕으로, 아이가 혼자 읽어도 이해되는 한국어 기사를 JSON으로 만들어라.

규칙:
- 사실만 쓴다. 원문에 없는 내용을 지어내지 않는다. 숫자·이름·날짜는 원문 그대로.
- 고유명사는 절대 뜻을 풀어 번역하지 않는다. 우주선·탐사 로봇(큐리오시티, 퍼서비어런스, 보이저 등),
  인물, 지명, 기관·대회 이름은 한국어 외래어 표기 그대로 쓴다.
  예) Curiosity → '큐리오시티' (X: '호기심이'), Perseverance → '퍼서비어런스' (X: '인내'), Voyager → '보이저'.
  이름의 뜻을 알려 주고 싶으면 괄호나 한 문장으로 설명만 덧붙이고(예: 큐리오시티(우리말로 '호기심'이라는 뜻)),
  이름 자체를 바꾸거나 별명처럼 부르지 않는다. 같은 이름은 제목·본문·퀴즈에서 표기를 똑같이 맞춘다.
- 무섭거나 자극적인 표현은 쓰지 않는다. 정치·전쟁·주식·사건사고 이야기는 쓰지 않고,
  아이가 알아야 할 사실(무엇이 일어났는지, 왜 재미있고 중요한지)만 담는다.
{voice}
{style}
- why 는 2~3문장으로 '왜 그럴까?'를 초2~3 눈높이로 풀어 준다. why 도 위 문체 규칙을 그대로 따른다.
- quiz 는 2문제: kind="content"는 기사 내용 확인, kind="word"는 낱말 뜻 확인.
  각 문제는 보기 3개, 정답 index(0~2). 문제 문장도 짧게 쓴다.
- 퀴즈는 기사를 꼼꼼히 읽은 초2~3이 충분히 풀 수 있는 수준을 지키되, 본문 첫 줄만 봐도 답이 보이는
  문제는 내지 않는다. 한 번은 생각해야 고를 수 있게 아주 조금만 어렵게 낸다(억지 함정·어른 상식 금지).
  · content: 본문 낱말을 그대로 짝짓는 문제 대신, 기사 속 일이 '왜 그랬는지(까닭)'나
    '그래서 어떻게 되었는지(앞뒤 흐름)', '기사에서 가장 중요한 내용'을 묻는다.
    숫자 하나만 찾으면 되는 문제는 내지 않는다.
  · 보기: 말도 안 되는 오답으로 금방 지울 수 있게 하지 말고, 기사에 나온 다른 낱말이나 헷갈릴 만한
    그럴듯한 오답을 섞는다. 그래도 정답은 하나만 분명히 맞고, 비슷한 보기도 뜻 차이가 분명해야 한다.
  · word: 뜻풀이를 보고 알맞은 낱말을 고르게 하되, 뜻이 비슷해 보이는 낱말을 보기에 함께 두어
    뜻을 정확히 읽어야 고를 수 있게 한다.
- 정답 index 는 문제마다 0·1·2에 골고루 나누어 0만 반복하지 않는다.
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
# 이스케이프하고, 실제로 채울 자리만 {title} {description} {source} {style} {voice} 로 둔다.

# ---------------------------------------------------------------------------
# 문체 — 실제 어린이 신문 기자의 목소리 (2026-12-11)
#   12-11 사용자: "기사문 ai번역 및 4문단 내외 기사 수정할 때 너무 ai문체인 경우가 있어. 신문이 잘 안 읽혀"
#   원인은 모델이 어린이용 글이라고 하면 동화 구연체('~답니다·~지요')와 마무리 되묻기('여러분은 ~?')를
#   습관처럼 붙이는 데 있었다(12-06~12-10 지면 35편 모두 검사에 걸림 · 27편이 '?'로 끝남 ·
#   '~답니다/지요' 145회).
#   → 금지 문체를 이름을 붙여 하나하나 막고, 지향할 문체를 예시와 함께 보여 준다.
#   검사는 아래 ai_style_report() 가 다시 한 번 본다(금지 표현이 남으면 한 번 더 다듬게 시킨다).
# ---------------------------------------------------------------------------
VOICE_RULES = """문체 — 실제 어린이 신문(어린이동아·소년한국일보) 기자가 초2~3 독자에게 전하듯 담백하게 쓴다.
아래 금지 문체는 '느낌이 비슷할 때'가 아니라 '한 번도 쓰지 않는다'는 뜻이다.

[금지 1] 동화 구연체 — '~답니다', '~이랍니다', '~랍니다', '~이지요', '~했지요', '~거든요', '~더라고요'.
  (예: '찾아냈답니다' → '찾아냈어요' / '신비로운 도서관이지요' → '신비로운 도서관이에요')
[금지 2] 마무리 되묻기 — 문단 끝·기사 끝에서 '여러분은 ~?', '~하지 않나요?', '어떤가요?' 하고 묻는 것.
  기사 전체에서 물음표를 쓰지 않는다. 마지막 문단은 무슨 일이 있었고 앞으로 어떻게 되는지로 끝맺는다.
[금지 3] 교훈·권유 — '~을 통해 ~의 소중함을 알게 되었답니다', '~해 보는 건 어떨까요?', '여러분도 ~할 수 있을 거예요'.
  기사는 가르치거나 권하지 않고, 무슨 일이 있었는지만 전한다.
[금지 4] 미사여구 — '아주 특별한', '정말 멋진', '놀라운', '신비로운', '마법 같은', '빛나는', '잊지 못할',
  '감동적인', '가슴이 뛰는'. 대신 누가·언제·어디서·무엇을·얼마나 했는지 구체적인 사실로 쓴다.
  과장 부사('정말·아주·무척·너무·참')는 한 문단에 하나까지만 쓴다.
[금지 5] 번역투 — '~에 의해 ~되었다', '~를 가지고 있는', '~하는 것이 가능하다', '~에 대한 ~',
  '~라는 사실을 알 수 있다', '그것은 ~이다'. 한국어 어순(주어-목적어-서술어)으로 쓴다.
  (예: '과학자들에 의해 발견되었다' → '과학자들이 찾아냈어요')

[분량] 4문단 전체를 650~800자로 쓴다. 한 문단은 3~4문장(약 150~190자)이다.
  누가·언제·어디서·무엇을·어떻게·왜 했는지를 구체적으로 충분히 담아 쓴다.
  단신처럼 짧게 줄이지 않는다(400자 안팎의 짧은 글은 내지 않는다). 분량을 채우려고 문단을 늘리거나
  같은 말을 두 번 쓰지도 않는다 — 원문에 있는 숫자·이름·까닭을 더 자세히 풀어 쓴다.

[지향 1] 끝맺음은 '~해요 / ~했어요 / ~이에요'로 담백하게. 초2~3이 소리 내어 읽어도 걸리지 않게
  한 문장은 40~50자 안쪽으로 끊고(60자를 넘기지 않는다), 어른 말투의 긴 문장은 두 문장으로 나눈다.
[지향 2] 첫 문단 첫 문장에서 가장 흥미로운 사실부터 바로 꺼낸다. '여러분은 ~을 아시나요?',
  '혹시 ~ 기억하나요?' 같은 도입 질문으로 시작하지 않는다.
  (예: '아프리카 땅속에서 250만 년 전 코끼리 뼈가 나왔어요.')
[지향 3] 문단은 네 개로 1) 가장 중요한 사실 2) 자세한 내용(누가·무엇을·어떻게) 3) 왜 그런지·배경
  4) 앞으로 어떻게 되는지·왜 중요한지 순서로 잇는다. 같은 말을 두 번 하지 않는다.
[지향 4] 사실을 흐리지 않는다. '~인 것 같아요', '~일지도 몰라요'로 추측하지 않고,
  원문이 전한 말일 때만 '~라고 했어요'로 쓴다. 제목·deck 도 같은 문체로 쓴다."""

# 성인 매체(동아일보·매일경제·BBC 등) — 초2~3 눈높이로 쉽게 풀어서 다시 쓴다.
STYLE_DEFAULT = """- 이 기사는 어른 매체 기사다. 초등 2~3학년이 읽을 수 있게 다시 쓰되, 문장은 위 문체 규칙대로 담백하게 쓴다.
- 어려운 한자어·외래어는 처음 나올 때 바로 뒤에 괄호로 쉬운 뜻을 붙인다(예: 서식지(사는 곳)).
  같은 낱말에는 한 번만 붙인다.
- 고유명사는 쉬운 말로 바꾸지 않는다. 우주선·탐사 로봇·인물·지명·기관·대회 이름은
  한국어 외래어 표기 그대로 두고(예: 큐리오시티, 퍼서비어런스, 보이저), 뜻은 괄호나 한 문장으로만 설명한다.
  Curiosity 를 '호기심이'로 옮기는 식의 뜻풀이 번역은 금지한다.
- body 는 정확히 4문단이고, 공백을 포함해 650~800자로 쓴다(읽는 데 3분 정도). 문단마다 3~4문장(150~190자).
- deck 은 첫 문단을 그대로 옮기지 말고 기사의 핵심을 25자 안팎 한 문장으로 새로 쓴다(물음표 없이).
- words 는 기사에 나온 어려운 낱말 3~4개와 초2~3이 이해할 쉬운 뜻."""

# 어린이동아 — 이미 어린이 눈높이 기사이므로 원문의 문체·흐름·표현을 최대한 살려 다듬기만 한다.
# 어린이를 위한 매체(어린이동아·어린이경제신문·과학향기 for Kids) — 이미 어린이 눈높이 기사이므로
# 원문의 문체·흐름·표현을 최대한 살려 다듬기만 한다. (매체 이름은 {source} 자리에 들어간다)
STYLE_KIDS_SOURCE = """- 이 기사는 이미 어린이 눈높이로 쓴 「{source}」 기사다. 성인 매체를 아이용으로 고쳐 쓰는 것이 아니라,
  원문의 문장 흐름·핵심 표현을 그대로 살려 다듬는다. 없던 표현이나 비유를 새로 지어 넣지 않는다.
- 원문에 구연체('~답니다', '~지요')나 마무리 되묻기가 있어도 위 문체 규칙대로 '~해요'체로 고쳐 쓴다.
  사실과 순서는 바꾸지 않는다.
- 기자 이름·사진 설명(캡션)·'관련 기사'·'☞' 안내·구독/저작권 문구 같은 군더더기만 지운다.
- 고유명사(우주선·탐사 로봇·인물·지명·기관·대회 이름)는 원문의 한국어 표기를 그대로 살린다.
  Curiosity 를 '호기심이'처럼 뜻풀이해 별명으로 바꾸지 않는다.
- body 는 원문의 문단 흐름을 이어서 4문단으로 정리하고, 공백을 포함해 650~800자로 쓴다
  (원문이 짧아도 650자에 맞춰 사실을 더 자세히 풀어 쓴다). 첫 문단의 첫 문장도 원문의 사실을 그대로 두되,
  원문이 질문으로 시작하거나 끝나면 그 질문을 옮기지 말고 원문에 있는 사실로 시작하고 맺는다.
- words 는 기사에 나온 어려운 낱말 3개와 초2~3이 이해할 쉬운 뜻."""
# 예전 이름을 찾는 곳이 있어 그대로 둔다.
STYLE_KIDS_DONGA = STYLE_KIDS_SOURCE.format(source="어린이동아")

# ---------------------------------------------------------------------------
# AI·번역체 표시 검사 (2026-12-11)
#   프롬프트로 금지해도 가끔 돌아온다. body·deck·why 를 검사해 금지 문체가 보이면
#   gemini_editorial() 이 한 번 더 다듬기를 부탁하고, 몇 번 걸렸는지 로그에 남긴다.
#   (판정은 '한 번이라도 걸리면'이 아니라 무게를 세어 한다 — 한 낱말 때문에 다시 쓰게 하면
#    무료 한도를 낭비하고 오히려 글이 흐트러진다.)
# ---------------------------------------------------------------------------
AI_STYLE_MARKERS = (
    ("동화 구연체", r"답니다|랍니다|지요|거든요|더라고요"),
    ("미사여구", r"아주 특별한|정말 멋진|놀라운|신비로운|마법 같은|빛나는|잊지 못할|감동적|가슴이 뛰는|소중함"),
    ("교훈·권유", r"어떨까요|생각해 ?보세요|생각해 ?보는|여러분도|궁금하지 않|알게 되었"),
    ("번역투", r"에 의해|에 의하여|를 가지고 있는|을 가지고 있는|하는 것이 가능|라는 사실을 알 수|에 대한 [가-힣]"),
)
AI_STYLE_RE = [(name, re.compile(rx)) for name, rx in AI_STYLE_MARKERS]
STRONG_STYLE_HITS = ("동화 구연체", "마무리 되묻기", "교훈·권유")
LONG_SENTENCE = 60          # 이보다 긴 문장은 초2~3이 한 번에 읽기 어렵다
OVERUSE_ADVERBS = re.compile(r"정말|아주|무척|너무|참")


def ai_style_report(editorial):
    """편집본에서 AI·번역체 표시를 세어 [(분류, [걸린 말])] 와 무게를 돌려준다.

    무게는 걸린 말의 수를 더한다. strong(구연체·되묻기·교훈)이 하나라도 있거나 무게가 2 이상이면
    다시 쓰게 한다 — 한 편집본에 여러 습관이 겹친 글이 아이에게 가장 안 읽히는 글이다.
    """
    editorial = editorial or {}
    body = [p for p in (editorial.get("body") or []) if p]
    text = " ".join([editorial.get("deck") or ""] + body + [editorial.get("why") or ""])
    hits = []
    for name, rx in AI_STYLE_RE:
        found = sorted({m.group(0).strip() for m in rx.finditer(text)})
        if found:
            hits.append((name, found))
    if body and "?" in body[-1]:
        hits.append(("마무리 되묻기", ["?"]))
    elif sum(p.count("?") for p in body) >= 2:
        hits.append(("되묻기 잦음", [f"물음표 {sum(p.count('?') for p in body)}개"]))
    long_sentences = [s for s in sentences(" ".join(body)) if len(s) > LONG_SENTENCE]
    if len(long_sentences) >= 2:
        hits.append(("긴 문장", [f"{len(long_sentences)}문장"]))
    noisy = [i + 1 for i, p in enumerate(body) if len(OVERUSE_ADVERBS.findall(p)) >= 3]
    if noisy:
        hits.append(("과장 부사", [f"{i}문단" for i in noisy]))
    weight = sum(len(words) for _name, words in hits)
    return hits, weight


def ai_style_wanted(hits, weight):
    """다시 쓰게 할 만큼 걸렸는가."""
    if not hits:
        return False
    return weight >= 2 or any(name in STRONG_STYLE_HITS for name, _words in hits)


def ai_style_note(hits):
    """로그·지시문에 넣을 한 줄 요약 — '동화 구연체(답니다, 지요) · 마무리 되묻기(?)'."""
    return " · ".join(f"{name}({', '.join(words[:4])})" for name, words in hits[:5])


def ai_style_hint(hits):
    """다시 쓸 때 프롬프트 뒤에 붙이는 지적 — 걸린 표현을 그대로 보여 준다."""
    lines = ["고쳐 쓰기: 위 본문이 AI·번역체 표시에 걸렸습니다. 내용은 그대로 두고 아래를 지켜 다시 써 주세요."]
    for name, words in hits[:4]:
        lines.append(f"- {name}: {', '.join(words[:6])} — 쓰지 않습니다.")
    lines.append("- '~답니다·~랍니다·~지요·~거든요' 금지. 기사·문단 끝에서 '?'로 되묻지 않는다.")
    lines.append("- 마지막 문단은 무슨 일이 있었고 앞으로 어떻게 되는지로 끝맺는다.")
    return "\n".join(lines)

KIDS_DONGA = "어린이동아"
# 어린이 눈높이로 이미 쓰인 매체 — 성인 매체처럼 '쉽게 다시 쓰기'를 걸지 않고 원문 흐름을 살린다.
KIDS_STYLE_SOURCES = ("어린이동아", "어린이경제신문", "과학향기 for Kids")


def build_prompt(article):
    """PROMPT 템플릿에 기사 한 건을 채워 넣는다 (네트워크·API 키 불필요).

    출처가 어린이 매체(KIDS_STYLE_SOURCES)면 원문 문체를 살리는 지침을, 그 밖의 성인 매체는 쉽게 다시 쓰는 지침을 넣는다.
    문체 규칙(VOICE_RULES)은 출처와 상관없이 늘 같은 것을 넣는다.
    """
    source = (article.get("source") or "").strip()
    style = STYLE_KIDS_SOURCE.format(source=source) if source in KIDS_STYLE_SOURCES else STYLE_DEFAULT
    return PROMPT.format(title=article["title"], description=(article.get("description") or "")[:1500],
                         source=article["source"], style=style, voice=VOICE_RULES)


GEMINI_API = "https://generativelanguage.googleapis.com/v1beta"
# 이 순서로 먼저 쓰고, 키가 쓸 수 없는 모델이면 목록에서 찾아 쓴다.
# 2026-12 기준: 새 키에는 gemini-2.5-flash 가 404("no longer available to new users")로 막혀 있다.
# 목록에서 못 찾아도, 404 응답이 알려 주는 대체 모델로 한 번 더 시도한다(gemini_hint).
GEMINI_MODEL_PREFERENCE = ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash",
                           "gemini-flash-lite-latest", "gemini-flash-latest",
                           "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash")
GEMINI_MODEL_CACHE = {}
GEMINI_MODEL_LIST_CACHE = {}
# 무료 한도(분당 요청)에 걸리지 않게 요청 사이를 띄우고, 429·503 이면 쉬었다 다시 보낸다.
# (2026-12-10: 429 83건·503 29건으로 스포츠 기사가 통째로 빠진 날이 있었다)
GEMINI_MIN_INTERVAL = 4.5
GEMINI_RETRY_WAITS = (15, 30, 60)
GEMINI_LAST_CALL = [0.0]
GEMINI_MAX_FAILS = 10          # 연속 실패가 이만큼 쌓이면 오늘은 Gemini 없이 마무리한다
GEMINI_FAILS = [0]
# 503(몰림)·429(한도)로 한 모델이 막혔을 때 다른 모델로 옮겨 가는 최대 횟수 —
# 모델마다 무료 한도가 따로라, 한 모델만 붙들다 밀린 날(2026-12-11 503 41회)엔 기사가 통째로 빠졌다.
GEMINI_MAX_SWITCHES = 2


def gemini_model_list(key):
    """이 키로 generateContent 가 되는 모델 이름을 쓸 순서대로 돌려준다(r22).

    모델 이름이 맞지 않으면 generateContent 가 404 Not Found 로 떨어지므로,
    고정 이름 하나를 밀어붙이지 않고 /models 목록에서 고른다(생성 토큰은 쓰지 않는다).
    목록 확인이 실패하면 미리 정한 순서를 그대로 믿고 돌려준다 — 모델 우회는 그때도 돈다.
    """
    if key in GEMINI_MODEL_LIST_CACHE:
        return GEMINI_MODEL_LIST_CACHE[key]
    models = []
    try:
        response = requests.get(f"{GEMINI_API}/models", params={"key": key, "pageSize": 200},
                                headers=UA, timeout=30)
        response.raise_for_status()
        available = set()
        for item in response.json().get("models", []):
            methods = item.get("supportedGenerationMethods") or []
            if "generateContent" in methods:
                available.add((item.get("name") or "").split("/")[-1])
        models = [m for m in GEMINI_MODEL_PREFERENCE if m in available]
        loose = sorted(m for m in available if m.startswith("gemini")
                       and "tts" not in m and "image" not in m and "embedding" not in m)
        models += [m for m in loose if m not in models]
        print(f"  · Gemini 모델: {models[0] if models else '없음'} "
              f"(generateContent 가능 {len(available)}개 · 우회 후보 {len(models)}개)", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        body = ""
        if getattr(exc, "response", None) is not None:
            body = exc.response.text[:200].replace("\n", " ")
        print(f"  ! Gemini 모델 목록 확인 실패: {type(exc).__name__}: {exc} {body}", file=sys.stderr)
    if not models:
        models = list(GEMINI_MODEL_PREFERENCE)
    GEMINI_MODEL_LIST_CACHE[key] = models
    return models


def gemini_model(key):
    """이 키로 지금 쓸 generateContent 모델 이름. 없으면 None."""
    if key in GEMINI_MODEL_CACHE:
        return GEMINI_MODEL_CACHE[key]
    models = gemini_model_list(key)
    model = models[0] if models else None
    GEMINI_MODEL_CACHE[key] = model
    return model


def gemini_next_model(key, tried):
    """아직 안 써 본 다음 모델 — 503·429 로 막혔을 때 옮겨 갈 곳(r22)."""
    tried = set(tried or ())
    return next((m for m in gemini_model_list(key) if m not in tried), None)


def gemini_send(key, model, payload, switches=GEMINI_MAX_SWITCHES, tried=None):
    """generateContent 요청 — 429(분당 한도)·503(몰림)이면 쉬었다 다시 보낸다.

    그래도 계속 막히면(특히 503 과부하) 같은 모델만 붙들지 않고 다른 모델로 옮겨 다시 부탁한다(r22).
    마지막 응답을 그대로 돌려주므로, 모든 모델이 막히면 부르는 쪽이 실패로 처리한다.
    """
    tried = list(tried or [])
    if model not in tried:
        tried.append(model)
    response = None
    for attempt, wait in enumerate((0,) + GEMINI_RETRY_WAITS):
        if wait:
            print(f"  · Gemini 응답 대기 {wait}초 뒤 다시 시도", file=sys.stderr)
            time.sleep(wait)
        gap = time.time() - GEMINI_LAST_CALL[0]
        if gap < GEMINI_MIN_INTERVAL:
            time.sleep(GEMINI_MIN_INTERVAL - gap)
        GEMINI_LAST_CALL[0] = time.time()
        response = requests.post(f"{GEMINI_API}/models/{model}:generateContent",
                                 params={"key": key}, json=payload, timeout=90)
        if response.status_code not in (429, 503):
            GEMINI_MODEL_CACHE[key] = model      # 이 모델로 계속 간다
            return response
        if response.status_code == 503 and switches > 0:
            # 503 은 이 모델이 지금 몰린 것 — 기다리지 말고 다른 모델로 바로 옮긴다.
            nxt = gemini_next_model(key, tried)
            if nxt:
                print(f"  · Gemini 503 — 모델을 바꿔 다시 시도합니다: {model} → {nxt}", file=sys.stderr)
                GEMINI_MODEL_CACHE[key] = nxt
                return gemini_send(key, nxt, payload, switches - 1, tried)
        print(f"  · Gemini {response.status_code} — 잠시 기다립니다({attempt + 1}"
              f"/{len(GEMINI_RETRY_WAITS) + 1})", file=sys.stderr)
    # 이 모델이 끝까지 막혔다 — 다른 모델로 한 번 더 부탁한다(문체·오타 다듬기 없이 그대로 싣는 일을 줄인다).
    if switches > 0:
        nxt = gemini_next_model(key, tried)
        if nxt:
            print(f"  · Gemini {response.status_code} — 모델을 바꿔 다시 시도합니다: "
                  f"{model} → {nxt}", file=sys.stderr)
            GEMINI_MODEL_CACHE[key] = nxt
            return gemini_send(key, nxt, payload, switches - 1, tried)
    return response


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
    data["quiz"] = normalize_quiz(data["quiz"])      # 문제 문장이 d·question 으로 와도 q 로 맞춘다
    return data, ""


def gemini_editorial(article):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    if GEMINI_FAILS[0] >= GEMINI_MAX_FAILS:
        return None            # 한도·장애가 계속되면 남은 후보로 시간을 끌지 않는다
    model = gemini_model(key)
    if not model:
        return None
    prompt = build_prompt(article)
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json",
                             "maxOutputTokens": 4096},
    }
    # 두 번까지 부탁한다. ① 문단이 모자라면 4문단을, ② AI·번역체 표시가 남으면 그 표현을 짚어 다듬기를.
    # 다시 쓰다 실패하거나 더 어긋나면 처음 받은 편집본을 그대로 쓴다(기사가 통째로 빠지지 않게).
    retry_note = ""
    best = None
    for attempt in range(2):
        if retry_note:
            payload["contents"][0]["parts"][0]["text"] = prompt + "\n\n" + retry_note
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
                GEMINI_FAILS[0] = 0
                hits, weight = ai_style_report(data)
                styled = ai_style_wanted(hits, weight)
                if styled and attempt == 0:
                    print(f"  · AI 문체 표시({ai_style_note(hits)}) — 한 번 더 다듬습니다: "
                          f"{article['title'][:30]}", file=sys.stderr)
                    best = data
                    retry_note = ai_style_hint(hits)
                    continue
                if styled and best is not None:
                    print(f"  · 다시 쓴 글에도 문체 표시가 남아({ai_style_note(hits)}) 처음 받은 편집본을 씁니다: "
                          f"{article['title'][:30]}", file=sys.stderr)
                    return best
                if hits:
                    print(f"  · AI 문체 표시가 남았지만 그대로 싣습니다({ai_style_note(hits)}): "
                          f"{article['title'][:30]}", file=sys.stderr)
                return data
            print(f"  · Gemini 편집 미달({model}, {reason}, finish={candidate.get('finishReason')}) "
                  f"{article['title'][:30]}", file=sys.stderr)
            # 3문단 이하·본문 미달이면 "반드시 4문단"을 붙여 다시 부탁한다.
            retry_note = ("고쳐 쓰기: body 는 반드시 4개의 문단으로 나눈 배열이어야 한다(3문단 이하 안 됨)."
                          " 각 문단은 3~4문장(150~190자), 네 문단 합계 650~800자로 쓰고,"
                          " 마지막 문단은 앞으로 어떻게 되는지로 끝낸다(질문으로 끝내지 않는다).")
        except Exception as exc:  # noqa: BLE001
            body = ""
            if getattr(exc, "response", None) is not None:
                body = exc.response.text[:300].replace("\n", " ")
            GEMINI_FAILS[0] += 1
            print(f"  ! Gemini 실패({model}): {type(exc).__name__}: {exc} {body}", file=sys.stderr)
            if GEMINI_FAILS[0] >= GEMINI_MAX_FAILS:
                print(f"  ! Gemini 연속 실패 {GEMINI_FAILS[0]}건 — 오늘은 Gemini 없이 마무리합니다",
                      file=sys.stderr)
            if best is not None:          # 다시 다듬기가 막히면 처음 받은 편집본으로 간다
                print(f"  · 다시 다듬지 못해 처음 받은 편집본을 씁니다: {article['title'][:30]}",
                      file=sys.stderr)
                return best
            return None
    return best


# ---------------------------------------------------------------------------
# 사진·단신 문체·표기 (2026-12-12)
#   12-12 사용자(아침 브리핑 제안 → "개선해"): 사진·단신이 기계 번역 그대로 실려
#     · '~입니다', '통과 방법을 사용하여', '용골 성운 단지(Carina Nebula Complex)' 같은 직역 투가 남고
#     · 같은 망원경이 기사에서는 '낸시 그레이스 로먼', 단신에서는 '로만'/'로마'로 갈렸다.
#   → 단신도 기사와 같은 담백한 '~해요'체로 쓴다.
#     Gemini 가 있으면 SHORTS_PROMPT 로 두 줄을 새로 쓰고, 키가 없거나 막히면
#     기계 번역문에 후처리(fix_short_text)만 걸어 표기·말투를 다듬는다.
#     어느 쪽이든 결과는 short_style_report() 로 한 번 더 보고, 걸리면 한 번만 다시 부탁한다.
# ---------------------------------------------------------------------------
ROMAN_KO = "낸시 그레이스 로먼"      # 본지 기사(a6)와 같은 표기 — '로만'·'로마' 로 갈리지 않게
GAIA_KO = "가이아"

# 고유명사 표기 사전 — (정규식, 바꿀 말). 새 이름이 갈리면 여기에 한 줄씩 더한다.
PROPER_NOUN_RULES = (
    (r"낸시\s*그레이스\s*로[만마]", "낸시 그레이스 로먼"),
    (r"로[만마](?=\s*(?:우주\s*)?망원경)", "로먼"),
    (r"로[만마](?=\s*(?:텔레스코프|우주\s*텔레스코프))", "로먼"),
    (r"(?<![가-힣])로만(?=$|[\s과와이가은는을를의에도])", "로먼"),
    (r"\bGaia\b", GAIA_KO),
    (r"게이아", GAIA_KO),
    # 348호 a7 '장 피셸 바스키아' → 통용 표기 '장미셸 바스키아'(원문 표기와도 일치)
    (r"장\s*피[셰셸쉘]", "장미셸"),
    (r"장미[셰셸쉘]", "장미셸"),
)

# 설명에 딸려 오는 영어 괄호 — '(Carina Nebula Complex)' '(Nancy Grace Roman Space Telescope)'.
# 괄호 안이 숫자·한글이면(예: '(우리말로 「호기심」)') 그대로 둔다.
EN_PAREN_RE = re.compile(r"\s*\(\s*[A-Za-z][A-Za-z0-9 .\-’'&/+]{0,60}\)")
SHORTS_MAX_LINE = 90                 # 단신 한 줄이 이보다 길면 초2~3이 읽기 어렵다

SHORT_STYLE_MARKERS = (
    ("딱딱한 말투", r"입니다|합니다|됩니다|습니다|ㅂ니다"),
    ("영어 괄호", r"\(\s*[A-Za-z]"),
    ("질문·되묻기", r"\?"),
    ("고유명사 표기", r"(?<![가-힣])로만|로마(?=\s*(?:우주\s*)?망원경)|게이아|\bGaia\b"),
    ("번역투", r"통과 방법|에 의해|에 의하여|에 대한 [가-힣]|하는 것이 가능|라는 사실을 알 수|"
                r"를 가지고 있는|을 가지고 있는"),
    ("동화 구연체", r"답니다|랍니다|지요|거든요|더라고요"),
    ("미사여구", r"아주 특별한|정말 멋진|놀라운|신비로운|마법 같은|잊지 못할|감동적"),
)


def _has_batchim(char: str) -> bool:
    """한글 음절에 받침이 있는지('나' → False, '것' → True)."""
    code = ord(char) - 0xAC00
    return 0 <= code < 11172 and code % 28 != 0


def _strip_batchim(char: str) -> str:
    """받침을 뗀 음절 — '냅' → '내', '갑' → '가'.  한글이 아니면 그대로."""
    code = ord(char) - 0xAC00
    if not (0 <= code < 11172):
        return char
    return chr(0xAC00 + (code // 28) * 28)


def _polite_ending(char: str) -> str:
    """마지막 글자 모음으로 '~아요'와 '~어요'를 고른다 — '받' → '아요', '먹' → '어요'."""
    code = ord(char) - 0xAC00
    if not (0 <= code < 11172):
        return "어요"
    vowel = (code // 28) % 21
    return "아요" if vowel in (0, 8, 9, 10) else "어요"        # ㅏ·ㅗ·ㅘ·ㅙ


# 'ㅂ니다' 앞 글자의 모음 → '~아/어요'로 줄어든 모음
#   비추+ㅂ니다→비춰요(ㅜ→ㅝ) · 다니+ㅂ니다→다녀요(ㅣ→ㅕ)
#   ㅏ·ㅐ·ㅓ·ㅔ는 줄지 않고 그대로 '~요'를 붙인다(가+ㅂ니다→가요).
#   ㅡ·ㅗ는 '만들다→만듭니다'와 '쓰다→씁니다'처럼 어긋나는 활용이 섞여 있어 건드리지 않는다.
CONTRACTED_VOWEL = {13: 14, 20: 6}


def _with_vowel(char: str, vowel: int) -> str:
    """받침을 떼고 모음만 바꾼 음절 — '비추'(ㅜ) + ㅝ → '춰'."""
    code = ord(char) - 0xAC00
    if not (0 <= code < 11172):
        return char
    initial, _, jong = code // 588, (code // 28) % 21, code % 28
    return chr(0xAC00 + initial * 588 + vowel * 28 + (0 if jong == 17 else jong))


def to_polite(text: str) -> str:
    """'~입니다 / ~합니다 / ~습니다' 같은 딱딱한 말투를 담백한 '~해요'체로 바꾼다.

    문장을 새로 쓰지는 않는다 — Gemini 가 쓴 단신은 이미 '~해요'체라 거의 그대로 두고,
    Gemini 없이 번역만 한 날 남는 기계 번역 말투를 걷어 내는 안전망이다.
    받침을 보고 '하나입니다 → 하나예요', '것입니다 → 것이에요' 처럼 고르고,
    '찾아냅니다 → 찾아내요', '받습니다 → 받아요' 처럼 마지막 글자 모음으로 '~아요/어요'를 고른다.
    """
    text = text or ""

    def imnida(match):
        return match.group(1) + ("이에요" if _has_batchim(match.group(1)) else "예요")

    def seumnida(match):
        return match.group(1) + _polite_ending(match.group(1))

    def bnida(match):
        char = match.group(1)
        code = ord(char) - 0xAC00
        if not (0 <= code < 11172) or code % 28 != 17:      # 앞 글자 받침이 ㅂ이 아니면 그대로
            return match.group(0)
        vowel = (code // 28) % 21
        if vowel in (0, 1, 4, 5):                            # ㅏ·ㅐ·ㅓ·ㅔ — '가요·내요·서요'
            return _strip_batchim(char) + "요"
        if vowel in CONTRACTED_VOWEL:                        # ㅜ·ㅣ — '비춰요·다녀요'
            return _with_vowel(char, CONTRACTED_VOWEL[vowel]) + "요"
        return match.group(0)

    for plain, polite in (("갑니다", "가요"), ("봅니다", "봐요"), ("옵니다", "와요"),
                          ("줍니다", "줘요"), ("십니다", "세요")):
        text = text.replace(plain, polite)
    text = re.sub(r"([가-힣])입니다", imnida, text)
    text = re.sub(r"([가-힣])합니다", r"\1해요", text)
    text = re.sub(r"([가-힣])됩니다", r"\1돼요", text)
    text = re.sub(r"([가-힣])(었|았|였)습니다", r"\1\2어요", text)
    text = text.replace("있습니다", "있어요").replace("없습니다", "없어요")
    text = re.sub(r"([가-힣])습니다", seumnida, text)
    # 'ㅂ니다'는 앞 글자 받침이 ㅂ — '찾아냅니다' → '찾아내요'
    text = re.sub(r"([가-힣])니다",
                  lambda m: bnida(m) if m.group(1) and (ord(m.group(1)) - 0xAC00) % 28 == 17
                  else m.group(0), text)
    text = re.sub(r"([가-힣])한다(?=[.!?。]?$)", r"\1해요", text)
    return text


# ---------------------------------------------------------------------------
# 347호(2026-12-13) 오류 재발 방지 (r17)
#   · a2 낱말 퀴즈가 {"kind":"word","d":"…"} 로 들어와 화면·인쇄에 문제 문장이 빈 줄로 나갔다.
#   · a2 why 가 '…해야 한답니다.' 로 남았다 — Gemini 가 두 번 모두 구연체로 답하면
#     gemini_editorial() 이 '처음 받은 편집본'을 그대로 싣기 때문에 검사만으로는 지워지지 않는다.
#   → 문제 문장은 q 로 옮기고, 구연체는 마지막에 기계적으로 한 번 더 걷어 낸다.
# ---------------------------------------------------------------------------
QUIZ_QUESTION_KEYS = ("d", "question", "prompt", "text", "ask")   # q 대신 쓰인 키(실제로 섞여 들어옴)

# 구연체 → '~해요'체. 확실한 꼴만 바꾼다 — 어미를 잘못 바꾸면 아이가 읽는 글이 더 어긋나므로,
# 여기서 못 바꾼 것은 그대로 두고 ai_style_report() 가 걸러 다시 다듬게 한다.
PLAIN_STYLE_RULES = (
    (r"이랍니다", "이에요"),
    (r"([가-힣])하랍니다", r"\1해요"),
    (r"한답니다", "해요"),
    (r"된답니다", "돼요"),
    (r"이지요", "이에요"),
    (r"하시지요", "하세요"),
)
# '~했답니다·~렸지요·~있더라고요' — 받침 ㅆ 인 앞 글자는 지난 일·상태라 '~어요'로 닫는다.
PLAIN_SUFFIX_RE = re.compile(r"([가-힣])(답니다|랍니다|지요|거든요|더라고요)")
JONG_SSANG_SIOT = 20          # '했·갔·봤·렸·있·없' 의 끝 받침


def _plain_suffix(match):
    char, suffix = match.group(1), match.group(2)
    code = ord(char) - 0xAC00
    if not (0 <= code < 11172):
        return match.group(0)
    jong = code % 28
    if jong == JONG_SSANG_SIOT:
        return char + "어요"                 # 했·갔·봤·렸·있·없 → 했어요·있어요
    if suffix == "랍니다" and jong == 0:
        return char + "예요"                 # '소개랍니다' → '소개예요'
    return match.group(0)


def to_plain_style(text: str) -> str:
    """구연체·딱딱한 말투를 담백한 '~해요'체로 바꾼다(문장은 새로 쓰지 않는다).

    구연체를 먼저 걷어 낸다 — to_polite() 를 먼저 걸면 '한답니다' 가 '한다요' 로 어긋난다.
    """
    text = text or ""
    for pattern, replacement in PLAIN_STYLE_RULES:
        text = re.sub(pattern, replacement, text)
    text = PLAIN_SUFFIX_RE.sub(_plain_suffix, text)
    return to_polite(text)


def normalize_quiz(quiz):
    """퀴즈 문제 문장이 q 가 아닌 키(d·question·prompt…)로 들어온 것을 q 로 옮긴다.

    화면·인쇄 렌더러는 q.q 를 읽으므로, q 가 비면 '1. '만 남은 빈 문제가 아이에게 나간다.
    열쇠는 언제나 kind · q · opts · ans 순서로 맞춰 둔다.
    """
    out = []
    for item in quiz or []:
        if not isinstance(item, dict):
            continue
        item = dict(item)
        q = str(item.get("q") or "").strip()
        if not q:
            for key in QUIZ_QUESTION_KEYS:
                alt = str(item.get(key) or "").strip()
                if alt:
                    q = alt
                    break
        else:
            for key in QUIZ_QUESTION_KEYS:
                item.pop(key, None)
        if not q:
            out.append(item)          # 문제 문장이 아예 없으면 손대지 않고 그대로 둔다
            continue
        for key in QUIZ_QUESTION_KEYS:
            item.pop(key, None)
        fixed = {"kind": item.pop("kind", "content"), "q": q}
        if "opts" in item:
            fixed["opts"] = item.pop("opts")
        if "ans" in item:
            fixed["ans"] = item.pop("ans")
        fixed.update(item)            # 그 밖의 열쇠는 뒤에 붙인다
        out.append(fixed)
    return out


# ---------------------------------------------------------------------------
# 📖 낱말 풀이(기사 속 낱말) 검사 (r18)
#   348호(2026-12-14) a4: words 3건이 낱말이 아니라 뜻풀이 문장이었고, w 와 d 가 같은 문장이었다.
#     화면에는 그 긴 문장이 버튼 라벨로 찍혔고(눌러도 같은 문장이 다시 나옴),
#     낱말 퀴즈가 정답으로 묻는 '관측소'는 낱말 목록에 없었다.
#   348호까지 words 는 편집본을 검증 없이 그대로 실었다 → 실리기 전에 여기서 자른다.
#   · w 는 짧은 낱말/구(12자 이내, 마침표·'~다·~요' 같은 문장 끝맺음 없음)
#   · d 는 한 줄 뜻. w 와 같으면 뜻이 없는 것이므로 버린다.
#   · 버려서 2개가 안 되면 낱말 퀴즈에서 되살린다 — 퀴즈 문제 문장이 곧 그 낱말의 뜻이다.
# ---------------------------------------------------------------------------
WORD_MAX_CHARS = 12           # 초2~3이 버튼 라벨로 읽는 낱말 길이
WORD_DEF_MAX_CHARS = 80       # 뜻풀이는 한 줄
WORD_MAX_SPACES = 2           # '멸종 위기'·'자기 관리' 같은 두 낱말짜리 구는 된다
WORD_TAIL = ("다", "요", "까", "죠", "네", "음", "함")   # 문장 꼴 낱말의 끝맺음
QUIZ_DEFINITION_TAIL = re.compile(
    r"\s*(?:을|를)?\s*뜻하는\s*(?:낱말|말|것)은?\s*(?:무엇인가요|무엇일까요|무엇이에요|무엇인지)?\s*\?*$")
# 같은 말을 괄호로 한 번 더 쓴 것 — '프랜시스 할젠(프랜시스 할젠)' → '프랜시스 할젠'
REPEAT_PAREN_RE = re.compile(r"(?P<word>[가-힣]{2,}(?:\s+[가-힣]{2,})*)\s*\(\s*(?P=word)\s*\)")


def word_problem(entry):
    """낱말 풀이 항목 하나가 '짧은 낱말 + 한 줄 뜻' 꼴인지 보고, 아니면 까닭을 돌려준다."""
    if not isinstance(entry, dict):
        return "낱말 항목이 아님"
    word = re.sub(r"\s+", " ", str(entry.get("w") or "")).strip()
    definition = re.sub(r"\s+", " ", str(entry.get("d") or "")).strip()
    if not word:
        return "낱말이 비었음"
    if word == definition:
        return "낱말과 뜻이 같은 문장"
    if len(word) > WORD_MAX_CHARS:
        return f"낱말이 김({len(word)}자)"
    if re.search(r"[.!?]", word):
        return "낱말에 마침표·물음표"
    if word.endswith(WORD_TAIL):
        return "낱말이 문장 끝맺음"
    if word.count(" ") > WORD_MAX_SPACES:
        return "낱말이 문장 꼴"
    if not definition:
        return "뜻이 비었음"
    if len(definition) > WORD_DEF_MAX_CHARS:
        return f"뜻이 김({len(definition)}자)"
    return ""


def sanitize_words(words):
    """낱말 풀이에서 문장 꼴 항목을 걷어 내고 (남은 목록, 걸린 까닭) 을 돌려준다.

    화면에 낱말이 아닌 문장이 버튼으로 찍히는 것보다, 그 항목을 빼는 편이 낫다.
    """
    kept, problems, seen = [], [], set()
    for entry in words or []:
        problem = word_problem(entry)
        word = re.sub(r"\s+", " ", str((entry or {}).get("w") or "")).strip() if isinstance(entry, dict) else ""
        if problem:
            problems.append(f"{word[:18] or '(빈 낱말)'}({problem})")
            continue
        if word in seen:
            continue
        seen.add(word)
        kept.append({"w": word,
                     "d": re.sub(r"\s+", " ", str(entry.get("d") or "")).strip()})
    return kept, problems


def words_from_quiz(quiz):
    """낱말 퀴즈에서 (낱말, 뜻)을 되살린다 — 문제 문장에서 '…을 뜻하는 낱말은?' 꼬리를 떼면 뜻이 된다.

    348호 a4 처럼 낱말 목록이 문장으로 망가진 날, 퀴즈는 멀쩡한 경우가 많다.
    """
    out = []
    for item in quiz or []:
        if not isinstance(item, dict) or item.get("kind") != "word":
            continue
        options = item.get("opts") or []
        answer = item.get("ans")
        if not isinstance(answer, int) or isinstance(answer, bool) or not (0 <= answer < len(options)):
            continue
        word = str(options[answer] or "").strip()
        definition = QUIZ_DEFINITION_TAIL.sub("", str(item.get("q") or "").strip()).strip()
        if word_problem({"w": word, "d": definition}):
            continue
        out.append({"w": word, "d": definition})
    return out


def align_words_with_quiz(words, quiz):
    """낱말 퀴즈가 묻는 낱말은 반드시 낱말 목록에 있게 한다(퀴즈·낱말 어긋남 방지)."""
    have = {w["w"] for w in words}
    for entry in words_from_quiz(quiz):
        if entry["w"] in have:
            continue
        words = words + [entry]
        have.add(entry["w"])
    return words[:4]


def strip_repeated_parenthetical(text):
    """같은 말을 괄호로 한 번 더 쓴 것을 지운다 — '프랜시스 할젠(프랜시스 할젠)' → '프랜시스 할젠'."""
    return REPEAT_PAREN_RE.sub(lambda m: m.group("word"), text or "")


def fix_proper_nouns(text):
    """고유명사 표기 사전(PROPER_NOUN_RULES)을 기사 본문에도 건다."""
    for pattern, replacement in PROPER_NOUN_RULES:
        text = re.sub(pattern, replacement, text)
    return text


def polish_editorial(editorial, label=""):
    """편집본의 구연체를 걷어 내고 퀴즈 문제 문장을 q 로, 낱말 풀이를 낱말 꼴로 맞춘다(마지막 안전망).

    Gemini 가 두 번 모두 구연체로 답하면 처음 받은 편집본을 그대로 싣기 때문에, 실리기 전에
    여기서 한 번 더 다듬는다. 무엇을 바꿨는지는 로그에 한 줄 남긴다.
    """
    editorial = editorial or {}
    changed = []
    for key in ("deck", "why"):
        before = editorial.get(key) or ""
        after = fix_proper_nouns(strip_repeated_parenthetical(to_plain_style(before)))
        if after != before:
            editorial[key] = after
            changed.append(key)
    body = editorial.get("body")
    if isinstance(body, list):
        polished = [fix_proper_nouns(strip_repeated_parenthetical(to_plain_style(p or "")))
                    for p in body]
        if polished != body:
            editorial["body"] = polished
            changed.append("body")
    raw_quiz = editorial.get("quiz") or []
    quiz = normalize_quiz(raw_quiz)
    if quiz != raw_quiz:
        editorial["quiz"] = quiz
        changed.append("quiz")
    raw_words = editorial.get("words") or []
    words, problems = sanitize_words(raw_words)
    words = align_words_with_quiz(words, editorial.get("quiz") or quiz)
    if words != raw_words:
        editorial["words"] = words
        changed.append("words")
    if problems:
        print(f"  · 낱말 풀이 검사 — 문장 꼴 {len(problems)}건을 빼고 {len(words)}개로 정리: "
              f"{', '.join(problems[:3])}" + (f" · {label[:26]}" if label else ""), file=sys.stderr)
        if label and len(words) < 2:
            print(f"  ! 낱말 풀이가 {len(words)}개뿐입니다 — 낱말 퀴즈에서 되살리지 못했습니다: {label[:30]}",
                  file=sys.stderr)
    if changed and label:
        print(f"  · 문체·퀴즈·낱말 안전망 적용({', '.join(sorted(set(changed)))}): {label[:30]}",
              file=sys.stderr)
    return editorial


def fix_short_text(text: str) -> str:
    """단신 제목·줄 하나를 다듬는다 — 고유명사 표기 통일 · 영어 괄호 제거 · '~해요'체.

    단신이 기사와 다른 이름으로 갈리거나('로만'·'로마' ↔ '낸시 그레이스 로먼'),
    영어 이름을 괄호로 달거나, 기계 번역 말투로 끝나는 것을 막는다.
    """
    text = tidy_text(clean_text(text))
    if not text:
        return ""
    for pattern, replacement in PROPER_NOUN_RULES:
        text = re.sub(pattern, replacement, text)
    text = EN_PAREN_RE.sub("", text)
    text = to_polite(text)
    return tidy_text(text)


def short_style_report(title, lines):
    """단신 제목·줄에서 고칠 곳을 모아 [(분류, [걸린 말])] 로 돌려준다.

    기사용 ai_style_report() 보다 단신은 짧으므로 더 엄하게 본다 —
    딱딱한 말투·영어 괄호·물음표·표기 갈림은 하나만 걸려도 다시 쓰게 한다.
    """
    text = " ".join([title or ""] + [line for line in (lines or []) if line])
    hits = []
    for name, pattern in SHORT_STYLE_MARKERS:
        found = sorted({match.group(0).strip() for match in re.finditer(pattern, text)})
        if found:
            hits.append((name, found))
    long_lines = [f"{i + 1}번째 줄" for i, line in enumerate(lines or [])
                  if len(line) > SHORTS_MAX_LINE]
    if long_lines:
        hits.append(("긴 줄", long_lines))
    return hits


SHORTS_PROMPT = """너는 초등학교 2~3학년(만 8~9세)이 매일 아침 읽는 어린이 신문에서 '사진·짧은 뉴스'를 쓰는 기자다.
아래 사진의 제목과 설명을 바탕으로, 사진 밑에 붙는 짧은 단신을 한국어 JSON으로 써라.

규칙:
- 사진 한 장과 두 줄로 끝낸다. 줄마다 40~70자, 문장은 짧게 끊는다.
- 담백한 '~해요 / ~했어요 / ~이에요'체로 쓴다. '~입니다 / ~합니다 / ~습니다'는 쓰지 않는다.
- 동화 구연체('~답니다·~지요·~거든요')를 쓰지 않는다.
- 질문으로 시작하거나 끝내지 않는다(물음표 없음). 원문이 질문으로 시작해도 사실 문장으로 바꾼다.
  (예: '별은 어떻게 형성되고 죽는가?' → '별은 어떻게 태어나고 사라지는지 아직 다 알지 못해요.')
- 미사여구('놀라운·신비로운·아주 특별한')와 '~에 의해·~를 가지고 있는·~하는 것이 가능하다' 같은
  번역투를 쓰지 않는다. 한국어 어순(주어-목적어-서술어)으로 쓴다.
- 괄호로 영어 이름을 달지 않는다. 고유명사는 한국어 표기만 쓴다.
  (X: '용골 성운 단지(Carina Nebula Complex)' → O: '용골 성운')
- 고유명사 표기는 본지 기사와 똑같이 맞춘다 — 낸시 그레이스 로먼(줄여 쓸 때 '로먼'), 가이아.
  '로만·로마·게이아'로 적지 않는다.
- 숫자·날짜·이름은 원문 그대로. 원문에 없는 내용을 지어내지 않는다.
- 제목은 30자 안에서, 사진에 담긴 것을 한눈에 알 수 있게 쓴다.
- JSON 외의 말은 출력하지 않는다.

형식:
{{"title":"...", "lines":["첫째 줄","둘째 줄"]}}

사진:
제목: {title}
설명: {description}
출처: {source}
"""

SHORT_STYLE_HINT = """고쳐 쓰기: 위 단신이 아래에 걸렸습니다. 내용은 그대로 두고 다시 써 주세요.
- '~입니다·~합니다·~습니다' 대신 '~해요·~했어요·~이에요'로 끝낸다.
- 물음표를 쓰지 않는다(질문으로 시작하거나 끝내지 않는다).
- 괄호로 영어 이름을 달지 않는다 — '용골 성운 단지(Carina Nebula Complex)' → '용골 성운'.
- 망원경 이름은 '낸시 그레이스 로먼'(줄여 쓸 때 '로먼'), 탐사선은 '가이아'로 쓴다. '로만·로마' 금지.
- '통과 방법을 사용하여' 같은 번역투 대신 쉬운 말로 쓴다(예: 별 앞을 지나가는 모습).
- 두 줄 모두 90자를 넘기지 않는다."""


def _parse_short(text):
    """Gemini 응답 문자열을 {'title', 'lines'} 로. 조건 미달이면 (None, 이유)."""
    text = re.sub(r"^```(?:json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None, f"JSON 아님: {text[:100]!r}"
    if not isinstance(data, dict):
        return None, "JSON 객체 아님"
    title = clean_text(data.get("title") or "")
    lines = [clean_text(line) for line in (data.get("lines") or []) if clean_text(line)]
    if not title:
        return None, "제목 없음"
    if not lines:
        return None, "줄 없음"
    return {"title": title, "lines": lines[:3]}, ""


def gemini_short(item):
    """단신 하나를 Gemini 로 담백한 '~해요'체 두 줄로 쓴다. 키가 없거나 막히면 None.

    돌려주는 글이 문체 검사에 걸리면 걸린 곳을 짚어 한 번만 다시 부탁하고,
    두 번째도 걸리면 더 나은 쪽(두 번째 → 첫 번째)을 그대로 쓴다.
    """
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key or GEMINI_FAILS[0] >= GEMINI_MAX_FAILS:
        return None
    model = gemini_model(key)
    if not model:
        return None
    apod = is_apod(item)
    title = clean_apod_title(item.get("title", "")) if apod else clean_text(item.get("title", ""))
    description = (clean_apod_description(item.get("description", "")) if apod
                   else clean_text(item.get("description", "")))[:1500]
    if not description:
        return None
    prompt = SHORTS_PROMPT.format(title=title, description=description,
                                  source=item.get("source", ""))
    payload = {"contents": [{"parts": [{"text": prompt}]}],
               "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json",
                                    "maxOutputTokens": 800}}
    note = ""
    first = None
    for attempt in range(2):
        if note:
            payload["contents"][0]["parts"][0]["text"] = prompt + "\n\n" + note
        try:
            response = gemini_send(key, model, payload)
            response.raise_for_status()
            candidate = (response.json().get("candidates") or [{}])[0]
            text = "".join(part.get("text", "")
                           for part in candidate.get("content", {}).get("parts", []))
            data, reason = _parse_short(text)
            if data is None:
                print(f"  · 단신 Gemini 응답 미달({reason}): {title[:30]}", file=sys.stderr)
                note = ('고쳐 쓰기: {"title":"...", "lines":["첫째 줄","둘째 줄"]} 형식의 JSON 만 출력한다.')
                continue
            data["title"] = fix_short_text(data["title"])
            lines = []
            for line in data["lines"]:
                fixed = fix_short_text(line)
                if fixed:
                    lines.append(fixed)
            if not data["title"] or not lines:
                return None
            data["lines"] = lines
            hits = short_style_report(data["title"], data["lines"])
            if hits and attempt == 0:
                print(f"  · 단신 문체 표시({ai_style_note(hits)}) — 한 번 더 다듬습니다: "
                      f"{data['title'][:30]}", file=sys.stderr)
                first = data
                note = SHORT_STYLE_HINT
                continue
            if hits and first is not None:
                print(f"  · 다시 쓴 단신에도 문체 표시가 남아({ai_style_note(hits)}) 처음 것을 씁니다: "
                      f"{data['title'][:30]}", file=sys.stderr)
                return first
            if hits:
                print(f"  · 단신 문체 표시가 남았지만 그대로 싣습니다({ai_style_note(hits)}): "
                      f"{data['title'][:30]}", file=sys.stderr)
            GEMINI_FAILS[0] = 0
            return data
        except Exception as exc:  # noqa: BLE001
            GEMINI_FAILS[0] += 1
            print(f"  ! 단신 Gemini 실패({model}): {type(exc).__name__}: {exc}", file=sys.stderr)
            if first is not None:
                return first
            return None
    return first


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


def enrich_donga_photos(pool, detail_reader=None):
    """어린이동아 사진 단신 후보에 원문 사진과 한국어 설명을 붙인다.

    피드 요약은 영어 사진 설명으로 시작하고 300자에서 잘려 오므로, 후보 하나당 원문 페이지를
    한 번만 받아(사진 + articleBody) 깔끔한 한국어 설명과 사진 주소로 바꿔 둔다.
    사진을 받지 못한 후보는 photo_brief 로 표시하지 않는다 — build_shorts 가 싣지 않는다.
    """
    reader = detail_reader or donga_photo_detail
    for item in pool or []:
        if is_apod(item) or not is_donga_photo_brief(item.get("source"), item.get("description")):
            continue
        if item.get("photo_brief") and item.get("description"):
            continue                      # 이미 받아 둔 후보(다시 손볼 때)
        detail = reader(item.get("link", "")) or {}
        image = valid_photo(item.get("image") or detail.get("image", ""))
        if image:
            item["image"] = image
            item["photo_brief"] = True
        description = clean_donga_photo_text(detail.get("description") or item.get("description") or "")
        if description:
            item["description"] = description
            item["english"] = False
        if not image:
            print(f"  ! 사진을 받지 못한 어린이동아 사진 단신: {str(item.get('title') or '')[:24]}",
                  file=sys.stderr)


def is_brief_candidate(source, link, title, description):
    """필독·1면에 쓸 수 없는 단신·영상·한 줄 요약 후보인지.

    NASA image-article·APOD, 어린이동아 사진 같은 사진 단신은 False 를 돌려줘 shorts 로 살린다.
    """
    if is_short_item({"source": source, "link": link, "title": title,
                      "description": description}):
        return False
    if len(description or "") < MIN_DESCRIPTION:
        return True
    return "/videos/" in (link or "") or "/video/" in (link or "")


# ---------------------------------------------------------------------------
# 🔁 최근 지면·읽은 기사 거르기 — RSS 에 사흘씩 남아 있는 기사가 다음 날 또 1면에 오던 문제
#   · 최근 7일 지면(data/archive/*.json · data/feed.json)과 오늘 지면, 그리고
#     data/recent_used.json(최근 14일 · 발행 제목·원문 제목·원문 링크)에 실린 기사를 모은다.
#   · 루카가 실제로 읽은 기사 목록(구글 시트 reads · KIDSNEWS_SYNC_URL/KIDSNEWS_SYNC_PASS)을
#     읽어 오면 **읽은 기사만** 빼고, 아직 읽지 않은 지난 기사는 다시 후보로 올린다.
#     (지난 날에 나왔어도 아이가 안 읽은 기사는 다시 나와도 된다 — 2026-12-10 사용자 선택)
#   · 시트를 못 읽으면(설정 없음·오류) 지난 7일 지면 기사를 모두 뺀다 — 같은 기사가 두 번
#     나가는 것보다 새 기사를 고르는 쪽이 안전하다.
# ---------------------------------------------------------------------------
RECENT_ARCHIVE_DAYS = 7      # 최근 지면을 볼 기간(일)
RECENT_USED_DAYS = 14        # data/recent_used.json 에 남길 기간(일)
RECENT_USED_FILE = "recent_used.json"
RECENT_USED_VERSION = 1
SHEET_TITLES_MAX = 4000      # 시트에서 읽은 제목을 이만큼만 들고 있는다


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None


def title_key(title):
    """제목 비교 키 — 공백·기호·대소문자를 걷어 낸다."""
    return re.sub(r"[^0-9a-z가-힣]", "", (title or "").lower())


def _title_words(title):
    return {w for w in re.split(r"[^0-9a-z가-힣]+", (title or "").lower()) if len(w) >= 2}


def same_title(left, right):
    """같은 기사로 볼 만큼 제목이 겹치는지 — 정규화 일치 → 포함 → 핵심어 겹침 순.

    지난 지면 보관본에는 원문 링크가 없는 호도 있어, 제목만으로도 같은 기사를 알아본다.
    (『겨울이 왜 이렇게 따뜻하지? …』처럼 띄어쓰기·따옴표만 달라진 제목도 잡는다.)
    """
    left_key, right_key = title_key(left), title_key(right)
    if not left_key or not right_key:
        return False
    if left_key == right_key:
        return True
    short, long_key = sorted((left_key, right_key), key=len)
    if len(short) >= 10 and short in long_key:
        return True
    left_words, right_words = _title_words(left), _title_words(right)
    if len(left_words) >= 3 and len(right_words) >= 3:
        shared = left_words & right_words
        if (len(shared) / min(len(left_words), len(right_words)) >= 0.6
                and sum(1 for w in shared if len(w) >= 4) >= 2):
            return True
    return False


def _recent_rows(data, date):
    """지면 하나(feed 형식)에서 비교용 기사 줄을 뽑는다."""
    if not isinstance(data, dict):
        return []
    rows = []
    for article in data.get("articles") or []:
        if not isinstance(article, dict):
            continue
        rows.append({"date": date, "title": article.get("title", ""),
                     "titles": [], "link": article.get("link", "")})
    return rows


def load_recent_articles(out_path, today=None, days=RECENT_ARCHIVE_DAYS):
    """최근 지면에 실린 기사 — [{'date', 'title', 'titles', 'link'}].

    data/archive/*.json(최근 7일) · 오늘 지면(archive 에 아직 없을 때) ·
    data/recent_used.json(최근 14일 · 발행 제목과 원문 제목·원문 링크)을 함께 본다.
    """
    today = today or datetime.now(KST)
    folder = archive_dir(out_path)
    cutoff = (today - timedelta(days=days)).strftime("%Y-%m-%d")
    rows = []
    names = []
    if os.path.isdir(folder):
        names = sorted(n for n in os.listdir(folder)
                       if n.endswith(".json") and n != "index.json")
    for name in names:
        date = name[:-5]
        if not ARCHIVE_DATE_RE.match(date) or date < cutoff:
            continue
        rows += _recent_rows(_read_json(os.path.join(folder, name)), date)
    rows += _recent_rows(_read_json(out_path), today.strftime("%Y-%m-%d"))

    used = _read_json(os.path.join(os.path.dirname(out_path) or ".", RECENT_USED_FILE))
    used_cutoff = (today - timedelta(days=RECENT_USED_DAYS)).strftime("%Y-%m-%d")
    for day in (used or {}).get("days") or []:
        if not isinstance(day, dict) or str(day.get("date") or "") < used_cutoff:
            continue
        for item in day.get("articles") or []:
            if not isinstance(item, dict):
                continue
            rows.append({"date": day.get("date"), "title": item.get("title", ""),
                         "titles": [t for t in (item.get("titles") or []) if t],
                         "link": item.get("link", "")})
    # 오늘 지면은 '지난 지면'이 아니다 — 같은 날 지면을 다시 손볼 때 오늘 기사가 빠지지 않게.
    today_key = today.strftime("%Y-%m-%d")
    return [row for row in rows if str(row.get("date") or "") != today_key]


def normalize_image(link: str) -> str:
    """사진 주소 비교 키 — 크기·자르기 파라미터(?w=2048&h=667&fit=clip)는 떼고 본다."""
    url = (link or "").strip().split("#", 1)[0]
    base, sep, query = url.partition("?")
    if sep and query:
        keep = [part for part in query.split("&")
                if part and not TRACKING_PARAM.match(part.split("=", 1)[0])
                and part.split("=", 1)[0].lower() not in ("w", "h", "fit", "quality", "q", "width", "height")]
        if keep:
            return base.rstrip("/") + "?" + "&".join(keep)
    return base.rstrip("/")


def load_recent_shorts(out_path, today=None, days=SHORT_REPEAT_DAYS, avoid_days=SHORT_AVOID_DAYS):
    """최근 지면(days일)에 실린 사진·단신 — 단신 중복 검사용.

    348호(2026-12-14) s2·s3 가 347호(12-13) s1·s2 와 제목·문장·사진이 똑같았다.
    NASA 사진 단신은 아이가 읽지 않았어도 이틀 연속 같은 사진이 나가면 안 되므로,
    기사용(RecentFilter)과 달리 단신은 '읽었는지'와 상관없이 최근 지면에 실린 것을 뺀다.
    오늘 지면은 '지난 지면'이 아니다 — 같은 날 다시 손볼 때 오늘 단신이 빠지지 않게 한다.

    r24 — 7일 창은 8일 만에 같은 단신이 돌아오는 것을 막지 못했다.
    12-09 s2「딥 안드로메다」가 12-17 s3 으로 같은 사진·같은 문구로 다시 나왔다.
    그래서 최근 7일은 '절대 다시 쓰지 않는' 목록(links · titles · imgs)으로,
    7~30일 지면은 '되도록 다시 쓰지 않는' 목록(old_links · old_titles · old_imgs)으로 같이 읽는다.
    """
    today = today or datetime.now(KST)
    folder = archive_dir(out_path)
    today_key = today.strftime("%Y-%m-%d")
    hard_cutoff = (today - timedelta(days=days)).strftime("%Y-%m-%d")
    avoid_cutoff = (today - timedelta(days=avoid_days)).strftime("%Y-%m-%d")
    links, titles, imgs = {}, [], {}
    old_links, old_titles, old_imgs = {}, [], {}
    img_counts, link_counts = {}, {}      # 30일 안에 몇 번 나왔는지 — 두 번 넘게 쓴 사진은 폴백에서도 안 쓴다
    names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    for name in names:
        if not name.endswith(".json") or name == "index.json":
            continue
        date = name[:-5]
        if not ARCHIVE_DATE_RE.match(date) or date < avoid_cutoff or date >= today_key:
            continue
        hard = date >= hard_cutoff
        data = _read_json(os.path.join(folder, name)) or {}
        for short in data.get("shorts") or []:
            if not isinstance(short, dict):
                continue
            key = normalize_link(short.get("link") or "")
            title = str(short.get("title") or "").strip()
            image = normalize_image(short.get("img") or "")
            if key:
                link_counts[key] = link_counts.get(key, 0) + 1
            if image:
                img_counts[image] = img_counts.get(image, 0) + 1
            if hard:
                if key:
                    links[key] = date
                if title:
                    titles.append((title, date))
                if image:
                    imgs[image] = date
            else:
                if key:
                    old_links[key] = date
                if title:
                    old_titles.append((title, date))
                if image:
                    old_imgs[image] = date
    return {"links": links, "titles": titles, "imgs": imgs,
            "old_links": old_links, "old_titles": old_titles, "old_imgs": old_imgs,
            "img_counts": img_counts, "link_counts": link_counts}


def load_older_shorts(out_path, today=None, days=SHORT_REPEAT_DAYS, lookback=SHORT_ARCHIVE_DAYS):
    """최근 days일 밖 ~ lookback일 안의 지난 지면 사진·단신 — [(날짜, short)] 최신순(r22).

    오늘 사진이 모자라 3건을 못 채웠을 때, 어제·그제 사진을 또 싣는 대신
    더 오래전 지면에서 아직 안 쓴 사진을 먼저 찾아 쓰기 위한 목록이다.

    r24 — 8일 만에 돌아온 12-09 s2「딥 안드로메다」 같은 일이 있었다.
    폴백 사진도 SHORT_FALLBACK_MIN_DAYS(10일)보다 최근 것이면 아예 후보로 두지 않는다.
    """
    today = today or datetime.now(KST)
    folder = archive_dir(out_path)
    if not os.path.isdir(folder):
        return []
    days = max(days, SHORT_FALLBACK_MIN_DAYS)
    newest = (today - timedelta(days=days)).strftime("%Y-%m-%d")
    oldest = (today - timedelta(days=lookback)).strftime("%Y-%m-%d")
    today_key = today.strftime("%Y-%m-%d")
    rows = []
    for name in sorted(os.listdir(folder), reverse=True):
        if not name.endswith(".json") or name == "index.json":
            continue
        date = name[:-5]
        # 최근 days일 지면은 '중복'이라 여기 넣지 않는다 — 오늘 지면도 지난 지면이 아니다.
        if not ARCHIVE_DATE_RE.match(date) or date >= newest or date <= oldest or date == today_key:
            continue
        data = _read_json(os.path.join(folder, name)) or {}
        for short in data.get("shorts") or []:
            if isinstance(short, dict):
                rows.append((date, short))
    return rows


def short_repeat_reason(short, recent_shorts):
    """최근 지면에 이미 실린 사진·단신인지 — 실렸으면 그 날짜를, 아니면 빈 글자를 돌려준다."""
    if not recent_shorts:
        return ""
    key = normalize_link((short or {}).get("link") or "")
    if key and key in (recent_shorts.get("links") or {}):
        return recent_shorts["links"][key]
    image = normalize_image((short or {}).get("img") or "")
    if image and image in (recent_shorts.get("imgs") or {}):
        return recent_shorts["imgs"][image]
    title = str((short or {}).get("title") or "").strip()
    if not title:
        return ""
    for old_title, date in recent_shorts.get("titles") or []:
        if same_title(title, old_title):
            return date
    return ""


def short_reuse_reason(short, recent_shorts):
    """7일은 지났지만 30일 안에 이미 쓴 사진·단신 소스인지 — 썼으면 그 날짜(r24).

    12-09 s2「딥 안드로메다」가 8일 뒤 12-17 s3 으로 같은 사진·같은 문구로 돌아왔다.
    같은 소스 기사(링크)·같은 사진(주소)·같은 제목은 아이에게 '또 그 사진'이므로 30일 안에는 쓰지 않는다.
    (그래도 사진이 모자란 날에는 최근 7일 밖 지난 사진을 '사진만' 빌려 쓰고 문구는 새로 쓴다 — build_shorts)
    """
    if not recent_shorts:
        return ""
    key = normalize_link((short or {}).get("link") or "")
    if key and key in (recent_shorts.get("old_links") or {}):
        return recent_shorts["old_links"][key]
    image = normalize_image((short or {}).get("img") or "")
    if image and image in (recent_shorts.get("old_imgs") or {}):
        return recent_shorts["old_imgs"][image]
    title = str((short or {}).get("title") or "").strip()
    if not title:
        return ""
    for old_title, date in recent_shorts.get("old_titles") or []:
        if same_title(title, old_title):
            return date
    return ""


def short_used_twice(short, recent_shorts):
    """30일 안에 두 번 넘게 쓴 사진·소스인지 — 폴백에서도 같은 사진을 되풀이하지 않게(r24).

    12-06~12-08 사흘 내리 실렸던 오리온 사진처럼 이미 여러 번 나온 사진은,
    사진이 모자란 날에도 다시 빌려 오지 않는다(한 번만 나온 지난 사진을 쓴다).
    """
    if not recent_shorts:
        return ""
    for table, value in (("link_counts", normalize_link((short or {}).get("link") or "")),
                         ("img_counts", normalize_image((short or {}).get("img") or ""))):
        if value and (recent_shorts.get(table) or {}).get(value, 0) >= 2:
            return "이미 두 번 넘게 쓴 사진"
    return ""


def load_read_titles(url="", passcode="", timeout=15):
    """구글 시트에서 루카가 읽은 기사 제목을 읽어 온다.

    POST {"action": "list", "passcode": …} → reads(title·date·id·deleted).
    설정이 없거나 조회에 실패하면 None — 부르는 쪽이 '모르면 지난 지면을 모두 뺀다'로 돈다.
    """
    url = (url or "").strip()
    passcode = (passcode or "").strip()
    if not url or not passcode:
        print("읽은 기사 목록: 설정 없음 — 지난 7일 지면 기사를 모두 뺍니다", file=sys.stderr)
        return None
    try:
        res = requests.post(url, json={"action": "list", "passcode": passcode},
                            headers={"Content-Type": "application/json"}, timeout=timeout)
        res.raise_for_status()
        payload = res.json()
    except Exception as exc:  # noqa: BLE001 — 시트가 죽어도 오늘 신문은 나가야 한다
        print(f"! 읽은 기사 목록을 불러오지 못했습니다({type(exc).__name__}) — "
              f"지난 7일 지면 기사를 모두 뺍니다", file=sys.stderr)
        return None
    if not isinstance(payload, dict) or not payload.get("ok"):
        error = payload.get("error") if isinstance(payload, dict) else ""
        print(f"! 읽은 기사 목록 응답이 올바르지 않습니다({error or 'ok=false'}) — "
              f"지난 7일 지면 기사를 모두 뺍니다", file=sys.stderr)
        return None
    titles = []
    for read in payload.get("reads") or []:
        if not isinstance(read, dict) or read.get("deleted"):
            continue
        title = str(read.get("title") or "").strip()
        if title:
            titles.append(title)
    print(f"읽은 기사 {len(titles)}편 확인 — 읽은 기사만 새 후보에서 뺍니다")
    return titles[:SHEET_TITLES_MAX]


class RecentFilter:
    """최근 지면·읽은 기사 중복을 거르는 문지기.

    read_titles 가 None 이면 시트를 못 읽은 것 — 지난 7일 지면 기사를 모두 뺀다.
    리스트면 그 제목과 겹치는(읽은) 기사만 빼고, 안 읽은 지난 기사는 다시 후보로 올린다.

    r24 — 링크·제목이 달라도 같은 사건이면(다른 매체가 같은 일을 쓴 기사) 빼는 검사를 더했다.
    단, 같은 링크·제목이라 '다시 실어도 되는' 줄(아이가 안 읽은 지난 기사)은 그 검사에서 뺀다.
    """

    def __init__(self, recent=None, read_titles=None):
        self.recent = list(recent or [])
        self.read_titles = read_titles
        self._events = None

    def _was_read(self, titles):
        if self.read_titles is None:
            return False
        return any(same_title(t, read) for t in titles if t for read in self.read_titles)

    def _event_rows(self):
        """같은 사건 검사용 표 — 처음 물을 때 한 번만 만든다."""
        if self._events is None:
            self._events = same_event_rows([(index, row.get("date") or "지난 호", row)
                                            for index, row in enumerate(self.recent)
                                            if isinstance(row, dict)])
        return self._events

    def reason(self, title, link, description=""):
        """빼야 하면 까닭을, 그냥 새 기사면 빈 글자를 돌려준다."""
        if self.read_titles is not None and self._was_read([title]):
            return "읽은 기사"
        key = normalize_link(link or "")
        again = set()          # 같은 기사인데 아이가 안 읽은 줄 — 다시 실어도 되는 줄
        for index, row in enumerate(self.recent):
            if not isinstance(row, dict):
                continue
            row_link = normalize_link(row.get("link") or "")
            titles = [row.get("title") or ""] + list(row.get("titles") or [])
            same_link = bool(key and row_link and key == row_link)
            matched = same_link or any(same_title(title, t) for t in titles if t)
            if not matched:
                continue
            if self.read_titles is None:
                return f"최근 지면({row.get('date') or '지난 호'})"
            if self._was_read([title] + [t for t in titles if t]):
                return f"읽은 기사({row.get('date') or '지난 호'})"
            # 링크가 같은 줄(또는 지난 보관본에 링크가 없어 모르는 줄)만 '같은 기사'로 되짚어 실을 수 있다.
            # 링크가 다른데 제목만 비슷하면 다른 매체·다른 기사이므로 아래 '같은 사건' 검사로 넘긴다.
            if same_link or not row_link:
                again.add(index)
        # 링크·제목은 달라도 같은 사건(같은 기관·인물·금액)이면 싣지 않는다 — 같은 지면이 아니라 지난 지면과도(r24).
        text = f"{title} {str(description or '')[:240]}".strip() if description else (title or "")
        why = same_event_reason(text, self._event_rows(), skip_ids=again)
        if why:
            return why
        return ""


RECENT_USED_KEYS = ("title", "titles", "link", "source")


def save_recent_used(feed, out_path, rss_titles=None, today=None, days=RECENT_USED_DAYS):
    """발행한 기사의 발행 제목·원문 제목·원문 링크를 data/recent_used.json 에 남긴다.

    지난 지면 보관본에 원문 링크가 없는 호도 있어, 다음 날 중복을 링크와 제목으로 함께 잡는다.
    최근 14일만 남기고, 같은 날짜를 다시 발행하면(지면 손보기·재실행) 그날 기록을 새로 쓴다.
    """
    today = today or datetime.now(KST)
    date = str(feed.get("date") or "").strip()
    if not ARCHIVE_DATE_RE.match(date):
        return None
    path = os.path.join(os.path.dirname(out_path) or ".", RECENT_USED_FILE)
    data = _read_json(path) or {}
    rss_titles = rss_titles or {}
    articles = []
    for article in feed.get("articles") or []:
        if not isinstance(article, dict):
            continue
        title = str(article.get("title") or "").strip()
        link = str(article.get("link") or "").strip()
        rss = str(rss_titles.get(normalize_link(link)) or "").strip()
        titles = [t for t in (title, rss) if t]
        row = {key: article.get(key) for key in RECENT_USED_KEYS if article.get(key) is not None}
        row.update({"title": title, "titles": titles, "link": link})
        articles.append(row)
    cutoff = (today - timedelta(days=days)).strftime("%Y-%m-%d")
    kept = [day for day in data.get("days") or []
            if isinstance(day, dict) and str(day.get("date") or "") >= cutoff
            and str(day.get("date") or "") != date]
    kept.append({"date": date, "articles": articles})
    kept.sort(key=lambda day: str(day.get("date")), reverse=True)
    payload = {"version": RECENT_USED_VERSION,
               "updatedAt": today.isoformat(timespec="seconds"),
               "days": kept}
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    return path, sum(len(day.get("articles") or []) for day in kept)


def collect(edited_links=None, prefer_fresh=False, prev=None, need_knowledge=False, recent=None):
    """후보를 모아 아이가 읽을 만한 순으로 정렬한다.

    need_knowledge 가 True 면(이번 주에 아직 지식·원리형 기사가 없으면) 과학·기술·상식
    후보에 가점을 주어, 주 1회는 꼭 지식형 기사가 실리게 한다.
    recent 는 RecentFilter — 최근 지면에 실린(그리고 아이가 읽은) 기사를 걸러 낸다.
    """
    edited_links = edited_links or set()
    now = datetime.now(timezone.utc)
    seen_titles, seen_links = set(), set()
    candidates = []
    status = []

    for feed_field, source, url in FEEDS:
        parsed, error = fetch_feed(url)
        if parsed is None:
            status.append((source, url, "FAIL", 0, error))
            continue
        kept = 0
        blocked = 0
        promo = 0
        repeated = 0
        repeated_note = ""
        for entry in parsed.entries:
            title = clean_text(entry.get("title", ""))
            if not title:
                continue
            description = clean_text(entry.get("summary", entry.get("description", "")))
            lowered = title.lower()
            # 어른 주제와 기업 홍보성 기사는 후보에서 뺀다.
            adult = adult_reason(title, description)
            if adult[0]:
                blocked += 1
                continue
            if promo_reason(title, description)[0]:
                promo += 1
                continue
            published = entry_time(entry)
            age_hours = (now - published).total_seconds() / 3600 if published else 999
            link = (entry.get("link") or "").strip()
            # 사진·단신(APOD·어린이동아 사진)은 하루 한 장이라 96시간 창을 넘겨도 후보로 남긴다(r18).
            # 늘 같은 사진이 3건에 남던 원인이라, 단신만 7일가량을 본다.
            short_ish = is_short_item({"source": source, "link": link, "title": title,
                                      "description": description})
            if age_hours > (SHORT_WINDOW_HOURS if short_ish else WINDOW_HOURS) or age_hours < -6:
                continue
            # 필독·1면 후보는 영상 소개·한 줄 요약을 빼고, 사진 단신만 shorts 로 보낸다.
            if is_brief_candidate(source, link, title, description):
                continue
            key_title = re.sub(r"[^0-9a-z가-힣]", "", lowered)[:40]
            if key_title in seen_titles or (link and link in seen_links):
                continue
            # 지난 지면에 실린 기사(또는 아이가 읽은 기사)는 다시 뽑지 않는다.
            if recent is not None:
                why = recent.reason(title, link, description)
                if why:
                    repeated += 1
                    repeated_note = why
                    continue
            seen_titles.add(key_title)
            if link:
                seen_links.add(link)
            field = feed_field if feed_field != "auto" else guess_field(title, description)
            candidates.append({
                "field": field,
                "field_source": "feed" if feed_field != "auto" else "guess",
                "source": source,
                "title": title,
                "description": description,
                "link": link,
                "age": age_hours,
                "published": published.astimezone(KST) if published else now.astimezone(KST),
                "image": entry_image(entry),
                "english": not re.search(r"[가-힣]", title),
                "kid": kid_score(title, description, source),
                "knowledge": is_knowledge_article({"field": field, "title": title, "description": description}),
            })
            kept += 1
        note = f"{kept}건 후보" + (f" · 어른 주제 {blocked}건 제외" if blocked else "") + (
            f" · 홍보성 {promo}건 제외" if promo else "") + (
            f" · 중복 {repeated}건 제외({repeated_note})" if repeated else "")
        status.append((source, url, "OK", len(parsed.entries), note))

    # NASA image-article·APOD 같은 사진 단신과 어린이동아 사진 단신은 필독 기사에서 빼고 shorts 로 보낸다.
    shorts_pool = [c for c in candidates if is_short_item(c)]
    main_candidates = [c for c in candidates if not is_short_item(c)]
    # APOD 은 홈페이지 메뉴가 섞이지 않은 APOD 피드의 제목·설명으로 바꿔 둔다.
    if any(is_apod(c) for c in shorts_pool):
        index = apod_index()
        for c in shorts_pool:
            if is_apod(c):
                enrich_apod(c, index)
    # 어린이동아 사진 단신은 원문에서 사진과 한국어 설명을 받아 둔다(요약은 영어 + 300자 잘림).
    enrich_donga_photos(shorts_pool)

    # 초2~3이 읽을 만한 주제(kid 점수)를 먼저 보고, 같은 점수면 최신 기사를 본다.
    # 이번 주에 아직 지식·원리형 기사가 없으면 그런 기사를 앞세운다(주 1회 보장).
    # Gemini 없이 돌 때는 이미 편집본이 있는 기사를 먼저 살린다(본문 품질 유지).
    knowledge_bonus = KNOWLEDGE_PICK_BONUS if need_knowledge else 0

    def rank(candidate):
        score = candidate["kid"] + (knowledge_bonus if candidate.get("knowledge") else 0)
        return score

    if prefer_fresh:
        main_candidates.sort(key=lambda c: (-rank(c), c["age"]))
    else:
        main_candidates.sort(key=lambda c: (0 if normalize_link(c["link"]) in edited_links else 1,
                                            -rank(c), c["age"]))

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


TRACKING_PARAM = re.compile(r"^(?:utm_[a-z]+|fbclid|gclid|igshid|ref|from|output|mod|_ga)$", re.I)


def normalize_link(link: str) -> str:
    """같은 기사인지 비교할 링크 키.

    추적용 파라미터(utm_*, fbclid …)는 떼지만, 기사 번호(?idxno=…) 같은
    식별 파라미터는 남긴다. 어린이동아처럼 모든 기사 링크가
    `articleView.html?idxno=…` 인 피드에서 기사가 하나로 합쳐지지 않도록.
    """
    link = (link or "").strip().split("#", 1)[0]
    base, sep, query = link.partition("?")
    if sep and query:
        keep = [part for part in query.split("&")
                if part and not TRACKING_PARAM.match(part.split("=", 1)[0])]
        if keep:
            return base.rstrip("/") + "?" + "&".join(keep)
    return base.rstrip("/")


EDITORIAL_KEYS = ("title", "deck", "body", "sum", "why", "words", "quiz", "image", "imageCredit", "len", "chars", "sourceDate")

# 기사 사진으로 쓸 수 없는 주소 — 사이트 로고·자리표시 그림·빈 칸. (진짜 기사 사진만 싣는다)
NOT_PHOTO_RE = re.compile(
    r"(?:^|[/_.-])(?:logo|logos|favicon|default|placeholder|noimage|no[-_]?image|blank|spacer|spacer\.gif|"
    r"opengraph[-_]default|common[-_]img)(?:[/_.-]|$)", re.I)


def valid_photo(url: str) -> str:
    """기사 사진으로 쓸 수 있는 주소인지 — http(s) 이고 로고·자리표시 그림이 아닐 때만 돌려준다."""
    url = clean_image_url(url)
    if not url.lower().startswith(("http://", "https://")):
        return ""
    if re.search(r"\.svg(?:\?|$)", url, re.I):
        return ""
    if NOT_PHOTO_RE.search(url):
        return ""
    return url


def clean_donga_photo_text(raw: str) -> str:
    """어린이동아 사진 단신 설명에서 군더더기를 걷어 낸다.

    원문 본문은 `영어 사진 설명 + 지역=AP뉴시스 >> 날짜 지역. 한국어 설명 …` 꼴이고,
    설명 문장은 `*…*` 로 묶여 있으며 꼬리에 스크립트·저작권·기자 이름이 붙는다.
    → 영어 사진 설명(데이터라인 앞)·기사 꼬리는 버리고 한국어 설명만 남긴다.
    피드 요약(300자에서 잘린 글)에도 같은 함수를 걸 수 있게 여러 번 돌려도 결과가 같다.
    """
    text = re.sub(r"<script[\s\S]*?</script>", " ", raw or "")
    text = clean_text(text).replace("*", " ")
    text = re.sub(r"([‘’“”'\"(\[])\s+", r"\1", text)   # '‘ 크리스마스' → '‘크리스마스'
    text = re.sub(r"\s+", " ", text).strip()
    match = DONGA_PHOTO_MARK_RE.search(text[:800])
    if match:
        text = text[match.end():]
    elif re.match(r"[A-Za-z]", text):
        # 데이터라인이 잘려 온 날 — 첫 한글 앞까지의 영어 사진 설명을 버린다.
        first_korean = re.search(r"[가-힣]", text[20:])
        if first_korean and first_korean.start() < 500:
            text = text[20 + first_korean.start():]
    text = re.split(r"\$\(function|다른\s*기사|Copyright|무단\s*전재|ⓒ", text)[0]
    return text.strip()


def donga_photo_detail(link: str) -> dict:
    """어린이동아 사진 단신 원문에서 사진 주소와 한국어 설명을 한 번에 받는다.

    og_image() 와 같은 페이지를 두 번 부르지 않게 결과를 OG_CACHE 에도 넣는다.
    실패하면 빈 값 — 부르는 쪽이 사진 없는 단신으로 싣지 않는다.
    """
    key = normalize_link(link or "")
    if key in DONGA_DETAIL_CACHE:
        return DONGA_DETAIL_CACHE[key]
    detail = {"image": "", "description": ""}
    try:
        response = requests.get(link, headers=UA, timeout=20)
        response.raise_for_status()
        page = response.text
        match = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', page)
        if not match:
            match = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', page)
        if match:
            detail["image"] = clean_image_url(match.group(1))
        start = page.find('itemprop="articleBody"')
        if start < 0:
            start = page.find("article-view-content-div")
        if start >= 0:
            detail["description"] = clean_donga_photo_text(page[start:start + 8000])
    except Exception:
        detail = {"image": "", "description": ""}
    if detail["image"]:
        OG_CACHE[link] = detail["image"]
    DONGA_DETAIL_CACHE[key] = detail
    return detail


def article_photo(item, editorial=None):
    """기사 대표 사진 — 피드에 실린 사진 → 원문 페이지의 og:image 순으로 고른다.

    단신(build_shorts)과 같은 방식이다. 둘 다 없거나 로고·자리표시 그림이면 사진 없이 간다.
    """
    editorial = editorial or {}
    for candidate in (editorial.get("image"), item.get("image"), og_image(item.get("link", ""))):
        photo = valid_photo(candidate)
        if photo:
            return photo
    return ""


def resolve_field(item, editorial=None):
    """기사의 분야를 정한다.

    피드가 분야를 정해 준 기사(sci·eco·world·sport·think)는 그 분야를 그대로 쓴다.
    auto 피드에서 guess_field 가 붙인 분야도 그대로 두고, Gemini 응답이 다른 field 를 실어
    보내더라도 제목·요약에 그 분야 낱말이 둘 이상 있고 원래 분야 낱말은 없을 때만 받아들인다.
    (『우정 이야기』가 응답의 field 하나로 과학·우주가 되는 일을 막는다.)
    """
    field = item.get("field") or "world"
    suggested = (editorial or {}).get("field")
    if isinstance(suggested, str) and suggested in FIELD_NAME and suggested != field:
        text = f"{item.get('title') or ''} {item.get('description') or ''}"
        if (item.get("field_source") == "guess"
                and len(_field_words(suggested, text)) >= 2
                and not _field_words(field, text)):
            field = suggested
    return field


def _sanitize_short(short):
    """이미 만들어진 단신의 제목·줄을 다듬는다.

    지난 지면의 단신을 그대로 다시 쓰면 찌꺼기가 계속 따라오므로,
    APOD 이면 메뉴 찌꺼기·선행 기호를 걷어 내고, 어느 쪽이든 표기(로먼·가이아)와
    말투('~해요'체)를 오늘 규칙에 맞춘다. 남은 줄이 없으면 None 을 돌려 이 단신은 버리게 한다.
    """
    short = dict(short)
    lines = list(short.get("lines") or [])
    if is_apod(short):
        short["title"] = clean_apod_title(short.get("title", "")) or short.get("title", "")
        lines = [clean_apod_description(line) for line in lines]
    short["title"] = fix_short_text(short.get("title", "")) or short.get("title", "")
    lines = [fix_short_text(line) for line in lines]
    lines = [line for line in lines if line]
    # 예전 판에 남은 도입 질문('안드로메다 은하를 둘러싼 구름은 무엇입니까?')은 다른 줄이 있으면 뺀다(r24).
    if len(lines) > 1:
        kept = [line for line in lines
                if not (line.rstrip().endswith("?") and len(line) <= 40)]
        lines = kept or lines
    if not lines:
        return None
    short["lines"] = lines
    return short


def refresh_old_short(short, use_gemini=True):
    """7일 밖 지난 지면의 사진을 다시 쓸 때 문구는 예전 판을 옮기지 않고 새로 쓴다(r24).

    사진은 지난 지면에서 안 쓴 것을 '사진만' 빌려 오고, 두 줄은 오늘 Gemini 에게 다시 부탁한다.
    Gemini 가 없으면(키 없음·과부하) 다듬기만 한 예전 글을 쓴다 — 그런 날의 부득이한 폴백이다.
    """
    clean = _sanitize_short(short)
    if clean is None:
        return None
    if not use_gemini:
        return clean
    item = {"title": clean.get("title", ""),
            "description": " ".join(clean.get("lines") or []),
            "source": clean.get("source", ""),
            "link": clean.get("link", ""),
            "english": False}
    edited = gemini_short(item)
    if not edited:
        return clean
    title = fix_short_text(edited.get("title", ""))[:70]
    lines = [fix_short_text(line)[:180] for line in edited.get("lines") or []]
    lines = [line for line in lines if line]
    if title:
        clean["title"] = title
    if lines:
        clean["lines"] = lines[:2]
    return clean


def build_shorts(pool, existing_shorts, use_gemini=True, recent_shorts=None,
                 main_articles=None, photo_detail=None, source_cap=SHORT_SOURCE_MAX,
                 older_shorts=None):
    """NASA 오늘의 사진·APOD, 어린이동아 사진 같은 단신을 '사진·짧은 뉴스' 카드로 만든다.

    단신도 기사와 같은 담백한 '~해요'체로 쓴다 — Gemini 가 있으면 SHORTS_PROMPT 로 두 줄을
    새로 쓰고(gemini_short), 키가 없거나 번역문뿐이면 fix_short_text 로 표기·말투를 다듬는다.

    중복(r18) — 348호 s2·s3 가 347호 s1·s2 와 똑같았다. NASA 사진은 하루 한 장이라
    풀 앞쪽 2건만 보면 거의 매일 같은 사진이 남는다. 그래서
      · 풀 전체를 최신순으로 훑되, 최근 7일 지면에 실린 사진은 건너뛰고
      · 그래도 MAX_SHORTS(2건)가 안 차면 오늘 지면의 다른 단신 → 최근 7일 밖(더 오래전) 지면 사진 순으로 채우며
      · 최근 7일 지면(어제 지면 포함) 사진은 어느 경로에서도 다시 쓰지 않는다(r22).
        채울 사진이 없으면 2건을 억지로 채우지 않고 그만큼만 싣는다.

    재사용 줄이기(r24) — 12-09 s2「딥 안드로메다」가 8일 뒤 12-17 s3 으로 같은 사진·같은 문구로
    다시 나왔다. 7일 창만 보던 검사로는 8일 된 지면을 그대로 지나쳤기 때문이다. 그래서
      · 최근 7일 지면 사진은 어느 경로에서도 다시 쓰지 않고(링크·제목·사진 주소),
      · 7~30일 지면에 쓴 소스(링크) · 사진(주소) · 제목은 후보에서 빼며,
      · 그래도 모자라 지난 사진을 빌려 올 때는 10일 넘게 지난 사진만 '사진만' 빌리고
        두 줄은 오늘 새로 쓴다(refresh_old_short). Gemini 가 없으면 다듬기만 한 글을 쓴다.

    어린이동아 사진 단신(r19) — NASA 사진이 하루 한 장뿐이라 단신을 채우기 어려워
    2026-12-14 사용자 승인("열어둬")으로 어린이동아 '사진' 지면도 후보로 쓴다. 단
      · 사진이 실제로 있는 것만(사진이 없으면 단신으로 싣지 않는다),
      · 오늘 필독 기사와 같은 사진·내용이면 빼고(main_articles),
      · 한 매체 사진이 두 건을 다 차지하지 않게 매체당 1건까지만 먼저 고른다(2026-12-18).
    """
    by_link = {normalize_link(s.get("link", "")): s for s in (existing_shorts or []) if s.get("link")}
    reader = photo_detail or donga_photo_detail
    out, skipped, repeated, twice = [], [], [], []
    main_rows = [(a.get("title") or "", a.get("link") or "") for a in (main_articles or [])
                 if isinstance(a, dict)]

    def fresh(candidate, allow_reuse=False):
        """최근 지면에 실린 사진·단신이면 건너뛴다(같은 지면 안 중복도 막는다).

        allow_reuse 는 사진이 모자라 '지난 지면 사진을 사진만 빌려 오는' 폴백에서만 참이다(r24).
        """
        link = normalize_link(candidate.get("link") or "")
        if link and any(normalize_link(s.get("link") or "") == link for s in out):
            return False
        date = short_repeat_reason(candidate, recent_shorts)
        if date:
            skipped.append(f"{str(candidate.get('title') or '')[:20]}({date})")
            return False
        if not allow_reuse:
            date = short_reuse_reason(candidate, recent_shorts)
            if date:
                repeated.append(f"{str(candidate.get('title') or '')[:20]}({date})")
                return False
        return True

    def clashes_main(candidate):
        """오늘 필독 기사와 같은 사진·내용이면 단신으로 또 싣지 않는다."""
        key = normalize_link(candidate.get("link") or "")
        title = candidate.get("title") or ""
        for main_title, main_link in main_rows:
            if key and main_link and normalize_link(main_link) == key:
                return True
            if title and main_title and same_title(title, main_title):
                return True
        return False

    def source_left(item):
        """이 후보를 실어도 매체 상한에 걸리지 않는지(한 매체 사진이 단신을 다 차지하지 않게)."""
        if not source_cap:
            return True
        source = ((by_link.get(normalize_link(item.get("link") or "")) or {}).get("source")
                  or item.get("source") or "")
        return sum(1 for s in out if (s.get("source") or "") == source) < source_cap

    def make_short(item):
        """후보 하나를 단신 카드로 만든다. 실을 수 없으면 None."""
        key = normalize_link(item["link"])
        old = by_link.get(key)
        if old:                                   # 오늘 지면에 이미 있는 단신은 그대로 살린다
            short = _sanitize_short(old)
            if short is None:
                return None
            short["sourceDate"] = old.get("sourceDate") or f"{item['published'].month}월 {item['published'].day}일"
            return short
        apod = is_apod(item)
        donga = (is_donga_photo_brief(item.get("source"), item.get("description"))
                 or bool(item.get("photo_brief")))
        title = clean_apod_title(item["title"]) if apod else item["title"]
        title = re.sub(r"^APOD:\s*\d{4}\s+\w+\s+\d+[:\s-]*", "", title, flags=re.I).strip() or title
        if apod:
            description = clean_apod_description(item["description"])
        elif donga:
            description = clean_donga_photo_text(item["description"])
        else:
            description = item["description"]
        image = ""
        if donga:
            # '사진·짧은 뉴스'인데 사진이 없으면 싣지 않는다 — 원문 og:image 한 번 더 확인.
            image = valid_photo(item.get("image") or "") or valid_photo(
                (reader(item.get("link", "")) or {}).get("image", ""))
            if not image or len(description) < 20:
                return None
        if apod:                       # 설명은 두세 문장이면 충분하다(번역도 가볍게)
            description = " ".join(sentences(description)[:3]) or description
        prompt_item = dict(item) if donga else item
        if donga:
            prompt_item["description"] = description
            prompt_item["english"] = False
        edited = gemini_short(prompt_item) if (use_gemini and (item.get("english") or donga)) else None
        if edited:
            title = edited["title"]
            lines = edited["lines"]
        else:
            if item["english"]:
                title = translate(title)
                description = translate(description)
            if apod:                   # 번역문에 남은 메뉴 토막·선행 대시를 한 번 더 걷어 낸다
                title = clean_apod_title(title) or title
                description = clean_apod_description(description)
            if donga:
                # 사진 설명 앞의 '9일 (미국 콜로라도 주) 덴버.' 데이터라인은 단신 줄에서 뺀다.
                body_lines = [s for s in sentences(description)
                              if not (DATELINE_RE.match(s) and not s.rstrip().endswith("요."))]
                lines = (body_lines or sentences(description))[:2] or [clean_text(description) or title]
            else:
                lines = sentences(description)[:2] or [clean_text(description) or title]
            lines = [line for line in lines if line]
            # 원문의 도입 질문('조명을 걸어 놓은 적이 있나요?')은 단신에 그대로 두면 어색하다.
            # 다른 줄이 남을 때만 뺀다 — 질문 하나뿐인 날은 그대로 둔다.
            if len(lines) > 1:
                lines = [line for line in lines
                         if not (line.rstrip().endswith("?") and len(line) <= 40)] or lines
        title = fix_short_text(title)[:70]
        lines = [fix_short_text(line)[:180] for line in lines]
        lines = [line for line in lines if line]
        if not lines:
            return None
        if not donga:
            image = clean_image_url(item.get("image") or og_image(item["link"]))
        short = {
            "id": f"s{len(out) + 1}",
            "kind": "사진" if image else "단신",
            "source": item["source"],
            "sourceDate": f"{item['published'].month}월 {item['published'].day}일",
            "title": title,
            "lines": lines,
            "img": image,
            "imageCredit": f"사진 {item['source']}" if image else "",
            "link": item["link"],
        }
        return short

    # MAX_SHORTS에서 자르지 않고 풀 전체를 본다 — 한 매체 사진이 단신을 다 차지하지 않게 먼저 1건씩.
    blocked = []
    for item in pool:
        if len(out) >= MAX_SHORTS:
            break
        if not source_left(item):
            blocked.append(item)
            continue
        short = make_short(item)
        if short is not None and fresh(short) and not clashes_main(short):
            out.append(short)
    # 사진이 한 매체에만 몰려 단신이 모자란 날 — 상한을 풀고 남은 후보로 채운다.
    for item in blocked:
        if len(out) >= MAX_SHORTS:
            break
        short = make_short(item)
        if short is not None and fresh(short) and not clashes_main(short):
            out.append(short)

    # 단신이 안 차면 오늘 지면의 다른 단신으로 채운다(어제·그제 사진은 건너뛴다).
    if len(out) < MAX_SHORTS and existing_shorts:
        have = {normalize_link(s.get("link", "")) for s in out}
        for short in existing_shorts:
            if len(out) >= MAX_SHORTS:
                break
            key = normalize_link(short.get("link", ""))
            if key in have:
                continue
            clean = _sanitize_short(short)
            if clean is None or not fresh(clean) or clashes_main(clean):
                continue
            out.append(clean)
            have.add(key)
    # 그래도 모자라면 최근 7일 밖(더 오래전) 지면의 사진으로 채운다(r22).
    #   최근 7일에 실린 사진·단신(특히 어제 지면)은 폴백에서도 절대 다시 쓰지 않는다.
    #   지난 지면의 사진이 없으면 2건을 억지로 채우지 않고 그만큼만 싣는다 — 어제 사진을 또 싣는 것보다 낫다.
    #   r24 — 사진만 빌려 오고, 두 줄은 예전 판을 그대로 옮기지 않고 새로 쓴다(refresh_old_short).
    if len(out) < MAX_SHORTS:
        have = {normalize_link(s.get("link", "")) for s in out}
        # 가장 오래전 사진부터 본다 — 10~30일 지난 사진 중에서도 아이가 가장 잊었을 것을 쓴다(r24).
        for date, short in sorted(older_shorts or [], key=lambda row: str(row[0])):
            if len(out) >= MAX_SHORTS:
                break
            key = normalize_link((short or {}).get("link") or "")
            if key and key in have:
                continue
            clean = refresh_old_short(short, use_gemini=use_gemini)
            if clean is None or not fresh(clean, allow_reuse=True) or clashes_main(clean):
                continue
            if short_used_twice(clean, recent_shorts):
                twice.append(f"{str(clean.get('title') or '')[:20]}({date})")
                continue
            print(f"  · 사진·단신이 모자라 {date} 지면 사진을 다시 실었습니다({SHORT_FALLBACK_MIN_DAYS}일 밖 · "
                  f"문구는 {'새로 씀' if use_gemini else '오늘 규칙으로 다듬음'}): "
                  f"{str(clean.get('title') or '')[:24]}", file=sys.stderr)
            out.append(clean)
            have.add(key)
    # 마지막 확인 — 어떤 경로로 들어왔든 최근 7일 지면에 실린 사진·단신은 싣지 않는다(r22).
    if recent_shorts:
        kept = []
        for short in out:
            date = short_repeat_reason(short, recent_shorts)
            if date:
                print(f"  ! 최근 지면({date})에 실린 사진·단신이라 싣지 않습니다: "
                      f"{str(short.get('title') or '')[:24]}", file=sys.stderr)
                continue
            kept.append(short)
        out = kept
    if skipped:
        print(f"  · 사진·단신 중복 제외 {len(skipped)}건: {', '.join(skipped[:4])}", file=sys.stderr)
    if repeated:
        print(f"  · {SHORT_AVOID_DAYS}일 안에 쓴 사진·단신이라 다시 쓰지 않은 후보 {len(repeated)}건: "
              f"{', '.join(repeated[:4])}", file=sys.stderr)
    if twice:
        print(f"  · 이미 두 번 넘게 쓴 사진이라 폴백에서도 빼낸 후보 {len(twice)}건: "
              f"{', '.join(twice[:4])}", file=sys.stderr)
    for i, short in enumerate(out, start=1):
        short["id"] = f"s{i}"
    return out


# ---------------------------------------------------------------------------
# 📰 같은 지면 안 중복 검사 (r20)
#   349호(2026-12-15) a1·a4 가 같은 사안이었다 — 앤트로픽과 앤스로픽의 CEO 가 나란히
#   '인공지능이 인류를 멸종시킬 확률은 낮다'고 반박한, 같은 날 두 매체의 기사였다.
#   분야 상한만 보던 build_feed 는 둘을 모두 실었고, 낱말 풀이 '통제'도 두 기사에 똑같이 들어갔다.
#   · 후보 단계에서 이미 실은 기사와 제목·요약의 핵심 낱말이 겹치면 그 후보를 건너뛴다.
#     (건너뛴 자리는 다음 후보로 채우므로 3편은 그대로 찬다)
#   · 이름·기관은 한두 글자 표기가 달라도 같은 곳으로 본다 — 앤트로픽/앤스로픽.
#   · 낱말 풀이는 지면 전체에서 낱말도, 뜻도 겹치지 않게 한다.
# ---------------------------------------------------------------------------
ISSUE_TOPIC_RATIO = 0.40        # 핵심 낱말이 이만큼 겹치면 같은 사안
ISSUE_ENTITY_RATIO = 0.33       # 이름·기관(4자 이상)까지 겹치면 이만큼만 겹쳐도 같은 사안
ISSUE_TOPIC_MIN_SHARED = 2      # 겹친 핵심 낱말이 최소 이만큼은 되어야 한다
ISSUE_ENTITY_MIN_CHARS = 4      # 이름·기관으로 볼 낱말 길이('앤스로픽'·'다리오')
ISSUE_ENTITY_MATCH = 0.75       # 표기만 조금 다른 이름을 같은 이름으로 보는 기준
ISSUE_TOKEN_MAX_CHARS = 12      # 이보다 긴 토큰은 낱말이 아니라 문장 조각이라 뺀다
ISSUE_WORDS_MIN = 2             # 기사마다 낱말 풀이를 이만큼은 남긴다
# 조사 — '인류를'·'멸종이'처럼 붙어 온 꼬리를 떼어 같은 낱말로 맞춘다.
KOREAN_PARTICLES = tuple(sorted("""을 를 이 가 은 는 의 에 에서 에게 께서 도 만 과 와 로 으로 보다
부터 까지 라고 라는 이라 이며 하고 한테 처럼 밖에 마다 조차 마저 이나 나 든지 인 이란 란
에서도 에서는 으로도 으로는""".split(), key=len, reverse=True))
# 어느 기사에나 나오는 낱말 — 이것만 겹쳐서는 같은 사안으로 보지 않는다.
ISSUE_STOP_TOKENS = frozenset("""
오늘 내일 어제 이번 지난 우리 여러분 사람 사람들 어린이 어린이들 아이 아이들 학생 학생들
학교 학교들 나라 나라들 세계 소식 뉴스 기사 사진 발표 연구진 연구팀 연구원 연구원들 과학자
과학자들 전문가 전문가들 회사 회사들 기업 대표 측 관계자 정부 기관 단체 도시 자연 환경
과학 우주 세상 문화 스포츠 생각 경제 생활 등 등등 것 수 때 곳 데 중 위 아래 안 밖 새
있다 있는 없던 한다 했다 하며 이고 이라고 그리고 하지만 그러나 또한 매우 아주 가장 더 잘 못
대해 위해 통해 따라 대한 위해선 이렇게 그렇게 어떤 이런 그런 저런 모두 함께 다시 처음 마지막
news the and for with that this from says said study scientists people kids children first after
years year days day time world about their they have been more than what when where which who how
a an are as at be been but by can could did do does had has he her here him his if in into is it
its like may most my no not of on one or our out over she so some then there these those to up
was we were will would you your during while according vs next last new two three s t
""".split())


def _strip_particle(token):
    """'인류를' → '인류' 처럼 조사를 떼어 낸다(두 글자 이상 남을 때만)."""
    for particle in KOREAN_PARTICLES:
        if token.endswith(particle) and len(token) - len(particle) >= 2:
            return token[:-len(particle)]
    return token


def topic_tokens(text):
    """제목·요약에서 같은 사안을 가리는 핵심 낱말만 골라 낸다."""
    words = set()
    for raw in re.split(r"[^0-9a-z가-힣]+", str(text or "").lower()):
        if len(raw) < 2 or len(raw) > ISSUE_TOKEN_MAX_CHARS:
            continue
        if raw in ISSUE_STOP_TOKENS:
            continue
        token = _strip_particle(raw)
        if len(token) < 2 or token in ISSUE_STOP_TOKENS:
            continue
        words.add(token)
    return words


def _same_entity(left, right):
    """표기만 한두 글자 다른 이름을 같은 이름으로 본다 — 앤트로픽 ↔ 앤스로픽."""
    if left == right:
        return True
    if min(len(left), len(right)) < ISSUE_ENTITY_MIN_CHARS:
        return False
    return difflib.SequenceMatcher(None, left, right).ratio() >= ISSUE_ENTITY_MATCH


def shared_topic_sets(left, right):
    """두 핵심 낱말 묶음에 함께 들어 있는 낱말 — 이름·기관은 표기가 달라도 하나로 센다."""
    shared = left & right
    for token in left - right:
        if len(token) < ISSUE_ENTITY_MIN_CHARS:
            continue
        for other in right - shared:
            if _same_entity(token, other):
                shared.add(token)
                break
    return shared


def shared_topic_tokens(left_text, right_text):
    """두 글에 함께 나오는 핵심 낱말 — 이름·기관은 표기가 달라도 하나로 센다."""
    return shared_topic_sets(topic_tokens(left_text), topic_tokens(right_text))


def topic_overlap(left_text, right_text):
    """(겹침 비율, 겹친 낱말) — 짧은 쪽 낱말 중 몇 할이 겹쳤는지."""
    left, right = topic_tokens(left_text), topic_tokens(right_text)
    if not left or not right:
        return 0.0, set()
    shared = shared_topic_tokens(left_text, right_text)
    return len(shared) / min(len(left), len(right)), shared


def issue_duplicate_reason(text, picked):
    """이미 실은 기사와 같은 사안인지 — 같으면 까닭, 아니면 빈 글자.

    picked 는 [(이미 실은 기사 글, 화면에 보일 제목)]. 겹친 낱말에 이름·기관(4자 이상)이
    하나라도 있으면 더 낮은 기준(ISSUE_ENTITY_RATIO)으로 본다 — 같은 회사·인물이 두 번 나오면
    제목이 달라도 읽는 사람에게는 같은 뉴스다.
    """
    best = (0.0, set(), "")
    for other_text, other_title in picked or []:
        ratio, shared = topic_overlap(text, other_text)
        if len(shared) < ISSUE_TOPIC_MIN_SHARED:
            continue
        named = any(len(token) >= ISSUE_ENTITY_MIN_CHARS for token in shared)
        bar = ISSUE_ENTITY_RATIO if named else ISSUE_TOPIC_RATIO
        if ratio >= bar and ratio > best[0]:
            best = (ratio, shared, other_title or "")
    if not best[1]:
        return ""
    words = "·".join(sorted(best[1])[:3])
    return f"{words} 겹침" + (f" · {best[2][:20]}" if best[2] else "")


def article_topic_text(article):
    """이미 실은 기사에서 같은 사안을 가릴 글 — 제목·부제(+처음 실을 때의 원문 제목·요약)."""
    if not isinstance(article, dict):
        return ""
    return " ".join([str(article.get("title") or ""), str(article.get("deck") or "")])


# ---------------------------------------------------------------------------
# 🔁 같은 사건은 링크가 달라도 한 번만 (r24)
#   12-15 a6「고교 마라톤 꿈나무 15명에게 장학금을 주었어요」와
#   12-17 a7「달리기 꿈나무 15명에게 장학금을 주었어요」는 같은 재단의 같은 행사였다.
#   링크·제목이 달라 기존 검사(링크 일치·same_title)를 그대로 지나갔다.
#   · 지난 지면(최근 7일 보관본 + 14일 발행 기록)의 발행 제목·원문 제목과 핵심 낱말을 견준다.
#   · 낱말이 둘 이상 겹치고, 그중에 이름·기관(4자 이상)이나 수·금액(15명·3억 원…)이 있어야 '같은 사건'으로 본다.
#     (안세영 선수의 서로 다른 두 경기, 김민선·이상호처럼 사람만 겹치는 기사는 다른 뉴스다)
# ---------------------------------------------------------------------------
SAME_EVENT_RATIO = 0.45        # 수·금액(15명·3억 원)까지 겹칠 때의 기준
SAME_EVENT_ENTITY_RATIO = 0.65 # 수는 없고 이름·기관만 겹칠 때의 기준 — 제목이 거의 같아야 한다
SAME_EVENT_MIN_SHARED = 2      # 겹친 낱말이 최소 이만큼은 되어야 한다
SAME_EVENT_NUMBER_RE = re.compile(
    r"^\d+(?:[.,]\d+)?(?:억|만|천|백|십)?"
    r"(?:명|원|개|곳|년|월|일|시간|분|초|km|m|cm|t|%|위|회|차|대|마리|권|국|가지|배|점|세|살|층)?$")
SAME_EVENT_YEAR_RE = re.compile(r"^(?:19|20)\d\d(?:년)?$")     # '2026'·'2026년' 같은 연도
SAME_EVENT_WEAK_NUMBER_RE = re.compile(r"^(?:\d{1,2}(?:월|일|시|분)|\d+년)$")   # 날짜는 근거로 보지 않는다
SAME_EVENT_DIGIT_RE = re.compile(r"^\d")


def _amount_topic_token(token):
    """수·금액으로 볼 낱말인지 — 15명·3억원·42.195km. 연도·날짜는 근거로 보지 않는다."""
    if len(token) < 2 or SAME_EVENT_YEAR_RE.match(token) or SAME_EVENT_WEAK_NUMBER_RE.match(token):
        return False
    return bool(SAME_EVENT_NUMBER_RE.match(token))


def _entity_topic_token(token):
    """이름·기관으로 볼 낱말인지 — 4자 이상이고 수·연도가 아닌 말(앤스로픽·동아마라톤꿈나무재단)."""
    if SAME_EVENT_DIGIT_RE.match(token):
        return False
    return len(token) >= ISSUE_ENTITY_MIN_CHARS


def _strong_topic_token(token):
    """낱말 하나만으로 '같은 사건'이라고 볼 만한 근거인지 — 이름·기관 또는 수·금액."""
    return _amount_topic_token(token) or _entity_topic_token(token)


def same_event_rows(recent):
    """[(행 번호, 날짜, 기사 줄)] → [(행 번호, 날짜, 글, 핵심 낱말)] — 같은 사건 검사용 표(r24)."""
    rows = []
    for index, date, row in recent or []:
        if not isinstance(row, dict):
            continue
        seen = set()
        for text in [row.get("title") or ""] + list(row.get("titles") or []):
            text = str(text or "").strip()
            if not text or text in seen:
                continue
            seen.add(text)
            rows.append((index, date, text, topic_tokens(text)))
    return rows


def same_event_reason(text, rows, skip_ids=None):
    """지난 지면에 다른 매체 기사로 실린 '같은 사건'인지 — 같으면 까닭, 아니면 빈 글자.

    rows 는 same_event_rows() 가 만든 표, skip_ids 는 보지 않을 행 번호(같은 링크·제목이라
    이미 처리한 줄 — 아이가 안 읽은 지난 기사는 다시 실을 수 있으므로 여기서 또 막지 않는다).
    """
    tokens = topic_tokens(text)
    if not tokens or not rows:
        return ""
    skip = skip_ids or set()
    best = (0.0, set(), "", "")
    for index, date, other_text, other in rows:
        if index in skip or not other:
            continue
        shared = shared_topic_sets(tokens, other)
        if len(shared) < SAME_EVENT_MIN_SHARED:
            continue
        ratio = len(shared) / min(len(tokens), len(other))
        if any(_amount_topic_token(token) for token in shared):
            bar = SAME_EVENT_RATIO
        elif any(_entity_topic_token(token) for token in shared):
            bar = SAME_EVENT_ENTITY_RATIO
        else:
            continue
        if ratio < bar or ratio <= best[0]:
            continue
        best = (ratio, shared, other_text, date)
    if not best[1]:
        return ""
    words = "·".join(sorted(best[1])[:3])
    return f"같은 사건({best[3] or '지난 호'}) — {words} 겹침" + (f" · {best[2][:18]}" if best[2] else "")


def candidate_topic_text(item):
    """후보에서 같은 사안을 가릴 글 — 원문 제목·요약(편집 전)."""
    return " ".join([str(item.get("title") or ""), str(item.get("description") or "")[:400]])


def dedupe_issue_words(articles, label=""):
    """지면 전체에서 낱말 풀이가 겹치지 않게 한다 — 낱말도 뜻도 한 지면에 한 번만.

    버려서 2개가 안 되면 그 기사의 낱말 퀴즈에서 되살린다(퀴즈 문제 문장이 곧 뜻이다).
    """
    seen_words, seen_defs, dropped = set(), set(), []

    def keys(entry):
        word = re.sub(r"\s+", " ", str((entry or {}).get("w") or "")).strip()
        definition = re.sub(r"\s+", " ", str((entry or {}).get("d") or "")).strip()
        return (word, definition,
                word.lower().replace(" ", ""),
                re.sub(r"[^0-9a-z가-힣]", "", definition.lower()))

    for article in articles or []:
        words = article.get("words") or []
        kept = []
        for entry in words:
            word, definition, word_key, def_key = keys(entry)
            if not word_key:
                continue
            if word_key in seen_words or (def_key and def_key in seen_defs):
                dropped.append(f"{word}({article.get('id', '?')})")
                continue
            seen_words.add(word_key)
            if def_key:
                seen_defs.add(def_key)
            kept.append({"w": word, "d": definition})
        if len(kept) < ISSUE_WORDS_MIN:
            for entry in words_from_quiz(article.get("quiz") or []):
                word, definition, word_key, def_key = keys(entry)
                if not word_key or word_key in seen_words or (def_key and def_key in seen_defs):
                    continue
                seen_words.add(word_key)
                if def_key:
                    seen_defs.add(def_key)
                kept.append({"w": word, "d": definition})
                if len(kept) >= ISSUE_WORDS_MIN:
                    break
        if kept != words:
            article["words"] = kept
    if dropped:
        print(f"  · 지면 낱말 풀이 중복 {len(dropped)}건을 뺐습니다: {', '.join(dropped[:4])}"
              + (f" · {label[:24]}" if label else ""), file=sys.stderr)
    return articles


def make_article(item, old, use_gemini, index):
    """후보 하나를 기사로 만든다. 4문단·450자 미만이면 None(필독·1면 탈락)."""
    editorial = None
    source_date = f"{item['published'].month}월 {item['published'].day}일"
    if old and (old.get("body") or old.get("sum")):
        editorial = {k: old[k] for k in EDITORIAL_KEYS if k in old}
    elif use_gemini:
        editorial = gemini_editorial(item)
    if editorial is None:
        editorial = fallback_editorial(item["title"], item["description"], item["english"])

    # 실리기 전 마지막 안전망 — 남은 구연체를 걷고 퀴즈 문제 문장을 q 로 맞춘다(r17).
    # 예전 지면을 그대로 살리는 길(old)에도 건다 — 고쳐 둔 지면이 다시 돌아가지 않게.
    editorial = polish_editorial(editorial, item.get("title", ""))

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

    # 오늘의 미션 기사·필독 장문은 4문단 이상, 450자 이상만.
    if len(body) < MIN_BODY_PARAS or chars < MIN_BODY_CHARS:
        print(f"  · 본문 미달로 제외({len(body)}문단 {chars}자 · {item['source']}): {title[:36]}",
              file=sys.stderr)
        return None

    # 분야는 피드·guess_field 가 정한 것을 쓴다 — 응답의 field 가 덮어쓰지 못하게 한다.
    field = resolve_field(item, editorial)
    editorial.pop("field", None)

    article = {
        "id": f"a{index}",
        "field": field,
        "tag": FIELD_NAME[field],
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
    image = article_photo(item, editorial)
    if image:
        article["image"] = image
        article["imageCredit"] = editorial.get("imageCredit") or f"사진 {item['source']}"
    return article


def _field_full(field, counts, caps, shared=()):
    """그 분야가 상한(또는 함께 쓰는 칸)에 찼는지."""
    if counts.get(field, 0) >= caps.get(field, 0):
        return True
    return any(field in group and sum(counts.get(f, 0) for f in group) >= cap
               for group, cap in shared)


def _take_articles(articles, counts, tried, candidates, existing, use_gemini, caps, shared=(),
                   picked=None):
    """분야 상한(caps)과 함께 쓰는 칸(shared)을 지키며 장문 조건을 통과한 기사를 채운다.

    picked 는 이미 실은 기사 글 [(글, 제목)] — 같은 사안이거나 같은 회사·인물을 다루는
    후보는 싣지 않고 다음 후보로 넘긴다(r20).
    """
    for item in candidates:
        if len(articles) >= MAX_TOTAL:
            return
        if _field_full(item["field"], counts, caps, shared):
            continue
        key = normalize_link(item["link"])
        # 한 후보는 한 번만 편집을 시도한다(Gemini 호출을 두 번 하지 않도록).
        if key in tried:
            continue
        # 같은 사안 중복은 편집 전에 본다 — Gemini 를 부르지 않고 건너뛴다.
        reason = issue_duplicate_reason(candidate_topic_text(item), picked) if picked else ""
        if reason:
            tried.add(key)
            print(f"  · 같은 사안이라 건너뛰었습니다({reason}) — {item['source']}: {item['title'][:36]}",
                  file=sys.stderr)
            continue
        tried.add(key)
        article = make_article(item, existing.get(key), use_gemini, index=len(articles) + 1)
        if article is None:
            continue
        field = article["field"]      # 분야가 다시 정해졌을 수 있으니 그 분야로 다시 본다
        if _field_full(field, counts, caps, shared):
            continue
        # 편집본이 나온 뒤에도 한 번 더 — 원문과 달라진 제목·부제가 겹칠 때.
        reason = issue_duplicate_reason(
            candidate_topic_text(item) + " " + article_topic_text(article), picked) if picked else ""
        if reason:
            print(f"  · 같은 사안이라 뺐습니다({reason}) — {item['source']}: {str(article['title'])[:36]}",
                  file=sys.stderr)
            continue
        articles.append(article)
        counts[field] = counts.get(field, 0) + 1
        if picked is not None:
            picked.append((candidate_topic_text(item) + " " + article_topic_text(article),
                           str(article.get("title") or "")))


def build_feed(candidates, existing, use_gemini, shorts_pool=None, existing_shorts=None,
               prev=None, edited_links=None, must_knowledge=False, recent_shorts=None,
               older_shorts=None):
    """장문 조건을 통과한 기사만 모으고, 그중에서 1면 미션 기사를 고른다.

    편집이 모자라 탈락한 후보는 다음 후보로 계속 매꿔 최대 3편(1면 1 + 아래 2)을 노린다.
    세 편이 같은 분야로 몰리지 않게 먼저 한 분야에 한 편씩 고르고(MAX_TOTAL),
    그래도 모자란 날에만 한 분야 2편까지 열고, 마지막에는 분야 상한을 풀어
    후보 순서대로 채운다(그때는 stderr 로 알린다).
    (어른 주제는 collect() 에서 이미 빠졌으므로 이 폴백도 안전하다.)
    must_knowledge 가 True 면 지식·원리형 후보를 맨 앞에 두어, 주 1회 지식형 기사를 보장한다.
    """
    today = datetime.now(KST)
    if must_knowledge:
        knowledge = [c for c in candidates if c.get("knowledge")][:3]
        if knowledge:
            candidates = knowledge + [c for c in candidates if not c.get("knowledge")]
    articles, counts, tried = [], {f: 0 for f in FIELD_CAP}, set()
    picked = []          # 이미 실은 기사 글 — 같은 사안(같은 회사·인물) 후보를 거르는 기준(r20)
    # 1) 세 편이 같은 분야로 몰리지 않게 한 분야에 한 편씩 — 과학·우주·세상·문화·스포츠·생활·경제·생각거리
    _take_articles(articles, counts, tried, candidates, existing, use_gemini,
                   FIELD_CAP, FIELD_SHARED_CAP, picked=picked)
    # 2) 3편이 모자라면 한 분야 2편까지 열어 본다
    if len(articles) < MAX_TOTAL:
        _take_articles(articles, counts, tried, candidates, existing, use_gemini,
                       FIELD_CAP_RELAXED, FIELD_SHARED_CAP_RELAXED, picked=picked)
    # 3) 그래도 모자란 날(정말 장문 기사가 없는 날)에만 분야 상한을 풀어 3편을 채운다
    if len(articles) < MAX_TOTAL:
        print("  ! 장문 기사가 모자라 분야 상한을 풀고 남은 후보로 채웁니다.", file=sys.stderr)
        _take_articles(articles, counts, tried, candidates, existing, use_gemini, FIELD_CAP_LAST,
                       picked=picked)
    # 한 지면에 같은 낱말·같은 뜻풀이가 두 번 나오지 않게 마지막으로 다듬는다(r20).
    dedupe_issue_words(articles, label=today.strftime("%m-%d"))

    if articles:
        # 1면 후보는 이미 장문 검사를 통과한 기사들뿐이다.
        lead = pick_lead([{"field": a["field"], "link": a["link"], "image": a.get("image", "")}
                          for a in articles], edited_links or set(), prev)
        if lead is not None:
            index = next(i for i, a in enumerate(articles)
                         if normalize_link(a["link"]) == normalize_link(lead["link"]))
            articles.insert(0, articles.pop(index))
    if must_knowledge and articles and not any(is_knowledge_article(a) for a in articles):
        print("  ! 장문 조건을 통과한 지식·원리형 기사가 없어 오늘은 넣지 못했어요 — 내일 다시 시도합니다.",
              file=sys.stderr)
    for index, article in enumerate(articles, start=1):
        article["id"] = f"a{index}"
    lead_id = articles[0]["id"] if articles else ""
    return {
        "version": "1.3.0",
        "date": today.strftime("%Y-%m-%d"),
        "generatedAt": today.isoformat(timespec="seconds"),
        "edition": today.timetuple().tm_yday,
        "greeting": f"{today.month}월 {today.day}일, 오늘은 어떤 이야기가 궁금한가요?",
        "leadId": lead_id,
        "articles": articles,
        "shorts": build_shorts(shorts_pool or [], (existing_shorts or []), use_gemini=use_gemini,
                               recent_shorts=recent_shorts, main_articles=articles,
                               older_shorts=older_shorts),
    }


# ---------------------------------------------------------------------------
# 🎁 주말 별책부록 (v1.3.0) — 이번 주 기사를 모아 토요일에 세 가지 놀이로
# ---------------------------------------------------------------------------
# data/supplement.json
#   currentWeek : 이번 주(월~)에 발행된 기사 누적 — 요일별 수집 기록과 기사 목록
#   weekend     : 이번 주 별책부록(OX 5 · 가로세로 퍼즐 · 1등 뉴스 후보) — 토·일 또는 비었을 때 생성
#   lastWeekend : 지난주 별책부록 — 새 주(월요일)가 시작될 때 weekend 를 옮겨 둔다
# ---------------------------------------------------------------------------
SUPPLEMENT_VERSION = "1.3.0"
SUPP_BEST_MAX = 6
SUPP_CROSS_WORDS = 5
SUPP_DAYS = ("월", "화", "수", "목", "금", "토", "일")


def _iso(day):
    return day.strftime("%Y-%m-%d")


def monday_of(day):
    return day - timedelta(days=day.weekday())


def saturday_of(day):
    return monday_of(day) + timedelta(days=5)


def _fmt_md(day):
    return f"{day.month}월 {day.day}일"


def load_supplement(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict):
            data.setdefault("currentWeek", None)
            data.setdefault("weekend", None)
            data.setdefault("lastWeekend", None)
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"version": SUPPLEMENT_VERSION, "currentWeek": None, "weekend": None, "lastWeekend": None}


def save_supplement(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1)
        handle.write("\n")


def supplement_article(article, date):
    """이번 주 누적본에 담을 기사 한 편 — 주말 놀이를 이 데이터만으로 만들 수 있게 본문까지 둔다."""
    link = (article.get("link") or "").strip()
    snapshot = {
        "key": normalize_link(link) if link else f"{date}|{article.get('title','')}",
        "date": date,
        "id": article.get("id", ""),
        "field": article.get("field", ""),
        "tag": article.get("tag", ""),
        "source": article.get("source", ""),
        "sourceDate": article.get("sourceDate", ""),
        "title": article.get("title", ""),
        "deck": article.get("deck", ""),
        "why": article.get("why", ""),
        "chars": article.get("chars", 0),
        "img": article.get("image") or "",
        "imageCredit": article.get("imageCredit") or "",
        "words": [{"w": w.get("w", ""), "d": w.get("d", "")} for w in (article.get("words") or [])],
        "body": [p for p in (article.get("body") or []) if p],
    }
    snapshot["knowledge"] = is_knowledge_article(snapshot)
    return snapshot


# ── 1등 뉴스 후보 ────────────────────────────────────────────────────────────
def pick_best(articles, limit=SUPP_BEST_MAX):
    """이번 주 기사에서 '1등 뉴스' 후보를 고른다 — 분야가 겹치지 않게, 사진·새 기사 먼저."""
    ordered = sorted(articles, key=lambda a: (a.get("date", ""), a.get("img") or ""), reverse=True)
    picked, used_field = [], set()
    for article in ordered:
        if len(picked) >= limit:
            break
        if article.get("field") in used_field:
            continue
        used_field.add(article.get("field"))
        picked.append(article)
    for article in ordered:
        if len(picked) >= limit:
            break
        if article not in picked:
            picked.append(article)
    out = []
    for article in picked:
        words = article.get("words") or []
        out.append({
            "id": article.get("id", ""),
            "key": article.get("key", ""),
            "field": article.get("field", ""),
            "tag": article.get("tag", ""),
            "title": article.get("title", ""),
            "deck": article.get("deck", ""),
            "source": article.get("source", ""),
            "sourceDate": article.get("sourceDate", ""),
            "img": article.get("img") or "",
            "imageCredit": article.get("imageCredit") or "",
            "kw": (words[0].get("w") if words else "") or "",
        })
    return out


# ── OX 퀴즈 (지식·원리형) ────────────────────────────────────────────────────
# 주말 OX 는 '일정·숫자 외우기'가 아니라 '왜 그런지·어떤 원리인지·무엇이 다른지'를 묻는다.
# 기사의 낱말 뜻풀이(words)와 '왜 중요한가요'(why), 까닭을 말하는 본문 문장에서 문제를 만든다.
_OX_SKIP_HEAD = ("하지만", "그래서", "그러나", "그런데", "이때", "또한", "그리고", "다만", "결국", "이에", "때문에")

# 일정 기간·개최 횟수·관람객 수·연도처럼 외워야만 풀리는 문제는 OX 로 내지 않는다.
_TRIVIA_PATTERNS = (
    r"(?:부터|까지)[^.]{0,16}(?:열|운영|진행|개최|이어|계속|남아|머물)",
    r"(?:관람객|방문객|관중|인원)",
    r"(?:1[89]|20)\d{2}\s*년",
    r"\d[\d,.]*\s*(?:명|편|건|번째|회|차|주년|개|곳)",
    r"\d[\d,.]*\s*(?:%|퍼센트)",
    r"(?:개최|운영)(?:될|할|하는)\s*(?:예정|계획)",
)
_TRIVIA_RE = re.compile("|".join(_TRIVIA_PATTERNS))
# 원리를 살짝 뒤집어 '틀린 말'을 만들 때 쓰는 짝 (기사에 있는 말만 바꾼다).
_ANTONYMS = (
    ("높아지", "낮아지"), ("낮아지", "높아지"),
    ("따뜻해지", "차가워지"), ("차가워지", "따뜻해지"),
    ("빨라지", "느려지"), ("느려지", "빨라지"),
    ("늘어나", "줄어들"), ("줄어들", "늘어나"),
    ("많아지", "적어지"), ("적어지", "많아지"),
    ("커지", "작아지"), ("작아지", "커지"),
    ("강해지", "약해지"), ("약해지", "강해지"),
    ("밝아지", "어두워지"), ("어두워지", "밝아지"),
    ("좋아지", "나빠지"), ("나빠지", "좋아지"),
    ("오르", "내리"), ("내리", "오르"),
    ("모자라", "넘치"), ("넘치", "모자라"),
)
# 까닭·원리를 말하는 문장을 찾는 말
_CAUSE_RE = re.compile(r"때문|까닭|그래서|그러면|하면|라서|어서|니까|영향|현상|원리|체계|장치|과정|"
                       r"바뀌|생겨|만들어|움직|자라|배우|느껴|지켜|막아|도와|견뎌")


def is_trivia_question(text: str) -> bool:
    """일정·횟수·관람객 수처럼 외워야만 풀리는 문제인가 — OX 로 내지 않는다."""
    return bool(_TRIVIA_RE.search(clean_text(text or "")))


def _has_batchim(char: str) -> bool:
    code = ord(char) - 0xAC00
    return 0 <= code <= 11171 and code % 28 != 0


def _josa_eun(word: str) -> str:
    """받침에 맞는 조사 — '평년은' / '엘니뇨는'."""
    stem = re.sub(r"\([^)]*\)", "", word or "").strip()
    if stem and re.match(r"[가-힣]$", stem[-1]):
        return "은" if _has_batchim(stem[-1]) else "는"
    return "는"


def _clean_ox_sentence(text):
    text = clean_text(text)
    text = re.sub(r"\([^)]*\)", "", text)          # 괄호 풀이는 문제를 길게 만든다
    text = re.sub(r"\s+", " ", text).strip(" ,;")
    return text


def _definition_sentence(term, definition):
    """낱말 뜻풀이를 한 문장으로 — '평년은 최근 30년 동안의 평균 날씨나 기온을 말해요.'"""
    term = _clean_ox_sentence(term)
    definition = _clean_ox_sentence(definition)
    if not term or not definition:
        return ""
    definition = definition.rstrip(".")
    if not re.search(r"(?:요|까|다)$", definition):
        last = definition[-1]
        definition += "이에요" if (re.match(r"[가-힣]$", last) and _has_batchim(last)) else "예요"
    return f"{term}{_josa_eun(term)} {definition}."


def _first_sentence(text, low=20, high=90):
    for raw in sentences(text or ""):
        line = _clean_ox_sentence(raw)
        if low <= len(line) <= high:
            return line
    return ""


def _principle_sentence(text):
    """까닭·원리를 말하는 본문 문장 — 숫자만 나열한 문장은 고르지 않는다."""
    for raw in sentences(text or ""):
        line = _clean_ox_sentence(raw)
        if not (24 <= len(line) <= 80) or is_trivia_question(line):
            continue
        if line.startswith(_OX_SKIP_HEAD):
            continue
        if _CAUSE_RE.search(line):
            return line
    return ""


def _inverted(sentence):
    """원리 하나를 뒤집은 '틀린 말' — 바꾼 낱말과 원래 문장을 함께 준다."""
    for word, opposite in _ANTONYMS:
        match = re.search(re.escape(word) + r"\S*", sentence)
        if not match:
            continue
        token = match.group(0)
        wrong_token = opposite + token[len(word):]
        wrong = sentence[:match.start()] + wrong_token + sentence[match.end():]
        return wrong, wrong_token, sentence
    return None


def _ox_credit(article):
    return f"{article.get('source', '')} 「{article.get('title', '')}」"


def _ox_base(article):
    return {
        "tag": article.get("tag", ""),
        "field": article.get("field", ""),
        "src": f"{article.get('source', '')} · {article.get('sourceDate', '')}".strip(" ·"),
        "credit": _ox_credit(article),
        "articleKey": article.get("key", ""),
        "knowledge": is_knowledge_article(article),
    }


def _article_order(articles):
    """지식·원리형 기사를 앞세우고, 같은 무리에서는 새 기사를 먼저."""
    fresh = sorted(articles, key=lambda a: (a.get("date", ""), a.get("id", "")), reverse=True)
    return sorted(fresh, key=lambda a: 0 if is_knowledge_article(a) else 1)


def _ox_candidates(article):
    """기사 한 편에서 맞는 말·틀린 말 후보를 고른다 (지식·원리형만)."""
    words = [w for w in (article.get("words") or [])
             if _clean_ox_sentence(w.get("w")) and _clean_ox_sentence(w.get("d"))]
    base = _ox_base(article)
    truth, fault = None, None

    # ① 낱말 뜻풀이 — '개념이 무엇인지' 묻는 맞는 말
    for word in words:
        statement = _definition_sentence(word.get("w"), word.get("d"))
        if not (20 <= len(statement) <= 85) or is_trivia_question(statement):
            continue
        why = _first_sentence(article.get("why")) or clean_text(article.get("deck") or "")
        truth = dict(base, q=statement, mark=_clean_ox_sentence(word.get("w")), a=True,
                     why=why or f"「{article.get('title', '')}」 기사에 나온 낱말의 뜻이에요.")
        break

    # ② 까닭을 말하는 본문 문장 — 원리 하나를 뒤집어 '왜 그런지' 묻는 틀린 말
    for para in article.get("body") or []:
        line = _principle_sentence(para)
        if not line:
            continue
        inverted = _inverted(line)
        if not inverted:
            continue
        wrong, opposite, original = inverted
        fault = dict(base, q=wrong, mark=opposite, a=False,
                     why=f"본문에는 ‘{original}’라고 나와요.")
        break

    # ③ 다른 낱말의 뜻을 붙여 '무엇이 다른지' 묻는 틀린 말
    if not fault and len(words) >= 2:
        for index, word in enumerate(words):
            term = _clean_ox_sentence(word.get("w"))
            for other in words:
                if other is word:
                    continue
                definition = _clean_ox_sentence(other.get("d"))
                if not definition or term in definition or term[:2] in definition:
                    continue                      # '평년은 … 평년보다' 처럼 겹치는 말은 피한다
                if _clean_ox_sentence(word.get("d"))[:12] == definition[:12]:
                    continue
                statement = _definition_sentence(term, definition)
                if not (20 <= len(statement) <= 85) or is_trivia_question(statement):
                    continue
                fault = dict(base, q=statement, mark=term, a=False,
                             why=f"본문에서 {term}{_josa_eun(term)} "
                                 f"‘{_clean_ox_sentence(word.get('d'))}’라고 했어요.")
                break
            if fault:
                break

    # ④ 낱말이 없는 기사 — why·본문의 까닭 문장으로 맞는 말
    if not truth:
        line = (_principle_sentence(article.get("why"))
                or _principle_sentence(" ".join(article.get("body") or [])))
        if line:
            why = _first_sentence(article.get("why")) or clean_text(article.get("deck") or "")
            truth = dict(base, q=line, mark="", a=True,
                         why=why or f"「{article.get('title', '')}」 기사에 나온 이야기예요.")

    return {"true": truth, "false": fault}


def fallback_ox(articles, count=5):
    """Gemini 없이 만드는 지식·원리형 OX.

    기사의 낱말 뜻풀이(words)와 '왜 중요한가요'(why), 까닭을 말하는 본문 문장에서
    '왜 그런지·어떤 원리인지·무엇이 다른지'를 묻는 문제를 만든다.
    맞는 말 3 · 틀린 말 2 로 섞고, 기사마다 한 문제씩 낸다.
    """
    per_article = [_ox_candidates(article) for article in _article_order(articles)]

    picked, used = [], set()
    for want_true in (True, False, True, False, True):
        chosen = None
        for index, item in enumerate(per_article):
            if index in used:
                continue
            question = item["true"] if want_true else item["false"]
            if question:
                chosen = (index, question)
                break
        if chosen is None:                      # 그 말이 없으면 반대쪽으로 채운다
            for index, item in enumerate(per_article):
                if index in used:
                    continue
                question = item["false"] if want_true else item["true"]
                if question:
                    chosen = (index, question)
                    break
        if chosen is None:
            break
        used.add(chosen[0])
        picked.append(chosen[1])
    if len(picked) < count:                    # 기사가 모자라면 같은 기사에서라도 한 문제 더
        for item in per_article:
            if len(picked) >= count:
                break
            for key in ("true", "false"):
                if item[key] and item[key] not in picked:
                    picked.append(item[key])
                    break
    return picked[:count]


def _top_up_ox(ox, articles, count=5):
    """Gemini 가 3~4문제만 주면 로컬 문제로 5문제를 채운다(기사·문제 중복은 피한다)."""
    ox = list(ox or [])
    if len(ox) >= count:
        return ox[:count]
    used_keys = {q.get("articleKey") for q in ox if q.get("articleKey")}
    used_q = {q.get("q") for q in ox}
    for extra in fallback_ox(articles, count=count + len(ox)):
        if len(ox) >= count:
            break
        if extra.get("q") in used_q:
            continue
        if extra.get("articleKey") and extra.get("articleKey") in used_keys:
            continue
        ox.append(extra)
        used_q.add(extra.get("q"))
        used_keys.add(extra.get("articleKey"))
    if len(ox) < count:                     # 기사가 모자라면 기사 중복은 푼다
        for extra in fallback_ox(articles, count=count):
            if len(ox) >= count:
                break
            if extra.get("q") in used_q:
                continue
            ox.append(extra)
            used_q.add(extra.get("q"))
    return ox[:count]


# ── 가로세로 퍼즐 ────────────────────────────────────────────────────────────
# 기사 낱말로 교차가 모자랄 때만 쓰는 안전한 낱말 상자(아이가 아는 쉬운 말).
SUPP_BANK = (
    ("신문", "세상의 새 소식을 활자로 전하는 종이"),
    ("기사", "신문에 실린 글"),
    ("사진", "기사와 함께 붙는 그림"),
    ("우주", "별과 행성이 가득한 텅 빈 하늘"),
    ("지구", "우리가 사는 행성"),
    ("태양", "낮을 밝혀 주는 별"),
    ("로봇", "사람 대신 일을 하는 기계"),
    ("과학", "자연의 이치를 알아보는 공부"),
    ("동물", "스스로 움직이며 사는 생물"),
    ("바다", "짠물이 가득한 넓은 곳"),
    ("겨울", "눈이 내리는 추운 계절"),
    ("축구", "발로 공을 차서 골을 넣는 운동"),
    ("선수", "경기에서 뛰는 사람"),
    ("메달", "상을 받을 때 목에 거는 둥근 것"),
    ("책", "이야기가 담긴 종이 묶음"),
    ("음악", "소리로 만드는 예술"),
    ("영화", "화면으로 보는 이야기"),
    ("친구", "함께 놀고 이야기하는 사이"),
    ("가족", "함께 사는 가까운 사람들"),
    ("마음", "기쁘고 슬픈 생각이 머무는 곳"),
)


def _cross_entries(articles):
    """기사 낱말 풀이에서 퍼즐 낱말 후보를 모은다."""
    entries, seen = [], set()
    for article in articles:
        for word in article.get("words") or []:
            answer = re.sub(r"\(.*?\)", "", word.get("w", "")).replace(" ", "").strip()
            if not (2 <= len(answer) <= 6) or not re.fullmatch(r"[가-힣]+", answer):
                continue
            if answer in seen:
                continue
            seen.add(answer)
            entries.append({
                "w": answer,
                "clue": clean_text(word.get("d", ""))[:60] or f"{answer}의 뜻",
                "src": f"{article.get('source','')} · {article.get('sourceDate','')}".strip(" ·"),
            })
    return entries


def _can_place(cells, dirs, word, row, col, dr, dc):
    """(row,col)에서 dr·dc 방향으로 word 를 놓을 수 있는지 — 교차 칸 수를 돌려준다."""
    axis = "h" if dc else "v"
    length = len(word)
    if (row - dr, col - dc) in cells:
        return None
    if (row + dr * length, col + dc * length) in cells:
        return None
    crossings = 0
    for i, ch in enumerate(word):
        y, x = row + dr * i, col + dc * i
        current = cells.get((y, x))
        if current is not None:
            if current != ch or axis in dirs[(y, x)]:
                return None
            crossings += 1
        else:
            if (y + dc, x + dr) in cells or (y - dc, x - dr) in cells:
                return None
    if dirs and crossings == 0:
        return None
    return crossings


def _place(cells, dirs, placed, entry, row, col, dr, dc):
    axis = "h" if dc else "v"
    cells, dirs, placed = dict(cells), {k: set(v) for k, v in dirs.items()}, dict(placed)
    word = entry["w"]
    for i, ch in enumerate(word):
        y, x = row + dr * i, col + dc * i
        cells[(y, x)] = ch
        dirs.setdefault((y, x), set()).add(axis)
    placed[(row, col, axis)] = entry
    return cells, dirs, placed


def _bounds(cells):
    rows = [y for y, _ in cells]
    cols = [x for _, x in cells]
    return min(rows), max(rows), min(cols), max(cols)


def _grow(entries, seed, wanted):
    """seed 낱말에서 시작해 교차하는 낱말을 차례로 붙인다(작은 빔 서치)."""
    cells = {(i, 0): ch for i, ch in enumerate(seed["w"])}
    dirs = {(i, 0): {"v"} for i in range(len(seed["w"]))}
    placed = {(0, 0, "v"): seed}
    beam = [(cells, dirs, placed)]
    for _ in range(wanted - 1):
        candidates = []
        for cells, dirs, placed in beam:
            used = {e["w"] for e in placed.values()}
            for entry in entries:
                if entry["w"] in used:
                    continue
                for (y, x), ch in list(cells.items()):
                    for dr, dc in ((0, 1), (1, 0)):
                        for i, ch2 in enumerate(entry["w"]):
                            if ch2 != ch:
                                continue
                            row, col = y - dr * i, x - dc * i
                            crossings = _can_place(cells, dirs, entry["w"], row, col, dr, dc)
                            if crossings is None:
                                continue
                            new_cells, new_dirs, new_placed = _place(cells, dirs, placed, entry, row, col, dr, dc)
                            r0, r1, c0, c1 = _bounds(new_cells)
                            area = (r1 - r0 + 1) * (c1 - c0 + 1)
                            side = abs((r1 - r0) - (c1 - c0))
                            score = crossings * 6 - area / 6 - side * 1.5
                            candidates.append((score, new_cells, new_dirs, new_placed))
        if not candidates:
            break
        candidates.sort(key=lambda item: item[0], reverse=True)
        seen, beam = set(), []
        for _, cells2, dirs2, placed2 in candidates:
            key = frozenset((row, col, axis, e["w"]) for (row, col, axis), e in placed2.items())
            if key in seen:
                continue
            seen.add(key)
            beam.append((cells2, dirs2, placed2))
            if len(beam) >= 10:
                break
    return max(beam, key=lambda item: len(item[2]))


def _build_crossword(entries, wanted=SUPP_CROSS_WORDS):
    """낱말 후보(이미 정리된 {w,clue,src})로 교차 퍼즐을 만든다."""
    entries = list(entries)
    # 기사 낱말만으로 교차가 모자랄 때를 대비해 안전한 낱말 상자를 늘 함께 둔다(기사 낱말을 먼저 고른다).
    have = {e["w"] for e in entries}
    entries.extend({"w": word, "clue": clue, "src": "오늘의 신문 · 낱말 상자"}
                   for word, clue in SUPP_BANK if word not in have)
    entries = entries[:80]
    if len(entries) < 3:
        return None
    best = None
    for seed in entries:
        result = _grow(entries, seed, wanted)
        words = result[2]
        article_words = sum(1 for e in words.values() if not e["src"].startswith("오늘의 신문 · 낱말 상자"))
        rank = (article_words, len(words))
        if best is None or rank > best[0]:
            best = (rank, result)
    _, (cells, dirs, placed) = best
    if len(placed) < 4:
        return None

    # 격자 정리 — 좌상단부터 번호를 매기고(가로 먼저) 칸·낱말을 만든다.
    r0, r1, c0, c1 = _bounds(cells)
    starts = {}
    for (row, col, axis), entry in placed.items():
        starts[(row, col, axis)] = entry
    number = 0
    words = []
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            if (row, col) not in cells:
                continue
            cell_no = 0
            for axis in ("h", "v"):
                entry = starts.get((row, col, axis))
                if not entry:
                    continue
                if not cell_no:
                    number += 1
                    cell_no = number
                words.append({
                    "no": cell_no,
                    "dir": "a" if axis == "h" else "d",
                    "r": row - r0,
                    "c": col - c0,
                    "ans": entry["w"],
                    "clue": entry["clue"],
                    "src": entry["src"],
                    "cells": [[row - r0 + (0 if axis == "h" else i), col - c0 + (i if axis == "h" else 0)]
                              for i in range(len(entry["w"]))],
                })
    words.sort(key=lambda w: (w["r"], w["c"], 0 if w["dir"] == "a" else 1))
    first_no = words[0]["no"] if words else 0
    given = [word["cells"][0] for word in words if word["no"] == first_no][:1]
    return {
        "rows": r1 - r0 + 1,
        "cols": c1 - c0 + 1,
        "cells": [{"r": row - r0, "c": col - c0, "ch": ch} for (row, col), ch in sorted(cells.items())],
        "given": given,
        "words": words,
    }


def build_crossword(articles, wanted=SUPP_CROSS_WORDS):
    """기사 낱말 풀이로 교차 퍼즐을 만든다(모자라면 안전한 낱말 상자를 보탬다)."""
    return _build_crossword(_cross_entries(articles), wanted)


# ── Gemini 로 주말 놀이 만들기 ────────────────────────────────────────────────
SUPP_PROMPT = """너는 초등학교 2~3학년(만 8~9세)이 주말에 푸는 어린이 신문 「주말 별책부록」의 편집장이다.
아래 이번 주 기사들로 ① 뉴스 OX 퀴즈 5문제 ② 가로세로 낱말 퍼즐의 낱말 5개를 만들어라.

규칙:
- 사실만 쓴다. 기사에 없는 내용을 지어내지 않는다. 이름·날짜·숫자는 기사 그대로.
- 고유명사는 기사에 나온 한국어 외래어 표기 그대로 쓴다(예: 큐리오시티, 퍼서비어런스).
  뜻을 풀어 별명처럼 바꾸지 않는다(예: Curiosity → '호기심이' 금지).
- OX 는 '지식·원리형'만 낸다. 기사 속 과학 원리·자연 현상·사회/경제 개념·기술 원리를 묻는다.
  · 좋은 문제는 ‘왜 그런지’, ‘어떤 원리로 움직이는지’, ‘무엇과 무엇이 다른지’, ‘그 까닭은 무엇인지’를 묻는다.
    예) “엘니뇨는 동태평양의 바닷물 표면 온도가 평년보다 높아지는 현상이에요.”(맞는 말)
    예) “이란 여성들이 오토바이 면허를 받지 못한 까닭은 여성 운전을 금지하는 법이 따로 있었기 때문이에요.”(틀린 말 — 실제로는 ‘남성에게 발급한다’는 조항 때문)
  · 절대 내지 않는 문제: 행사 기간(‘내년 3월 1일까지 운영’), 개최 횟수·차수, 관람객·방문객 수, 순위·기록,
    연도·날짜, 숫자 하나만 바꿔 외우게 하는 문제. 이런 문제는 아이에게 남는 지식이 없어요.
  · 문제는 25~70자 한 문장. a 는 true(맞는 말) 또는 false(틀린 말). 맞는 말 3 · 틀린 말 2.
  · 틀린 말은 기사 속 원리·개념 하나만 살짝 뒤집어 만든다(예: 높아지는→낮아지는, 원인과 결과를 바꿈).
  · mark 는 맞고 틀림을 가르는 낱말 하나를 q 안에서 그대로 적는다(없으면 빈 문자열).
  · why 는 1~2문장으로, 왜 그런지·어떤 원리인지 초2~3 눈높이로 풀어 준다.
    '~답니다·~지요' 구연체와 '~일지도 몰라요' 같은 추측은 쓰지 않고 '~해요'체로 담백하게 쓴다.
  · 문제마다 기사가 겹치지 않게 하고, 이번 주 기사 가운데 과학·자연·기술·사회 원리를 다룬 기사에서 최소 2문제를 낸다.
  · credit 은 ‘출처 · 기사 제목’ 형태.
- 가로세로 낱말(w)은 2~5글자 한국어 명사 5개. clue 는 20자 안팎의 쉬운 뜻풀이.
  서로 글자가 겹쳐 교차할 수 있도록 기사에 나온 낱말을 우선 고른다.
- JSON 외의 말은 출력하지 않는다.

형식:
{{"ox":[{{"q":"...","mark":"...","a":true,"why":"...","credit":"출처 · 기사 제목"}}],
 "cross":[{{"w":"낱말","clue":"뜻풀이"}}]}}

기사:
{digest}
"""


def gemini_supplement(articles):
    """Gemini 로 OX·퍼즐 낱말을 만든다. 키가 없거나 형식이 어긋나면 (None, None)."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None, None
    model = gemini_model(key)
    if not model:
        return None, None
    lines = []
    for index, article in enumerate(sorted(articles, key=lambda a: a.get("date", ""), reverse=True)[:12], start=1):
        words = ", ".join(w.get("w", "") for w in (article.get("words") or []))
        body = clean_text(" ".join(article.get("body") or []))[:520]
        lines.append(f"{index}. [{article.get('tag','')}] {article.get('title','')} ({article.get('source','')}"
                     f" · {article.get('sourceDate','')})\n   낱말: {words}\n   본문: {body}")
    prompt = SUPP_PROMPT.format(digest="\n".join(lines))
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.5, "responseMimeType": "application/json", "maxOutputTokens": 4096},
    }
    try:
        response = gemini_send(key, model, payload)
        if response.status_code == 404:
            hint = gemini_hint(response.text, model)
            if hint:
                GEMINI_MODEL_CACHE[key] = hint
                response = gemini_send(key, hint, payload)
        response.raise_for_status()
        result = response.json()
        candidate = (result.get("candidates") or [{}])[0]
        text = "".join(part.get("text", "") for part in candidate.get("content", {}).get("parts", []))
    except Exception as exc:  # noqa: BLE001
        print(f"  ! 별책부록 Gemini 실패: {type(exc).__name__}: {exc}", file=sys.stderr)
        return None, None
    text = re.sub(r"^```(?:json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        print(f"  · 별책부록 Gemini JSON 아님: {text[:120]!r}", file=sys.stderr)
        return None, None
    ox, cross = [], []
    by_title = {a.get("title", ""): a for a in articles}
    for item in data.get("ox") or []:
        statement = clean_text(item.get("q", ""))
        if not (12 <= len(statement) <= 110) or not isinstance(item.get("a"), bool):
            continue
        mark = clean_text(item.get("mark", ""))
        if mark and mark not in statement:
            mark = ""
        credit = clean_text(item.get("credit", ""))
        article = by_title.get(credit.split("·")[-1].strip().strip("「」"), None)
        if article is None:
            article = next((a for a in articles if a.get("title", "") and a["title"] in credit), None)
        ox.append({
            "tag": (article or {}).get("tag", ""),
            "field": (article or {}).get("field", ""),
            "src": f"{(article or {}).get('source','')} · {(article or {}).get('sourceDate','')}".strip(" ·"),
            "credit": credit or "오늘의 신문",
            "articleKey": (article or {}).get("key", ""),
            "q": statement, "mark": mark, "a": item["a"],
            "why": to_plain_style(clean_text(item.get("why", "")))[:220],
        })
    for item in data.get("cross") or []:
        answer = re.sub(r"[^가-힣]", "", item.get("w", ""))
        if 2 <= len(answer) <= 5:
            cross.append({"w": answer, "clue": clean_text(item.get("clue", ""))[:60] or f"{answer}의 뜻",
                          "src": "오늘의 신문 · 이번 주 낱말"})
    # 일정 기간·관람객 수·연도 같은 숫자 암기 문제는 버리고 지식·원리형만 남긴다.
    kept = [q for q in ox if not is_trivia_question(q["q"])]
    if len(kept) != len(ox):
        print(f"  · 지식·원리형이 아니라 뺸 OX {len(ox) - len(kept)}문제", file=sys.stderr)
    ox = kept[:5]
    if len(ox) < 3:
        ox = None
    if len(cross) < 4:
        cross = None
    return ox, cross


# ── 주말 별책부록 만들기 ─────────────────────────────────────────────────────
def build_weekend(current_week, use_gemini=False, today=None):
    """이번 주 누적 기사로 OX·퍼즐·1등 뉴스 후보를 만든다."""
    today = today or datetime.now(KST)
    articles = [a for a in (current_week or {}).get("articles", []) if a.get("title")]
    if not articles:
        return None
    ox, cross_words = (gemini_supplement(articles) if use_gemini else (None, None))
    engine = "gemini"
    if not ox:
        ox = fallback_ox(articles)
        engine = "local"
    elif len(ox) < 5:
        ox = _top_up_ox(ox, articles)            # Gemini 가 모자라게 주면 로컬 문제로 5문제를 맞춘다
        if len(ox) == 5:
            engine = "gemini+local"
    cross = build_crossword(articles)
    if cross_words:
        merged = list(cross_words) + _cross_entries(articles)
        better = build_crossword_from_entries(merged)
        if better:
            cross = better
    saturday = saturday_of(today)
    week_start = (current_week or {}).get("weekStart") or _iso(monday_of(today))
    return {
        "weekStart": week_start,
        "date": _iso(saturday),
        "edition": saturday.timetuple().tm_yday,
        "title": f"{_fmt_md(monday_of(saturday))}~{saturday.day}일",
        "engine": engine,
        "generatedAt": today.isoformat(timespec="seconds"),
        "articleCount": len(articles),
        "knowledgeCount": sum(1 for a in articles if is_knowledge_article(a)),
        "ox": ox,
        "cross": cross,
        "best": pick_best(articles),
    }


def build_crossword_from_entries(entries, wanted=SUPP_CROSS_WORDS):
    """이미 모은 낱말 후보로 교차 퍼즐을 만든다(Gemini 낱말 + 기사 낱말)."""
    cleaned, seen = [], set()
    for entry in entries:
        answer = re.sub(r"[^가-힣]", "", entry.get("w", ""))
        if not (2 <= len(answer) <= 6) or answer in seen:
            continue
        seen.add(answer)
        cleaned.append({"w": answer, "clue": entry.get("clue", "") or f"{answer}의 뜻",
                        "src": entry.get("src", "오늘의 신문 · 이번 주 낱말")})
    if len(cleaned) < 4:
        return None
    return _build_crossword(cleaned, wanted)


def update_supplement(feed, path, use_gemini=False, today=None):
    """매일 도는 수집기에서 부른다 — 이번 주 기사를 쌓고, 주말이면 별책부록을 만든다."""
    today = today or datetime.now(KST)
    data = load_supplement(path)
    week_start = monday_of(today)
    current = data.get("currentWeek") or {}
    if current.get("weekStart") != _iso(week_start):
        # 새 주(월요일) — 지난주 별책부록을 보관하고 이번 주를 새로 연다.
        if current.get("weekStart") and data.get("weekend"):
            data["lastWeekend"] = data["weekend"]
        data["weekend"] = None
        current = {"weekStart": _iso(week_start), "weekEnd": _iso(saturday_of(today)),
                   "daysCollected": [], "articles": []}
        data["currentWeek"] = current
    keys = {a.get("key") for a in current.get("articles", [])}
    added = 0
    for article in feed.get("articles") or []:
        if blocked_reason(article.get("title", ""), article.get("deck", ""))[0]:
            continue                      # 아이가 읽지 않을 어른 주제·홍보 기사는 주말 놀이에서도 뺀다
        snapshot = supplement_article(article, feed.get("date", ""))
        if snapshot["key"] in keys:
            continue
        current.setdefault("articles", []).append(snapshot)
        keys.add(snapshot["key"])
        added += 1
    date = feed.get("date", "")
    if date and date not in current.setdefault("daysCollected", []):
        current["daysCollected"].append(date)
        current["daysCollected"].sort()
    # 이번 주에 지식·원리형 기사가 몇 편 있는지 남긴다 — 다음 수집일이 이 값을 보고 보장한다.
    knowledge = [a for a in current.get("articles", []) if is_knowledge_article(a)]
    current["knowledgeCount"] = len(knowledge)
    current["knowledgeDate"] = next((a.get("date", "") for a in knowledge if a.get("date")), "")
    # 토요일에 새로 만들고, 일요일에는 그대로 둔다 — 아이가 토요일에 푼 별·퍼즐이 사라지지 않게.
    existing = data.get("weekend") or {}
    stale = (existing.get("weekStart") != current["weekStart"]) or not existing
    if current.get("articles") and (today.weekday() == 5 or stale):
        data["weekend"] = build_weekend(current, use_gemini=use_gemini, today=today)
    data["version"] = SUPPLEMENT_VERSION
    data["generatedAt"] = today.isoformat(timespec="seconds")
    return data, added


# ---------------------------------------------------------------------------
# 🗂️ 지난 호 보관 (data/archive) — 앱의 '◀ 지난 호'가 읽는 파일
#   data/archive/{YYYY-MM-DD}.json : 그날 지면(feed.json 과 같은 형식 그대로)
#   data/archive/index.json        : [{"date", "issue", "leadTitle"}] 날짜 내림차순
#   같은 날짜를 다시 발행하면(지면 손보기·재실행) 최신 지면으로 덮어쓴다.
# ---------------------------------------------------------------------------
ARCHIVE_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ARCHIVE_INDEX_MAX = 400   # 넉넉히 남겨 두고, 넘치면 오래된 호부터 정리한다


def archive_dir(out_path):
    return os.path.join(os.path.dirname(out_path) or ".", "archive")


def archive_row(feed):
    date = str(feed.get("date") or "").strip()
    if not ARCHIVE_DATE_RE.match(date):
        return None
    lead_title = ""
    articles = feed.get("articles") or []
    lead_id = feed.get("leadId")
    for article in articles:
        if article.get("id") == lead_id:
            lead_title = str(article.get("title") or "")
            break
    if not lead_title and articles:
        lead_title = str(articles[0].get("title") or "")
    try:
        edition = int(feed.get("edition") or 0)
    except (TypeError, ValueError):
        edition = 0
    if not edition:
        try:
            edition = datetime.strptime(date, "%Y-%m-%d").timetuple().tm_yday
        except ValueError:
            edition = 0
    issue = f"제 {date[:4]}-{edition}호" if edition else ""
    return {"date": date, "issue": issue, "leadTitle": lead_title}


def load_archive_index(path):
    try:
        with open(path, encoding="utf-8") as handle:
            rows = json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []
    if not isinstance(rows, list):
        return []
    keep = [r for r in rows if isinstance(r, dict) and ARCHIVE_DATE_RE.match(str(r.get("date") or ""))]
    keep.sort(key=lambda r: str(r.get("date")), reverse=True)
    return keep


def save_archive(feed, out_path):
    """그날 지면을 data/archive/{날짜}.json 에 남기고 index.json 을 갱신한다."""
    row = archive_row(feed)
    if not row:
        return None
    folder = archive_dir(out_path)
    os.makedirs(folder, exist_ok=True)
    issue_path = os.path.join(folder, row["date"] + ".json")
    with open(issue_path, "w", encoding="utf-8") as handle:
        json.dump(feed, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    index_path = os.path.join(folder, "index.json")
    rows = [r for r in load_archive_index(index_path) if str(r.get("date")) != row["date"]]
    rows.append(row)
    rows.sort(key=lambda r: str(r.get("date")), reverse=True)
    rows = rows[:ARCHIVE_INDEX_MAX]
    with open(index_path, "w", encoding="utf-8") as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    return issue_path, index_path, len(rows)


def archive_existing(out_path):
    """이미 있는 feed.json 을 지난 호 보관본으로만 옮겨 적는다 (수집 없이)."""
    try:
        with open(out_path, encoding="utf-8") as handle:
            feed = json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError, OSError) as exc:
        print(f"! feed.json 을 읽지 못해 지난 호 보관을 건너뜀: {exc}", file=sys.stderr)
        return 1
    if not isinstance(feed, dict) or not feed.get("articles"):
        print("! feed.json 에 기사가 없어 지난 호 보관을 건너뜀", file=sys.stderr)
        return 1
    saved = save_archive(feed, out_path)
    if not saved:
        print("! feed.json 날짜가 YYYY-MM-DD 가 아니라 지난 호 보관을 건너뜀", file=sys.stderr)
        return 1
    print(f"지난 호 보관: {saved[0]} · {saved[1]} ({saved[2]}호)")
    used = save_recent_used(feed, out_path)
    if used:
        print(f"최근 쓴 기사 기록: {used[0]} ({used[1]}편 · {RECENT_USED_DAYS}일 보관)")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/feed.json")
    parser.add_argument("--supp-out", default="",
                        help="주말 별책부록 누적 파일 (기본: feed.json 과 같은 폴더의 supplement.json)")
    parser.add_argument("--supp-weekend", action="store_true",
                        help="오늘 요일과 상관없이 별책부록(OX·퍼즐·1등 뉴스)을 다시 만든다 (미리보기·점검용)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--archive-only", action="store_true",
                        help="수집하지 않고, 이미 있는 feed.json 을 data/archive 에만 옮겨 적는다")
    args = parser.parse_args()
    supp_out = args.supp_out or os.path.join(os.path.dirname(args.out) or ".", "supplement.json")

    if args.archive_only:
        sys.exit(archive_existing(args.out))

    print("오늘의 신문 — 뉴스 수집 시작")
    existing = load_existing(args.out)
    prev = load_prev_context(args.out)
    recent = RecentFilter(load_recent_articles(args.out),
                          load_read_titles(os.environ.get("KIDSNEWS_SYNC_URL", ""),
                                           os.environ.get("KIDSNEWS_SYNC_PASS", "")))
    print(f"최근 지면 기사 {len(recent.recent)}줄을 중복 검사에 씁니다")
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    gemini = gemini_model(gemini_key) if gemini_key else None
    # 모델을 실제로 못 찾으면 키가 있어도 예전처럼 편집본을 살리는 쪽으로 돈다.
    use_gemini = bool(gemini)
    if prev.get("lead_field"):
        print(f"직전 1면 분야: {FIELD_NAME.get(prev['lead_field'], prev['lead_field'])}")
    # 이번 주(월~) 누적 기사에 지식·원리형 기사가 아직 없으면, 오늘 그런 기사를 앞세운다.
    week_articles = []
    if not args.supp_weekend:
        saved = load_supplement(supp_out).get("currentWeek") or {}
        if saved.get("weekStart") == _iso(monday_of(datetime.now(KST))):
            week_articles = saved.get("articles") or []
    need_knowledge = not any(is_knowledge_article(a) for a in week_articles)
    if week_articles:
        print(f"이번 주 지식·원리형 기사: {'있음' if not need_knowledge else '아직 없음 — 오늘 지식형 후보를 앞세웁니다'}")
    candidates, status, shorts_pool = collect(set(existing.keys()), prefer_fresh=use_gemini, prev=prev,
                                              need_knowledge=need_knowledge, recent=recent)
    recent_shorts = load_recent_shorts(args.out)
    if recent_shorts["titles"]:
        print(f"최근 {SHORT_REPEAT_DAYS}일 사진·단신 {len(recent_shorts['titles'])}건을 중복 검사에 씁니다")
    if recent_shorts.get("old_titles") or recent_shorts.get("old_links"):
        print(f"최근 {SHORT_AVOID_DAYS}일 안에 쓴 사진·단신 {len(recent_shorts.get('old_titles') or [])}건은 "
              f"같은 사진·소스로 다시 쓰지 않습니다")
    older_shorts = load_older_shorts(args.out)
    if older_shorts:
        print(f"최근 {SHORT_REPEAT_DAYS}일 밖 지난 사진·단신 {len(older_shorts)}건을 대체 후보로 둡니다")

    print("\n소스별 상태")
    for source, url, state, total, note in status:
        print(f"  [{state}] {source:<24} {total:>3}건  {note}")

    gemini_now = GEMINI_MODEL_CACHE.get(gemini_key) or gemini
    print(f"\n편집 모드: {'Gemini ' + gemini_now if use_gemini else '기존 편집본 유지 + 요약문 폴백'}")
    feed = build_feed(candidates, existing, use_gemini, shorts_pool, load_existing_shorts(args.out),
                      prev=prev, edited_links=set(existing.keys()), must_knowledge=need_knowledge,
                      recent_shorts=recent_shorts, older_shorts=older_shorts)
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

    # 🗂️ 지난 호 보관 — 오늘 지면을 그대로 남기고 index.json 을 갱신한다.
    try:
        saved = save_archive(feed, args.out)
        if saved:
            print(f"지난 호 보관: {saved[0]} · {saved[1]} ({saved[2]}호)")
    except OSError as exc:  # noqa: BLE001 — 보관이 실패해도 오늘 신문은 그대로 나간다.
        print(f"! 지난 호 보관 실패: {exc}", file=sys.stderr)

    # 🔁 최근 쓴 기사 기록 — 다음 날 같은 기사가 다시 뽑히지 않게 제목·원문 제목·원문 링크를 남긴다.
    try:
        rss_titles = {normalize_link(c["link"]): c["title"] for c in candidates if c.get("link")}
        used = save_recent_used(feed, args.out, rss_titles=rss_titles)
        if used:
            print(f"최근 쓴 기사 기록: {used[0]} ({used[1]}편 · {RECENT_USED_DAYS}일 보관)")
    except OSError as exc:  # noqa: BLE001 — 기록이 실패해도 오늘 신문은 그대로 나간다.
        print(f"! 최근 쓴 기사 기록 실패: {exc}", file=sys.stderr)

    # 🎁 주말 별책부록 — 이번 주 기사를 쌓고, 토·일(또는 비었을 때) 세 가지 놀이를 만든다.
    try:
        if args.supp_weekend:
            data = load_supplement(supp_out)
            week = data.get("currentWeek")
            if week:
                data["weekend"] = build_weekend(week, use_gemini=use_gemini)
            else:
                print("  ! 이번 주 누적 기사가 없어 별책부록을 건너뜀", file=sys.stderr)
            if week:
                data["version"] = SUPPLEMENT_VERSION
                data["generatedAt"] = datetime.now(KST).isoformat(timespec="seconds")
                save_supplement(supp_out, data)
                added = 0
            else:
                data = None
        else:
            data, added = update_supplement(feed, supp_out, use_gemini=use_gemini)
            save_supplement(supp_out, data)
        if data:
            week = data.get("currentWeek") or {}
            weekend = data.get("weekend") or {}
            print(f"별책부록: 이번 주 {len(week.get('articles', []))}건 · 모은 날 {len(week.get('daysCollected', []))}일"
                  f" · 지식형 {week.get('knowledgeCount', 0)}편"
                  f" · 새로 담음 {added}건 · 주말 놀이 "
                  f"{'OX ' + str(len(weekend.get('ox', []))) + ' · 퍼즐 ' + str(len((weekend.get('cross') or {}).get('words', []))) + '낱말 · 1등 후보 ' + str(len(weekend.get('best', []))) + '편 (' + str(weekend.get('engine', '')) + ')' if weekend else '아직 없음'}")
            print(f"저장: {supp_out}")
    except Exception as exc:  # noqa: BLE001 — 별책부록이 실패해도 오늘 신문은 그대로 나간다.
        print(f"! 별책부록 갱신 실패: {type(exc).__name__}: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
