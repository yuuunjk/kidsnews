/**
 * 오늘의 신문 — 여러 기기(갤럭시 탭·엄마 폰·PC) 동기화 Apps Script
 * v1.2.0 (2026-12-12) — 🎁 주말 별책부록 · 💡 주간 힌트도 함께 동기화(새 '별책부록' 탭)
 * v1.1.0 (2026-12-06)
 *
 * 무엇을 동기화하나요?
 *   · 읽은 기사 — 날짜 + 기사 id, 퀴즈 2문제의 정답/고른 답
 *   · 스크랩 — 기사 id, 제목, 분야, 출처, 원문 링크 (스크랩을 풀면 삭제 표식)
 *   · 별책부록 — 주(월요일)마다 OX 답·가로세로 퍼즐·1등 뉴스·주간 힌트 (v1.2.0 · r16)
 *
 * 보안 (사용자 지정 원칙)
 *   · 가족 동기화 암호는 코드에 넣지 않습니다. 편집기에서 setupSecurity('암호')를 한 번 실행하면
 *     ScriptProperties에 솔트 + SHA-256 해시로만 저장합니다. 원문은 어디에도 남기지 않습니다.
 *   · 앱은 암호를 URL·평문 localStorage에 남기지 않습니다. 암호로 한 번 인증하면
 *     이 기기 전용 '동기화 토큰'(긴 무작위 문자열)을 받아 저장하고, 이후에는 토큰으로만 요청합니다.
 *     토큰은 해시로만 서버에 저장되고 180일마다 갱신됩니다.
 *   · doGet은 시트를 읽지 않습니다. 읽기·쓰기 모두 POST 본문으로만 받습니다(암호가 주소·로그에 남지 않게).
 *   · 짧은 시간에 암호를 12번 틀리면 10분 동안 막습니다(실패 횟수 제한).
 *   · doPost는 LockService.getScriptLock()으로 한 번에 하나만 실행합니다.
 *   · 시트에 쓰기 전에 =,+,-,@ 로 시작하는 글자를 막아 수식 인젝션을 예방합니다.
 *
 * 처음 한 번만 하면 되는 준비
 *   1) 편집기에서 setupSheet() 를 실행합니다(동기화 시트를 자동으로 만들고 id를 저장).
 *      스프레드시트에 스크립트를 연결했다면 그 시트를 그대로 씁니다.
 *   2) 편집기에서 setupSecurity('가족이 쓸 암호') 를 실행합니다.
 *   3) 배포 > 새 배포 > 유형 '웹 앱' > 실행 계정 '나' > 액세스 '모든 사용자' 로 배포합니다.
 *   4) 나온 /exec 주소를 오늘의 신문 ⚙️ 기기 연동에 넣습니다.
 *
 * ※ 시트 id를 코드에 박아 두지 않아도 됩니다. 스크립트를 스프레드시트에 연결했다면
 *   getActiveSpreadsheet()를 쓰고, 독립 스크립트라면 SHEET_ID를 채워 주세요.
 */

/* ───────────────────────── 0. 기본 상수 ───────────────────────── */
const API_VERSION = '1.2.0';
const SHEET_ID = '';                 /* 비워 두면 이 스크립트에 연결된 스프레드시트를 씁니다 */
const DEFAULT_TZ = 'Asia/Seoul';
const CLOCK_SKEW_MS = 5 * 60 * 1000;
const MAX_READS = 5000;              /* 한 기기가 보낼 수 있는 최대 기록 수 */
const MAX_SCRAPS = 1000;
const MAX_SUPP_WEEKS = 30;           /* 별책부록은 최근 30주(월요일 기준)만 주고받는다 */
const MAX_TEXT = 400;
const TOKEN_TTL_MS = 180 * 24 * 60 * 60 * 1000;   /* 180일 */
const TOKEN_PREFIX = 'KN_TOK_';
const MAX_TOKENS = 24;

const READS_TAB = '읽은기사';
const READS_HEADERS = [
  'key', 'date', 'id', 'title', 'field', 'ts', 'updatedAt', 'legacy',
  'contentOk', 'contentPick', 'contentAns', 'wordOk', 'wordPick', 'wordAns', 'deleted'
];
const SCRAPS_TAB = '스크랩';
const SCRAPS_HEADERS = [
  'id', 'title', 'field', 'source', 'link', 'date', 'ts', 'updatedAt', 'deleted'
];
const SUPP_TAB = '별책부록';
const SUPP_HEADERS = [
  'key', 'ox', 'oxAt', 'xw', 'xwAt', 'best', 'bestAt', 'hint', 'hintAt', 'updatedAt'
];

const PROP_SEC = { salt: 'SEC_PASS_SALT', hash: 'SEC_PASS_HASH', ver: 'SEC_PASS_VER', at: 'SEC_PASS_AT' };
const PROP_SHEET = 'SHEET_ID_V1';
let TZ_CACHE = '';

