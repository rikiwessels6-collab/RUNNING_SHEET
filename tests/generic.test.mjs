// Checks for the generic sheet (docs/index.html). Run with:  node --test tests/generic.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadGeneric, t, bowl } from './harness.mjs';

const rs = loadGeneric();
const preset = id => rs.PRESETS.find(p => p.id === id);

function match(rules = {}) {
  rs.resetState();
  const m = rs.newMatch();
  m.rules = Object.assign({}, rs.RULE_BASE, rules);
  m.matchOvers = m.rules.overs; m.brk = m.rules.brk;
  m.teamA = 'Lions'; m.teamB = 'Tigers'; m.inn[0].bowling = 'Lions'; m.inn[1].bowling = 'Tigers';
  m.inn.forEach(inn => { inn.perOver = m.rules.per; });
  m.rev = { s1: [], s2: [] }; m.xi = {}; m.xtra = {}; m.subs = [];
  rs.use(m);
  return m;
}
const late = c => c.keys.actual - c.keys.finish;
const allow = (inn, r, start, secs, reason = 'Umpire Review') => Object.assign(inn.allow[r], { reason, src: 'U', start, stop: start + secs });

// ---------- over-rate sums come from the match's own rules ----------
test('ICC men’s T20I preset: 4:15 an over, 85:00 for 20 overs, 20-minute interval', () => {
  const p = preset('icc-m').r;
  assert.equal(p.per, 255); assert.equal(p.full, 5100); assert.equal(p.brk, 1200);
  const m = match(p); const s = t(14, 0);
  bowl(m.inn[0], s, 20, 255);
  const c = rs.recalc()[0];
  assert.equal(c.keys.finish, s + 5100);
  assert.equal(late(c), 0);
});

test('ICC women’s T20I preset: 3:45 an over, 75:00 for 20 overs, 15-minute interval, two drinks', () => {
  const p = preset('icc-w').r;
  assert.equal(p.per, 225); assert.equal(p.full, 4500); assert.equal(p.brk, 900); assert.equal(p.dk, 2);
  match(p);
  assert.equal(JSON.stringify(rs.drinkOvers(20)), '[6,14]');
});

test('custom rules: a 16-over match at 4:00 an over finishes 64:00 after the start', () => {
  const m = match({ overs: 16, per: 240, full: 3840 }); const s = t(10, 0);
  bowl(m.inn[0], s, 16, 250);
  const c = rs.recalc()[0];
  assert.equal(c.keys.finish, s + 3840);
  assert.equal(late(c), 160);
});

test('a reduced innings uses overs x time per over + the extra time set on Match setup', () => {
  const m = match({ per: 240, full: 4800, red: 120 }); const s = t(19, 0);
  m.inn[0].N = 12; bowl(m.inn[0], s, 12, 240);
  assert.equal(rs.recalc()[0].keys.finish, s + 12 * 240 + 120);
});

test('ICC wicket allowance: 1 minute each for the 6th to 9th wickets only', () => {
  const m = match(preset('icc-m').r); const s = t(14, 0);
  bowl(m.inn[0], s, 20, 255);
  for (let k = 0; k < 9; k++) m.inn[0].overs[k * 2].balls[0] = 'WKT';   // 9 wickets
  const c = rs.recalc()[0];
  assert.equal(c.wk, 9);
  assert.equal(c.wkA, 240);
  assert.equal(c.keys.finish, s + 5100 + 240);
});

test('no wicket allowance when the rules say none', () => {
  const m = match({ wk: 'none' }); const s = t(14, 0);
  bowl(m.inn[0], s, 20, 240);
  for (let k = 0; k < 9; k++) m.inn[0].overs[k * 2].balls[0] = 'WKT';
  assert.equal(rs.recalc()[0].wkA, 0);
});

test('the last-3-overs wicket rule still works when chosen', () => {
  const m = match({ wk: 'last3' }); const s = t(14, 0);
  bowl(m.inn[0], s, 20, 240);
  m.inn[0].overs[17].balls[0] = 'WKT'; m.inn[0].overs[18].balls[0] = 'WKT';
  assert.equal(rs.recalc()[0].wkA, 90);
});

test('a stoppage after the finish time still does not move it (v50 fix kept)', () => {
  const m = match({ per: 240, full: 4800 }); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 260);
  allow(m.inn[0], 0, s + 4900, 120);
  const c = rs.recalc()[0];
  assert.equal(c.keys.finish, s + 4800);
});

test('changing a match’s rules never changes another match', () => {
  const m = match({ per: 240, full: 4800 }); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 240);
  const before = rs.recalc()[0].keys.finish;
  rs.S.settings.lastRules = { per: 999, full: 99999 };
  assert.equal(rs.recalc()[0].keys.finish, before);
});

test('new matches start with the rules used last time', () => {
  rs.resetState(); rs.S.settings.lastRules = Object.assign({}, preset('icc-w').r, { overs: 20 });
  const m = rs.newMatch();
  assert.equal(m.rules.per, 225); assert.equal(m.inn[0].perOver, 225); assert.equal(m.brk, 900);
});

