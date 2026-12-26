/* 오늘의 신문 — service worker (v1.3.0)
   · 설치 요건(manifest + service worker)을 채워 브라우저 메뉴의 '홈 화면에 추가 / 앱 설치'로 설치된다.
   · 오늘의 기사(data/feed.json)와 주말 별책부록(data/supplement.json)은 네트워크 우선 — 새 신문이 오면 바로 보이고,
     끊기면 마지막 지면을 보여 준다.
   · 화면·사진·아이콘은 캐시 우선 — 두 번째부터 빠르게 열린다.
   · 날씨·구글 폰트 같은 바깥 요청은 캐시하지 않는다.
   r9 — 🎁 주말 별책부록(v1.3.0) — data/supplement.json 도 네트워크 우선으로 받아 둔다 (index.html·sw.js 캐시 갱신)
  r10 — OX 를 지식·원리형으로 바꾸고 '🌟 모은 별' 카드를 걷어냈다 (index.html 캐시 갱신)
  r11 — 상단 ⚙️ 설정 왼쪽에 🔄 동기화 버튼 (index.html 캐시 갱신)
  r12 — 좁은 폰 헤더에서 상단 버튼 5개가 한 줄에 서도록 여백 조정 (index.html 캐시 갱신)
  r13 — 🗂️ 지난 호 다시 보기 — data/archive/* 는 네트워크 우선(지난 호를 고치면 바로 반영)
  r14 — 초2~3 눈높이 글씨 크기 — 기사 본문 21px·행간 1.85, 카드·단신·퀴즈·인쇄 A4까지 한 단계 확대 (index.html 캐시 갱신)
  r15 — 비상 비번 안내 문구 제거 · 숫자 키패드 아래줄을 `전체삭제`·`0`·`⌫`로 (index.html 캐시 갱신)
  r16 — 주간 힌트 적립 + 가로세로 퍼즐 직접 타이핑·정답 확인·힌트(절반 한도), 별책부록·힌트 다기기 동기화,
        manifest 회전 고정 해제 (index.html·manifest.webmanifest 캐시 갱신)
  r17 — 퀴즈 문제 문장이 q 가 아닌 d 키로 와도 화면·인쇄에 그대로 나오게 방어(`q.q || q.d || ''`) (index.html 캐시 갱신)
  r22 — 350호 s3 사진·단신 교체(인도양 폭풍 → 케냐 마가디 호수). 화면 캐시만 갱신 — 지면(data/feed.json)은 네트워크 우선
  r23 — 사진 주소에 referrerpolicy="no-referrer" — News for Kids 처럼 다른 사이트에서 온 사진을 Referer 로 막아(403) 1면 사진이 깨지던 것 (index.html 캐시 갱신)
  r24 — 지난 지면과 같은 사건 차단 · 사진·단신 30일 재사용 회피 — 수집기(scripts)만 고쳐 화면 파일은 그대로
  r25 — 지면 구성을 1면 미션 1 + 아래 기사 2 = 3편 · 사진·단신 2건으로 출이고(2026-12-18),
        아래 기사 2장은 두 칸으로 놓는다. 루틴 보상은 퀴즈를 다 맞힌 기사만 받는다 (index.html 캐시 갱신)
  r26 — 보던 지면·분야 칩을 sessionStorage 에만 기억 — 같은 창 새로고침은 그대로, 앱을 닫았다 열면
        오늘 지면 `전체`로 (2026-12-18) (index.html 캐시 갱신)
  r27 — 루틴 앱의 신문 보상·미션 연동을 걷어냈다 — 신문은 읽기·퀴즈·기록 그 자체로 (2026-12-18) (index.html 캐시 갱신)
  r28 — 기사 읽기 창 본문 위에 원문 사진·출처 표시(사진 없거나 못 불러오면 숨김), 사진 주소의 HTML 엔티티(&#038;) 정리 (index.html 캐시 갱신)
  r29 — 기사·단신 읽기 창을 열 때마다 이전 스크롤 위치가 남지 않고 맨 위부터 시작하도록 초기화 (index.html 캐시 갱신)
  r30 — 🎨 설정 잠금 화면을 승인 시안 2단 스튜디오(뉴스페이퍼 크림·네이비 프레임 + 스텔스 키패드 + 3×3 패턴)로 새로
        이식. 잠금 전용 로컬 글꼴 assets/fonts/{PretendardVariable.woff2, ChosunIlboMyungjo.woff} 를 프리캐시
        (index.html·sw.js 캐시 갱신, 화면 버전 v1.3.0 그대로)
*/
const VERSION = 'kidsnews-v1.3.0-r30';
const CORE = [
  './',
  'index.html',
  'manifest.webmanifest',
  'data/feed.json',
  'data/supplement.json',
  'icon-192.png',
  'icon-512.png',
  'apple-touch-icon.png',
  'assets/lead_scorpion.jpg',
  'assets/short_orion.jpg',
  'assets/short_curiosity.jpg',
  'assets/short_dolphin.jpg',
  'assets/fonts/PretendardVariable.woff2',
  'assets/fonts/ChosunIlboMyungjo.woff'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(VERSION)
      .then(cache => Promise.all(CORE.map(url => cache.add(url).catch(() => null))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key !== VERSION).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

function isJsonFeed(url) {
  return url.pathname.endsWith('/data/feed.json') || url.pathname.endsWith('data/feed.json')
      || url.pathname.endsWith('/data/supplement.json') || url.pathname.endsWith('data/supplement.json');
}

/* 🗂️ 지난 호 보관본 · 목록 — 네트워크 우선. 실패하면 그 파일의 캐시만 쓴다(오늘 지면으로 대신하지 않는다). */
function isArchiveJson(url) {
  return url.pathname.indexOf('/data/archive/') !== -1;
}

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;

  let url;
  try { url = new URL(request.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;   /* 바깥 날씨·폰트는 그대로 */

  /* 지난 호 보관본 — 네트워크 우선, 끊기면 그 지면의 캐시 */
  if (isArchiveJson(url)) {
    event.respondWith(
      fetch(request, { cache: 'no-store' })
        .then(response => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(VERSION).then(cache => cache.put(request, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => caches.match(request))
    );
    return;
  }

  /* 오늘의 기사 · 주말 별책부록 — 네트워크 우선, 실패하면 캐시 */
  if (isJsonFeed(url)) {
    const fallback = url.pathname.endsWith('supplement.json') ? 'data/supplement.json' : 'data/feed.json';
    event.respondWith(
      fetch(request, { cache: 'no-store' })
        .then(response => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(VERSION).then(cache => cache.put(request, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => caches.match(request).then(hit => hit || caches.match(fallback)))
    );
    return;
  }

  /* 페이지 이동 — 네트워크 우선, 끊기면 저장해 둔 지면 */
  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request)
        .then(response => {
          const copy = response.clone();
          caches.open(VERSION).then(cache => cache.put('index.html', copy)).catch(() => {});
          return response;
        })
        .catch(() => caches.match('index.html').then(hit => hit || caches.match('./')))
    );
    return;
  }

  /* 사진·아이콘·화면 — 캐시 우선 */
  event.respondWith(
    caches.match(request).then(hit => {
      if (hit) return hit;
      return fetch(request).then(response => {
        if (response && response.ok) {
          const copy = response.clone();
          caches.open(VERSION).then(cache => cache.put(request, copy)).catch(() => {});
        }
        return response;
      }).catch(() => hit);
    })
  );
});