/* ───────────────────────── 1. 공통 유틸 ───────────────────────── */
function nowMs_() { return Date.now(); }
function pad2_(n) { return (n < 10 ? '0' : '') + n; }
function props_() { return PropertiesService.getScriptProperties(); }

function openSheet_() {
  if (SHEET_ID) return SpreadsheetApp.openById(SHEET_ID);
  const saved = props_().getProperty(PROP_SHEET);
  if (saved) return SpreadsheetApp.openById(saved);
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  if (ss) return ss;
  throw new Error('동기화 시트가 없어요. 편집기에서 setupSheet()를 한 번 실행해 주세요.');
}
/**
 * 편집기에서 한 번 실행: 동기화용 스프레드시트를 만들고(또는 연결된 시트를 쓰고) id를 저장한다.
 * 스프레드시트에 스크립트를 연결했다면 그 시트를 그대로 쓴다.
 */
function setupSheet() {
  let ss = null;
  if (SHEET_ID) ss = SpreadsheetApp.openById(SHEET_ID);
  if (!ss) {
    const saved = props_().getProperty(PROP_SHEET);
    if (saved) { try { ss = SpreadsheetApp.openById(saved); } catch (e) { ss = null; } }
  }
  if (!ss) ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss) ss = SpreadsheetApp.create('오늘의 신문 동기화');
  props_().setProperty(PROP_SHEET, ss.getId());
  ensureSheet_(ss, READS_TAB, READS_HEADERS, '#EAF1E8');
  ensureSheet_(ss, SCRAPS_TAB, SCRAPS_HEADERS, '#FFF6D6');
  ensureSheet_(ss, SUPP_TAB, SUPP_HEADERS, '#F3ECF7');
  Logger.log('✅ 동기화 시트를 준비했어요.\n' + ss.getUrl() + '\n이제 setupSecurity("가족 암호")를 실행하고 웹앱으로 배포하세요.');
  return ss.getUrl();
}
function ssTimeZone_(ss) {
  if (TZ_CACHE) return TZ_CACHE;
  let tz = DEFAULT_TZ;
  try { tz = (ss || openSheet_()).getSpreadsheetTimeZone() || DEFAULT_TZ; } catch (e) { tz = DEFAULT_TZ; }
  TZ_CACHE = tz;
  return tz;
}
function scrub_(s) {
  let out = String(s == null ? '' : s);
  try {
    const p = props_();
    [PROP_SEC.hash].forEach(k => {
      const v = p.getProperty(k);
      if (v && v.length >= 6) out = out.split(v).join('***');
    });
  } catch (e) {}
  return out.slice(0, 300);
}
function jsonOut(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
function fail_(code, extra) {
  const o = { ok: false, error: String(code || 'error') };
  if (extra && typeof extra === 'object') Object.keys(extra).forEach(k => { if (k !== 'error') o[k] = extra[k]; });
  return jsonOut(o);
}

/* ───────────────────────── 2. 값 정규화 ───────────────────────── */
/* 시트 수식으로 실행되지 않게 막는다(읽을 때 한 겹 벗긴다) */
function cell_(v) {
  if (typeof v !== 'string') return v;
  if (!v) return '';
  return /^[=+\-@\t\r]/.test(v) ? "'" + v : v;
}
function unCell_(v) {
  const s = String(v == null ? '' : v);
  return /^'[=+\-@\t\r]/.test(s) ? s.slice(1) : s;
}
function toBool_(v) {
  if (v === true) return true;
  if (v === false || v == null || v === '') return false;
  const s = String(v).trim().toUpperCase();
  return s === 'TRUE' || s === '1' || s === 'Y' || s === 'YES';
}
function num_(v, def, min, max) {
  let n = Number(v);
  if (!isFinite(n)) n = def;
  if (min != null && n < min) n = min;
  if (max != null && n > max) n = max;
  return n;
}
function ts_(v) {
  const n = Number(v);
  if (!isFinite(n) || n <= 0) return 0;
  return Math.round(Math.min(n, nowMs_() + CLOCK_SKEW_MS));
}
function text_(v, max) {
  return unCell_(v).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').slice(0, max || MAX_TEXT);
}
function dateKey_(v) {
  const m = String(v == null ? '' : v).match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return '';
  const y = +m[1], mo = +m[2], d = +m[3];
  if (mo < 1 || mo > 12 || d < 1 || d > 31) return '';
  const dt = new Date(y, mo - 1, d);
  if (dt.getFullYear() !== y || dt.getMonth() !== mo - 1 || dt.getDate() !== d) return '';
  return `${y}-${pad2_(mo)}-${pad2_(d)}`;
}
function safeLink_(v) {
  const s = text_(v, 600).trim();
  return /^https?:\/\//i.test(s) ? s : '';
}
function field_(v) {
  const f = String(v == null ? '' : v).trim();
  return ['sci', 'eco', 'world', 'sport', 'think'].indexOf(f) >= 0 ? f : 'sci';
}

/* ───────────────────────── 3. 시트 준비 ───────────────────────── */
function ensureSheet_(ss, name, headers, color) {
  let sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    try { sh.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold'); } catch (e) {}
    try { sh.setFrozenRows(1); } catch (e) {}
    try { sh.setTabColor(color || '#FAF6EC'); } catch (e) {}
    return sh;
  }
  const width = Math.max(sh.getLastColumn(), headers.length);
  const row = sh.getRange(1, 1, 1, width).getValues()[0] || [];
  let changed = false;
  headers.forEach((h, i) => { if (String(row[i] || '').trim() !== h) { row[i] = h; changed = true; } });
  if (changed) {
    const vals = [];
    for (let i = 0; i < width; i++) vals.push(row[i] === undefined ? '' : row[i]);
    sh.getRange(1, 1, 1, width).setValues([vals]).setFontWeight('bold');
  }
  return sh;
}
function readRows_(sh, headers) {
  const last = sh.getLastRow();
  if (last < 2) return [];
  const width = Math.max(sh.getLastColumn(), headers.length);
  const values = sh.getRange(2, 1, last - 1, width).getValues();
  return values.map((row, i) => {
    const o = {};
    headers.forEach((h, c) => { o[h] = row[c]; });
    o.__row = i + 2;
    return o;
  }).filter(o => {
    /* 완전히 빈 행은 버린다 */
    return headers.some(h => String(o[h] == null ? '' : o[h]).trim() !== '');
  });
}
function upsert_(sh, headers, items, keyOf, toValues) {
  const existing = readRows_(sh, headers);
  const byKey = new Map();
  existing.forEach(o => {
    const k = String(o[keyOf] == null ? '' : o[keyOf]);
    if (k) byKey.set(k, o);
  });
  const added = [], changed = [];
  items.forEach(item => {
    const k = String(keyOf === 'key' ? item.key : item.id);
    const values = toValues(item);
    const old = byKey.get(k);
    if (!old) { added.push(values); return; }
    const oldVals = headers.map(h => old[h] === undefined ? '' : old[h]);
    if (JSON.stringify(oldVals) !== JSON.stringify(values)) changed.push({ row: old.__row, values });
  });
  let wrote = 0;
  changed.forEach(c => {
    sh.getRange(c.row, 1, 1, headers.length).setValues([c.values.map(cell_)]);
    wrote++;
  });
  if (added.length) {
    sh.getRange(sh.getLastRow() + 1, 1, added.length, headers.length)
      .setValues(added.map(r => r.map(cell_)));
    wrote += added.length;
  }
  return { added: added.length, changed: changed.length, wrote: wrote };
}

/* ───────────────────────── 4. 읽은 기사 · 스크랩 ───────────────────────── */
function readFromRow_(o) {
  const quiz = {};
  const kinds = [['content', 'contentOk', 'contentPick', 'contentAns'], ['word', 'wordOk', 'wordPick', 'wordAns']];
  let hasQuiz = false;
  kinds.forEach(k => {
    if (o[k[1]] === '' && o[k[2]] === '' && o[k[3]] === '') return;
    hasQuiz = true;
    quiz[k[0]] = {
      ok: toBool_(o[k[1]]),
      pick: num_(unCell_(o[k[2]]), -1, -1, 9),
      ans: num_(unCell_(o[k[3]]), -1, -1, 9)
    };
  });
  return {
    key: text_(o.key, 90),
    date: dateKey_(unCell_(o.date)),
    id: text_(o.id, 60),
    title: text_(o.title, 300),
    field: field_(o.field),
    ts: ts_(o.ts),
    updatedAt: ts_(o.updatedAt),
    legacy: toBool_(o.legacy),
    quiz: hasQuiz ? quiz : null,
    deleted: toBool_(o.deleted)
  };
}
function readToValues_(r) {
  const c = (r.quiz && r.quiz.content) || {};
  const w = (r.quiz && r.quiz.word) || {};
  return [
    r.key, r.date, r.id, r.title, r.field, r.ts, r.updatedAt, !!r.legacy,
    c.ok == null ? '' : (c.ok ? 1 : 0), c.pick == null ? '' : c.pick, c.ans == null ? '' : c.ans,
    w.ok == null ? '' : (w.ok ? 1 : 0), w.pick == null ? '' : w.pick, w.ans == null ? '' : w.ans,
    !!r.deleted
  ];
}
function scrapFromRow_(o) {
  return {
    id: text_(o.id, 60),
    title: text_(o.title, 300),
    field: field_(o.field),
    source: text_(o.source, 80),
    link: safeLink_(o.link),
    date: dateKey_(unCell_(o.date)),
    ts: ts_(o.ts),
    updatedAt: ts_(o.updatedAt),
    deleted: toBool_(o.deleted)
  };
}
function scrapToValues_(s) {
  return [s.id, s.title, s.field, s.source, s.link, s.date, s.ts, s.updatedAt, !!s.deleted];
}
function loadReads_(ss) {
  const sh = ensureSheet_(ss, READS_TAB, READS_HEADERS, '#EAF1E8');
  return readRows_(sh, READS_HEADERS).map(readFromRow_).filter(r => r.key && r.id && r.date);
}
function loadScraps_(ss) {
  const sh = ensureSheet_(ss, SCRAPS_TAB, SCRAPS_HEADERS, '#FFF6D6');
  return readRows_(sh, SCRAPS_HEADERS).map(scrapFromRow_).filter(s => s.id);
}
function cleanRead_(x) {
  if (!x || typeof x !== 'object') return null;
  const id = text_(x.id, 60);
  const date = dateKey_(x.date);
  if (!id || !date) return null;
  const key = text_(x.key || (date + '|' + id), 90);
  if (!key) return null;
  let quiz = null;
  if (x.quiz && typeof x.quiz === 'object') {
    quiz = {};
    ['content', 'word'].forEach(kind => {
      const q = x.quiz[kind];
      if (!q || typeof q !== 'object') return;
      quiz[kind] = {
        ok: !!q.ok,
        pick: num_(q.pick, -1, -1, 9),
        ans: num_(q.ans, -1, -1, 9)
      };
    });
    if (!Object.keys(quiz).length) quiz = null;
  }
  return {
    key: key,
    date: date,
    id: id,
    title: text_(x.title, 300),
    field: field_(x.field),
    ts: ts_(x.ts) || nowMs_(),
    updatedAt: ts_(x.updatedAt) || nowMs_(),
    legacy: !!x.legacy,
    quiz: quiz,
    deleted: !!x.deleted
  };
}
function cleanScrap_(x) {
  if (!x || typeof x !== 'object') return null;
  const id = text_(x.id, 60);
  if (!id) return null;
  return {
    id: id,
    title: text_(x.title, 300),
    field: field_(x.field),
    source: text_(x.source, 80),
    link: safeLink_(x.link),
    date: dateKey_(x.date) || '',
    ts: ts_(x.ts) || nowMs_(),
    updatedAt: ts_(x.updatedAt) || nowMs_(),
    deleted: !!x.deleted
  };
}

/* 최신 updatedAt이 이긴다. 같은 시각이면 정보가 많은 쪽, 그다음 내용 비교로 결정적으로. */
function mergeList_(serverList, clientList, keyOf, max) {
  const map = new Map();
  const score = x => (x.quiz ? 2 : 0) + (x.deleted ? 1 : 0) + JSON.stringify(x).length / 100000;
  const put = x => {
    if (!x) return;
    const k = keyOf(x);
    if (!k) return;
    const prev = map.get(k);
    if (!prev) { map.set(k, x); return; }
    const a = Number(prev.updatedAt || prev.ts || 0);
    const b = Number(x.updatedAt || x.ts || 0);
    /* 퀴즈 결과는 한 번 생기면 지워지지 않는다 */
    if (!!prev.quiz !== !!x.quiz){ if (x.quiz) map.set(k, x); return; }
    if (b > a) map.set(k, x);
    else if (b === a && score(x) > score(prev)) map.set(k, x);
  };
  (serverList || []).forEach(put);
  (clientList || []).forEach(put);
  const out = [...map.values()];
  out.sort((a, b) => (a.ts || 0) - (b.ts || 0));
  return max ? out.slice(-max) : out;
}

/* ───────────────────────── 4-2. 🎁 별책부록 · 💡 주간 힌트 ─────────────────────────
   한 주(월요일 날짜 'YYYY-MM-DD')에 한 행. 칸마다 바뀐 시각(at)을 적어 두고 기기끼리 칸별로 합친다.
     ox   — ⭕❌ 문항별 답 [true, false, …]
     xw   — 가로세로 퍼즐 {cells:{'r,c':글자}, solved:{'2a':true}, hipped:{}, cur, cursor, hintUsed}
     best — 이번 주 1등 뉴스 {sel, react}
     hint — 주간 힌트 {n, got:{기사키:1}}
   앱(payload.supp)이 없으면 이 탭은 그냥 비어 있고, 예전 앱과도 그대로 호환된다. */
function suppFromRow_(o) {
  const week = dateKey_(unCell_(o.key));
  if (!week) return null;
  const rec = { key: week, updatedAt: ts_(o.updatedAt) || 0 };
  ['ox', 'xw', 'best', 'hint'].forEach(f => {
    let v = null;
    try { v = JSON.parse(unCell_(o[f]) || 'null'); } catch (e) { v = null; }
    rec[f] = { v: v, at: ts_(o[f + 'At']) || 0 };
  });
  return rec;
}
function suppToValues_(w) {
  const j = v => (v == null ? '' : JSON.stringify(v).slice(0, 40000));
  return [w.key, j(w.ox.v), w.ox.at, j(w.xw.v), w.xw.at, j(w.best.v), w.best.at, j(w.hint.v), w.hint.at, w.updatedAt];
}
function loadSupp_(ss) {
  const sh = ensureSheet_(ss, SUPP_TAB, SUPP_HEADERS, '#F3ECF7');
  const map = {};
  readRows_(sh, SUPP_HEADERS).map(suppFromRow_).filter(Boolean).forEach(w => { map[w.key] = w; });
  return map;
}
/* 앱이 보낸 별책부록 — 모양을 다듬고 너무 큰 값은 버린다 */
function cleanSupp_(p) {
  if (!p || typeof p !== 'object' || !p.weeks || typeof p.weeks !== 'object') return null;
  const weeks = {};
  Object.keys(p.weeks).sort().slice(-MAX_SUPP_WEEKS).forEach(k => {
    const week = dateKey_(k);
    if (!week) return;
    const w = p.weeks[k];
    if (!w || typeof w !== 'object') return;
    const rec = { key: week, updatedAt: ts_(p.updatedAt) || 0 };
    ['ox', 'xw', 'best', 'hint'].forEach(f => {
      const x = w[f];
      if (!x || typeof x !== 'object' || x.v == null) return;
      const s = JSON.stringify(x.v);
      if (s.length > 40000) return;
      rec[f] = { v: x.v, at: ts_(x.at) || 0 };
    });
    if (!rec.ox && !rec.xw && !rec.best && !rec.hint) return;
    weeks[week] = rec;
  });
  return { weeks: weeks };
}
/* 같은 주 별책부록을 두 기기에서 푼 기록을 잃지 않게 칸별로 합친다 */
function mergeSuppWeek_(a, b) {
  const atOf = x => Number((x && x.at) || 0);
  const newer = (x, y) => atOf(x) >= atOf(y) ? x : y;
  const older = (x, y) => atOf(x) >= atOf(y) ? y : x;
  const out = { key: a.key || b.key, updatedAt: Math.max(atOf(a), atOf(b)) };
  /* OX — 문항별로 답이 있는 쪽을 쓴다(나중에 푼 쪽이 이김) */
  const oxN = (atOf(a.ox) >= atOf(b.ox) ? a.ox : b.ox) || {};
  const oxO = (oxN === a.ox ? b.ox : a.ox) || {};
  const arr = ((oxN.v) || []).slice();
  ((oxO.v) || []).forEach((v, i) => { if (typeof v === 'boolean' && typeof arr[i] !== 'boolean') arr[i] = v; });
  out.ox = { v: arr, at: Math.max(atOf(a.ox), atOf(b.ox)) };
  /* 퍼즐 — 칸 글자는 합집합(빈 칸이 채워진 칸을 지우지 않게), 완성 표시 합집합, 쓴 힌트 수는 큰 쪽 */
  const xwN = (newer(a.xw, b.xw) || {}).v || {}, xwO = (older(a.xw, b.xw) || {}).v || {};
  const cells = Object.assign({}, xwO.cells || {}, xwN.cells || {});
  Object.keys(xwO.cells || {}).forEach(k => { if (!cells[k]) cells[k] = xwO.cells[k]; });
  out.xw = { v: {
    cells: cells,
    solved: Object.assign({}, xwO.solved || {}, xwN.solved || {}),
    hipped: Object.assign({}, xwO.hipped || {}, xwN.hipped || {}),
    cur: typeof xwN.cur === 'number' ? xwN.cur : (typeof xwO.cur === 'number' ? xwO.cur : 0),
    cursor: xwN.cursor || xwO.cursor || null,
    hintUsed: Math.max(Number(xwN.hintUsed || 0), Number(xwO.hintUsed || 0))
  }, at: Math.max(atOf(a.xw), atOf(b.xw)) };
  /* 1등 뉴스 — 나중에 고른 쪽. 단, 고른 것이 없는 쪽이 고른 것을 지우지는 않는다. */
  const bN = (newer(a.best, b.best) || {}), bO = (older(a.best, b.best) || {});
  let bestV = bN.v || null;
  const oldBest = bO.v || null;
  if (bestV && oldBest){
    if (bestV.sel == null && oldBest.sel != null) bestV = { sel: oldBest.sel, react: bestV.react || oldBest.react };
    else if (!bestV.react && oldBest.react && bestV.sel === oldBest.sel) bestV = { sel: bestV.sel, react: oldBest.react };
  } else if (!bestV && oldBest){
    bestV = oldBest;
  }
  out.best = { v: bestV, at: Math.max(atOf(a.best), atOf(b.best)) };
  /* 힌트 — 기기마다 따로 읽어 모은 몫은 더하고, 같은 기사로는 두 번 받지 않는다 */
  const hA = (a.hint || {}).v, hB = (b.hint || {}).v;
  const hAt = Math.max(atOf(a.hint), atOf(b.hint));
  if (!hA && !hB) out.hint = { v: null, at: 0 };
  else if (!hA || !hB) out.hint = { v: hA || hB, at: hAt };
  else {
    const gotA = hA.got || {}, gotB = hB.got || {};
    const got = Object.assign({}, gotA, gotB);
    const an = Number(hA.n || 0), bn = Number(hB.n || 0);
    const earned = Object.keys(got).length;
    /* 쓴 힌트 = 그 기기에서 읽어 모은 수 - 남은 수 */
    const spent = Math.max(0, Object.keys(gotA).length - an) + Math.max(0, Object.keys(gotB).length - bn);
    const n = earned ? Math.max(0, earned - spent) : Math.max(an, bn);
    out.hint = { v: { n: n, got: got }, at: hAt };
  }
  return out;
}
function mergeSuppMap_(serverMap, clientMap) {
  const out = {};
  Object.keys(serverMap || {}).forEach(k => { out[k] = serverMap[k]; });
  Object.keys(clientMap || {}).forEach(k => {
    out[k] = out[k] ? mergeSuppWeek_(out[k], clientMap[k]) : clientMap[k];
  });
  return out;
}

/* ───────────────────────── 5. 보안 ───────────────────────── */
function sha256Hex_(text) {
  const raw = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(text), Utilities.Charset.UTF_8);
  let hex = '';
  for (let i = 0; i < raw.length; i++) {
    const b = raw[i] < 0 ? raw[i] + 256 : raw[i];
    hex += (b < 16 ? '0' : '') + b.toString(16);
  }
  return hex;
}
function passHash_(pass, salt) {
  return sha256Hex_('luka-kidsnews.v1|' + salt + '|' + pass);
}
function timingEqual_(a, b) {
  const x = String(a || ''), y = String(b || '');
  if (x.length !== y.length) return false;
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= (x.charCodeAt(i) ^ y.charCodeAt(i));
  return diff === 0;
}
/**
 * 편집기에서 한 번 실행: 가족 동기화 암호를 정한다.
 * 암호 원문은 저장하지 않고 솔트 + SHA-256 해시만 ScriptProperties에 둔다.
 */