// ---------- powerplay worked in balls ----------
test('powerplay: 6 overs in 20, shorter innings get the same share in balls', () => {
  match({ pp: 6 });
  assert.equal(rs.ppInfo(20).balls, 36);
  assert.equal(rs.ppInfo(10).balls, 18);
  assert.equal(rs.ppInfo(8).balls, 14);   // 2.2 overs
  assert.equal(rs.ppInfo(5).balls, 9);    // 1.3 overs
  match({ pp: 0 });
  assert.equal(rs.ppInfo(20), null);
});

// ---------- rain tool uses the match's rules ----------
test('reduced overs: a 40-minute late start at 4:00 an over takes the match to 15 overs a side', () => {
  const m = match({ per: 240, full: 4800, brk: 900 });
  m.time = '19:00'; m.rev = { s1: [{ from: t(19, 0), to: t(19, 40) }], s2: [], sched: t(19, 0) };
  const c = rs.revCalc();
  assert.equal(c.mode, 1);
  assert.equal(c.C, 40);
  assert.equal(c.plan.overs, 15);
});

// ---------- penalties follow the 2026 Laws ----------
const P = cl => rs.PEN.find(p => p.cl === cl);
test('penalties: no WBBL-only entries, Law numbers from the 2026 Laws, new 21.9 added', () => {
  const cls = rs.PEN.map(p => p.cl);
  for (const gone of ['41.3.7', '41.6.12', '12.7.3']) assert.ok(!cls.includes(gone), gone + ' should be gone');
  for (const need of ['18.5', '21.9', '24.2', '24.4', '26.4', '27.4', '28.2', '28.3', '28.6', '41.2', '41.3', '41.4', '41.5', '41.6', '41.7', '41.8', '41.9', '41.10', '41.12', '41.13', '41.14', '41.15', '41.16', '42.2', '42.3', '42.4', '42.5'])
    assert.ok(cls.includes(need), need + ' missing');
});
test('ball tampering (41.3): 5 runs straight away, no warning; second offence by the fielding side suspends the bowler for the match', () => {
  assert.equal(rs.penWarnsNeeded(P('41.3'), []), 0);
  assert.match(P('41.3').seq.join(' '), /MATCH/);
  assert.match(P('41.3').when, /saliva/);
});
test('short balls (41.6): warning then suspension for the innings, not the match; no per-over limit', () => {
  const s = P('41.6').seq.join(' ');
  assert.match(s, /INNINGS/); assert.doesNotMatch(s, /MATCH/); assert.doesNotMatch(P('41.6').when, /shoulder/);
});
test('fielding side wasting time (41.9): during an over the bowler is suspended for the innings', () => {
  assert.match(P('41.9').seq.join(' '), /DURING an over: bowler suspended for the rest of the innings/);
});
test('penalty time (24.2): capped at 90 minutes, no 8-minute rule', () => {
  const txt = JSON.stringify(P('24.2'));
  assert.match(txt, /90 minutes/); assert.doesNotMatch(txt, /8 minutes|40 minutes/);
});
test('Level 1 conduct: warning only if the team has no earlier offence at any Level', () => {
  assert.equal(rs.penWarnsNeeded(P('42.2'), []), 1);
  assert.equal(rs.penWarnsNeeded(P('42.2'), [{ cl: '42.3', kind: 'pen' }]), 0);
  assert.equal(rs.penWarnsNeeded(P('42.3'), []), 0);
});
test('21.9 is a No ball with no penalty runs', () => {
  assert.equal(rs.penFixed(P('21.9')), 'NB');
});
test('the over-rate penalty card only shows when the match uses it', () => {
  match({ penOn: false }); assert.ok(!rs.PENS().some(p => p.cl === 'PC'));
  match({ penOn: true }); assert.ok(rs.PENS().some(p => p.cl === 'PC'));
});

// ---------- nothing Australian or DLS left, and every screen draws ----------
test('every screen draws and none mentions WBBL, BBL, CA, DLS or the PC reader', () => {
  const m = match(Object.assign({ name: 'Test Cup' }, preset('icc-m').r)); const s = t(14, 0);
  m.third = 'A. Umpire'; m.role = 'Match referee';
  bowl(m.inn[0], s, 20, 255); m.s1Runs = 150;
  rs.recalc();
  bowl(m.inn[1], rs.secondStart(), 12, 255);
  rs.recalc();
  const V = rs.views, out = [V.setupView(), V.inningsView(0), V.inningsView(1), V.liveHTML(0), V.liveHTML(1), V.keysHTML(0), V.chipsHTML(1), V.sumView(), V.summaryText(), V.settingsView(), V.caReportHTML(), V.ppView(), V.revView(), V.penView(), V.soView()].join('\n');
  assert.doesNotMatch(out, /WBBL|\bBBL|\bCA\b|Cricket Australia|\bDLS\b|Power Surge|📖|Riki/);
  assert.match(V.caReportHTML(), /Test Cup Over-Rate Report/);
  assert.match(V.caReportHTML(), /A\. Umpire \(Match referee\)/);
  assert.match(V.liveHTML(1), /Target/);
});

test('revised target typed in replaces 1st innings score + 1', () => {
  const m = match(); rs.S.settings.runs = false; m.s1Runs = 150; m.s2Runs = 100; m.tgt = 140;
  rs.recalc();
  const live = rs.views.liveHTML(1);
  assert.match(live, /Target \(revised\)/);
  assert.match(live, /<b>40 <span>off 120 balls/);
});
