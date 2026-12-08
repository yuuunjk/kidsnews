/* 오늘의 신문 — service worker (v1.2.0)
   · 설치 요건(manifest + service worker)을 채워 브라우저 메뉴의 '홈 화면에 추가 / 앱 설치'로 설치된다.
   · 오늘의 기사(data/feed.json)는 네트워크 우선 — 새 신문이 오면 바로 보이고, 끊기면 마지막 신문을 보여 준다.
   · 화면·사진·아이콘은 캐시 우선 — 두 번째부터 빠르게 열린다.
   · 날씨·구글 폰트 같은 바깥 요청은 캐시하지 않는다.
   r8 — 🔄 아래로 당겨 새로고침해도 보던 지면(1면·스크랩)과 분야 칩으로 돌아온다 (index.html 캐시 갱신)
*/
const VERSION = 'kidsnews-v1.2.0-r8';
const CORE = [
  './',
  'index.html',
  'manifest.webmanifest',
  'data/feed.json',
  'icon-192.png',
  'icon-512.png',
  'apple-touch-icon.png',
  'assets/lead_scorpion.jpg',
  'assets/short_orion.jpg',
  'assets/short_curiosity.jpg',
  'assets/short_dolphin.jpg'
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

function isFeed(url) {
  return url.pathname.endsWith('/data/feed.json') || url.pathname.endsWith('data/feed.json');
}

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;

  let url;
  try { url = new URL(request.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;   /* 바깥 날씨·폰트는 그대로 */

  /* 오늘의 기사 — 네트워크 우선, 실패하면 캐시 */
  if (isFeed(url)) {
    event.respondWith(
      fetch(request, { cache: 'no-store' })
        .then(response => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(VERSION).then(cache => cache.put(request, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => caches.match(request).then(hit => hit || caches.match('data/feed.json')))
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
