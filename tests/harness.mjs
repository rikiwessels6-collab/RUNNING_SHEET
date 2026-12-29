// Loads the running sheet's own JavaScript in Node (no browser) so the over-rate sums can be checked.
// Nothing here is shipped in the app: it only reads Running Sheet.swiftpm/Resources/running-sheet.html (or docs/index.html for the generic sheet).
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

const HTML = fileURLToPath(new URL('../Running Sheet.swiftpm/Resources/running-sheet.html', import.meta.url));
const GENERIC = fileURLToPath(new URL('../docs/index.html', import.meta.url));
const EXPORTS = `calcInn, newMatch, defaultSettings, csFor, CS, CP, COMPS, secondStart, innPos, sumData, caReportHTML, keysHTML,
    views: { inningsView, sumView, summaryText, settingsView, liveHTML, keysHTML, chipsHTML, caReportHTML },`;
const GENERIC_EXPORTS = `calcInn, newMatch, defaultSettings, CS, CP, RL, RULE_BASE, PRESETS, PEN, PENS, ppInfo, drinkOvers, revCalc, secondStart, innPos, sumData, caReportHTML, keysHTML, penWarnsNeeded, penPrior, penFixed,
    views: { setupView, inningsView, sumView, summaryText, settingsView, liveHTML, keysHTML, chipsHTML, caReportHTML, ppView, revView, penView, soView },`;

// The generic sheet (docs/index.html) for any match: same over-rate code, rules set per match on Match setup.
export function loadGeneric() { return loadSheet(GENERIC, GENERIC_EXPORTS); }

export function loadSheet(file = HTML, exportsList = EXPORTS) {
  const html = readFileSync(file, 'utf8');
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
  let code = scripts.join('\n;\n');
  const boot = 'init(); render();';
  if (!code.includes(boot)) throw new Error('Could not find the start-up call in the sheet');
  code = code.replace(boot, `globalThis.__rs = {
    ${exportsList}
    get S(){ return S; }, get M(){ return M; }, get CC(){ return CC; },
    use(m){ if(!S){ S={matches:{},order:[],current:null,settings:defaultSettings(),tab:'i0'}; } S.matches[m.id]=m; S.current=m.id; M=m; CC=[calcInn(0),calcInn(1)]; return CC; },
    recalc(){ CC=[calcInn(0),calcInn(1)]; return CC; },
    setSettings(o){ if(!S){ S={matches:{},order:[],current:null,settings:defaultSettings(),tab:'i0'}; } Object.assign(S.settings,o); },
    resetState(){ S={matches:{},order:[],current:null,settings:defaultSettings(),tab:'i0'}; M=null; CC=[]; }
  };`);
  const el = () => new Proxy(function () {}, { get: (t, k) => (k === 'style' ? { setProperty() {} } : k === 'dataset' ? {} : k === Symbol.toPrimitive ? () => '' : el()), apply: () => el() });
  const document = {
    querySelector: () => el(), querySelectorAll: () => [], getElementById: () => el(),
    addEventListener() {}, removeEventListener() {}, createElement: () => el(),
    documentElement: { dataset: {}, style: { setProperty() {} } }, body: null, head: el(), visibilityState: 'visible'
  };
  const store = new Map();
  const ctx = {
    document, navigator: { userAgent: 'node' }, console, Math, Date, JSON, Intl,
    localStorage: { getItem: k => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k) },
    matchMedia: () => ({ matches: false, addEventListener() {}, addListener() {} }),
    setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {}, requestAnimationFrame: () => 0,
    addEventListener() {}, removeEventListener() {}, location: { href: '', hash: '' }, history: { replaceState() {} },
    alert() {}, confirm: () => true, prompt: () => null, scrollTo() {}, getComputedStyle: () => ({}),
    Blob: function () {}, URL: { createObjectURL: () => '' }
  };
  ctx.window = ctx; ctx.self = ctx; ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(code, ctx, { filename: file.split('/').pop() });
  ctx.__rs.resetState();
  return ctx.__rs;
}

// Time helpers: seconds since midnight
export const t = (h, m = 0, s = 0) => h * 3600 + m * 60 + s;

// Fill an innings with overs of a fixed length, starting at `start`. Returns the time the last over finished.
export function bowl(inn, start, overs, secs, gap = 0) {
  let now = start;
  for (let k = 0; k < overs; k++) {
    const o = inn.overs[k];
    o.start = now; o.finish = now + secs; o.balls = ['.', '.', '.', '.', '.', '.', '', '', ''];
    now = o.finish + gap;
  }
  return inn.overs[overs - 1].finish;
}