function setupSecurity(passcode) {
  const pass = String(passcode == null ? '' : passcode).trim();
  if (pass.length < 4) throw new Error('가족 동기화 암호는 4자 이상으로 정해 주세요.');
  const p = props_();
  const salt = Utilities.getUuid().replace(/-/g, '');
  p.setProperty(PROP_SEC.salt, salt);
  p.setProperty(PROP_SEC.hash, passHash_(pass, salt));
  p.setProperty(PROP_SEC.ver, '1');
  p.setProperty(PROP_SEC.at, String(nowMs_()));
  revokeTokens_();   /* 암호를 바꾸면 예전 기기 토큰도 모두 끊는다 */
  Logger.log('✅ 가족 동기화 암호를 저장했어요. 앱 ⚙️ 기기 연동의 「가족 동기화 암호」에 같은 암호를 넣으세요.');
  return 'ok';
}
function clearSecurity() {
  const p = props_();
  [PROP_SEC.salt, PROP_SEC.hash, PROP_SEC.ver, PROP_SEC.at].forEach(k => p.deleteProperty(k));
  revokeTokens_();
  Logger.log('가족 동기화 암호와 기기 토큰을 지웠어요. 다시 쓰려면 setupSecurity("암호")를 실행해 주세요.');
  return 'cleared';
}
function revokeTokens_() {
  const p = props_();
  const all = p.getProperties();
  Object.keys(all).forEach(k => { if (k.indexOf(TOKEN_PREFIX) === 0) p.deleteProperty(k); });
}
/* "ok" | "unauthorized" | "setup_required" */
function verifyPass_(pass) {
  const p = props_();
  const hash = p.getProperty(PROP_SEC.hash);
  if (!hash) return 'setup_required';
  const s = String(pass == null ? '' : pass);
  if (!s) return 'unauthorized';
  return timingEqual_(passHash_(s, p.getProperty(PROP_SEC.salt) || ''), hash) ? 'ok' : 'unauthorized';
}
function tokenKey_(token) {
  return TOKEN_PREFIX + sha256Hex_('kidsnews-token.v1|' + String(token));
}
function issueToken_() {
  const token = Utilities.getUuid().replace(/-/g, '') + Utilities.getUuid().replace(/-/g, '');
  const p = props_();
  cleanupTokens_(p);
  p.setProperty(tokenKey_(token), String(nowMs_() + TOKEN_TTL_MS));
  return token;
}
function verifyToken_(token) {
  const t = String(token == null ? '' : token);
  if (t.length < 40) return false;
  const p = props_();
  const k = tokenKey_(t);
  const v = p.getProperty(k);
  if (!v) return false;
  if (Number(v) < nowMs_()) { p.deleteProperty(k); return false; }
  p.setProperty(k, String(nowMs_() + TOKEN_TTL_MS));   /* 쓰는 동안 수명 연장 */
  return true;
}
function cleanupTokens_(p) {
  const all = p.getProperties();
  const live = [];
  Object.keys(all).forEach(k => {
    if (k.indexOf(TOKEN_PREFIX) !== 0) return;
    if (Number(all[k]) < nowMs_()) p.deleteProperty(k);
    else live.push(k);
  });
  if (live.length >= MAX_TOKENS) {
    live.sort((a, b) => Number(all[a]) - Number(all[b]));
    live.slice(0, live.length - MAX_TOKENS + 1).forEach(k => p.deleteProperty(k));
  }
}
function authGate_() {
  try {
    const c = CacheService.getScriptCache();
    return { cache: c, blocked: Number(c.get('kn_auth_fail') || 0) >= 12 };
  } catch (e) { return { cache: null, blocked: false }; }
}
function noteAuthFail_(g) {
  if (!g.cache) return 0;
  try {
    const n = Number(g.cache.get('kn_auth_fail') || 0) + 1;
    g.cache.put('kn_auth_fail', String(n), 600);
    return n;
  } catch (e) { return 0; }
}
function clearAuthFail_(g) {
  if (!g.cache) return;
  try { g.cache.remove('kn_auth_fail'); } catch (e) {}
}

