// Real-browser validation of the IDC MRI Anatomy Explorer (Node >= 22, no packages).
// Serves app/ on 127.0.0.1, drives headless Chrome over the DevTools protocol, compares the
// page with validation/expected_results.json (computed independently from the source data),
// exercises the UI, measures timings and memory, and saves screenshots.
//
// Usage: node validation/browser_test.mjs [--chrome "C:\\path\\chrome.exe"] [--profile DIR]
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir, mkdtemp, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const APP = path.join(ROOT, 'app');
const SHOTS = path.join(HERE, 'screenshots');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const CHROME = arg('--chrome', ['C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find((p) => existsSync(p)));
const expected = JSON.parse(await readFile(path.join(HERE, 'expected_results.json'), 'utf8'));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const SC = Object.fromEntries(expected.scenarios.map((s) => [s.id, s]));
const NO_QC_TEXT = 'No visual or technical QC is recorded for this series in the cohort selection workflow.';
const COVERAGE_TEXT = 'The classifier uses metadata alone. Any subsequent image-based screening is reported separately under Cohort and QC.';

const results = { started_utc: new Date().toISOString(), browser: null, checks: [], timings: {}, memory: {}, screenshots: [], console_errors: [], external_requests: [] };
let failures = 0;
function check(name, ok, detail) {
  results.checks.push({ name, ok: !!ok, detail });
  if (!ok) failures++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail !== undefined && !ok ? `  ${JSON.stringify(detail).slice(0, 500)}` : ''}`);
}
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const nonzero = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v > 0).sort(([a], [b]) => (a < b ? -1 : 1)));
const fmt = (n) => Number(n).toLocaleString('en-US');

// ---------------------------------------------------------------- static server
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.gz': 'application/gzip' };
const server = createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  let p = decodeURIComponent(u.pathname);
  if (p === '/__frame.html') {
    // Artifact-like host page: the standalone edition in a cross-site, sandboxed iframe.
    const src = `http://sandbox.test:${server.address().port}/__standalone.html`;
    const html = `<!DOCTYPE html><html><head><title>frame host</title><style>html,body,iframe{margin:0;border:0;width:100%;height:100%}</style></head><body><iframe id="f" src="${src}" sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-modals allow-forms" allow="clipboard-write"></iframe></body></html>`;
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); res.end(html); return;
  }
  if (p === '/__standalone.html') {
    const body = await readFile(path.join(ROOT, 'standalone', 'idc_mri_anatomy_explorer_standalone.html'));
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Content-Length': body.length }); res.end(body); return;
  }
  if (p.endsWith('/')) p += 'index.html';
  const file = path.join(APP, path.normalize(p));
  if (!file.startsWith(APP)) { res.writeHead(403); res.end(); return; }
  try {
    const body = await readFile(file);
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Content-Length': body.length, 'Cache-Control': 'no-cache' });
    res.end(body);
  } catch { res.writeHead(404); res.end('not found'); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${server.address().port}/`;

// ---------------------------------------------------------------- Chrome + CDP
const profile = arg('--profile', null) || await mkdtemp(path.join(tmpdir(), 'idc-explorer-test-'));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
  '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
  '--enable-precise-memory-info', '--window-size=1440,900', '--host-resolver-rules=MAP *.test 127.0.0.1', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const wsUrl = await new Promise((resolve, reject) => {
  let buf = '';
  const t = setTimeout(() => reject(new Error('Chrome did not start')), 30000);
  chrome.stderr.on('data', (d) => {
    buf += d;
    const m = buf.match(/DevTools listening on (ws:\/\/\S+)/);
    if (m) { clearTimeout(t); resolve(m[1]); }
  });
});
const ws = new WebSocket(wsUrl);
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let nextId = 1;
const pending = new Map();
const listeners = [];
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(`${msg.error.message} ${msg.error.data || ''}`)); else resolve(msg.result);
  } else if (msg.method) for (const l of listeners) l(msg);
};
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
  const id = nextId++;
  pending.set(id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params, sessionId }));
});
results.browser = (await send('Browser.getVersion')).product;

async function newPage(width, height, mobile = false) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const s = (m, p) => send(m, p, sessionId);
  await s('Page.enable'); await s('Runtime.enable'); await s('Network.enable'); await s('Performance.enable');
  await s('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile });
  listeners.push((msg) => {
    if (msg.sessionId !== sessionId) return;
    if (msg.method === 'Runtime.exceptionThrown') results.console_errors.push(msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text);
    if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') results.console_errors.push(msg.params.args.map((a) => a.value ?? a.description).join(' '));
    if (msg.method === 'Network.requestWillBeSent') {
      const u = msg.params.request.url;
      if (!/^(http:\/\/127\.0\.0\.1|http:\/\/[a-z]+\.test:|file:|data:|blob:|about:)/.test(u)) results.external_requests.push(u);
    }
  });
  const ev = async (expr) => {
    const r = await s('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(`evaluate failed: ${r.exceptionDetails.exception?.description || r.exceptionDetails.text}\n${expr.slice(0, 200)}`);
    return r.result.value;
  };
  return { s, ev, targetId, sessionId, width, height };
}
async function goto(page, url) {
  const t0 = Date.now();
  await page.s('Page.navigate', { url });
  for (let i = 0; i < 600; i++) {
    const st = await page.ev('window.__explorer ? {ready: window.__explorer.ready, error: window.__explorer.error || null} : null').catch(() => null);
    if (st && (st.ready || st.error)) return { wall_ms: Date.now() - t0, ...st };
    await sleep(50);
  }
  throw new Error(`page did not become ready: ${url}`);
}
async function shot(page, name, full = false) {
  await sleep(150);
  let clip;
  if (full) {
    const m = await page.s('Page.getLayoutMetrics');
    clip = { x: 0, y: 0, width: page.width, height: Math.min(m.cssContentSize.height, 4000), scale: 1 };
  }
  const { data } = await page.s('Page.captureScreenshot', { format: 'png', captureBeyondViewport: full, ...(clip ? { clip } : {}) });
  await mkdir(SHOTS, { recursive: true });
  const file = path.join(SHOTS, `${name}.png`);
  await writeFile(file, Buffer.from(data, 'base64'));
  results.screenshots.push(path.relative(ROOT, file).replaceAll('\\', '/'));
}
async function clickSel(page, selector) {
  const box = await page.ev(`(() => { const el = document.querySelector(${JSON.stringify(selector)}); if (!el) return null; el.scrollIntoView({block:'center'}); const r = el.getBoundingClientRect(); return {x: r.x + r.width/2, y: r.y + r.height/2}; })()`);
  if (!box) throw new Error(`no element ${selector}`);
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) {
    await page.s('Input.dispatchMouseEvent', { type, x: box.x, y: box.y, button: 'left', clickCount: 1 });
  }
  await sleep(60);
}
async function typeInto(page, selector, text) {
  await page.ev(`(() => { const el = document.querySelector(${JSON.stringify(selector)}); el.focus(); el.select && el.select(); })()`);
  await page.s('Input.insertText', { text });
  await sleep(60);
}
async function heap(page) {
  const { metrics } = await page.s('Performance.getMetrics');
  const m = Object.fromEntries(metrics.map((x) => [x.name, x.value]));
  return { JSHeapUsedMB: +(m.JSHeapUsedSize / 1e6).toFixed(1), JSHeapTotalMB: +(m.JSHeapTotalSize / 1e6).toFixed(1), Nodes: m.Nodes };
}
const median = (a) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.floor(s.length / 2)] : null; };
const SUMV = `document.querySelector('#summary .stat .v').textContent`;
// Reads the bars of one chart: token -> displayed count, plus pressed/overlap state.
const BARS = (id) => `[...document.querySelectorAll('#${id} .bar')].map(b => ({ t: b.dataset.token, n: Number(b.querySelector('.bv b').textContent.replace(/,/g, '')), pressed: b.getAttribute('aria-pressed') === 'true', overlap: b.classList.contains('overlap') }))`;
const SIDE = (facet) => `Object.fromEntries([...document.querySelectorAll('#filters input[data-facet="${facet}"]')].map(i => [i.dataset.token, Number(i.closest('label').querySelector('.cnt').textContent.replace(/,/g, ''))]))`;
const POP = `(() => { const b = [...document.querySelectorAll('#population [data-pop]')]; return { pressed: b.filter(x => x.getAttribute('aria-pressed') === 'true').map(x => x.dataset.pop), custom: document.querySelector('#population .seg.custom')?.textContent || null, humanBox: !!document.querySelector('#filters input[data-facet="object"][data-token="human"]:checked'), objChecked: [...document.querySelectorAll('#filters input[data-facet="object"]:checked')].map(i => i.dataset.token).sort() }; })()`;

// Out-of-filter notice on the selected series, plus the page's own membership answer.
const NOTICE = `(() => { const n = document.getElementById('d-outside'); const h = document.querySelector('#detail .d-head');
  return { exists: !!n, shown: !!n && !n.hidden && getComputedStyle(n).display !== 'none' && n.getBoundingClientRect().height > 0,
    title: n?.querySelector('strong')?.textContent || null, text: n?.querySelector('span')?.textContent || null,
    belowHeader: !!n && n.parentElement === h && !!n.previousElementSibling?.classList.contains('row'), inResult: window.__explorer.selectedInResult(),
    series: window.__explorer.state().series, panel: !document.getElementById('detail').hidden, v: document.querySelector('#summary .stat .v').textContent,
    rowHighlighted: !!document.querySelector('#table tbody tr.sel') }; })()`;
// Population fingerprint: summary, sidebar, charts, result membership and the current table page.
const POPKEY = `(() => { const e = window.__explorer; const t = JSON.stringify({ s: e.summary(), side: ['region', 'plane', 'weighting', 'qc'].map((k) => e.tokenCounts(k)),
  c: ['region', 'status', 'object', 'collection'].map((k) => e.chartCounts(k)), r: e.resultUids(), pg: e.pageUids() });
  let h = 2166136261; for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return { h, n: e.summary().series, len: t.length }; })()`;
const OUT_TITLE = 'Outside current filters';
const OUT_TEXT = 'This series does not match the active filters and is excluded from the displayed result counts.';
const MEM = Object.fromEntries(expected.selection_membership.map((x) => [x.id, x]));

try {
  // ============================================================ desktop, primary app
  const p = await newPage(1440, 900);
  const loads = [];
  for (let i = 0; i < 3; i++) {
    const r = await goto(p, `${BASE}index.html?run=${i}`);
    const t = await p.ev('window.__explorer.timings');
    loads.push({ wall_ms: r.wall_ms, ready_since_navigation_ms: Math.round(t.readyAt), fetch_ms: Math.round(t.fetch), parse_ms: Math.round(t.parse), prepare_ms: Math.round(t.prepare), first_render_ms: Math.round(t.update) });
    check(`load ${i + 1} without error`, r.ready && !r.error, r);
  }
  results.timings.load = loads;
  const ready = loads.map((l) => l.ready_since_navigation_ms);
  check('initial load under 5 s (all 3 loads)', Math.max(...ready) < 5000, ready);
  results.memory.after_load = await heap(p);

  // ---- 1. fixed population counts (unchanged from Task 2)
  const f = expected.fixed;
  const s0 = await p.ev('window.__explorer.summary()');
  check('127,798 unique series / 16,858 studies / 72 collections', s0.series === f.series && s0.studies === f.studies && s0.collections === f.collections, s0);
  check('685 unresolved, 75 multi-region, 126,731 assignments, 1,142 without region', s0.unresolved === f.unresolved && s0.multi === f.multi_region && s0.assignments === f.anatomical_assignments && s0.noRegion === 1142, s0);
  const st = await p.ev('window.__explorer.tokenCounts("status")');
  check('126,656 inferred / 685 unresolved / 457 not applicable', st.counts.inferred === f.inferred && st.counts.unresolved === f.unresolved && st.counts.not_applicable === f.not_applicable, st.counts);
  const ob = await p.ev('window.__explorer.tokenCounts("object")');
  check('124,177 human (non-cadaver) series', ob.counts.human === f.human_non_cadaver, ob.counts);
  const qc = await p.ev('window.__explorer.tokenCounts("qc")');
  check('QC layer: 64 locked, 5 visual rejections, 1 technical rejection, 69 reviewed, 70 records',
    qc.counts.locked === f.locked && qc.counts.rejected_visual === f.anatomical_rejections && qc.counts.rejected_technical === f.technical_rejections &&
    qc.counts.reviewed === f.visually_screened && qc.counts.any === 70 && qc.counts.rejected_visual + qc.counts.rejected_technical === f.rejected_or_superseded, qc.counts);
  const uids = await p.ev('(() => { const u = window.__explorer.resultUids(); return {n: u.length, unique: new Set(u).size}; })()');
  check('one row per series (no duplicates)', uids.n === f.series && uids.unique === f.series, uids);
  const qc64 = await p.ev(`window.__explorer.qcFor(${JSON.stringify(expected.known.MR064.SeriesInstanceUID)})`);
  const allQc = await p.ev(`(() => { const out = []; for (const u of window.__explorer.resultUids()) { const q = window.__explorer.qcFor(u); if (q) out.push(q); } return out; })()`);
  check('cohort records no longer carry the training-source flag (provenance)', allQc.length === 70 && allQc.every((q) => !('provenance' in q)) && qc64.code === 'MR064', { n: allQc.length, keys: Object.keys(qc64) });

  // ---- 2. scenarios against independent pandas results
  const opTimes = [];
  for (const sc of expected.scenarios) {
    const out = await p.ev(`window.__explorer.setState(${JSON.stringify({ sel: {}, mode: { region: 'any' }, q: '', ...sc.state })})`);
    opTimes.push(out.ms);
    check(`scenario ${sc.id} ${sc.desc}`, same(out.summary, sc.expected), { got: out.summary, expected: sc.expected });
    if (sc.tokens) {
      const tc = await p.ev(`window.__explorer.tokenCounts(${JSON.stringify(sc.tokens.facet)})`);
      const got = Object.fromEntries(Object.keys(sc.tokens.counts).map((k) => [k, tc.counts[k] ?? 0]));
      check(`scenario ${sc.id} sidebar counts (${sc.tokens.facet}, other filters only)`, tc.base === sc.tokens.base && same(got, sc.tokens.counts), { got: { base: tc.base, ...got }, expected: sc.tokens });
    }
    for (const [k, exp] of Object.entries(sc.sidebar || {})) {
      const tc = await p.ev(`window.__explorer.tokenCounts(${JSON.stringify(k)})`);
      check(`scenario ${sc.id} sidebar counts, all ${k} values (other filters only)`, tc.base === exp.base && same(nonzero(tc.counts), exp.counts), { got: { base: tc.base, c: nonzero(tc.counts) }, expected: exp });
    }
    for (const [k, exp] of Object.entries(sc.chart || {})) {
      const rc = await p.ev(`window.__explorer.resultTokenCounts(${JSON.stringify(k)})`);
      let ok = rc.base === exp.base && same(nonzero(rc.counts), exp.counts);
      let detail = { got: { base: rc.base, c: nonzero(rc.counts) }, expected: exp };
      if (['region', 'status', 'object', 'collection'].includes(k)) {
        const cc = await p.ev(`window.__explorer.chartCounts(${JSON.stringify(k)})`);
        ok = ok && cc.base === exp.base && same(nonzero(cc.counts), exp.counts);
        detail = { ...detail, chart: { base: cc.base, c: nonzero(cc.counts) } };
      }
      check(`scenario ${sc.id} chart counts (${k}, all filters)`, ok, detail);
    }
    if (sc.uids) {
      const got = (await p.ev('window.__explorer.resultUids()')).sort();
      check(`scenario ${sc.id} exact series set`, same(got, sc.uids), { got, expected: sc.uids });
    }
  }
  for (const so of expected.sorts) {
    const out = await p.ev(`window.__explorer.setState(${JSON.stringify({ sel: {}, mode: { region: 'any' }, q: '', ...so.state })})`);
    opTimes.push(out.ms);
    const got = await p.ev('window.__explorer.pageUids()');
    check(`sort ${so.id} ${so.desc}`, same(got, so.page_uids), { first_got: got.slice(0, 3), first_expected: so.page_uids.slice(0, 3), n: [got.length, so.page_uids.length] });
  }
  results.timings.filter_operations_ms = { n: opTimes.length, median: +median(opTimes).toFixed(1), max: +Math.max(...opTimes).toFixed(1), over_250: opTimes.filter((x) => x > 250).length };
  check('filter operations (compute + full render) under 250 ms', Math.max(...opTimes) < 250, results.timings.filter_operations_ms);

  // ---- 3. viewer URLs and known records
  for (const [code, k] of Object.entries(expected.known)) {
    const url = await p.ev(`window.__explorer.viewerUrlFor(${JSON.stringify(k.SeriesInstanceUID)})`);
    check(`viewer URL ${code} equals Form A`, url === k.viewer_url, { url, expected: k.viewer_url });
  }
  const k64 = expected.known.MR064, k23 = expected.known.MR023, k52 = expected.known.MR052;
  check('MR064 local metadata: series 8, T1_Tse_tra (320), 63 images', k64.SeriesNumber === '8' && k64.SeriesDescription === 'T1_Tse_tra (320)' && k64.instanceCount === 63, k64);
  check('MR023 local metadata: series 6, T2_tse_tra (320) FS, 55 images', k23.SeriesNumber === '6' && k23.SeriesDescription === 'T2_tse_tra (320) FS' && k23.instanceCount === 55, k23);
  check('MR064 and MR023 share one study and produce different viewer links', k64.StudyInstanceUID === k23.StudyInstanceUID && k64.viewer_url !== k23.viewer_url);
  const ed = await p.ev(`({ here: window.__explorer.edition, https: window.__explorer.editionFor('https:', 'example.org'), http: window.__explorer.editionFor('http:', 'dashboard.example.org'),
    lh: window.__explorer.editionFor('http:', 'localhost'), lo: window.__explorer.editionFor('http:', '127.0.0.1'), file: window.__explorer.editionFor('file:', ''), v6: window.__explorer.editionFor('http:', '[::1]') })`);
  const mx = await p.ev(`(() => { const f = window.__explorer.shareReasonFor; return {
    artifact: f('https:', 'abc.claudeusercontent.com', { embedded: true, framed: true }),
    framedApp: f('https:', 'user.github.io', { embedded: false, framed: true }),
    pages: f('https:', 'user.github.io', { embedded: false, framed: false }),
    standaloneOnWeb: f('https:', 'user.github.io', { embedded: true, framed: false }),
    standaloneFile: f('file:', '', { embedded: true, framed: false }),
    launcher: f('http:', '127.0.0.1', { embedded: false, framed: false }),
    here: window.__explorer.shareReason }; })()`);
  check('share-mode matrix: Artifact/framed -> view code; single-file edition -> view code; app/ on a web host -> link; launcher -> view code',
    mx.artifact === 'framed' && mx.framedApp === 'framed' && mx.pages === 'hosted' && mx.standaloneOnWeb === 'embedded' && mx.standaloneFile === 'embedded' && mx.launcher === 'local' && mx.here === 'local', mx);
  check('edition detection: localhost/127.0.0.1/::1/file are local; other http(s) hosts are hosted', ed.here === 'local' && ed.https === 'hosted' && ed.http === 'hosted' && ed.lh === 'local' && ed.lo === 'local' && ed.file === 'local' && ed.v6 === 'local', ed);

  // ============================================================ UI interactions
  await goto(p, `${BASE}index.html`);
  const dom0 = await p.ev(`({ first: ${SUMV}, rows: document.querySelectorAll('#table tbody tr').length,
    pager: document.querySelector('#pager .result-count').textContent, notice: document.querySelector('.notice').textContent.replace(/\\s+/g, ' '),
    release: document.getElementById('release-line').textContent,
    order: [...document.querySelectorAll('#facets-main .facet')].map(s => s.dataset.key),
    advLast: !!document.querySelector('#filters > details.advanced:last-child #facets-adv .facet'),
    popTop: Math.round(document.getElementById('population').getBoundingClientRect().top),
    regionLabels: [...document.querySelectorAll('#bars-region .bar .bl')].map(x => x.textContent) })`);
  check('initial DOM: 127,798 series, 50 rows, pager text', dom0.first === '127,798' && dom0.rows === 50 && dom0.pager === 'Showing 1–50 of 127,798', dom0);
  check('notice uses the approved coverage wording; release line', dom0.notice.includes(COVERAGE_TEXT) && dom0.release === 'IDC v25 · idc-index-data 25.1.1 · classifier 0.3-provisional', dom0.notice);
  check('sidebar order: region, focus, collection, object, status, plane, weighting, BodyPartExamined, cohort/QC, then advanced',
    same(dom0.order, ['region', 'focus', 'collection', 'object', 'status', 'plane', 'weighting', 'bpe', 'qc']) && dom0.advLast, dom0.order);
  let dom;
  let pop = await p.ev(POP);
  check('population selector near the top, defaulting to All MRI series', same(pop.pressed, ['all']) && !pop.custom && dom0.popTop < 160, { pop, top: dom0.popTop });
  check('readable chart labels (e.g. "Lower limb", "No region assigned"; no underscores)', dom0.regionLabels.includes('Lower limb') && dom0.regionLabels.includes('No region assigned') && dom0.regionLabels.every((x) => !x.includes('_')), dom0.regionLabels);
  const FIT = `(() => { const w = document.querySelector('.results .table-wrap'); return w.scrollWidth - w.clientWidth; })()`;
  dom = await p.ev(FIT);
  check('1440 px: results table fits without horizontal scrolling (viewer column visible)', dom <= 0, dom);
  await shot(p, '01_main_desktop');

  // Click the "pelvis" bar with a real mouse event.
  let t0 = Date.now();
  await clickSel(p, '#bars-region [data-token="pelvis"]');
  dom = await p.ev(`({ v: ${SUMV}, chips: document.querySelectorAll('#chips .chip').length, hash: location.hash, pressed: document.querySelector('#bars-region [data-token="pelvis"]').getAttribute('aria-pressed') })`);
  results.timings.chart_click_roundtrip_ms = Date.now() - t0;
  check('chart click filters (pelvis -> 25,556) and shows chip, hash and pressed state', dom.v === '25,556' && dom.chips === 1 && dom.hash === '#region=pelvis' && dom.pressed === 'true', dom);
  // Plane and weighting via facet checkboxes (real clicks).
  await clickSel(p, '#facets-main input[data-facet="plane"][data-token="axial"]');
  await clickSel(p, '#facets-main input[data-facet="weighting"][data-token="T2"]');
  dom = await p.ev(`({ v: ${SUMV}, hash: location.hash, studies: document.querySelectorAll('#summary .stat .v')[1].textContent })`);
  check('pelvis + axial + T2 -> 1,977 series, 1,767 studies', dom.v === '1,977' && dom.studies === '1,767' && dom.hash.includes('plane=axial') && dom.hash.includes('weighting=T2'), dom);
  // Chart semantics: the region chart describes the 1,977 series; the sidebar keeps "other filters only".
  const s11 = SC.S11;
  let bars = await p.ev(BARS('bars-region'));
  const barCounts = Object.fromEntries(bars.map((b) => [b.t, b.n]));
  check('region chart describes the 1,977 filtered series (pelvis 1,977; lower limb 11 and abdomen 3 as overlaps)',
    same(nonzero(barCounts), s11.chart.region.counts) && bars.find((b) => b.t === 'pelvis').pressed && bars.filter((b) => b.overlap).map((b) => b.t).sort().join() === 'abdomen,lower_limb', bars);
  dom = await p.ev(`({ denom: document.getElementById('denom-region').textContent, status: ${BARS('bars-status')}, object: ${BARS('bars-object')} })`);
  check('region chart states its denominator and the 14 two-region series', dom.denom.includes('of 1,977 filtered series') && dom.denom.includes('14 have two regions and appear in two bars'), dom.denom);
  check('status and object charts use the same 1,977 series', same(dom.status.map((b) => [b.t, b.n]), [['inferred', 1977]]) && same(dom.object.map((b) => [b.t, b.n]), [['human', 1977]]), dom);
  const side = await p.ev(SIDE('region'));
  check('sidebar region counts still exclude the region filter (pelvis 14,275 base; matches pandas)', same(nonzero(side), s11.sidebar.region.counts) && s11.sidebar.region.base === 14275, side);
  const sideW = await p.ev(SIDE('weighting'));
  check('sidebar weighting counts exclude the weighting filter (matches pandas)', same(nonzero(sideW), s11.sidebar.weighting.counts), sideW);
  dom = await p.ev(FIT);
  check('1440 px: filtered results table fits without horizontal scrolling', dom <= 0, dom);
  await p.ev('window.scrollTo(0, 0)');
  await shot(p, '02_pelvis_axial_T2_desktop');
  const sharedHash = (await p.ev('location.hash'));

  // Chart "Clear" link clears only that dimension; then a bar click restores it.
  await clickSel(p, '#denom-region [data-clear="region"]');
  dom = await p.ev(`({ v: ${SUMV}, hash: location.hash })`);
  check('chart "Clear" link clears the region filter only (-> 14,275 axial T2)', dom.v === '14,275' && !dom.hash.includes('region=') && dom.hash.includes('weighting=T2'), dom);
  await clickSel(p, '#bars-region [data-token="pelvis"]');
  dom = await p.ev(SUMV);
  check('clicking the pelvis bar again restores 1,977', dom === '1,977', dom);
  // Clicking an overlap bar adds that region to the selection (any-of); the result grows accordingly.
  await clickSel(p, '#bars-region [data-token="lower_limb"]');
  const exp03 = await p.ev(`(() => { const s = window.__explorer.state(); return { sel: s.sel.region.slice().sort(), v: document.querySelector('#summary .stat .v').textContent }; })()`);
  check('clicking an overlap bar adds it to the region filter (pelvis OR lower limb)', same(exp03.sel, ['lower_limb', 'pelvis']), exp03);
  await clickSel(p, '#bars-region [data-token="lower_limb"]');

  // Sorting by Images (click header twice -> descending) and pagination.
  await clickSel(p, '#table thead [data-sort="instances"]');
  await clickSel(p, '#table thead [data-sort="instances"]');
  dom = await p.ev(`({ sort: document.querySelector('#table thead [aria-sort="descending"] button')?.dataset.sort, vals: [...document.querySelectorAll('#table tbody tr')].map(tr => Number(tr.children[9].textContent)) })`);
  const desc = dom.vals.every((v, i, a) => i === 0 || a[i - 1] >= v);
  check('header click sorts by images, descending', dom.sort === 'instances' && desc && dom.vals.length === 50, dom.vals.slice(0, 5));
  await clickSel(p, '#pager [aria-label="Next page"]');
  dom = await p.ev(`document.querySelector('#pager .result-count').textContent`);
  check('pagination: next page shows 51–100', dom === 'Showing 51–100 of 1,977', dom);

  // Reset all.
  await clickSel(p, '#btn-reset');
  dom = await p.ev(`({ v: ${SUMV}, chips: document.querySelectorAll('#chips .chip').length, hash: location.hash, q: document.getElementById('search').value, sortOn: !!document.querySelector('#table thead [aria-sort="descending"], #table thead [aria-sort="ascending"]') })`);
  check('reset all clears filters, sort, search and hash', dom.v === '127,798' && dom.chips === 0 && dom.hash === '' && dom.q === '' && !dom.sortOn, dom);

  // ---- Population selector synchronisation.
  await clickSel(p, '#population [data-pop="human"]');
  pop = await p.ev(POP);
  dom = await p.ev(SUMV);
  check('population "Human only" -> 124,177 and checks Human in the object filter', dom === '124,177' && same(pop.pressed, ['human']) && pop.humanBox && same(pop.objChecked, ['human']), { dom, pop });
  await clickSel(p, '#filters input[data-facet="object"][data-token="mouse"]');
  pop = await p.ev(POP);
  dom = await p.ev(SUMV);
  check('adding Mouse in the object filter switches the selector to a custom state (no contradictory pressed option)', dom === fmt(124177 + 2490) && pop.pressed.length === 0 && pop.custom && pop.custom.includes('Human, Mouse') && same(pop.objChecked, ['human', 'mouse']), { dom, pop });
  await clickSel(p, '#filters input[data-facet="object"][data-token="human"]');
  pop = await p.ev(POP);
  check('object filter Mouse only: still custom, selector not "Human only"', pop.pressed.length === 0 && pop.custom.includes('Mouse') && same(pop.objChecked, ['mouse']), pop);
  await clickSel(p, '#population [data-pop="all"]');
  pop = await p.ev(POP);
  dom = await p.ev(`({ v: ${SUMV}, hash: location.hash })`);
  check('population "All MRI series" clears the object filter', dom.v === '127,798' && dom.hash === '' && same(pop.pressed, ['all']) && pop.objChecked.length === 0, { dom, pop });
  await clickSel(p, '#filters input[data-facet="object"][data-token="human"]');
  pop = await p.ev(POP);
  check('checking Human in the object filter selects "Human only" in the selector', same(pop.pressed, ['human']), pop);
  await clickSel(p, '#btn-reset');
  pop = await p.ev(POP);
  check('reset returns the selector to "All MRI series"', same(pop.pressed, ['all']) && pop.objChecked.length === 0, pop);

  // ---- Human + pelvis + cptac_sar through the interface (selector, checkbox, facet value search).
  await clickSel(p, '#population [data-pop="human"]');
  await clickSel(p, '#facets-main input[data-facet="region"][data-token="pelvis"]');
  await typeInto(p, '[data-facet-filter="collection"]', 'cptac_sar');
  await clickSel(p, '#facets-main input[data-facet="collection"][data-token="cptac_sar"]');
  dom = await p.ev(`({ v: [...document.querySelectorAll('#summary .stat .v')].map(x => x.textContent), qcSide: ${SIDE('qc')}, badges: [...document.querySelectorAll('#table tbody .badge')].map(b => b.textContent).sort(), rows: document.querySelectorAll('#table tbody tr[data-row]').length })`);
  const s40 = SC.S40;
  check('human + pelvis + cptac_sar -> 38 series, 3 studies, 1 collection', dom.v[0] === '38' && dom.v[1] === '3' && dom.v[2] === '1' && dom.rows === 38, dom.v);
  check('… 2 locked, 4 rejected at visual QC, 32 without a cohort QC record (sidebar QC counts)', dom.qcSide.locked === 2 && dom.qcSide.rejected_visual === 4 && dom.qcSide.none === 32 && dom.qcSide.rejected_technical === 0 && same(s40.chart.qc.counts, { any: 6, locked: 2, none: 32, rejected_visual: 4, reviewed: 6 }), dom.qcSide);
  check('… 6 cohort codes shown in the results table', dom.badges.length === 6, dom.badges);
  await p.ev('window.scrollTo(0, 0)');
  await shot(p, '03_human_pelvis_cptac_sar_desktop');
  // The visually rejected codes in this view must be the four recorded rejections.
  const rejCodes = (await p.ev(`[...document.querySelectorAll('#table tbody .badge.rej')].map(b => b.textContent).sort()`));
  check('… the 4 rejections are MR023, MR064 and two others recorded as visual rejections', rejCodes.length === 4 && rejCodes.includes('MR023') && rejCodes.includes('MR064'), rejCodes);
  await clickSel(p, '#btn-reset');

  // ---- Search typed into the box (real key input), then open the known mismatch.
  await p.ev(`document.getElementById('search').focus()`);
  t0 = Date.now();
  await p.s('Input.insertText', { text: 'MR064' });
  for (let i = 0; i < 40; i++) { if ((await p.ev(SUMV)) === '1') break; await sleep(25); }
  results.timings.search_keystroke_to_result_ms_including_180ms_debounce = Date.now() - t0;
  dom = await p.ev(`({ v: ${SUMV}, badge: document.querySelector('#table tbody tr .badge')?.textContent })`);
  check('typed search "MR064" finds exactly the cohort series', dom.v === '1' && dom.badge === 'MR064', dom);
  await clickSel(p, '#table tbody tr[data-row] td:nth-child(2)');
  const PANEL = `(() => { const d = document.getElementById('detail'); const a = d.querySelector('a.btn[data-open-viewer]'); const q = d.querySelector('#d-qc');
    const cmp = Object.fromEntries([...(q?.querySelectorAll('table.cmp tr') || [])].map(tr => [tr.querySelector('th').firstChild.textContent.trim(), tr.querySelector('td').textContent.trim()]));
    return { open: !d.hidden, href: a?.getAttribute('href'), target: a?.target, rel: a?.rel, text: d.textContent, inner: d.innerText,
      qcText: q?.textContent || '', qcClass: q?.className || '', decision: q?.querySelector('.decision .dv')?.textContent || null, decisionLabel: q?.querySelector('.decision .dl')?.textContent || null,
      reason: q?.querySelector('.decision .dr')?.textContent || null, cmp, headBadge: d.querySelector('.d-head .badge')?.textContent || null,
      moreOpen: q?.querySelector('details.qc-more')?.open, sib: d.querySelectorAll('.sib tr').length, hash: location.hash }; })()`;
  dom = await p.ev(PANEL);
  check('row click opens the inspection panel', dom.open && dom.hash.includes('series=' + k64.SeriesInstanceUID), dom.hash);
  check('panel viewer link is Form A and opens a new tab safely', dom.href === k64.viewer_url && dom.target === '_blank' && dom.rel.includes('noopener'), { href: dom.href, target: dom.target, rel: dom.rel });
  check('MR064: researcher decision "Reject" with the recorded reason, shown first', dom.decisionLabel === 'Researcher decision (visual QC)' && dom.decision === 'Reject' &&
    dom.reason.includes('anatomical region mismatch: thigh only, no meaningful regional pelvic coverage') && dom.qcText.indexOf('Reject') < dom.qcText.indexOf('Anatomy by source'), { decision: dom.decision, reason: dom.reason });
  check('MR064: intended region, classifier inference and AI-screened region kept apart (pelvis / pelvis / other)',
    dom.cmp['Intended region']?.startsWith('Pelvis') && dom.cmp['Classifier inference']?.startsWith('Pelvis') && dom.cmp['AI-screened observed region']?.startsWith('Other'), dom.cmp);
  check('MR064: no region label derived from the free-text reason; note says so', dom.qcText.includes('no region label is derived from it') && Object.keys(dom.cmp).length === 3, dom.cmp);
  check('MR064: technical details and AI screening category are secondary (collapsed)', dom.moreOpen === false && dom.qcText.includes('AI screening category') && dom.qcText.includes('potential_rejection'), dom.moreOpen);
  check('MR064: review provenance preserved (reviewer, date, basis, recorded time, batch)', dom.qcText.includes('researcher, 2026-12-15') && dom.qcText.includes('not expert anatomical validation') && dom.qcText.includes('2026-12-15T04:04:54+00:00') && dom.qcText.includes('VOL_B5'));
  check('MR064: replacement history (replaced by MR066)', dom.qcText.includes('Replaced by') && dom.qcText.includes('MR066'));
  check('MR064: no training-source flag shown in the panel', !dom.text.includes('ts_source_collection') && !dom.text.includes('Collection group') && !dom.text.includes('training'), null);
  check('MR064: one header badge, no redundant QC wording', dom.headBadge === 'MR064 · Rejected at visual QC' && !dom.text.includes('visual QC: reject'), dom.headBadge);
  check('classifier field verified_anatomical_coverage kept as "unknown" with the approved explanation', dom.text.includes('Verified anatomical coverage') && dom.inner.includes(`unknown\n${COVERAGE_TEXT}`), dom.inner.slice(dom.inner.indexOf('Verified anatomical'), dom.inner.indexOf('Verified anatomical') + 200));
  const lab = await p.ev(`(() => { const dt = [...document.querySelectorAll('#detail dt')].find(x => x.textContent === 'Inferred regions'); const dd = dt.nextElementSibling; return { shown: dd.firstChild.textContent.trim(), raw: dd.querySelector('code.raw')?.textContent }; })()`);
  check('readable labels in the panel keep the recorded value ("Pelvis" with raw "pelvis")', lab.shown === 'Pelvis' && lab.raw === 'pelvis', lab);
  check('panel lists the 9 MR series of the study', dom.sib === k64.study_series, dom.sib);
  check('panel shows full copyable UIDs', dom.text.includes(k64.SeriesInstanceUID) && dom.text.includes(k64.StudyInstanceUID));
  await p.ev('window.scrollTo(0, 0)');
  await shot(p, '04_MR064_details');
  await clickSel(p, '#detail .d-head .badge.jump');
  await p.ev(`document.querySelector('#d-qc details.qc-more').open = true`);
  dom = await p.ev(`(() => { const d = document.getElementById('detail'); const q = document.getElementById('d-qc'); return { top: Math.round(q.getBoundingClientRect().top - d.querySelector('.d-head').getBoundingClientRect().bottom) }; })()`);
  check('header badge jumps to the cohort and QC record', Math.abs(dom.top) < 40, dom);
  await shot(p, '04b_MR064_QC');

  // Same-study sibling navigation, then replacement link.
  await clickSel(p, `#detail .sib button[data-open-row]`);
  dom = await p.ev(`({ cur: document.querySelector('#detail .sib tr.cur')?.textContent || '', series: new URLSearchParams(location.hash.slice(1)).get('series'), sib: document.querySelectorAll('#detail .sib tr').length })`);
  check('sibling link switches the panel to another series of the same study', dom.series && dom.series !== k64.SeriesInstanceUID && dom.sib === k64.study_series && dom.cur.length > 0, dom);
  await p.ev(`location.hash = 'series=${k64.SeriesInstanceUID}'`); await sleep(150);
  await clickSel(p, '#d-qc button[data-open-row]');
  dom = await p.ev(PANEL);
  check('replacement link opens MR066 (locked, accepted, replaces MR064)', dom.headBadge === 'MR066 · Locked cohort' && dom.decision === 'Accept' && dom.qcText.includes('Replaces') && dom.qcText.includes('MR064'), { b: dom.headBadge, d: dom.decision });

  // Non-cohort series: missing QC must not read as acceptance, nor claim the series was never reviewed.
  await p.ev(`location.hash = 'series=${SC.S28.uids.find((u) => u !== k64.SeriesInstanceUID && u !== k23.SeriesInstanceUID)}'`); await sleep(150);
  dom = await p.ev(`({ qc: document.querySelector('#detail .d-sec.noqc')?.textContent || '', badge: document.querySelector('#detail .d-head .badge')?.textContent || null })`);
  check('series without QC record: approved wording, no acceptance, no "never reviewed" claim', dom.qc.includes(NO_QC_TEXT) && dom.qc.includes('does not mean acceptance') && !/never|not .*reviewed/i.test(dom.qc) && dom.badge === null, dom);
  // MR052: technical rejection, no visual QC.
  await p.ev(`location.hash = 'series=${k52.SeriesInstanceUID}'`); await sleep(150);
  dom = await p.ev(PANEL);
  check('MR052: technical rejection shown as the primary outcome (Technical QC: Fail, recorded failure)', dom.headBadge === 'MR052 · Rejected at technical QC' && dom.decisionLabel === 'Technical QC' && dom.decision === 'Fail' && dom.reason.includes('missing slice positions'), { b: dom.headBadge, d: dom.decision, r: dom.reason });
  check('MR052: no visual QC record and no researcher visual decision', !dom.qcText.includes('Researcher decision') && dom.cmp['AI-screened observed region'] === 'No visual QC is recorded for this series' && !dom.qcText.includes('Rejected at visual QC'), dom.cmp);
  check('MR052: replaced by MR065 (same study)', dom.qcText.includes('MR065') && dom.qcText.includes('same study'));
  check('MR052: intended region Abdomen from the sampling slot "abdomen pair axial"', dom.cmp['Intended region'] === 'Abdomen abdomen' && dom.qcText.includes('cohort sampling slot "abdomen pair axial"'), dom.cmp);
  // Every cohort record: intended region shown from its sampling slot (independent pandas values).
  const IR = expected.intended_regions;
  const irBad = [];
  for (const [code, x] of Object.entries(IR)) {
    await p.ev(`location.hash = 'series=${x.SeriesInstanceUID}'`); await sleep(40);
    const got = await p.ev(`(() => { const tr = [...document.querySelectorAll('#d-qc table.cmp tr')].find(t => t.querySelector('th').firstChild.textContent.trim() === 'Intended region');
      return tr ? { v: tr.querySelector('td code.raw')?.textContent, src: tr.querySelector('th span').textContent, badge: document.querySelector('#detail .d-head .badge')?.textContent } : null; })()`);
    if (!got || got.v !== x.intended_region || got.src !== `cohort sampling slot "${x.sampling_row}"` || !got.badge.startsWith(code)) irBad.push({ code, got, x });
  }
  check(`all ${Object.keys(IR).length} cohort records show the intended region of their sampling slot (69 agree with visual QC; MR052 has none)`,
    Object.keys(IR).length === 70 && irBad.length === 0 && Object.values(IR).filter((x) => x.visual_qc_intended_region === null).map((x) => x.sampling_row).join() === 'abdomen pair axial', irBad.slice(0, 3));
  await p.ev(`location.hash = 'series=${k52.SeriesInstanceUID}'`); await sleep(150);
  await p.ev(`(() => { const d = document.getElementById('detail'); const q = document.getElementById('d-qc'); d.scrollTop = q.offsetTop - d.querySelector('.d-head').offsetHeight - 8; })()`);
  await shot(p, '05_MR052_QC');

  // ---- Empty result state.
  await p.ev(`location.hash = 'object=human&status=not_applicable'`); await sleep(200);
  dom = await p.ev(`({ v: ${SUMV}, table: document.querySelector('#table tbody .empty')?.textContent || '', charts: document.querySelectorAll('.chart-empty').length, pager: document.querySelector('#pager .result-count').textContent })`);
  check('empty result: summary 0, table message with reset, charts say no series match', dom.v === '0' && dom.table.includes('No series match') && dom.charts === 3 && dom.pager === 'Showing 0–0 of 0', dom);
  await shot(p, '06_empty_result');
  await clickSel(p, '#table tbody .empty [data-reset]');
  dom = await p.ev(SUMV);
  check('reset link in the empty table restores the population', dom === '127,798', dom);
  // Multi-region "all selected" mode through the interface.
  await clickSel(p, '#facets-main input[data-facet="region"][data-token="pelvis"]');
  await clickSel(p, '#facets-main input[data-facet="region"][data-token="lower_limb"]');
  await clickSel(p, '#facets-main input[name="mode-region"][value="all"]');
  dom = await p.ev(`({ v: ${SUMV}, bars: ${BARS('bars-region')}, denom: document.getElementById('denom-region').textContent })`);
  const s04 = SC.S04;
  check('region "all selected" (pelvis AND lower limb): series and chart match pandas; both bars equal the series count',
    dom.v === fmt(s04.expected.series) && same(nonzero(Object.fromEntries(dom.bars.map((b) => [b.t, b.n]))), s04.chart.region.counts) && dom.denom.includes(`${fmt(s04.expected.multi)} have two regions`), dom);
  await clickSel(p, '#btn-reset');

  // ---- Safe rendering of metadata containing markup characters.
  for (const probe of expected.markup_probes) {
    await p.ev(`location.hash = ${JSON.stringify('q=' + encodeURIComponent(probe.text) + '&series=' + probe.SeriesInstanceUID)}`); await sleep(250);
    dom = await p.ev(`({ panel: document.getElementById('detail').textContent.includes(${JSON.stringify(probe.text)}),
      table: [...document.querySelectorAll('#table tbody td')].some(td => td.textContent.includes(${JSON.stringify(probe.text)})),
      injected: document.querySelectorAll('mip, MIP').length, scripts: document.scripts.length })`);
    check(`markup text rendered literally: ${probe.text}`, dom.panel && dom.table && dom.injected === 0, dom);
  }

  // ---- URL state: share link round trip in a fresh page load.
  await goto(p, `${BASE}index.html${sharedHash}`);
  dom = await p.ev(`({ v: ${SUMV}, chips: document.querySelectorAll('#chips .chip').length })`);
  check('URL fragment restores the filtered view (1,977, 3 chips)', dom.v === '1,977' && dom.chips === 3, dom);

  // ---- Share dialog in a local edition (127.0.0.1): view code instead of an unusable address.
  await p.ev(`location.hash = ${JSON.stringify(sharedHash.slice(1) + '&series=' + k23.SeriesInstanceUID)}`); await sleep(200);
  dom = await p.ev(NOTICE);
  check('MR023 belongs to pelvis + axial + T2 (pandas: in result of 1,977; page agrees); no out-of-filter notice',
    MEM.M01.in_result === true && MEM.M01.result_series === 1977 && MEM.M01.SeriesInstanceUID === k23.SeriesInstanceUID && dom.inResult === true && dom.exists && !dom.shown && dom.v === '1,977', dom);
  await clickSel(p, '#detail [data-open-share]'); // the panel covers the header on the right; it has its own share button
  dom = await p.ev(`({ open: document.getElementById('share').open, local: !document.getElementById('share-local').hidden, hosted: !document.getElementById('share-hosted').hidden,
    code: document.getElementById('share-code').value, origin: document.getElementById('share-origin').textContent, viewer: document.getElementById('share-viewer').value,
    seriesShown: !document.getElementById('share-series').hidden, btn: document.getElementById('btn-share').textContent })`);
  const code = dom.code;
  check('local edition: share dialog offers a view code, explains the limitation, hides the local address', dom.open && dom.local && !dom.hosted && dom.origin === 'it is served from this computer' && code === `region=pelvis&plane=axial&weighting=T2&series=${k23.SeriesInstanceUID}` && dom.btn === 'Share or restore view', dom);
  check('share dialog keeps the IDC viewer link for the selected series (Form A)', dom.seriesShown && dom.viewer === k23.viewer_url, dom.viewer);
  await shot(p, '07_share_dialog_local');
  await clickSel(p, '#share-close');
  await clickSel(p, '#detail-close');
  await clickSel(p, '#btn-reset');
  dom = await p.ev(`({ v: ${SUMV}, panel: !document.getElementById('detail').hidden })`);
  check('reset after closing the panel returns to the full population', dom.v === '127,798' && !dom.panel, dom);
  await clickSel(p, '#btn-share');
  dom = await p.ev(`({ open: document.getElementById('share').open, code: document.getElementById('share-code').value, seriesShown: !document.getElementById('share-series').hidden })`);
  check('header "Share or restore view" opens the dialog; full population code is "all"', dom.open && dom.code === 'all' && !dom.seriesShown, dom);
  await typeInto(p, '#restore-input', code);
  await clickSel(p, '#restore-apply');
  dom = await p.ev(`({ v: ${SUMV}, msg: document.getElementById('restore-msg').textContent, series: new URLSearchParams(location.hash.slice(1)).get('series'), panel: !document.getElementById('detail').hidden, n: ${NOTICE} })`);
  check('restore: pasting the view code restores filters and the selected series MR023 (in the result; no notice)', dom.v === '1,977' && dom.msg === 'View restored.' && dom.series === k23.SeriesInstanceUID && dom.panel && dom.n.inResult === true && !dom.n.shown, dom);
  // A view code pairing these filters with an excluded series restores both, and says so.
  const outCode = `region=pelvis&plane=axial&weighting=T2&series=${k64.SeriesInstanceUID}`;
  await typeInto(p, '#restore-input', outCode);
  await clickSel(p, '#restore-apply');
  dom = await p.ev(`({ msg: document.getElementById('restore-msg').textContent, n: ${NOTICE} })`);
  check('restore: a view code with an excluded series (MR064, T1) keeps filters and series and shows the out-of-filter notice',
    MEM.M02.in_result === false && dom.msg === 'View restored.' && dom.n.v === '1,977' && dom.n.series === k64.SeriesInstanceUID && dom.n.panel && dom.n.shown && dom.n.inResult === false, dom);
  await clickSel(p, '#share-close');
  await clickSel(p, '#detail-close');
  await clickSel(p, '#btn-share');
  await typeInto(p, '#restore-input', 'hello world');
  await clickSel(p, '#restore-apply');
  dom = await p.ev(`({ v: ${SUMV}, msg: document.getElementById('restore-msg').textContent, bad: document.getElementById('restore-msg').classList.contains('bad') })`);
  check('restore: an unrecognised code changes nothing and says so', dom.v === '1,977' && dom.bad && dom.msg.startsWith('Not a recognised view code'), dom);
  await typeInto(p, '#restore-input', 'https://dashboard.example.org/index.html#region=pelvis&weighting=bogus');
  await clickSel(p, '#restore-apply');
  dom = await p.ev(`({ v: ${SUMV}, msg: document.getElementById('restore-msg').textContent })`);
  check('restore: a full dashboard link works; unknown values are ignored and reported', dom.v === '25,556' && dom.msg === 'View restored. 1 unrecognised value was ignored.', dom);
  await typeInto(p, '#restore-input', 'all');
  await clickSel(p, '#restore-apply');
  dom = await p.ev(SUMV);
  check('restore: "all" returns to the full population', dom === '127,798', dom);
  await clickSel(p, '#share-close');

  // ---- Selected series outside the filtered result (ordinary interaction).
  const F3 = 'region=pelvis&plane=axial&weighting=T2';
  await goto(p, `${BASE}index.html#${F3}&series=${k23.SeriesInstanceUID}`);
  dom = await p.ev(NOTICE);
  check('MR023 under pelvis + axial + T2 (ordinary page load): no notice', !dom.shown && dom.inResult === true && dom.v === '1,977' && dom.panel, dom);
  await p.ev('window.scrollTo(0, 0)');
  await shot(p, '12_MR023_in_filters_no_notice');
  // Same-study navigation to MR064 (series 8 of the same study; T1, so excluded).
  const sibN = await p.ev(`(() => { const b = [...document.querySelectorAll('#detail .sib button[data-open-row]')].filter(x => x.textContent.startsWith('#8 ')); if (b.length === 1) b[0].id = 'sib-series-8'; return b.length; })()`);
  check('MR023 panel lists exactly one same-study series numbered 8 (MR064)', sibN === 1 && k64.SeriesNumber === '8', sibN);
  await clickSel(p, '#sib-series-8');
  dom = await p.ev(NOTICE);
  const sameStudy = dom;
  check('same-study link to an excluded series (MR064, series 8, T1): panel opens with the amber notice; filters and 1,977 unchanged',
    dom.series === k64.SeriesInstanceUID && dom.shown && dom.inResult === false && dom.v === '1,977' && !dom.rowHighlighted && (await p.ev('document.querySelectorAll("#chips .chip").length')) === 3, dom);
  check('notice text, placement (immediately below the series header) and amber styling', dom.title === OUT_TITLE && dom.text === OUT_TEXT && dom.belowHeader &&
    (await p.ev(`getComputedStyle(document.getElementById('d-outside')).borderLeftColor`)) === 'rgb(201, 138, 0)', dom);
  await p.ev('window.scrollTo(0, 0)');
  await shot(p, '12b_MR064_outside_filters_notice');
  // Replacement link MR064 -> MR066 (T1, excluded).
  await clickSel(p, '#d-qc button[data-open-row]');
  dom = await p.ev(`({ n: ${NOTICE}, b: document.querySelector('#detail .d-head .badge')?.textContent })`);
  check('replacement link to an excluded series (MR066, T1): notice shown; 1,977 unchanged', MEM.M04.in_result === false && dom.b === 'MR066 · Locked cohort' && dom.n.shown && dom.n.inResult === false && dom.n.v === '1,977', dom);
  // Back to MR064 through MR066's "Replaces" link, then change T2 to T1 in the sidebar.
  await clickSel(p, '#d-qc button[data-open-row]');
  dom = await p.ev(NOTICE);
  check('"Replaces" link back to MR064: notice still shown', dom.series === k64.SeriesInstanceUID && dom.shown, dom);
  await clickSel(p, '#facets-main input[data-facet="weighting"][data-token="T1"]');
  await clickSel(p, '#facets-main input[data-facet="weighting"][data-token="T2"]');
  dom = await p.ev(`({ n: ${NOTICE}, hash: location.hash })`);
  check('changing T2 to T1 while viewing MR064: notice disappears; panel stays open; 14,729 (pandas)',
    MEM.M03.in_result === true && dom.n.panel && !dom.n.shown && dom.n.inResult === true && dom.n.v === fmt(MEM.M03.result_series) && dom.hash.includes('weighting=T1') && !dom.hash.includes('weighting=T2'), dom);
  // Back to T2 (notice returns), then remove the weighting filter in the sidebar: MR064 matches again.
  await clickSel(p, '#facets-main input[data-facet="weighting"][data-token="T2"]');
  await clickSel(p, '#facets-main input[data-facet="weighting"][data-token="T1"]');
  dom = await p.ev(NOTICE);
  check('switching back to T2 brings the notice back (updates dynamically)', dom.shown && dom.v === '1,977', dom);
  await clickSel(p, '#facets-main input[data-facet="weighting"][data-token="T2"]');
  dom = await p.ev(NOTICE);
  check('removing the weighting filter (pelvis + axial): MR064 matches again and the notice disappears (20,133, pandas)',
    MEM.M05.in_result === true && !dom.shown && dom.inResult === true && dom.v === fmt(MEM.M05.result_series) && dom.panel, dom);
  // Zero matching results with a selection.
  await p.ev(`location.hash = 'object=human&status=not_applicable&series=${k23.SeriesInstanceUID}'`); await sleep(200);
  dom = await p.ev(NOTICE);
  check('zero matching results with MR023 selected: panel stays open with the notice; summary 0', MEM.M06.result_series === 0 && dom.v === '0' && dom.panel && dom.shown && dom.inResult === false, dom);
  // Search criteria (typed) that exclude, then include, the selected series.
  await p.ev(`location.hash = '${F3}&series=${k23.SeriesInstanceUID}'`); await sleep(200);
  await typeInto(p, '#search', 'tcga');
  for (let i = 0; i < 40; i++) { if ((await p.ev(SUMV)) === fmt(MEM.M07.result_series)) break; await sleep(25); }
  dom = await p.ev(NOTICE);
  check(`typed search "tcga" excludes MR023 (cptac_sar): notice shown; ${fmt(MEM.M07.result_series)} series (pandas)`, MEM.M07.in_result === false && dom.v === fmt(MEM.M07.result_series) && dom.shown && dom.series === k23.SeriesInstanceUID, dom);
  await typeInto(p, '#search', 'cptac_sar');
  for (let i = 0; i < 40; i++) { if ((await p.ev(SUMV)) === fmt(MEM.M08.result_series)) break; await sleep(25); }
  dom = await p.ev(NOTICE);
  check(`typed search "cptac_sar" includes MR023: notice disappears; ${fmt(MEM.M08.result_series)} series (pandas)`, MEM.M08.in_result === true && dom.v === fmt(MEM.M08.result_series) && !dom.shown && dom.inResult === true, dom);
  // Selection never changes population counts, sidebar, charts, result membership or the table page.
  const indep = [];
  for (const x of expected.selection_membership) {
    const base = { ...x.state, q: x.state.q || '' };
    await p.ev(`window.__explorer.setState(${JSON.stringify(base)})`);
    const a = await p.ev(POPKEY);
    await p.ev(`window.__explorer.setState(${JSON.stringify({ ...base, series: x.SeriesInstanceUID })})`);
    const b2 = await p.ev(POPKEY);
    const n = await p.ev(NOTICE);
    indep.push({ id: x.id, ok: a.h === b2.h && a.len === b2.len && a.n === x.result_series && n.inResult === x.in_result && n.shown === !x.in_result && n.panel, a, b: b2, n: { shown: n.shown, inResult: n.inResult } });
  }
  check(`selection never changes counts, sidebar, charts, result membership or table page; notice matches pandas membership (${indep.length} cases)`, indep.every((x) => x.ok), indep.filter((x) => !x.ok));
  await p.ev(`window.__explorer.setState({ sel: {} })`);
  await p.ev(`document.getElementById('search').value = ''`);
  results.out_of_filter = { same_study: sameStudy, cases: indep.map((x) => ({ id: x.id, ok: x.ok })) };

  // ---- Methods dialog.
  await clickSel(p, '#btn-about');
  dom = await p.ev(`(() => { const a = document.getElementById('about'); const t = a.textContent.replace(/\\s+/g, ' '); return { open: a.open, rules: document.querySelectorAll('#rules-table tbody tr').length,
    inputs: document.querySelectorAll('#prov-table tbody tr').length, lic: document.querySelectorAll('#lic-table tbody tr').length, dois: document.querySelectorAll('#doi-table tbody tr').length,
    audit: document.getElementById('about-qc').textContent.includes('not a measure of anatomical accuracy'), cp: document.getElementById('cp-count').textContent, cpc: document.getElementById('cp-cols').textContent,
    viewer: document.getElementById('about-viewer').textContent.replace(/\\s+/g, ' '), t }; })()`);
  check('methods dialog: rules, provenance hashes, licences, 72 collection DOIs, audit caveat', dom.open && dom.rules === 17 && dom.inputs >= 10 && dom.lic === 4 && dom.dois === 72 && dom.audit, { ...dom, t: undefined, viewer: undefined });
  check('methods: viewer-link checks for MR064 (local), MR023 and MR052 (hosted Artifact); not anatomical validation; MR052 QC unchanged',
    dom.viewer.includes('MR064 (series 8, T1_Tse_tra (320), 63 images): confirmed in the local edition') &&
    dom.viewer.includes('MR023 (series 6, T2_tse_tra (320) FS, 55 images; same study as MR064): confirmed from the hosted Artifact') &&
    dom.viewer.includes('MR052 (series 4, AX SPGR, 15 images): confirmed from the hosted Artifact') && dom.viewer.includes('No other series has been checked') &&
    dom.viewer.includes('not anatomical validation') && dom.viewer.includes('MR052 remains rejected at technical QC, with no visual screening recorded') && !dom.viewer.includes('not yet confirmed'), dom.viewer);
  check('MR052 viewer-check metadata matches the record (series 4, AX SPGR, 15 images)', k52.SeriesNumber === '4' && k52.SeriesDescription === 'AX SPGR' && k52.instanceCount === 15, k52);
  check('methods: collection context explained (36,176 series, 9 collections, D40)', dom.cp === '36,176' && dom.cpc === '9' && dom.t.includes('A region can be inferred even when no DICOM field names any anatomy'), { cp: dom.cp, cpc: dom.cpc });
  check('methods: classifier verification kept distinct from QC; consistent no-record wording; no "never reviewed"',
    dom.t.includes('verified_anatomical_coverage stays “unknown” in the classifier data') && dom.t.includes('no visual or technical QC is recorded in the cohort selection workflow') && !/never (been )?reviewed/i.test(dom.t) && dom.t.includes('The classifier uses metadata alone'), null);
  check('methods: count semantics explained (charts all filters; sidebar excludes own; 1,977 vs 14,275)', dom.t.includes('every active filter') && dom.t.includes('14,275') && dom.t.includes('1,977'));
  await shot(p, '08_methods_dialog');
  await p.ev(`document.getElementById('about').close()`);
  const wholeText = await p.ev(`document.body.innerText`);
  check('no "never reviewed" or training-source wording anywhere in the main interface', !/never (been )?reviewed|ts_source_collection/i.test(wholeText));

  results.memory.after_interactions = await heap(p);
  check('no uncaught errors or console errors (desktop)', results.console_errors.length === 0, results.console_errors);

  // ---- 1920 x 1080 view for screen sharing.
  const big = await newPage(1920, 1080);
  await goto(big, `${BASE}index.html#region=pelvis&plane=axial&weighting=T2`);
  dom = await big.ev(`({ tableTop: Math.round(document.querySelector('.results').getBoundingClientRect().top), overflow: document.documentElement.scrollWidth - window.innerWidth })`);
  check('1920x1080: results table starts in the upper two thirds of the screen', dom.tableTop < 1080 * 0.67 && dom.overflow <= 0, dom);
  results.layout_1920 = dom;
  await shot(big, '01b_main_1920x1080');
  const small = await newPage(1280, 800);
  await goto(small, `${BASE}index.html`);
  const fit1280 = [await small.ev(FIT)];
  await goto(small, `${BASE}index.html#region=pelvis&plane=axial&weighting=T2`);
  fit1280.push(await small.ev(FIT));
  check('1280 px: results table fits without horizontal scrolling (full and filtered views)', Math.max(...fit1280) <= 0, fit1280);

  // ============================================================ narrow viewports
  const m = await newPage(390, 844, true);
  await goto(m, `${BASE}index.html`);
  dom = await m.ev(`({ overflow: document.documentElement.scrollWidth - window.innerWidth, filtersHidden: getComputedStyle(document.getElementById('filters')).display === 'none',
    popTop: Math.round(document.getElementById('population').getBoundingClientRect().top), popW: Math.round(document.getElementById('population').getBoundingClientRect().width) })`);
  check('phone width (390 px): no horizontal page overflow; filters collapsed; population selector visible at the top', dom.overflow <= 0 && dom.filtersHidden && dom.popTop < 300 && dom.popW <= 390, dom);
  await shot(m, '09_mobile_main');
  await m.ev(`document.querySelector('.results').scrollIntoView({block: 'start'})`);
  dom = await m.ev(`(() => { const tr = document.querySelector('#table tbody tr[data-row]'); const w = [...tr.children].map(td => td.getBoundingClientRect().width);
    return { display: getComputedStyle(tr).display, h: Math.round(tr.getBoundingClientRect().height), minCellWidth: Math.round(Math.min(...w)), labelled: [...tr.children].filter(td => td.dataset.l).length }; })()`);
  check('phone: results render as stacked labelled rows (no crushed columns)', dom.display === 'grid' && dom.minCellWidth >= 90 && dom.labelled === 11, dom);
  results.layout_phone_row = dom;
  await shot(m, '09b_mobile_results');
  await m.ev('window.scrollTo(0, 0)');
  await clickSel(m, '#btn-filters');
  dom = await m.ev(`getComputedStyle(document.getElementById('filters')).display`);
  check('phone: Filters button reveals the filter panel', dom === 'block', dom);
  await m.ev(`location.hash = 'series=${k64.SeriesInstanceUID}'`); await sleep(250);
  dom = await m.ev(`(() => { const d = document.getElementById('detail').getBoundingClientRect(); return { w: Math.round(d.width), vis: !document.getElementById('detail').hidden, over: document.getElementById('detail').scrollWidth - document.getElementById('detail').clientWidth }; })()`);
  check('phone: inspection panel uses the full width without horizontal overflow', dom.vis && dom.w === 390 && dom.over <= 0, dom);
  await shot(m, '09c_mobile_panel');
  await m.ev(`(() => { const d = document.getElementById('detail'); const q = document.getElementById('d-qc'); d.scrollTop = q.offsetTop - d.querySelector('.d-head').offsetHeight - 8; })()`);
  await shot(m, '09d_mobile_MR064_QC');
  const t = await newPage(820, 1180, true);
  await goto(t, `${BASE}index.html`);
  dom = await t.ev(`document.documentElement.scrollWidth - window.innerWidth`);
  check('tablet width (820 px): no horizontal page overflow', dom <= 0, dom);
  await shot(t, '10_main_tablet');

  // ============================================================ standalone edition (file://)
  const sa = await newPage(1440, 900);
  const saUrl = pathToFileURL(path.join(ROOT, 'standalone', 'idc_mri_anatomy_explorer_standalone.html')).href;
  const sr = await goto(sa, saUrl);
  const st2 = await sa.ev('window.__explorer.timings');
  results.timings.standalone_load = { wall_ms: sr.wall_ms, ready_since_navigation_ms: Math.round(st2.readyAt) };
  const ss = await sa.ev('window.__explorer.summary()');
  check('standalone edition loads from file:// with the full population', sr.ready && ss.series === f.series && ss.assignments === f.anatomical_assignments, { sr, ss });
  const so = await sa.ev(`window.__explorer.setState(${JSON.stringify({ sel: { qc: ['rejected_visual'], region: ['pelvis'] } })})`);
  check('standalone edition filter matches (visual rejections with inferred pelvis = 5)', so.summary.series === 5, so.summary);
  const so40 = await sa.ev(`window.__explorer.setState(${JSON.stringify(SC.S40.state)})`);
  check('standalone edition: human + pelvis + cptac_sar = 38 series, 3 studies', so40.summary.series === 38 && so40.summary.studies === 3, so40.summary);
  await clickSel(sa, '#btn-share');
  dom = await sa.ev(`({ local: !document.getElementById('share-local').hidden, origin: document.getElementById('share-origin').textContent, code: document.getElementById('share-code').value })`);
  check('standalone (file://): share dialog offers the view code, not the file address', dom.local && dom.origin === 'it is the single-file edition' && !dom.code.startsWith('file:') && dom.code.includes('collection=cptac_sar'), dom);
  await sa.ev(`document.getElementById('share').close()`);
  await sa.ev(`window.__explorer.setState({ sel: {} })`);
  await shot(sa, '11_standalone_file');
  results.memory.standalone_after_load = await heap(sa);

  // ============================================================ conventional web hosting (app/ under a non-local host name)
  const H = `http://explorer.test:${server.address().port}/`;
  const hp = await newPage(1440, 900);
  await goto(hp, `${H}index.html#${code}`);
  dom = await hp.ev(NOTICE);
  check('hosted app/: link with filters and MR023 opens with MR023 in the result and no notice', dom.v === '1,977' && dom.series === k23.SeriesInstanceUID && dom.inResult === true && !dom.shown, dom);
  await hp.ev(`document.querySelector('#detail [data-open-share]').click()`); await sleep(100);
  dom = await hp.ev(`({ reason: window.__explorer.shareReason, hosted: !document.getElementById('share-hosted').hidden, local: !document.getElementById('share-local').hidden,
    url: document.getElementById('share-url').value, href: location.href, btn: document.getElementById('btn-share').textContent, viewer: document.getElementById('share-viewer').value })`);
  check('hosted app/: "Share this series" gives a normal link with filters and series (no view code)', dom.reason === 'hosted' && dom.hosted && !dom.local && dom.url === dom.href && dom.url === `${H}index.html#${code}` && dom.btn === 'Share view' && dom.viewer === k23.viewer_url, dom);
  const hp2 = await newPage(1440, 900);
  await goto(hp2, dom.url);
  dom = await hp2.ev(`({ v: ${SUMV}, series: window.__explorer.state().series, panel: !document.getElementById('detail').hidden })`);
  check('hosted app/: opening the shared link restores the 1,977-series view and the selected series', dom.v === '1,977' && dom.series === k23.SeriesInstanceUID && dom.panel, dom);
  await goto(hp2, `${H}index.html#region=pelvis&plane=axial&weighting=T2&series=${k64.SeriesInstanceUID}`);
  dom = await hp2.ev(NOTICE);
  check('hosted app/: a conventional link with an excluded series (MR064) shows the out-of-filter notice; counts unchanged', dom.v === '1,977' && dom.series === k64.SeriesInstanceUID && dom.shown && dom.inResult === false, dom);

  // ============================================================ Artifact-like: standalone in a cross-site sandboxed iframe
  const fp = await newPage(1440, 900);
  const frameSession = new Promise((resolve) => listeners.push((msg) => {
    if (msg.method === 'Target.attachedToTarget' && msg.sessionId === fp.sessionId && msg.params.targetInfo.type === 'iframe') resolve(msg.params.sessionId);
  }));
  await fp.s('Target.setAutoAttach', { autoAttach: true, waitForDebuggerOnStart: false, flatten: true });
  await fp.s('Page.navigate', { url: `http://artifact.test:${server.address().port}/__frame.html` });
  const fsid = await frameSession;
  const fs = (m, prm) => send(m, prm, fsid);
  await fs('Runtime.enable');
  listeners.push((msg) => { if (msg.sessionId === fsid && msg.method === 'Runtime.exceptionThrown') results.console_errors.push('frame: ' + (msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text)); });
  const fev = async (expr) => { const r = await fs('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(`frame evaluate failed: ${r.exceptionDetails.exception?.description || r.exceptionDetails.text}`); return r.result.value; };
  for (let i = 0; i < 300; i++) { if (await fev('!!(window.__explorer && window.__explorer.ready)').catch(() => false)) break; await sleep(50); }
  dom = await fev(`({ reason: window.__explorer.shareReason, edition: window.__explorer.edition, n: window.__explorer.summary().series, origin: location.origin, framed: window.self !== window.top })`);
  check('Artifact-like frame: standalone loads cross-site in a sandboxed iframe (127,798 series) and selects view-code mode', dom.n === 127798 && dom.framed && dom.reason === 'framed' && dom.edition === 'local', dom);
  await fev(`window.__explorer.setState(${JSON.stringify({ sel: { region: ['pelvis'], plane: ['axial'], weighting: ['T2'] }, series: k23.SeriesInstanceUID })})`);
  await fev(`document.querySelector('#detail [data-open-share]').click()`); await sleep(100);
  dom = await fev(`({ local: !document.getElementById('share-local').hidden, hosted: !document.getElementById('share-hosted').hidden, code: document.getElementById('share-code').value,
    url: document.getElementById('share-url').value, why: document.getElementById('share-origin').textContent, viewer: document.getElementById('share-viewer').value, href: location.href })`);
  const fcode = dom.code;
  check('Artifact-like frame: "Share this series" gives a view code, never the internal frame URL', dom.local && !dom.hosted && fcode === code && dom.url === '' && !fcode.includes('sandbox.test') && dom.why === 'it is shown inside another page, such as Claude Artifacts', dom);
  check('Artifact-like frame: IDC viewer link (Form A) still offered for the selected series', dom.viewer === k23.viewer_url, dom.viewer);
  await shot(fp, '07b_share_dialog_artifact_frame');
  // Manual-copy fallback: clipboard refused and execCommand unavailable -> message, text left selectable.
  dom = await fev(`(async () => { const hadClipboard = !!navigator.clipboard; if (hadClipboard) navigator.clipboard.writeText = () => Promise.reject(new Error('blocked')); document.execCommand = () => false;
    document.querySelector('[data-copy-field="share-code"]').click(); await new Promise(r => setTimeout(r, 150));
    const el = document.getElementById('share-code'); return { hadClipboard, toast: document.getElementById('toast').textContent, selected: el.selectionStart === 0 && el.selectionEnd === el.value.length }; })()`);
  results.frame_clipboard_api_present = dom.hadClipboard;
  check('Artifact-like frame: blocked clipboard falls back to a manual-copy message with the code selected', dom.toast === 'Copy was blocked by the browser; select the text and copy it manually' && dom.selected, dom);
  await fev(`document.getElementById('share-close').click()`);
  await fev(`window.__explorer.setState({ sel: {} })`);
  await fev(`document.getElementById('btn-share').click()`); await sleep(80);
  dom = await fev(`({ code: document.getElementById('share-code').value, hosted: !document.getElementById('share-hosted').hidden, btn: document.getElementById('btn-share').textContent })`);
  check('Artifact-like frame: header "Share or restore view" gives the view code too (full population = "all")', dom.code === 'all' && !dom.hosted && dom.btn === 'Share or restore view', dom);
  // Restore the filtered view with its selected series from the code.
  dom = await fev(`(async () => { const i = document.getElementById('restore-input'); i.value = ${JSON.stringify(fcode)}; document.getElementById('restore-apply').click(); await new Promise(r => setTimeout(r, 120));
    return { v: document.querySelector('#summary .stat .v').textContent, series: window.__explorer.state().series, panel: !document.getElementById('detail').hidden,
      head: document.querySelector('#detail .d-head .badge')?.textContent, msg: document.getElementById('restore-msg').textContent, chips: document.querySelectorAll('#chips .chip').length, n: ${NOTICE} }; })()`);
  check('Artifact-like frame: restoring the view code brings back pelvis + axial + T2 (1,977) and MR023, which is in the result (no notice)', dom.v === '1,977' && dom.chips === 3 && dom.series === k23.SeriesInstanceUID && dom.panel && dom.head === 'MR023 · Rejected at visual QC' && dom.msg === 'View restored.' && dom.n.inResult === true && !dom.n.shown, dom);
  dom = await fev(`(async () => { document.getElementById('btn-share').click(); const i = document.getElementById('restore-input'); i.value = ${JSON.stringify(`region=pelvis&plane=axial&weighting=T2&series=${k64.SeriesInstanceUID}`)};
    document.getElementById('restore-apply').click(); await new Promise(r => setTimeout(r, 120)); document.getElementById('share-close').click(); return ${NOTICE}; })()`);
  check('Artifact-like frame: restoring a view code with an excluded series (MR064) shows the out-of-filter notice; 1,977 unchanged', dom.v === '1,977' && dom.series === k64.SeriesInstanceUID && dom.shown && dom.inResult === false && dom.title === OUT_TITLE, dom);
  // A filter-only code (no series) restores without opening a panel.
  dom = await fev(`(async () => { window.__explorer.setState({ sel: {} }); document.getElementById('btn-share').click(); const i = document.getElementById('restore-input'); i.value = 'object=human&region=pelvis&collection=cptac_sar';
    document.getElementById('restore-apply').click(); await new Promise(r => setTimeout(r, 120));
    return { v: document.querySelector('#summary .stat .v').textContent, panel: !document.getElementById('detail').hidden }; })()`);
  check('Artifact-like frame: filter-only view code restores human + pelvis + cptac_sar (38) with no panel', dom.v === '38' && !dom.panel, dom);

  check('no requests to external hosts during the session (viewer links not prefetched)', results.external_requests.length === 0, results.external_requests);
  check('no uncaught errors or console errors (all pages)', results.console_errors.length === 0, results.console_errors);
} catch (err) {
  check('test run completed', false, String(err.stack || err));
} finally {
  results.finished_utc = new Date().toISOString();
  results.summary = { checks: results.checks.length, failed: failures };
  await writeFile(path.join(HERE, 'browser_results.json'), JSON.stringify(results, null, 1) + '\n');
  console.log(`\n${results.checks.length - failures}/${results.checks.length} checks passed`);
  try { await send('Browser.close'); } catch { /* ignore */ }
  chrome.kill();
  server.close();
  await sleep(300);
  if (!arg('--profile', null)) await rm(profile, { recursive: true, force: true }).catch(() => {});
  process.exit(failures ? 1 : 0);
}
