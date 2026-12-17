/* IDC MRI Anatomy Explorer. Plain JavaScript, no dependencies.
 * Data: data/explorer_data.json.gz (or the same bytes embedded in the standalone edition).
 * All metadata text is rendered through esc() or textContent; nothing from the data is parsed as HTML.
 *
 * Count semantics
 *   Summary cards, charts and the results table: every active filter, including the chart's own dimension.
 *   Sidebar option counts: every active filter EXCEPT that facet's own selection, so alternatives can be compared.
 */
(() => {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ESC[c]);
  const fmt = (n) => Number(n).toLocaleString('en-US');
  const pct = (a, b) => (b ? (100 * a) / b : 0);
  const pctTxt = (a, b) => {
    const p = pct(a, b);
    return (p > 0 && p < 0.1 ? '<0.1' : p.toFixed(1)) + '%';
  };
  const UID_RE = /^[0-9]+(\.[0-9]+)*$/;
  const PAGE_SIZES = [25, 50, 100];
  const NONE = '(none)';
  const MISSING = '(missing)';
  const NO_QC_TEXT = 'No visual or technical QC is recorded for this series in the cohort selection workflow.';
  const COVERAGE_TEXT = 'The classifier uses metadata alone. Any subsequent image-based screening is reported separately under Cohort and QC.';

  // ---------------------------------------------------------------- display labels
  // Raw values stay in the data, the URL state and tooltips; only the visible label changes.
  const PRETTY = {
    not_applicable: 'Not applicable', lower_limb: 'Lower limb', upper_limb: 'Upper limb',
    limb_unspecified: 'Limb, unspecified', physical_phantom: 'Physical phantom', human_cadaver: 'Human cadaver',
    inner_ear_iac: 'Inner ear / IAC', uterus_cervix_ovary: 'Uterus / cervix / ovary', rectum_anus: 'Rectum / anus',
    orbit_optic: 'Orbit / optic', ankle_foot: 'Ankle / foot', arm_hand: 'Arm / hand',
    abdomen_and_pelvis: 'Abdomen and pelvis',
    U1_multi_region_study: 'U1 · Multi-region study', U2_tag_study_conflict: 'U2 · Tag/study conflict',
    U4_whole_body_station: 'U4 · Whole-body station', U5_no_evidence: 'U5 · No evidence',
    U6_undocumented_exam_code: 'U6 · Undocumented exam code',
  };
  function pretty(t) {
    if (t === null || t === undefined) return t;
    const s = String(t).trim();
    if (PRETTY[s]) return PRETTY[s];
    if (/^[a-z][a-z0-9_]*$/.test(s)) { const w = s.replace(/_/g, ' '); return w.charAt(0).toUpperCase() + w.slice(1); }
    const c = s.match(/^(\w+)~(\w+):(\w+)$/); // field conflicts
    if (c) return `${c[1]} vs ${c[2]} (${c[3]})`;
    return s;
  }
  const prettyList = (v) => String(v).split(';').map((x) => x.trim()).filter(Boolean).map(pretty).join(', ');

  // ---------------------------------------------------------------- facets (sidebar order)
  // tokens: value null -> MISSING, '' -> NONE, multi -> split on ';', else the value itself.
  const FACETS = [
    { key: 'region', label: 'Inferred anatomical region', col: 'inferred_regions', multi: true, group: 'main',
      none: 'No region assigned', modes: true, pretty: true },
    { key: 'focus', label: 'Imaging focus', col: 'inferred_imaging_focus', multi: true, group: 'main',
      none: 'No focus inferred', filter: true, limit: 8, pretty: true },
    { key: 'collection', label: 'Collection', col: 'collection_id', group: 'main', filter: true, limit: 8 },
    { key: 'object', label: 'Subject/object type', col: 'object_type', group: 'main', pretty: true },
    { key: 'status', label: 'Classification status', col: 'classification_status', group: 'main', pretty: true },
    { key: 'plane', label: 'Acquisition plane', col: 'acquisition_plane', group: 'main', pretty: true },
    { key: 'weighting', label: 'Weighting', col: 'weighting', group: 'main', pretty: true },
    { key: 'bpe', label: 'Original BodyPartExamined', col: 'BodyPartExamined', group: 'main',
      missing: 'Not recorded', filter: true, limit: 8 },
    { key: 'qc', label: 'Cohort and QC', col: '_qc', multi: true, group: 'main',
      tip: '70 series drawn in the cohort selection workflow. "No cohort QC record" does not mean accepted.' },
    { key: 'nreg', label: 'Number of inferred regions', col: 'n_inferred_regions', group: 'adv',
      labels: { 0: '0 (none)', 1: '1', 2: '2 (multi-region)' } },
    { key: 'mrbasis', label: 'Multi-region basis', col: 'multi_region_basis', group: 'adv', none: 'Not multi-region', pretty: true },
    { key: 'evidence', label: 'Evidence type', col: 'evidence_type', group: 'adv', pretty: true },
    { key: 'rule', label: 'Decision rule', col: 'decision_rule', group: 'adv', glossary: 'decision_rule' },
    { key: 'conflicts', label: 'Field conflicts', col: 'field_conflicts', multi: true, group: 'adv', none: 'No conflict recorded', pretty: true },
    { key: 'unresolved', label: 'Unresolved reason', col: 'unresolved_reason', group: 'adv', none: 'Not unresolved', pretty: true },
    { key: 'candidates', label: 'Candidate regions', col: 'candidate_regions', multi: true, group: 'adv', none: 'No candidates', pretty: true },
    { key: 'possible', label: 'Possible additional regions', col: 'possible_additional_regions', multi: true, group: 'adv', none: 'None', pretty: true },
    { key: 'cautions', label: 'Cautions', col: 'cautions', multi: true, group: 'adv', none: 'No caution', glossary: 'cautions' },
    { key: 'kind', label: 'Series kind', col: 'series_kind', multi: true, group: 'adv', none: 'Not flagged', pretty: true },
    { key: 'sequence', label: 'Sequence family', col: 'sequence_family', group: 'adv', pretty: true },
    { key: 'contrast', label: 'Contrast state', col: 'contrast_state', group: 'adv', pretty: true },
    { key: 'license', label: 'Licence', col: 'license_short_name', group: 'adv' },
  ];
  const FACET = Object.fromEntries(FACETS.map((f) => [f.key, f]));
  const CHART_KEYS = ['region', 'status', 'object', 'collection'];
  const QC_TOKENS = [
    ['locked', 'Locked cohort'], ['rejected_visual', 'Rejected at visual QC'],
    ['rejected_technical', 'Rejected at technical QC'], ['replacement', 'Replacement series'],
    ['reviewed', 'Visually screened'], ['any', 'Any cohort QC record'], ['none', 'No cohort QC record'],
  ];
  const QC_LABEL = Object.fromEntries(QC_TOKENS);
  const ROLE_LABEL = { locked: 'Locked cohort', rejected_visual: 'Rejected at visual QC', rejected_technical: 'Rejected at technical QC' };

  // ---------------------------------------------------------------- table columns
  const COLUMNS = [
    { key: 'collection', label: 'Collection', col: 'collection_id' },
    { key: 'series', label: 'Series', col: 'SeriesDescription', cls: 'desc' },
    { key: 'study', label: 'Study', title: 'StudyDescription', col: 'StudyDescription', cls: 'desc' },
    { key: 'bpe', label: 'BodyPart', title: 'BodyPartExamined (original DICOM)', col: 'BodyPartExamined' },
    { key: 'region', label: 'Region', title: 'Inferred anatomical region (metadata only)', col: 'inferred_regions' },
    { key: 'focus', label: 'Focus', title: 'Inferred imaging focus', col: 'inferred_imaging_focus' },
    { key: 'status', label: 'Status', col: 'classification_status' },
    { key: 'plane', label: 'Plane', col: 'acquisition_plane' },
    { key: 'weighting', label: 'Weighting', col: 'weighting' },
    { key: 'instances', label: 'Images', col: 'instanceCount', numeric: true, cls: 'num' },
    { key: 'qc', label: 'QC', title: 'Cohort and QC record (code)', col: '_qccode' },
    { key: 'open', label: 'Viewer', title: 'Open the series in the IDC viewer (new tab)', sortable: false },
  ];
  const COLUMN = Object.fromEntries(COLUMNS.map((c) => [c.key, c]));

  // ---------------------------------------------------------------- state
  const defaultState = () => ({ sel: {}, mode: { region: 'any' }, q: '', sort: null, page: 1, size: 50, series: null });
  let S = defaultState();
  let D = null;           // prepared data
  let R = null;           // last compute result
  let sorted = null;      // sorted row indices for the current result
  let sortedKey = '';
  const ui = {
    open: { region: true, focus: true, collection: true, object: true, status: true, plane: true, weighting: true, qc: true },
    expanded: {}, facetFilter: {}, allCollections: false,
  };
  const timings = {};

  // Share mode. 'hosted' copies a normal link; 'local' offers a portable view code instead.
  // Decided by how the page is deployed, not by naming hosts:
  //   framed   - shown inside another page (Claude Artifacts, any embedding): its own address is an internal frame URL
  //   embedded - the single-file edition (data inlined): a file, attachment or frame, never a stable dashboard URL
  //   file / local - opened from disk, or served from this computer by the launcher
  // Only the multi-file app/ edition, top-level, on a web host (e.g. GitHub Pages) hands out links.
  function shareContext() {
    let framed = false;
    try { framed = window.self !== window.top; } catch (e) { framed = true; }
    return { embedded: !!document.getElementById('embedded-data'), framed };
  }
  function shareReason(protocol, hostname, ctx = {}) {
    if (ctx.framed) return 'framed';
    if (ctx.embedded) return 'embedded';
    if (protocol !== 'http:' && protocol !== 'https:') return 'file';
    const h = String(hostname || '').toLowerCase();
    if (h === '' || h === 'localhost' || h === '[::1]' || h === '::1' || /^127(\.\d+){3}$/.test(h)) return 'local';
    return 'hosted';
  }
  const editionFor = (protocol, hostname, ctx) => (shareReason(protocol, hostname, ctx) === 'hosted' ? 'hosted' : 'local');
  const SHARE_CTX = shareContext();
  const SHARE_REASON = shareReason(location.protocol, location.hostname, SHARE_CTX);
  const EDITION = SHARE_REASON === 'hosted' ? 'hosted' : 'local';
  const WHERE = {
    framed: 'it is shown inside another page, such as Claude Artifacts',
    embedded: 'it is the single-file edition',
    file: 'it was opened from a file',
    local: 'it is served from this computer',
  };

  // ---------------------------------------------------------------- loading
  async function readBytes() {
    const emb = document.getElementById('embedded-data');
    if (emb) {
      const bin = atob(emb.textContent.trim());
      const u = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
      return u;
    }
    const res = await fetch('data/explorer_data.json.gz', { cache: 'no-cache' });
    if (!res.ok) throw new Error(`The dataset could not be loaded (HTTP ${res.status}).`);
    const total = Number(res.headers.get('Content-Length')) || 0;
    if (!res.body || !res.body.getReader) return new Uint8Array(await res.arrayBuffer());
    const reader = res.body.getReader();
    const parts = [];
    let got = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      parts.push(value);
      got += value.length;
      $('load-text').textContent = `Loading the dataset… ${(got / 1e6).toFixed(1)} MB` + (total ? ` of ${(total / 1e6).toFixed(1)} MB` : '');
      if (total) $('load-bar').style.width = `${Math.min(100, (100 * got) / total)}%`;
    }
    const out = new Uint8Array(got);
    let o = 0;
    for (const p of parts) { out.set(p, o); o += p.length; }
    return out;
  }

  async function decodeJson(u8) {
    if (u8[0] !== 0x1f || u8[1] !== 0x8b) return JSON.parse(new TextDecoder().decode(u8));
    if (typeof DecompressionStream === 'undefined') {
      throw new Error('This browser cannot decompress the dataset (no DecompressionStream). Use a current version of Chrome, Edge, Firefox or Safari.');
    }
    const stream = new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip'));
    return JSON.parse(await new Response(stream).text());
  }

  function codesArray(list, size) {
    if (size <= 256) return Uint8Array.from(list);
    if (size <= 65536) return Uint16Array.from(list);
    return Int32Array.from(list);
  }

  function prepare(p) {
    if (p.format !== 'idc-mri-anatomy-explorer-data/1') throw new Error(`Unexpected data format ${p.format}`);
    const n = p.n;
    const col = {};
    for (const [name, c] of Object.entries(p.columns)) {
      if (c.t === 's') col[name] = { values: c.v, str: true };
      else col[name] = { values: c.v, codes: codesArray(c.c, c.v.length) };
      if ((c.t === 's' ? c.v.length : c.c.length) !== n) throw new Error(`Column ${name} has the wrong length`);
    }
    const uid = col.SeriesInstanceUID.values;
    const rowOf = new Map();
    for (let i = 0; i < n; i++) rowOf.set(uid[i], i);
    if (rowOf.size !== n) throw new Error('SeriesInstanceUID is not unique');

    // QC records, keyed by row.
    const qcByRow = new Map();
    const rowOfCode = new Map();
    for (const q of p.qc) {
      const r = rowOf.get(q.series);
      if (r === undefined) throw new Error(`QC record ${q.code} does not match a series`);
      qcByRow.set(r, q);
      rowOfCode.set(q.code, r);
    }
    // Derived QC facet column and sortable code column.
    const combos = [];
    const comboIdx = new Map();
    const qcCodes = new Uint8Array(n);
    const qcCodeVals = [null];
    const qcCodeCodes = new Uint8Array(n);
    const keyOf = (q) => {
      if (!q) return 'none';
      const t = [q.role];
      if (q.replaces) t.push('replacement');
      if (q.visually_reviewed) t.push('reviewed');
      t.push('any');
      return t.join(';');
    };
    for (let i = 0; i < n; i++) {
      const q = qcByRow.get(i);
      const k = keyOf(q);
      if (!comboIdx.has(k)) { comboIdx.set(k, combos.length); combos.push(k); }
      qcCodes[i] = comboIdx.get(k);
      if (q) { qcCodeCodes[i] = qcCodeVals.length; qcCodeVals.push(q.code); }
    }
    col._qc = { values: combos, codes: qcCodes };
    // _qccode: one value per QC row (at most 71 values) so it fits a Uint8Array.
    col._qccode = { values: qcCodeVals, codes: qcCodeCodes };

    // Studies.
    const st = col.StudyInstanceUID;
    const studyRows = Array.from({ length: st.values.length }, () => []);
    for (let i = 0; i < n; i++) studyRows[st.codes[i]].push(i);

    D = { n, meta: p.meta, col, uid, rowOf, qcByRow, rowOfCode, studyRows, facets: {}, rank: {} };

    // Facet token tables.
    for (const f of FACETS) {
      const c = col[f.col];
      const tokIdx = new Map();
      const tokens = [];
      const codeTokens = c.values.map((v) => {
        let t;
        if (f.key === 'qc') t = v.split(';');
        else if (v === null) t = [MISSING];
        else if (v === '') t = [NONE];
        else if (f.multi) t = v.split(';').map((s) => s.trim()).filter(Boolean);
        else t = [String(v)];
        return t.map((x) => {
          if (!tokIdx.has(x)) { tokIdx.set(x, tokens.length); tokens.push(x); }
          return tokIdx.get(x);
        });
      });
      if (f.key === 'qc') {
        for (const [k] of QC_TOKENS) if (!tokIdx.has(k)) { tokIdx.set(k, tokens.length); tokens.push(k); }
      }
      D.facets[f.key] = { f, codes: c.codes, nCodes: c.values.length, tokens, tokIdx, codeTokens };
    }
  }

  // ---------------------------------------------------------------- labels
  function tokenLabel(f, t) {
    if (f.key === 'qc') return QC_LABEL[t] || t;
    if (t === NONE) return f.none || 'None';
    if (t === MISSING) return f.missing || 'Not recorded';
    if (f.labels && f.labels[t] !== undefined) return f.labels[t];
    return f.pretty ? pretty(t) : t;
  }
  // Tooltip that keeps the original recorded value whenever the label differs from it.
  function rawTitle(f, t, extra) {
    const parts = [];
    if (t !== NONE && t !== MISSING && f.key !== 'qc' && tokenLabel(f, t) !== t) parts.push(`Recorded value: ${t}`);
    if (extra) parts.push(extra);
    return parts.join('\n');
  }
  const val = (name, r) => D.col[name].values[D.col[name].codes[r]];

  // ---------------------------------------------------------------- compute
  function searchMask(q) {
    const needle = q.trim().toLowerCase();
    if (!needle) return null;
    const n = D.n;
    const out = new Uint8Array(n);
    const cols = ['collection_id', 'SeriesDescription', 'StudyDescription', 'BodyPartExamined', 'StudyInstanceUID'];
    const hit = cols.map((name) => {
      const c = D.col[name];
      return { codes: c.codes, m: Uint8Array.from(c.values, (v) => (v !== null && String(v).toLowerCase().includes(needle) ? 1 : 0)) };
    });
    const uid = D.uid;
    for (let i = 0; i < n; i++) {
      let ok = 0;
      for (let k = 0; k < hit.length; k++) if (hit[k].m[hit[k].codes[i]]) { ok = 1; break; }
      if (!ok && uid[i].includes(needle)) ok = 1;
      out[i] = ok;
    }
    for (const [r, q] of D.qcByRow) if (q.code.toLowerCase().includes(needle)) out[r] = 1;
    return out;
  }

  function passTable(fd, selected, mode) {
    const pass = new Uint8Array(fd.nCodes);
    const sel = new Uint8Array(fd.tokens.length);
    let nSel = 0;
    for (const t of selected) { const i = fd.tokIdx.get(t); if (i !== undefined) { sel[i] = 1; nSel++; } }
    for (let c = 0; c < fd.nCodes; c++) {
      const toks = fd.codeTokens[c];
      if (mode === 'all') {
        let m = 0;
        for (const t of toks) if (sel[t]) m++;
        pass[c] = nSel > 0 && m === nSel ? 1 : 0;
      } else {
        let ok = 0;
        for (const t of toks) if (sel[t]) { ok = 1; break; }
        pass[c] = ok;
      }
    }
    return pass;
  }

  function tokensFromCodes(fd, cc) {
    const tc = new Uint32Array(fd.tokens.length);
    for (let c = 0; c < fd.nCodes; c++) if (cc[c]) for (const t of fd.codeTokens[c]) tc[t] += cc[c];
    return tc;
  }

  function compute() {
    const t0 = performance.now();
    const n = D.n;
    const keys = FACETS.map((f) => f.key);
    const fds = keys.map((k) => D.facets[k]);
    const active = [];
    const pass = fds.map((fd, i) => {
      const sel = S.sel[fd.f.key];
      if (!sel || !sel.length) return null;
      active.push(i);
      return passTable(fd, sel, fd.f.modes ? S.mode[fd.f.key] || 'any' : 'any');
    });
    const sm = searchMask(S.q);
    // codeCounts: sidebar semantics (rows passing every filter except the facet's own).
    const codeCounts = fds.map((fd) => new Uint32Array(fd.nCodes));
    const base = new Uint32Array(fds.length);
    // chartCodes: chart semantics (rows passing every filter).
    const chartF = CHART_KEYS.map((k) => keys.indexOf(k));
    const chartCodes = chartF.map((f) => new Uint32Array(fds[f].nCodes));
    const chartSrc = chartF.map((f) => fds[f].codes);
    const nC = chartF.length;
    const result = [];
    const fCodes = fds.map((fd) => fd.codes);
    const aCodes = active.map((i) => fCodes[i]);
    const aPass = active.map((i) => pass[i]);
    const nA = active.length;
    const nF = fds.length;
    for (let r = 0; r < n; r++) {
      if (sm && !sm[r]) continue;
      let fails = 0;
      let failAt = -1;
      for (let a = 0; a < nA; a++) {
        if (!aPass[a][aCodes[a][r]]) { fails++; failAt = a; if (fails > 1) break; }
      }
      if (fails === 0) {
        result.push(r);
        for (let f = 0; f < nF; f++) codeCounts[f][fCodes[f][r]]++;
        for (let c = 0; c < nC; c++) chartCodes[c][chartSrc[c][r]]++;
      } else if (fails === 1) {
        const f = active[failAt];
        codeCounts[f][fCodes[f][r]]++;
        base[f]++;
      }
    }
    const tokenCounts = {};
    fds.forEach((fd, f) => {
      base[f] += result.length;
      tokenCounts[fd.f.key] = { counts: tokensFromCodes(fd, codeCounts[f]), base: base[f] };
    });
    const chart = {};
    CHART_KEYS.forEach((k, c) => { chart[k] = { counts: tokensFromCodes(D.facets[k], chartCodes[c]), base: result.length }; });
    // Summary.
    const st = D.col.StudyInstanceUID.codes;
    const co = D.col.collection_id.codes;
    const status = D.col.classification_status;
    const unresolvedCode = status.values.indexOf('unresolved');
    const nr = D.col.n_inferred_regions;
    const nrVal = nr.values.map((v) => Number(v));
    const seenS = new Uint8Array(D.col.StudyInstanceUID.values.length);
    const seenC = new Uint8Array(D.col.collection_id.values.length);
    let studies = 0, collections = 0, unresolved = 0, multi = 0, assignments = 0, noRegion = 0;
    for (const r of result) {
      if (!seenS[st[r]]) { seenS[st[r]] = 1; studies++; }
      if (!seenC[co[r]]) { seenC[co[r]] = 1; collections++; }
      if (status.codes[r] === unresolvedCode) unresolved++;
      const k = nrVal[nr.codes[r]];
      assignments += k;
      if (k === 2) multi++;
      if (k === 0) noRegion++;
    }
    R = { result, tokenCounts, chart, summary: { series: result.length, studies, collections, unresolved, multi, assignments, noRegion } };
    timings.compute = performance.now() - t0;
    sorted = null;
    return R;
  }

  function rankFor(colKey) {
    if (D.rank[colKey]) return D.rank[colKey];
    const c = D.col[colKey];
    const idx = c.values.map((_, i) => i);
    const numeric = COLUMNS.some((x) => x.col === colKey && x.numeric);
    idx.sort((a, b) => {
      const va = c.values[a], vb = c.values[b];
      if (va === null && vb === null) return 0;
      if (va === null) return 1;
      if (vb === null) return -1;
      if (numeric) return Number(va) - Number(vb);
      return va < vb ? -1 : va > vb ? 1 : 0;
    });
    const rank = new Int32Array(c.values.length);
    idx.forEach((code, i) => { rank[code] = i; });
    // nulls sort last in both directions
    const nullCode = c.values.indexOf(null);
    D.rank[colKey] = { rank, nullCode };
    return D.rank[colKey];
  }

  function sortedRows() {
    const key = S.sort ? `${S.sort.key}:${S.sort.dir}` : '';
    if (sorted && sortedKey === key) return sorted;
    const t0 = performance.now();
    if (!S.sort) sorted = R.result;
    else {
      const colKey = COLUMN[S.sort.key].col;
      const { rank, nullCode } = rankFor(colKey);
      const codes = D.col[colKey].codes;
      const dir = S.sort.dir === 'desc' ? -1 : 1;
      sorted = R.result.slice().sort((a, b) => {
        const ca = codes[a], cb = codes[b];
        if (ca === cb) return a - b;
        if (ca === nullCode) return 1;
        if (cb === nullCode) return -1;
        return (rank[ca] - rank[cb]) * dir || a - b;
      });
    }
    sortedKey = key;
    timings.sort = performance.now() - t0;
    return sorted;
  }

  // ---------------------------------------------------------------- render: population selector
  function populationMode() {
    const sel = S.sel.object || [];
    if (!sel.length) return 'all';
    if (sel.length === 1 && sel[0] === 'human') return 'human';
    return 'custom';
  }

  function renderPopulation() {
    const mode = populationMode();
    const tc = R.tokenCounts.object; // other filters only, like the sidebar
    const hi = D.facets.object.tokIdx.get('human');
    const opt = (key, label, n) => `<button type="button" class="seg" data-pop="${key}" aria-pressed="${mode === key}"><span>${esc(label)}</span><span class="seg-n">${fmt(n)}</span></button>`;
    let custom = '';
    if (mode === 'custom') {
      const labels = S.sel.object.map((t) => tokenLabel(FACET.object, t)).join(', ');
      custom = `<span class="seg custom" aria-current="true" title="Set in the Subject/object type filter"><span>Custom: ${esc(labels)}</span><span class="seg-n">${fmt(R.summary.series)}</span></span>`;
    }
    $('population').innerHTML = `<span class="pop-label" id="pop-label">Population</span><div class="segs" role="group" aria-labelledby="pop-label">${opt('all', 'All MRI series', tc.base)}${opt('human', 'Human only', hi === undefined ? 0 : tc.counts[hi])}${custom}</div>`;
  }

  // ---------------------------------------------------------------- render: facets
  function renderFacets() {
    const main = [], adv = [];
    for (const f of FACETS) (f.group === 'adv' ? adv : main).push(facetHtml(f));
    $('facets-main').innerHTML = main.join('');
    $('facets-adv').innerHTML = adv.join('');
    const nAdv = FACETS.filter((f) => f.group === 'adv' && (S.sel[f.key] || []).length).length;
    $('advanced').querySelector('summary').textContent = nAdv ? `Advanced classification evidence (${nAdv} active)` : 'Advanced classification evidence';
    if (nAdv) $('advanced').open = true;
  }

  function facetHtml(f) {
    const fd = D.facets[f.key];
    const tc = R.tokenCounts[f.key];
    const sel = new Set(S.sel[f.key] || []);
    const open = ui.open[f.key] || sel.size > 0;
    let items = fd.tokens.map((t, i) => ({ t, i, n: tc.counts[i], label: tokenLabel(f, t) }));
    if (f.key === 'qc') items.sort((a, b) => QC_TOKENS.findIndex((x) => x[0] === a.t) - QC_TOKENS.findIndex((x) => x[0] === b.t));
    else items.sort((a, b) => b.n - a.n || (a.label < b.label ? -1 : 1));
    items = items.filter((x) => x.n > 0 || sel.has(x.t) || f.key === 'qc');
    const ff = (ui.facetFilter[f.key] || '').toLowerCase();
    let shown = ff ? items.filter((x) => x.label.toLowerCase().includes(ff) || x.t.toLowerCase().includes(ff) || sel.has(x.t)) : items;
    const more = f.limit && !ui.expanded[f.key] && !ff && shown.length > f.limit;
    if (more) shown = shown.filter((x, i) => i < f.limit || sel.has(x.t));
    const gl = f.glossary ? (D.meta.glossary[f.glossary] || {}) : {};
    const opts = shown.map((x) => {
      const id = `f-${f.key}-${x.i}`;
      const tip = rawTitle(f, x.t, gl[x.t]);
      return `<label class="opt${x.n ? '' : ' zero'}" for="${id}"${tip ? ` title="${esc(tip)}"` : ''}><input type="checkbox" id="${id}" data-facet="${f.key}" data-token="${esc(x.t)}"${sel.has(x.t) ? ' checked' : ''}><span class="lab">${esc(x.label)}</span><span class="cnt">${fmt(x.n)}</span></label>`;
    }).join('');
    const mode = f.modes && sel.size > 1
      ? `<div class="facet-mode" role="radiogroup" aria-label="Match mode"><label><input type="radio" name="mode-${f.key}" data-mode="${f.key}" value="any"${S.mode[f.key] !== 'all' ? ' checked' : ''}> any selected</label><label><input type="radio" name="mode-${f.key}" data-mode="${f.key}" value="all"${S.mode[f.key] === 'all' ? ' checked' : ''}> all selected</label></div>`
      : '';
    const filterBox = f.filter && items.length > (f.limit || 0)
      ? `<input type="search" class="facet-filter" data-facet-filter="${f.key}" placeholder="Find a value" aria-label="Find a ${esc(f.label)} value" value="${esc(ui.facetFilter[f.key] || '')}">`
      : '';
    const moreBtn = f.limit && !ff && items.length > f.limit
      ? `<button type="button" class="linkish facet-more" data-more="${f.key}">${ui.expanded[f.key] ? 'Show fewer' : `Show all ${items.length}`}</button>`
      : '';
    const clear = sel.size ? `<button type="button" class="linkish facet-clear" data-clear="${f.key}" aria-label="Clear ${esc(f.label)} filter">Clear</button>` : '';
    const tip = f.tip ? `<span class="info" title="${esc(f.tip)}" aria-hidden="true">i</span>` : '';
    const tipText = f.tip ? `<p class="vh">${esc(f.tip)}</p>` : '';
    return `<section class="facet" data-key="${f.key}"><div class="facet-top"><button type="button" class="facet-head" data-toggle="${f.key}" aria-expanded="${open}"><span class="fl">${esc(f.label)}${tip}</span><span>${sel.size ? `<span class="n-sel">${sel.size}</span> ` : ''}<span class="chev" aria-hidden="true">${open ? '−' : '+'}</span></span></button>${clear}</div><div class="facet-body"${open ? '' : ' hidden'}>${tipText}${mode}${filterBox}${opts || '<p class="facet-help">No values</p>'}${moreBtn}</div></section>`;
  }

  // ---------------------------------------------------------------- render: summary, chips, charts
  function renderSummary() {
    const s = R.summary;
    const tot = D.totals;
    const stat = (k, v, of, note) => `<div class="stat"><div class="v">${fmt(v)}</div><div class="k">${esc(k)}</div><div class="of">${esc(of)}${note ? ` · ${esc(note)}` : ''}</div></div>`;
    $('summary').innerHTML = [
      stat('Series', s.series, `of ${fmt(tot.series)}`, pctTxt(s.series, tot.series)),
      stat('Studies', s.studies, `of ${fmt(tot.studies)}`),
      stat('Collections', s.collections, `of ${fmt(tot.collections)}`),
      stat('Unresolved', s.unresolved, `${pctTxt(s.unresolved, s.series)} of filtered`),
      stat('Multi-region', s.multi, `${pctTxt(s.multi, s.series)} of filtered`),
      stat('Region assignments', s.assignments, `${fmt(s.noRegion)} series with none`),
    ].join('');
    $('result-count').textContent = `${fmt(s.series)} series match`;
  }

  function renderChips() {
    const chips = [];
    for (const f of FACETS) {
      for (const t of S.sel[f.key] || []) {
        const tip = rawTitle(f, t);
        chips.push(`<span class="chip"${tip ? ` title="${esc(tip)}"` : ''}><span><b>${esc(f.label)}:</b> ${esc(tokenLabel(f, t))}</span><button type="button" class="x" data-unsel="${f.key}" data-token="${esc(t)}" aria-label="Remove ${esc(f.label)} ${esc(tokenLabel(f, t))}">×</button></span>`);
      }
      if (f.modes && (S.sel[f.key] || []).length > 1) {
        chips.push(`<span class="chip"><span><b>${esc(f.label)}:</b> match ${S.mode[f.key] === 'all' ? 'all' : 'any'}</span></span>`);
      }
    }
    if (S.q.trim()) chips.push(`<span class="chip"><span><b>Search:</b> “${esc(S.q.trim())}”</span><button type="button" class="x" data-unsearch aria-label="Clear search">×</button></span>`);
    if (chips.length) chips.push('<button type="button" class="linkish clear" data-reset>Reset all</button>');
    $('chips').innerHTML = chips.join('');
  }

  // Chart bars: counts among the series that pass ALL active filters (R.chart).
  function chartItems(fKey) {
    const fd = D.facets[fKey];
    const c = R.chart[fKey].counts;
    const sel = new Set(S.sel[fKey] || []);
    return fd.tokens.map((t, i) => ({ t, n: c[i] }))
      .filter((x) => x.n > 0 || sel.has(x.t))
      .sort((a, b) => b.n - a.n || (a.t < b.t ? -1 : 1));
  }

  function barsHtml(fKey, items, denom) {
    const f = FACET[fKey];
    const sel = new Set(S.sel[fKey] || []);
    const max = Math.max(1, ...items.map((x) => x.n));
    return items.map((x) => {
      const w = (100 * x.n) / max;
      const label = tokenLabel(f, x.t);
      const none = x.t === NONE || x.t === MISSING;
      const on = sel.has(x.t);
      const overlap = sel.size > 0 && !on && x.n > 0; // only possible for multi-valued facets (second region)
      const what = overlap ? `${fmt(x.n)} of the ${fmt(denom)} filtered series are also assigned ${label}` : `${label}: ${fmt(x.n)} of ${fmt(denom)} filtered series`;
      const tip = [what, rawTitle(f, x.t), on ? 'Click to remove from the filter' : 'Click to add to the filter'].filter(Boolean).join('\n');
      return `<button type="button" class="bar${none ? ' none' : ''}${overlap ? ' overlap' : ''}" data-facet-toggle="${fKey}" data-token="${esc(x.t)}" aria-pressed="${on}" title="${esc(tip)}"><span class="bl">${esc(label)}</span><span class="bt"><span class="bf" style="width:${w.toFixed(2)}%"></span></span><span class="bv"><b>${fmt(x.n)}</b> ${pctTxt(x.n, denom)}</span></button>`;
    }).join('');
  }

  function chartClear(fKey) {
    return (S.sel[fKey] || []).length ? ` <button type="button" class="linkish" data-clear="${fKey}">Clear ${esc(FACET[fKey].label.toLowerCase())} filter</button>` : '';
  }

  function renderCharts() {
    const N = R.summary.series;
    const empty = N === 0;
    const emptyMsg = '<p class="chart-empty">No series match the current filters.</p>';
    const denomTxt = `of ${fmt(N)} filtered series`;

    // Region: a two-region series appears in two bars, so bars can add up to more than N.
    const regItems = chartItems('region');
    const regOverlap = (S.sel.region || []).length > 0 && regItems.some((x) => !(S.sel.region || []).includes(x.t) && x.n > 0);
    let regNote = '';
    if (!empty && R.summary.multi) {
      regNote = ` ${fmt(R.summary.multi)} have two regions and appear in two bars${regOverlap ? '; unselected bars show their second region' : ''}.`;
    }
    $('denom-region').innerHTML = empty ? '' : `Share ${esc(denomTxt)}.${esc(regNote)}${chartClear('region')}`;
    $('bars-region').innerHTML = empty ? emptyMsg : barsHtml('region', regItems, N);

    const stItems = chartItems('status');
    $('denom-status').innerHTML = empty ? '' : `Share ${esc(denomTxt)}.${chartClear('status')}`;
    $('bars-status').innerHTML = empty ? emptyMsg : barsHtml('status', stItems, N);

    const obItems = chartItems('object');
    $('denom-object').innerHTML = empty ? '' : `Share ${esc(denomTxt)}.${chartClear('object')}`;
    $('bars-object').innerHTML = empty ? '' : barsHtml('object', obItems, N);

    let coItems = chartItems('collection');
    const nAll = coItems.length;
    if (!ui.allCollections) coItems = coItems.filter((x, i) => i < 8 || (S.sel.collection || []).includes(x.t));
    $('denom-collection').innerHTML = empty ? '' : `Share ${esc(denomTxt)}; ${fmt(nAll)} collection${nAll === 1 ? '' : 's'}.${chartClear('collection')}`;
    const bc = $('bars-collection');
    bc.classList.toggle('scroll', ui.allCollections);
    bc.innerHTML = empty ? emptyMsg : barsHtml('collection', coItems, N);
    const tg = $('toggle-collections');
    tg.hidden = empty || nAll <= 8;
    tg.textContent = ui.allCollections ? 'Show the 8 largest' : `Show all ${nAll} collections`;
  }

  // ---------------------------------------------------------------- render: table and pager
  function cellText(v, cls) {
    if (v === null || v === undefined) return '<span class="miss" title="Not recorded">—</span>';
    if (v === '') return '<span class="miss" title="None">—</span>';
    return `<span${cls ? ` class="${cls}"` : ''}>${esc(v)}</span>`;
  }
  // Collection IDs: allow line breaks after underscores (escaped text, then <wbr>).
  const cellColl = (v) => (v ? `<span>${esc(v).replace(/_/g, '_<wbr>')}</span>` : cellText(v));
  // Readable label with the recorded value kept in the tooltip.
  function cellPretty(v, cls) {
    if (v === null || v === undefined || v === '') return cellText(v);
    const p = prettyList(v);
    return `<span${cls ? ` class="${cls}"` : ''}${p !== v ? ` title="Recorded value: ${esc(v)}"` : ''}>${esc(p)}</span>`;
  }

  function viewerUrl(r) {
    const st = val('StudyInstanceUID', r);
    const se = D.uid[r];
    if (!UID_RE.test(st) || !UID_RE.test(se)) return null;
    return `https://viewer.imaging.datacommons.cancer.gov/v3/viewer/?StudyInstanceUIDs=${encodeURIComponent(st)}&initialSeriesInstanceUID=${encodeURIComponent(se)}`;
  }

  function qcBadge(r) {
    const q = D.qcByRow.get(r);
    if (!q) return '<span class="miss" title="No cohort QC record">—</span>';
    const cls = q.role === 'locked' ? 'ok' : 'rej';
    return `<span class="badge ${cls}" title="${esc(ROLE_LABEL[q.role])}">${esc(q.code)}</span>`;
  }

  function renderTable() {
    const t0 = performance.now();
    const rows = sortedRows();
    const pages = Math.max(1, Math.ceil(rows.length / S.size));
    if (S.page > pages) S.page = pages;
    if (S.page < 1) S.page = 1;
    const start = (S.page - 1) * S.size;
    const slice = rows.slice(start, start + S.size);
    const head = COLUMNS.map((c) => {
      const ttl = c.title ? ` title="${esc(c.title)}"` : '';
      if (c.sortable === false) return `<th scope="col"${ttl}>${esc(c.label)}</th>`;
      const on = S.sort && S.sort.key === c.key;
      const dir = on ? S.sort.dir : '';
      const aria = on ? (dir === 'asc' ? 'ascending' : 'descending') : 'none';
      return `<th scope="col" aria-sort="${aria}"${c.numeric ? ' class="num"' : ''}${ttl}><button type="button" data-sort="${c.key}">${esc(c.label)}<span class="dir" aria-hidden="true">${on ? (dir === 'asc' ? '▲' : '▼') : '↕'}</span></button></th>`;
    }).join('');
    $('table').tHead.innerHTML = `<tr>${head}</tr>`;
    const body = slice.map((r) => {
      const sn = val('SeriesNumber', r);
      const status = val('classification_status', r);
      const url = viewerUrl(r);
      const sel = S.series === D.uid[r] ? ' class="sel"' : '';
      return `<tr data-row="${r}" tabindex="0"${sel}>` +
        `<td class="wide coll" data-l="Collection">${cellColl(val('collection_id', r))}</td>` +
        `<td class="desc wide" data-l="Series description"><span class="sn">${sn === null ? '#?' : `#${esc(sn)}`}</span>${cellText(val('SeriesDescription', r))}</td>` +
        `<td class="desc wide" data-l="Study description">${cellText(val('StudyDescription', r))}</td>` +
        `<td data-l="BodyPartExamined">${cellText(val('BodyPartExamined', r))}</td>` +
        `<td data-l="Region">${cellPretty(val('inferred_regions', r))}</td>` +
        `<td data-l="Focus">${cellPretty(val('inferred_imaging_focus', r))}</td>` +
        `<td data-l="Status">${cellPretty(status, `st-${status}`)}</td>` +
        `<td data-l="Plane">${cellPretty(val('acquisition_plane', r))}</td>` +
        `<td data-l="Weighting">${cellPretty(val('weighting', r))}</td>` +
        `<td class="num" data-l="Images">${cellText(val('instanceCount', r))}</td>` +
        `<td data-l="QC">${qcBadge(r)}</td>` +
        `<td class="wide">${url ? `<a class="open" href="${esc(url)}" target="_blank" rel="noopener noreferrer" data-open-viewer title="Open in the IDC viewer (new tab)" aria-label="Open series ${esc(sn === null ? '' : sn)} in the IDC viewer (new tab)">Open ↗</a>` : '<span class="miss">invalid UID</span>'}</td>` +
        '</tr>';
    }).join('');
    $('table').tBodies[0].innerHTML = body || `<tr><td colspan="${COLUMNS.length}" class="empty">No series match these filters. <button type="button" class="linkish" data-reset>Reset all filters</button></td></tr>`;

    const from = rows.length ? start + 1 : 0;
    const to = Math.min(rows.length, start + S.size);
    const pb = [];
    const pageBtn = (p, label = String(p)) => `<button type="button" data-page="${p}"${p === S.page ? ' aria-current="page"' : ''}>${label}</button>`;
    pb.push(`<button type="button" data-page="${S.page - 1}"${S.page <= 1 ? ' disabled' : ''} aria-label="Previous page">‹ Prev</button>`);
    const win = new Set([1, pages, S.page - 2, S.page - 1, S.page, S.page + 1, S.page + 2].filter((p) => p >= 1 && p <= pages));
    let last = 0;
    for (const p of [...win].sort((a, b) => a - b)) {
      if (p - last > 1) pb.push('<span aria-hidden="true">…</span>');
      pb.push(pageBtn(p));
      last = p;
    }
    pb.push(`<button type="button" data-page="${S.page + 1}"${S.page >= pages ? ' disabled' : ''} aria-label="Next page">Next ›</button>`);
    const sizes = PAGE_SIZES.map((n) => `<option value="${n}"${n === S.size ? ' selected' : ''}>${n} per page</option>`).join('');
    $('pager').innerHTML = `<span class="result-count">Showing ${fmt(from)}–${fmt(to)} of ${fmt(rows.length)}</span><span class="pages">${pb.join('')}</span><label><span class="vh">Rows per page</span><select id="page-size">${sizes}</select></label>`;
    timings.table = performance.now() - t0;
  }

  // ---------------------------------------------------------------- render: detail
  function kv(rows, cls = '') {
    return `<dl class="kv${cls ? ` ${cls}` : ''}">${rows.filter(Boolean).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>`;
  }
  const txt = (v, noneText = 'None') => {
    if (v === null || v === undefined) return '<span class="miss">Not recorded</span>';
    if (v === '') return `<span class="miss">${esc(noneText)}</span>`;
    return esc(v);
  };
  // Readable label followed by the recorded value when they differ.
  const pv = (v, noneText = 'None') => {
    if (v === null || v === undefined || v === '') return txt(v, noneText);
    const p = prettyList(v);
    return p === v ? esc(v) : `${esc(p)} <code class="raw" title="Recorded value">${esc(v)}</code>`;
  };
  const uidRow = (label, v) => `<div class="uidrow"><span class="uid">${esc(v)}</span><button type="button" data-copy="${esc(v)}" aria-label="Copy ${esc(label)}">Copy</button></div>`;
  const codeLink = (code) => {
    const r = D.rowOfCode.get(code);
    return r === undefined ? esc(code) : `<button type="button" class="linkish" data-open-row="${r}">${esc(code)}</button>`;
  };

  function qcHeadBadge(r) {
    const q = D.qcByRow.get(r);
    if (!q) return '';
    const cls = q.role === 'locked' ? 'ok' : 'rej';
    return ` · <button type="button" class="badge ${cls} jump" data-jump="d-qc" title="Go to the cohort and QC record">${esc(q.code)} · ${esc(ROLE_LABEL[q.role] || q.role)}</button>`;
  }

  function qcSection(r) {
    const q = D.qcByRow.get(r);
    if (!q) {
      return `<section class="d-sec noqc" id="d-qc" aria-label="Cohort and QC"><h3>Cohort and QC</h3><p>${esc(NO_QC_TEXT)} The absence of a record does not mean acceptance.</p></section>`;
    }
    const out = [];
    // 1. Primary outcome: the researcher decision and reason; for a technical rejection, the technical failure.
    if (q.visually_reviewed) {
      const dec = q.vqc_researcher_decision;
      out.push(`<div class="decision ${dec === 'accept' ? 'ok' : dec === 'reject' ? 'rej' : ''}">` +
        `<div class="dl">Researcher decision (visual QC)</div>` +
        `<div class="dv">${dec ? esc(pretty(dec)) : '<span class="miss">Not recorded</span>'}</div>` +
        `<div class="dr"><span class="dk">Recorded reason</span> ${txt(q.vqc_researcher_reason)}</div>` +
        `<div class="dm">${txt(q.vqc_reviewer)}, ${txt(q.vqc_review_date)}</div></div>`);
    } else if (q.role === 'rejected_technical') {
      out.push('<div class="decision rej">' +
        '<div class="dl">Technical QC</div>' +
        `<div class="dv">${esc(pretty(q.technical_qc || 'not recorded'))}</div>` +
        `<div class="dr"><span class="dk">Recorded failure</span> ${txt(q.technical_qc_failures || q.rejection_reason)}</div>` +
        `<div class="dm">Rejected at technical QC${q.rejection_round ? `, round ${esc(q.rejection_round)}` : ''}</div></div>`);
    }
    // 2. Anatomy by source, kept apart; no label is derived from the free-text reason.
    const inferred = val('inferred_regions', r);
    const cmp = [
      ['Intended region', q.intended_region_source || 'cohort sampling slot', q.intended_region ? pv(q.intended_region) : '<span class="miss">Not recorded</span>'],
      ['Classifier inference', 'metadata only', pv(inferred, 'No region assigned')],
      ['AI-screened observed region', 'montage screening', q.visually_reviewed ? pv(q.vqc_observed_region) : '<span class="miss">No visual QC is recorded for this series</span>'],
    ];
    out.push(`<table class="cmp"><caption>Anatomy by source</caption><tbody>${cmp.map(([k, s, v]) => `<tr><th scope="row">${esc(k)}<span>${esc(s)}</span></th><td>${v}</td></tr>`).join('')}</tbody></table>`);
    out.push(q.visually_reviewed
      ? '<p class="d-note">The researcher finding is the recorded reason above, quoted as written; no region label is derived from it. Screening is AI-assisted with researcher review, not expert anatomical validation.</p>'
      : '<p class="d-note">No visual QC is recorded for this series; its anatomy was not screened in the cohort selection workflow.</p>');
    // 3. Replacement history.
    const rep = [
      q.replaced_by ? ['Replaced by', `${codeLink(q.replaced_by)} <span class="miss">(${esc(q.replacement_kind || '')}${q.rejection_round ? `, round ${esc(q.rejection_round)}` : ''})</span>`] : null,
      q.replaces ? ['Replaces', `${codeLink(q.replaces)} <span class="miss">(${esc(q.replacement_kind || '')}, round ${esc(q.replacement_round)})</span>`] : null,
      q.replaces && q.replacement_reason ? ['Reason for replacement', esc(q.replacement_reason)] : null,
    ].filter(Boolean);
    if (rep.length) out.push(`<h4>Replacement</h4>${kv(rep)}`);
    // 4. Secondary: technical details, AI screening category and selection provenance.
    const more = [
      ['Technical QC', q.technical_qc ? `${esc(pretty(q.technical_qc))}${q.technical_qc_rounds ? ` <span class="miss">(${esc(q.technical_qc_rounds)})</span>` : ''}` : '<span class="miss">Not recorded</span>'],
      q.technical_qc_failures && q.visually_reviewed ? ['Technical QC failure', esc(q.technical_qc_failures)] : null,
      q.visually_reviewed ? ['AI screening category', q.vqc_screening_category ? pv(q.vqc_screening_category) : '<span class="miss">Not recorded (replacement round 2 batch)</span>'] : null,
      q.visually_reviewed ? ['Screening batch', txt(q.vqc_batch)] : null,
      q.vqc_basis ? ['Review basis', esc(q.vqc_basis)] : null,
      q.vqc_decision_recorded_utc ? ['Decision recorded (UTC)', esc(q.vqc_decision_recorded_utc)] : null,
      ['Selected in', txt(q.selected_in)],
      q.sampling_row ? ['Sampling slot', esc(q.sampling_row)] : null,
      q.pair_code ? ['Pair', esc(q.pair_code)] : null,
      q.lock_technical_qc || q.lock_visual_qc ? ['Lock record', `technical QC ${txt(q.lock_technical_qc)}, visual QC ${txt(q.lock_visual_qc)}`] : null,
      q.rejection_reason ? ['Rejection record', `${esc(q.rejection_stage)}, round ${esc(q.rejection_round)}: ${esc(q.rejection_reason)}`] : null,
      q.lock_status ? ['Lock status', esc(q.lock_status)] : null,
    ];
    out.push(`<details class="qc-more"><summary>Technical, screening and selection details</summary>${kv(more)}</details>`);
    // The role badge is shown once, in the sticky panel header; the section heading names the code only.
    return `<section class="d-sec qc" id="d-qc" aria-label="Cohort and QC"><h3>Cohort and QC <span class="h-sub">${esc(q.code)}</span></h3>${out.join('')}</section>`;
  }

  function siblingsSection(r) {
    const sc = D.col.StudyInstanceUID.codes[r];
    const rows = D.studyRows[sc];
    const body = rows.map((i) => {
      const cur = i === r;
      const sn = val('SeriesNumber', i);
      const desc = val('SeriesDescription', i);
      const label = `${sn === null ? '#?' : `#${sn}`} ${desc === null ? '(no description)' : desc}`;
      const q = D.qcByRow.get(i);
      const reg = val('inferred_regions', i);
      return `<tr${cur ? ' class="cur"' : ''}><td>${cur ? esc(label) : `<button type="button" data-open-row="${i}">${esc(label)}</button>`}</td><td>${reg ? esc(prettyList(reg)) : '<span class="miss">no region</span>'}</td><td>${esc(pretty(val('acquisition_plane', i)) ?? '—')} / ${esc(pretty(val('weighting', i)) ?? '—')}</td><td class="num">${txt(val('instanceCount', i))}</td><td>${q ? esc(q.code) : ''}</td></tr>`;
    }).join('');
    return `<section class="d-sec"><h3>MR series in this study (${fmt(rows.length)})</h3><div class="table-wrap"><table class="sib"><tbody>${body}</tbody></table></div><p class="d-note">Each series is classified separately; series of one study can differ in region and focus.</p></section>`;
  }

  // The selected series is independent of the filters (study and replacement links, restored
  // views); say so when it is not in the current result. Selection never changes the counts.
  const OUTSIDE_TITLE = 'Outside current filters';
  const OUTSIDE_TEXT = 'This series does not match the active filters and is excluded from the displayed result counts.';
  function inResult(r) {
    const a = R.result;
    let lo = 0, hi = a.length - 1;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (a[m] === r) return true; if (a[m] < r) lo = m + 1; else hi = m - 1; }
    return false;
  }
  function renderOutside() {
    const el = $('d-outside');
    if (!el || !S.series || !D.rowOf.has(S.series)) return;
    el.hidden = inResult(D.rowOf.get(S.series));
  }

  function renderDetail() {
    const panel = $('detail');
    if (!S.series || !D.rowOf.has(S.series)) { panel.hidden = true; panel.innerHTML = ''; return; }
    const r = D.rowOf.get(S.series);
    const g = D.meta.glossary;
    const rule = val('decision_rule', r);
    const url = viewerUrl(r);
    const sn = val('SeriesNumber', r);
    const doi = val('source_DOI', r);
    const ev = val('evidence_type', r);
    const cautions = val('cautions', r);
    const cautionHtml = cautions ? cautions.split(';').map((c) => c.trim()).filter(Boolean)
      .map((c) => `${esc(c)}${g.cautions[c] ? `<span class="rule-help">${esc(g.cautions[c])}</span>` : ''}`).join('') : txt(cautions, 'None');
    const flags = [val('flag_weak_constant_tag', r) === 'yes' ? 'weak constant tag' : null,
      val('flag_qin_sarcoma_anatomy_unverified', r) === 'yes' ? 'qin_sarcoma anatomy unverified' : null].filter(Boolean);
    const desc = val('SeriesDescription', r);
    panel.innerHTML =
      `<div class="d-head"><div class="row"><div><h2>${desc === null ? '<span class="miss">No series description</span>' : esc(desc)}</h2>` +
      `<div class="meta">${esc(val('collection_id', r))} · Series ${sn === null ? 'number not recorded' : esc(sn)} · ${txt(val('instanceCount', r))} images${qcHeadBadge(r)}</div></div>` +
      '<button type="button" id="detail-close" aria-label="Close details">Close</button></div>' +
      `<div class="outside" id="d-outside" role="status" hidden><strong>${esc(OUTSIDE_TITLE)}</strong><span>${esc(OUTSIDE_TEXT)}</span></div>` +
      `<div class="d-actions">${url ? `<a class="btn" href="${esc(url)}" target="_blank" rel="noopener noreferrer" data-open-viewer>Open in IDC viewer ↗</a><button type="button" data-copy-viewer>Copy viewer link</button>` : ''}<button type="button" data-open-share>Share this series</button></div></div>` +
      `<section class="d-sec"><h3>Identifiers</h3>${kv([
        ['SeriesInstanceUID', uidRow('SeriesInstanceUID', D.uid[r])],
        ['StudyInstanceUID', uidRow('StudyInstanceUID', val('StudyInstanceUID', r))],
        ['Collection', esc(val('collection_id', r))],
        ['Licence', txt(val('license_short_name', r))],
        ['Source DOI', doi ? `<a href="https://doi.org/${esc(encodeURI(doi))}" target="_blank" rel="noopener noreferrer">${esc(doi)}</a>` : txt(doi)],
        ['IDC release', `first in v${txt(val('series_init_idc_version', r))}, last revised in v${txt(val('series_revised_idc_version', r))}`],
      ])}</section>` +
      `<section class="d-sec"><h3>Original DICOM metadata</h3>${kv([
        ['BodyPartExamined', txt(val('BodyPartExamined', r))],
        ['StudyDescription', txt(val('StudyDescription', r))],
        ['SeriesDescription', txt(desc)],
        ['Collection target', txt(val('clinical_target_collection', r))],
        ['Collection cancer types', txt(val('cancer_types_collection', r))],
      ])}</section>` +
      `<section class="d-sec"><h3>Inferred anatomy <span class="h-sub">classifier ${esc(val('classification_version', r))}, metadata only</span></h3>${kv([
        ['Status', `<strong>${pv(val('classification_status', r))}</strong>`],
        ['Inferred regions', `${pv(val('inferred_regions', r), 'None assigned')} <span class="miss">(${txt(val('n_inferred_regions', r))})</span>`],
        ['Imaging focus', pv(val('inferred_imaging_focus', r), 'None inferred')],
        ['Focus source', pv(val('inferred_imaging_focus_source', r))],
        ['Object type', pv(val('object_type', r))],
        val('represented_object', r) ? ['Represented object', pv(val('represented_object', r))] : null,
        ['Multi-region basis', pv(val('multi_region_basis', r))],
        ['Candidate regions', pv(val('candidate_regions', r))],
        ['Possible additional', pv(val('possible_additional_regions', r))],
        ['Unresolved reason', pv(val('unresolved_reason', r), 'Not unresolved')],
        ev === 'collection_protocol' ? ['Collection context', '<span class="rule-help" style="margin:0">No DICOM field names usable anatomy for this series; the region comes from the documented imaging protocol of its collection.</span>'] : null,
        ['Verified anatomical coverage', `<code class="raw" style="margin:0">${txt(val('verified_anatomical_coverage', r))}</code><span class="rule-help">${esc(COVERAGE_TEXT)}</span>`],
      ])}</section>` +
      qcSection(r) +
      `<section class="d-sec"><h3>Evidence</h3>${kv([
        ['Evidence type', pv(ev)],
        ['Evidence fields', txt(val('evidence_sources', r))],
        ['Decision rule', `${txt(rule)}${g.decision_rule[rule] ? `<span class="rule-help">${esc(g.decision_rule[rule])}</span>` : ''}`],
        ['Rule trace', `<span class="mono">${txt(val('applied_rules', r))}</span>`],
        ['Collection rules', txt(val('collection_rules', r))],
        ['Regions named: tag / study / series', `${txt(val('reported_regions_tag', r), '–')} / ${txt(val('reported_regions_study', r), '–')} / ${txt(val('reported_regions_series', r), '–')}`],
        ['Focus named: tag / study / series', `${txt(val('reported_focus_tag', r), '–')} / ${txt(val('reported_focus_study', r), '–')} / ${txt(val('reported_focus_series', r), '–')}`],
        ['Focus not adopted', txt(val('reported_focus_not_adopted', r))],
        ['Tag demoted as constant', txt(val('tag_demoted_as_constant', r))],
        ['Field conflicts', txt(val('field_conflicts', r))],
        ['Overridden fields', txt(val('overridden_fields', r))],
        ['Collection protocol check', txt(val('collection_protocol_check', r))],
        ['Cautions', cautionHtml],
        ['Series kind', txt(val('series_kind', r), 'Not flagged')],
        ['Geometry flags', txt(val('geometry_flags', r))],
        ['Annotations (SEG/RTSTRUCT)', `${txt(val('annotation_types', r))}; regions ${txt(val('annotation_structure_regions', r))}; ${txt(val('annotation_relation', r))}`],
        flags.length ? ['Characterization flags', esc(flags.join('; '))] : null,
      ])}</section>` +
      `<section class="d-sec"><h3>Acquisition <span class="h-sub">derived from DICOM attributes</span></h3>${kv([
        ['Plane', `${pv(val('acquisition_plane', r))} <span class="miss">(source: ${txt(val('plane_source', r))})</span>`],
        ['Weighting', `${pv(val('weighting', r))} <span class="miss">(source: ${txt(val('weighting_source', r))})</span>`],
        ['Sequence family', pv(val('sequence_family', r))],
        ['Contrast state', pv(val('contrast_state', r))],
        ['Fat suppression', pv(val('fat_suppression', r))],
      ])}</section>` +
      siblingsSection(r);
    panel.hidden = false;
  }

  // ---------------------------------------------------------------- URL state and view codes
  // A view code is the URL fragment without '#': the same text in every edition.
  function stateToCode(st = S) {
    const p = new URLSearchParams();
    for (const f of FACETS) for (const t of st.sel[f.key] || []) p.append(f.key, t);
    if (st.mode.region === 'all') p.set('regionmode', 'all');
    if (st.q.trim()) p.set('q', st.q.trim());
    if (st.sort) p.set('sort', `${st.sort.key}:${st.sort.dir}`);
    if (st.page > 1) p.set('page', String(st.page));
    if (st.size !== 50) p.set('size', String(st.size));
    if (st.series) p.set('series', st.series);
    return p.toString();
  }
  function stateToHash() {
    const s = stateToCode();
    return s ? `#${s}` : '';
  }

  // Parses a fragment, a view code or a full dashboard link. Unknown values are counted, never applied.
  function parseView(text) {
    let s = String(text || '').trim();
    const hashAt = s.indexOf('#');
    if (hashAt >= 0) s = s.slice(hashAt + 1);
    else if (/^[a-z]+:\/\//i.test(s)) s = '';
    const st = defaultState();
    const p = new URLSearchParams(s);
    let recognised = 0, ignored = 0;
    const known = new Set(['regionmode', 'q', 'sort', 'page', 'size', 'series', ...FACETS.map((f) => f.key)]);
    for (const k of new Set(p.keys())) if (!known.has(k)) ignored += p.getAll(k).length;
    for (const f of FACETS) {
      const all = p.getAll(f.key);
      const v = all.filter((t) => D.facets[f.key].tokIdx.has(t));
      ignored += all.length - v.length;
      if (v.length) { st.sel[f.key] = [...new Set(v)]; recognised += v.length; }
    }
    if (p.get('regionmode') === 'all') { st.mode.region = 'all'; recognised++; }
    if (p.get('q')) { st.q = p.get('q'); recognised++; }
    const so = (p.get('sort') || '').split(':');
    if (COLUMN[so[0]] && COLUMN[so[0]].sortable !== false && (so[1] === 'asc' || so[1] === 'desc')) { st.sort = { key: so[0], dir: so[1] }; recognised++; } else if (p.has('sort')) ignored++;
    const pg = parseInt(p.get('page'), 10);
    if (pg > 0) { st.page = pg; recognised++; }
    const sz = parseInt(p.get('size'), 10);
    if (PAGE_SIZES.includes(sz)) { st.size = sz; recognised++; } else if (p.has('size')) ignored++;
    const se = p.get('series');
    if (se && D.rowOf.has(se)) { st.series = se; recognised++; } else if (se) ignored++;
    return { state: st, recognised, ignored };
  }
  const hashToState = (hash) => parseView(`#${String(hash || '').replace(/^#/, '')}`).state;

  let lastHash = null;
  function writeHash() {
    const h = stateToHash();
    lastHash = h;
    const url = location.pathname + location.search + h;
    try { history.replaceState(null, '', url || location.pathname); } catch (e) { /* sandboxed frames may refuse */ }
  }

  // ---------------------------------------------------------------- update cycle
  function update({ recompute = true, facets = true, table = true, detail = true } = {}) {
    const t0 = performance.now();
    if (recompute) compute();
    if (facets) { renderPopulation(); renderFacets(); renderSummary(); renderChips(); renderCharts(); }
    if (table) renderTable();
    if (detail) renderDetail();
    renderOutside();
    writeHash();
    timings.update = performance.now() - t0;
  }

  function toggleToken(fKey, t) {
    const cur = new Set(S.sel[fKey] || []);
    if (cur.has(t)) cur.delete(t); else cur.add(t);
    if (cur.size) S.sel[fKey] = [...cur]; else delete S.sel[fKey];
    S.page = 1;
    update({ detail: false });
  }
  function clearFacet(fKey) {
    delete S.sel[fKey];
    S.page = 1;
    update({ detail: false });
  }
  function setPopulation(mode) {
    if (mode === 'human') S.sel.object = ['human']; else delete S.sel.object;
    S.page = 1;
    update({ detail: false });
  }

  function openRow(r) {
    S.series = D.uid[r];
    update({ recompute: false, facets: false });
    const panel = $('detail');
    panel.scrollTop = 0;
    panel.focus({ preventScroll: true });
  }

  function closeDetail() {
    const prev = S.series;
    S.series = null;
    update({ recompute: false, facets: false });
    const tr = prev && document.querySelector(`#table tbody tr[data-row="${D.rowOf.get(prev)}"]`);
    if (tr) tr.focus();
  }

  function toast(msg) {
    const t = $('toast');
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toast.h);
    toast.h = setTimeout(() => { t.hidden = true; }, 2400);
  }

  async function copy(text, what) {
    try {
      await navigator.clipboard.writeText(text);
      toast(`${what} copied`);
    } catch (e) {
      // Fallback: select a temporary field so the user can copy manually.
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch (e2) { ok = false; }
      ta.remove();
      toast(ok ? `${what} copied` : 'Copy was blocked by the browser; select the text and copy it manually');
    }
  }

  // ---------------------------------------------------------------- share and restore
  function openShare() {
    const code = stateToCode();
    $('share-hosted').hidden = EDITION !== 'hosted';
    $('share-local').hidden = EDITION !== 'local';
    if (EDITION === 'hosted') $('share-url').value = location.href;
    else {
      $('share-origin').textContent = WHERE[SHARE_REASON] || 'it runs locally';
      $('share-code').value = code || 'all';
    }
    const r = S.series ? D.rowOf.get(S.series) : undefined;
    const vu = r === undefined ? null : viewerUrl(r);
    $('share-series').hidden = !vu;
    if (vu) $('share-viewer').value = vu;
    $('restore-msg').textContent = '';
    $('restore-input').value = '';
    const dlg = $('share');
    if (!dlg.open) dlg.showModal();
  }

  function restoreView(text) {
    const t = String(text || '').trim();
    const msg = $('restore-msg');
    msg.classList.remove('bad');
    if (!t) { msg.textContent = 'Paste a view code or a dashboard link first.'; msg.classList.add('bad'); return false; }
    if (t.toLowerCase() === 'all') { S = defaultState(); }
    else {
      const p = parseView(t);
      if (!p.recognised) { msg.textContent = 'Not a recognised view code: nothing was changed.'; msg.classList.add('bad'); return false; }
      S = p.state;
      msg.textContent = p.ignored ? `View restored. ${p.ignored} unrecognised value${p.ignored === 1 ? ' was' : 's were'} ignored.` : 'View restored.';
    }
    if (t.toLowerCase() === 'all') msg.textContent = 'View restored: the full population.';
    $('search').value = S.q;
    update();
    return true;
  }

  // ---------------------------------------------------------------- events
  function bind() {
    const filters = $('filters');
    filters.addEventListener('change', (e) => {
      const el = e.target;
      if (el.matches('input[data-facet]')) toggleToken(el.dataset.facet, el.dataset.token);
      else if (el.matches('input[data-mode]')) { S.mode[el.dataset.mode] = el.value; S.page = 1; update({ detail: false }); }
    });
    filters.addEventListener('click', (e) => {
      const tg = e.target.closest('[data-toggle]');
      if (tg) { const k = tg.dataset.toggle; ui.open[k] = tg.getAttribute('aria-expanded') !== 'true'; renderFacets(); return; }
      const mo = e.target.closest('[data-more]');
      if (mo) { ui.expanded[mo.dataset.more] = !ui.expanded[mo.dataset.more]; renderFacets(); }
    });
    filters.addEventListener('input', (e) => {
      const el = e.target;
      if (!el.matches('[data-facet-filter]')) return;
      const k = el.dataset.facetFilter;
      ui.facetFilter[k] = el.value;
      const pos = el.selectionStart;
      renderFacets();
      const again = filters.querySelector(`[data-facet-filter="${k}"]`);
      if (again) { again.focus(); try { again.setSelectionRange(pos, pos); } catch (e2) { /* ignore */ } }
    });

    document.addEventListener('click', (e) => {
      const pop = e.target.closest('[data-pop]');
      if (pop) { setPopulation(pop.dataset.pop); return; }
      const bar = e.target.closest('[data-facet-toggle]');
      if (bar) { toggleToken(bar.dataset.facetToggle, bar.dataset.token); return; }
      const cl = e.target.closest('[data-clear]');
      if (cl) { clearFacet(cl.dataset.clear); return; }
      const un = e.target.closest('[data-unsel]');
      if (un) { toggleToken(un.dataset.unsel, un.dataset.token); return; }
      if (e.target.closest('[data-unsearch]')) { S.q = ''; $('search').value = ''; S.page = 1; update({ detail: false }); return; }
      if (e.target.closest('[data-reset]')) { resetAll(); return; }
      const so = e.target.closest('[data-sort]');
      if (so) {
        const k = so.dataset.sort;
        if (!S.sort || S.sort.key !== k) S.sort = { key: k, dir: 'asc' };
        else if (S.sort.dir === 'asc') S.sort = { key: k, dir: 'desc' };
        else S.sort = null;
        S.page = 1;
        update({ recompute: false, facets: false, detail: false });
        return;
      }
      const pg = e.target.closest('[data-page]');
      if (pg && !pg.disabled) { S.page = Number(pg.dataset.page); update({ recompute: false, facets: false, detail: false }); $('table').scrollIntoView({ block: 'nearest' }); return; }
      const cp = e.target.closest('[data-copy]');
      if (cp) { copy(cp.dataset.copy, 'UID'); return; }
      const cf = e.target.closest('[data-copy-field]');
      if (cf) { const el = $(cf.dataset.copyField); el.select(); copy(el.value, cf.dataset.what || 'Text'); return; }
      if (e.target.closest('[data-copy-viewer]')) { const u = viewerUrl(D.rowOf.get(S.series)); if (u) copy(u, 'IDC viewer link'); return; }
      if (e.target.closest('[data-open-share]')) { openShare(); return; }
      const jp = e.target.closest('[data-jump]');
      if (jp) { const t = $(jp.dataset.jump); if (t) { const d = $('detail'); d.scrollTop = t.offsetTop - d.querySelector('.d-head').offsetHeight - 8; } return; }
      const orow = e.target.closest('[data-open-row]');
      if (orow) { openRow(Number(orow.dataset.openRow)); return; }
      if (e.target.closest('#detail-close')) { closeDetail(); return; }
      if (e.target.closest('[data-open-viewer]')) return; // let the link open in a new tab
      const tr = e.target.closest('#table tbody tr[data-row]');
      if (tr) { openRow(Number(tr.dataset.row)); return; }
      const ab = e.target.closest('[data-open-about]');
      if (ab) { openAbout(ab.dataset.openAbout); return; }
    });
    $('table').addEventListener('keydown', (e) => {
      const tr = e.target.closest('tbody tr[data-row]');
      if (tr && (e.key === 'Enter' || e.key === ' ') && e.target === tr) { e.preventDefault(); openRow(Number(tr.dataset.row)); }
    });
    $('pager').addEventListener('change', (e) => {
      if (e.target.id === 'page-size') { S.size = Number(e.target.value); S.page = 1; update({ recompute: false, facets: false, detail: false }); }
    });
    let st;
    $('search').addEventListener('input', (e) => {
      clearTimeout(st);
      st = setTimeout(() => { S.q = e.target.value; S.page = 1; update({ detail: false }); }, 180);
    });
    $('toggle-collections').addEventListener('click', () => { ui.allCollections = !ui.allCollections; renderCharts(); });
    $('btn-reset').addEventListener('click', resetAll);
    $('btn-share').addEventListener('click', openShare);
    $('share-close').addEventListener('click', () => $('share').close());
    $('restore-apply').addEventListener('click', () => restoreView($('restore-input').value));
    $('restore-input').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); restoreView(e.target.value); } });
    $('btn-about').addEventListener('click', () => openAbout());
    $('about-close').addEventListener('click', () => $('about').close());
    $('about').addEventListener('click', (e) => {
      const a = e.target.closest('[data-about-link]');
      if (a) { e.preventDefault(); const t = document.querySelector(a.getAttribute('href')); if (t) t.scrollIntoView({ block: 'start' }); }
    });
    $('btn-filters').addEventListener('click', () => {
      const f = $('filters');
      const open = !f.classList.contains('open');
      f.classList.toggle('open', open);
      $('btn-filters').setAttribute('aria-expanded', String(open));
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !$('detail').hidden && !$('about').open && !$('share').open) closeDetail();
    });
    window.addEventListener('hashchange', () => {
      if (location.hash === lastHash || (location.hash === '' && lastHash === '')) return;
      S = hashToState(location.hash);
      $('search').value = S.q;
      update();
    });
  }

  function resetAll() {
    S = defaultState();
    ui.facetFilter = {};
    $('search').value = '';
    update();
  }

  function openAbout(section) {
    const dlg = $('about');
    if (!dlg.open) dlg.showModal();
    if (section) { const t = $(`about-${section}`); if (t) t.scrollIntoView({ block: 'start' }); }
  }

  // ---------------------------------------------------------------- about content
  function renderAbout() {
    const m = D.meta;
    document.querySelectorAll('[data-fill]').forEach((el) => {
      const k = el.dataset.fill;
      el.textContent = fmt(k === 'n-series' ? D.totals.series : k === 'n-studies' ? D.totals.studies : D.totals.collections);
    });
    $('release-line').textContent = `IDC ${m.idc_version} · idc-index-data ${m.idc_index_data} · classifier ${m.classification_version}`;
    $('rules-table').tBodies[0].innerHTML = Object.entries(m.glossary.decision_rule)
      .map(([k, v]) => `<tr><td class="h">${esc(k)}</td><td>${esc(v)}</td></tr>`).join('');
    $('prov-line').textContent = `Dataset built from IDC ${m.idc_version} (idc-index ${m.idc_index}, idc-index-data ${m.idc_index_data}); population filter: ${m.population_filter}. Viewer link status: ${m.viewer_url_status}.`;
    $('prov-table').tBodies[0].innerHTML = m.inputs.map((i) => `<tr><td>${esc(i.path)}</td><td class="h">${esc(i.sha256)}</td><td>${esc(i.status)}</td></tr>`).join('');
    // Collection-protocol evidence, counted from the data.
    const evc = D.col.evidence_type, co = D.col.collection_id;
    const cpCode = evc.values.indexOf('collection_protocol');
    let nCp = 0;
    const cpCols = new Set();
    for (let r = 0; r < D.n; r++) if (evc.codes[r] === cpCode) { nCp++; cpCols.add(co.codes[r]); }
    $('cp-count').textContent = fmt(nCp);
    $('cp-cols').textContent = fmt(cpCols.size);
    // Licences and DOIs from the data itself.
    const lic = D.col.license_short_name, doi = D.col.source_DOI;
    const byLic = new Map(), byCol = new Map();
    for (let r = 0; r < D.n; r++) {
      const l = lic.values[lic.codes[r]], c = co.values[co.codes[r]];
      if (!byLic.has(l)) byLic.set(l, { n: 0, cols: new Set() });
      const L = byLic.get(l); L.n++; L.cols.add(c);
      if (!byCol.has(c)) byCol.set(c, { n: 0, lic: new Set(), doi: new Set() });
      const C = byCol.get(c); C.n++; C.lic.add(l); C.doi.add(doi.values[doi.codes[r]]);
    }
    $('lic-table').tBodies[0].innerHTML = [...byLic].sort((a, b) => b[1].n - a[1].n)
      .map(([l, v]) => `<tr><td>${esc(l)}</td><td>${fmt(v.n)}</td><td>${fmt(v.cols.size)}</td></tr>`).join('');
    $('doi-table').tBodies[0].innerHTML = [...byCol].sort((a, b) => (a[0] < b[0] ? -1 : 1))
      .map(([c, v]) => `<tr><td>${esc(c)}</td><td>${fmt(v.n)}</td><td>${esc([...v.lic].join('; '))}</td><td>${[...v.doi].map((d) => `<a href="https://doi.org/${esc(encodeURI(d))}" target="_blank" rel="noopener noreferrer">${esc(d)}</a>`).join('<br>')}</td></tr>`).join('');
    $('btn-share').textContent = EDITION === 'hosted' ? 'Share view' : 'Share or restore view';
  }

  // ---------------------------------------------------------------- start
  async function start() {
    const t0 = performance.now();
    try {
      const bytes = await readBytes();
      timings.fetch = performance.now() - t0;
      const t1 = performance.now();
      const payload = await decodeJson(bytes);
      timings.parse = performance.now() - t1;
      const t2 = performance.now();
      prepare(payload);
      D.totals = {
        series: D.n,
        studies: D.col.StudyInstanceUID.values.length,
        collections: D.col.collection_id.values.length,
      };
      timings.prepare = performance.now() - t2;
      S = hashToState(location.hash);
      $('search').value = S.q;
      renderAbout();
      bind();
      $('loading').hidden = true;
      $('layout').hidden = false;
      update();
      timings.ready = performance.now() - t0;
      timings.readyAt = performance.now(); // ms since navigation start
      window.__explorer.ready = true;
    } catch (err) {
      const box = $('loading');
      box.classList.add('error');
      $('load-text').textContent = `${err.message || err}`;
      if (location.protocol === 'file:' && !document.getElementById('embedded-data')) {
        $('load-text').textContent += ' This page was opened directly from disk. Start it with launch_explorer.bat, or open the standalone edition instead.';
      }
      window.__explorer.error = String(err && err.message ? err.message : err);
    }
  }

  // Test and inspection hook (read-only use by validation/browser_test.mjs).
  const countsOf = (fd, tc) => Object.fromEntries(fd.tokens.map((t, i) => [t, tc[i]]));
  window.__explorer = {
    ready: false,
    timings,
    edition: EDITION,
    shareReason: SHARE_REASON,
    editionFor,
    shareReasonFor: shareReason,
    setState(st) {
      S = Object.assign(defaultState(), JSON.parse(JSON.stringify(st)));
      if (!S.mode) S.mode = { region: 'any' };
      $('search').value = S.q || '';
      const t0 = performance.now();
      update();
      return { ms: performance.now() - t0, compute: timings.compute, summary: R.summary };
    },
    summary: () => R.summary,
    // Sidebar semantics: all filters except the facet's own.
    tokenCounts: (k) => ({ base: R.tokenCounts[k].base, counts: countsOf(D.facets[k], R.tokenCounts[k].counts) }),
    // Chart semantics: all filters (as computed for the charts).
    chartCounts: (k) => ({ base: R.chart[k].base, counts: countsOf(D.facets[k], R.chart[k].counts) }),
    // Any facet, counted directly over the current result rows.
    resultTokenCounts: (k) => {
      const fd = D.facets[k];
      const cc = new Uint32Array(fd.nCodes);
      for (const r of R.result) cc[fd.codes[r]]++;
      return { base: R.result.length, counts: countsOf(fd, tokensFromCodes(fd, cc)) };
    },
    pageUids: () => sortedRows().slice((S.page - 1) * S.size, S.page * S.size).map((r) => D.uid[r]),
    resultUids: () => R.result.map((r) => D.uid[r]),
    selectedInResult: () => (S.series && D.rowOf.has(S.series) ? inResult(D.rowOf.get(S.series)) : null),
    viewerUrlFor: (uid) => (D.rowOf.has(uid) ? viewerUrl(D.rowOf.get(uid)) : null),
    qcFor: (uid) => D.qcByRow.get(D.rowOf.get(uid)) || null,
    state: () => JSON.parse(JSON.stringify(S)),
    hash: () => stateToHash(),
    viewCode: () => stateToCode(),
    parseView: (t) => { const p = parseView(t); return { recognised: p.recognised, ignored: p.ignored, code: stateToCode(p.state) }; },
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