/* ───────────────────────── 6. 동기화 본체 ───────────────────────── */
function syncResponse_(ss, body, readOnly) {
  const payload = (body.payload && typeof body.payload === 'object') ? body.payload : body;
  const inReads = (!readOnly && Array.isArray(payload.reads)) ? payload.reads.slice(0, MAX_READS).map(cleanRead_).filter(Boolean) : null;
  const inScraps = (!readOnly && Array.isArray(payload.scraps)) ? payload.scraps.slice(0, MAX_SCRAPS).map(cleanScrap_).filter(Boolean) : null;
  const inSupp = (!readOnly && payload.supp) ? cleanSupp_(payload.supp) : null;

  const reads = loadReads_(ss);
  const mergedReads = mergeList_(reads, inReads || [], r => r.key || (r.date + '|' + r.id), MAX_READS);

  const scraps = loadScraps_(ss);
  const mergedScraps = mergeList_(scraps, inScraps || [], s => s.id, MAX_SCRAPS);

  const suppMap = loadSupp_(ss);
  const mergedSupp = mergeSuppMap_(suppMap, (inSupp && inSupp.weeks) || {});

  const wrote = { reads: 0, scraps: 0, supp: 0 };
  if (!readOnly) {
    try {
      if (inReads) {
        const sh = ensureSheet_(ss, READS_TAB, READS_HEADERS, '#EAF1E8');
        wrote.reads = upsert_(sh, READS_HEADERS, mergedReads, 'key', readToValues_).wrote;
      }
    } catch (e) { console.error('write reads: ' + scrub_(e && e.message)); }
    try {
      if (inScraps) {
        const sh = ensureSheet_(ss, SCRAPS_TAB, SCRAPS_HEADERS, '#FFF6D6');
        wrote.scraps = upsert_(sh, SCRAPS_HEADERS, mergedScraps, 'id', scrapToValues_).wrote;
      }
    } catch (e) { console.error('write scraps: ' + scrub_(e && e.message)); }
    try {
      if (inSupp) {
        const sh = ensureSheet_(ss, SUPP_TAB, SUPP_HEADERS, '#F3ECF7');
        const items = Object.keys(mergedSupp).map(k => mergedSupp[k]);
        wrote.supp = upsert_(sh, SUPP_HEADERS, items, 'key', suppToValues_).wrote;
      }
    } catch (e) { console.error('write supp: ' + scrub_(e && e.message)); }
  }

  const out = {
    ok: true,
    api: API_VERSION,
    reads: mergedReads,
    scraps: mergedScraps,
    supp: { updatedAt: nowMs_(), weeks: mergedSupp },
    wrote: wrote,
    updatedAt: nowMs_()
  };
  if (readOnly) out.readOnly = true;
  return jsonOut(out);
}
function withScriptLock_(fn) {
  const lock = LockService.getScriptLock();
  let got = false;
  try { got = lock.tryLock(10000); } catch (e) { got = false; }
  if (!got) return fail_('busy', { message: '다른 기기가 동기화 중이에요. 잠시 뒤 다시 시도해 주세요.' });
  try {
    return fn();
  } finally {
    try { SpreadsheetApp.flush(); } catch (e) {}
    try { lock.releaseLock(); } catch (e) {}
  }
}

/* ───────────────────────── 7. 웹앱 진입점 ───────────────────────── */
/** GET으로는 데이터를 내보내지 않는다. 암호를 쿼리에 실으면 기록·로그에 남기 때문. */
function doGet(e) {
  const action = (e && e.parameter && e.parameter.action) || '';
  if (action === 'ping') return jsonOut({ ok: true, api: API_VERSION, auth: 'passcode' });
  if (action === 'status') return jsonOut({ ok: true, api: API_VERSION, auth: 'passcode', note: 'POST로 인증해 주세요' });
  return jsonOut({ ok: false, error: 'auth_required', api: API_VERSION, message: '앱에서 동기화(POST)로 요청해 주세요.' });
}
function doPost(e) {
  let body;
  try {
    body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
  } catch (err) {
    return fail_('bad_request');
  }
  if (!body || typeof body !== 'object') return fail_('bad_request');

  const gate = authGate_();
  if (gate.blocked) return fail_('too_many_attempts');

  let freshToken = '';
  let authed = false;
  if (body.token && verifyToken_(body.token)) {
    authed = true;
  } else {
    const st = verifyPass_(body.passcode);
    if (st === 'setup_required') {
      return jsonOut({
        ok: false, error: 'setup_required',
        message: "Apps Script 편집기에서 setupSecurity('가족 암호')를 한 번 실행해 주세요."
      });
    }
    if (st !== 'ok') {
      const fails = noteAuthFail_(gate);
      return jsonOut({ ok: false, error: fails >= 12 ? 'too_many_attempts' : 'unauthorized' });
    }
    authed = true;
    freshToken = issueToken_();
  }
  clearAuthFail_(gate);

  const action = String(body.action || 'sync');
  if (action === 'ping') {
    const o = { ok: true, api: API_VERSION };
    if (freshToken) o.token = freshToken;
    return jsonOut(o);
  }
  if (action !== 'sync' && action !== 'list') return fail_('unknown_action');

  return withScriptLock_(function () {
    let ss;
    try {
      ss = openSheet_();
      ssTimeZone_(ss);
    } catch (err) {
      console.error('open sheet: ' + scrub_(err && err.message));
      return fail_('sheet_unavailable');
    }
    try {
      const res = syncResponse_(ss, body, action === 'list');
      if (freshToken) {
        /* syncResponse_는 문자열을 돌려주므로, 토큰을 넣기 위해 한 번 파싱해 다시 만든다 */
        const obj = JSON.parse(res.getContent());
        obj.token = freshToken;
        return jsonOut(obj);
      }
      return res;
    } catch (err) {
      console.error('sync failed: ' + scrub_(err && err.message));
      return fail_('server_error');
    }
  });
}

/* ───────────────────────── 8. 관리 도구(편집기에서 실행) ───────────────────────── */
function showStatus() {
  const ss = openSheet_();
  const reads = loadReads_(ss);
  const scraps = loadScraps_(ss);
  const liveR = reads.filter(r => !r.deleted).length;
  const liveS = scraps.filter(s => !s.deleted).length;
  const p = props_();
  const tokens = Object.keys(p.getProperties()).filter(k => k.indexOf(TOKEN_PREFIX) === 0).length;
  Logger.log([
    '오늘의 신문 동기화 API v' + API_VERSION,
    '· 가족 암호: ' + (p.getProperty(PROP_SEC.hash) ? '설정됨' : '아직 없음(setupSecurity 실행 필요)'),
    '· 읽은 기사 ' + liveR + '편(삭제 표식 포함 ' + reads.length + '행)',
    '· 스크랩 ' + liveS + '편(삭제 표식 포함 ' + scraps.length + '행)',
    '· 별책부록(힌트) ' + Object.keys(loadSupp_(ss)).length + '주',
    '· 이 기기 토큰 ' + tokens + '개',
    '· 스프레드시트: ' + ss.getUrl()
  ].join('\n'));
}
function backupSpreadsheet() {
  const ss = openSheet_();
  const file = DriveApp.getFileById(ss.getId());
  const name = '오늘의 신문 동기화 백업 ' + Utilities.formatDate(new Date(), DEFAULT_TZ, 'yyyy-MM-dd HHmm');
  const copy = file.makeCopy(name);
  Logger.log('📦 백업 파일: ' + copy.getName() + '\n' + copy.getUrl());
  return copy.getUrl();
}
/* 앱에서 '연결 해제'를 눌러도 서버 토큰은 남는다. 기기를 잃어버렸을 때 여기서 모두 끊는다. */
function revokeAllTokens() {
  revokeTokens_();
  Logger.log('이 기기 토큰을 모두 끊었어요. 각 기기에서 암호를 다시 넣으면 새 토큰을 받습니다.');
  return 'ok';
}
