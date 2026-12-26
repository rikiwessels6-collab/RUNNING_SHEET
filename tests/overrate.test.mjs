// Over-rate checks for the running sheet. Run with:  node --test tests/
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadSheet, t, bowl } from './harness.mjs';

const rs = loadSheet();
const W = rs.COMPS.WBBL, B = rs.COMPS.BBL;

function match(comp = 'WBBL') {
  rs.resetState();
  const m = rs.newMatch(); m.comp = comp; m.teamA = 'Heat'; m.teamB = 'Sixers';
  m.inn[0].bowling = 'Heat'; m.inn[1].bowling = 'Sixers';
  m.inn.forEach(inn => { inn.perOver = rs.COMPS[comp].per; });
  m.brk = rs.COMPS[comp].brk;
  rs.use(m);
  return m;
}
const allow = (inn, r, start, secs, reason = 'Umpire Review') => Object.assign(inn.allow[r], { reason, src: 'U', start, stop: start + secs });
const late = c => c.keys.actual - c.keys.finish;          // + = finished past the finish time
// the one-line verdict for innings i in the summary box at the top of the CA report
const verdictOf = i => { const box = rs.caReportHTML().split('<div class="sumbox">')[1].split('</div>\n')[0]; return box.split(`<b>Innings ${i + 1} `)[1].split('</div>')[0]; };

// ---------- baseline ----------
test('full WBBL innings: finish time is start + 78:45', () => {
  const m = match(); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 240);                                 // 4:00 overs = 80:00
  const c = rs.recalc()[0];
  assert.equal(c.keys.finish, s + 4725);
  assert.equal(late(c), 75);                                   // 1:15 past
});

test('full BBL innings: finish time is start + 84:00', () => {
  const m = match('BBL'); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 240);
  const c = rs.recalc()[0];
  assert.equal(c.keys.finish, s + 5040);
  assert.ok(late(c) < 0);
});

// ---------- 1. stoppages that start after the finish time ----------
test('a stoppage logged after the finish time has passed does not move it back (review scenario: 2:40 over)', () => {
  const m = match(); const s = t(19, 0);
  const end = bowl(m.inn[0], s, 20, 4725 / 20 + 8);            // each over 8 s slow: 20 x 8 = 2:40 past
  // review of the last ball, 2:50 long, starting 1:00 before the innings ended (finish time already passed by then)
  allow(m.inn[0], 0, end - 60, 170);
  const c = rs.recalc()[0];
  assert.equal(c.keys.finish, s + 4725, 'finish time unchanged');
  assert.equal(late(c), 160, 'still 2:40 past');
  assert.equal(c.tot, 0, 'stoppage not counted in the allowances');
  assert.match(verdictOf(0), /2:40 past/);
  assert.match(verdictOf(0), /penalty applied/);
});

test('a stoppage that starts before the finish time still counts in full, even if it runs past it', () => {
  const m = match(); const s = t(19, 0);
  const end = bowl(m.inn[0], s, 20, 4725 / 20 + 8);
  allow(m.inn[0], 0, s + 4725 - 30, 170);                      // starts 30 s before the finish time
  const c = rs.recalc()[0];
  assert.equal(c.tot, 170);
  assert.equal(c.keys.finish, s + 4725 + 170);
  assert.equal(late(c), -10, '0:10 inside');
});

test('a stoppage logged after the innings ended does not count', () => {
  const m = match(); const s = t(19, 0);
  const end = bowl(m.inn[0], s, 20, 230);                      // finishes 1:25 inside
  allow(m.inn[0], 0, end + 30, 120);
  const c = rs.recalc()[0];
  assert.equal(c.tot, 0);
  assert.equal(late(c), -(4725 - 20 * 230));
});

test('stoppages are checked in time order: an earlier stoppage moves the finish time so a later one still counts', () => {
  const m = match(); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 4725 / 20 + 8);
  allow(m.inn[0], 0, s + 3000, 300);                           // 5:00 early in the innings
  allow(m.inn[0], 1, s + 4725 + 100, 90);                      // after the bare finish time, but before finish + 5:00
  const c = rs.recalc()[0];
  assert.equal(c.tot, 390);
  assert.equal(c.keys.finish, s + 4725 + 390);
});

test('a stoppage typed as minutes only (no times) still counts', () => {
  const m = match(); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 240);
  Object.assign(m.inn[0].allow[0], { reason: 'TV', src: 'TV', min: 2 });
  const c = rs.recalc()[0];
  assert.equal(c.tot, 120);
});

test('the over-by-over position ignores a stoppage that did not count', () => {
  const m = match(); const s = t(19, 0);
  const end = bowl(m.inn[0], s, 20, 4725 / 20 + 8);
  allow(m.inn[0], 0, end - 60, 170);
  const c = rs.recalc()[0];
  assert.equal(c.rows[19].alw, 0);
  assert.ok(c.rows[19].pi < 0, 'last over shows behind');
});

// ---------- 2. all out / target reached ----------
function allOut(inn, s, overs, secs, wkOver) {
  // `overs` full overs, then the 10th wicket falls on ball 3 of the next over, which is then ended
  bowl(inn, s, overs, secs);
  let w = 0; inn.overs.slice(0, overs).forEach(o => { if (w < 9) { o.balls[0] = 'WKT'; w++; } });
  const o = inn.overs[overs]; o.start = inn.overs[overs - 1].finish; o.balls = ['.', '.', 'WKT', '', '', '', '', '', ''];
  o.finish = o.start + 100;
  return o.finish;
}

test('1st innings all out: the summary and CA report show the result, not "Innings not completed"', () => {
  const m = match(); const s = t(19, 0);
  const end = allOut(m.inn[0], s, 17, 225);
  const c = rs.recalc()[0];
  assert.equal(c.wk, 10);
  assert.equal(c.keys.actual, end);
  assert.ok(late(c) < 0);
  assert.notEqual(rs.sumData()[0].result, 'not complete');
  assert.doesNotMatch(verdictOf(0), /Innings not completed/);
  assert.match(verdictOf(0), /All out in 17.3 overs/);
  assert.equal(rs.innPos(0).complete, true);
});

test('1st innings all out: the 2nd innings start is the end of the 1st innings plus the break', () => {
  const m = match(); const s = t(19, 0);
  const end = allOut(m.inn[0], s, 17, 225);
  rs.recalc();
  assert.equal(rs.secondStart(), end + m.brk);
  const c2 = rs.recalc()[1];
  assert.equal(c2.keys.finish, end + m.brk + 4725);
});

test('all out after the finish time shows the penalty', () => {
  const m = match(); const s = t(19, 0);
  const end = allOut(m.inn[0], s, 18, 260);                    // 18 x 4:20 + 1:40 = 79:40 > 78:45
  const c = rs.recalc()[0];
  assert.equal(late(c), end - (s + 4725));
  assert.ok(late(c) > 0);
  assert.match(verdictOf(0), /penalty applied/);
});

test('slow chase: target reached at 18.2 after the finish time shows the penalty', () => {
  const m = match(); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 225);
  const s2 = rs.recalc() && rs.secondStart();
  const inn = m.inn[1];
  bowl(inn, s2, 18, 270);                                      // 18 x 4:30 = 81:00
  const o = inn.overs[18]; o.start = inn.overs[17].finish; o.balls = ['.', '4', '', '', '', '', '', '', ''];
  o.finish = o.start + 60;
  inn.endOver = 19;                                            // "Target reached" pressed after over 19 was ended
  const c = rs.recalc()[1];
  assert.equal(c.keys.actual, o.finish);
  assert.ok(late(c) > 0);
  assert.match(verdictOf(1), /target reached/i);
  assert.match(verdictOf(1), /penalty applied/);
  assert.equal(c.cur, c.N + 1, 'live screen shows the innings as complete');
});

test('an innings that has not ended is still "not complete"', () => {
  const m = match(); const s = t(19, 0);
  bowl(m.inn[0], s, 12, 225);
  const c = rs.recalc()[0];
  assert.equal(c.keys.actual, null);
  assert.equal(rs.sumData()[0].result, 'not complete');
  assert.match(verdictOf(0), /Innings not completed/);
});

test('the over in which the 10th wicket fell must be ended before the innings counts as finished', () => {
  const m = match(); const s = t(19, 0);
  allOut(m.inn[0], s, 17, 225);
  m.inn[0].overs[17].finish = null;
  const c = rs.recalc()[0];
  assert.equal(c.keys.actual, null);
});

// ---------- 3. rule times come from the Playing Conditions ----------
test('changing the old Settings rule times no longer changes a match', () => {
  const m = match(); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 240);
  const before = rs.recalc()[0].keys.finish;
  rs.setSettings({ fullFinish: 9999, redExtra: 999, perOver: 999, brk: 1 });
  rs.S.settings.bbl = Object.assign({}, rs.S.settings.bbl, { fullFinish: 9999, redExtra: 999, perOver: 999 });
  assert.equal(rs.recalc()[0].keys.finish, before);
  assert.equal(rs.CS().fullFinish, W.full);
  assert.equal(rs.csFor('BBL').fullFinish, B.full);
  assert.equal(rs.csFor('BBL').redExtra, B.red);
  assert.equal(rs.csFor('WBBL').perOver, W.per);
});

test('a reduced WBBL innings uses overs x 3:45 + 2:00 from the Playing Conditions', () => {
  const m = match(); const s = t(19, 0);
  m.inn[0].N = 10; m.inn[0].rRed = false;
  bowl(m.inn[0], s, 10, 225);
  rs.setSettings({ redExtra: 999 });
  const c = rs.recalc()[0];
  assert.equal(c.keys.finish, s + 10 * 225 + 120);
});

test('the two BBL ruling switches still come from Settings', () => {
  match('BBL');
  rs.S.settings.bbl = { intRule: 'gt21', cut5: 'extra' };
  assert.equal(rs.csFor('BBL').intRule, 'gt21');
  assert.equal(rs.csFor('BBL').cut5, 'extra');
  assert.equal(rs.csFor('BBL').fullFinish, B.full);
});

test('new matches take the Playing Conditions times', () => {
  rs.resetState(); rs.setSettings({ perOver: 999, brk: 1, lastComp: 'BBL' });
  const m = rs.newMatch();
  assert.equal(m.brk, B.brk);
  assert.equal(m.inn[0].perOver, B.per);
});

// ---------- the screens still draw ----------
test('every screen draws for a full innings, an all-out innings and a chase ended with "Target reached"', () => {
  const m = match(); const s = t(19, 0);
  const end = allOut(m.inn[0], s, 17, 225);
  allow(m.inn[0], 0, end + 10, 60);                            // logged after the end: shown as not counted
  rs.recalc();
  const s2 = rs.secondStart();
  bowl(m.inn[1], s2, 15, 230); m.inn[1].endOver = 15;
  rs.recalc();
  const V = rs.views;
  for (const i of [0, 1]) { V.inningsView(i); V.liveHTML(i); V.keysHTML(i); V.chipsHTML(i); }
  const sum = V.sumView(), set = V.settingsView(), rep = V.caReportHTML(); V.summaryText();
  assert.match(sum, /all out in 17\.3 overs/);
  assert.match(sum, /target reached in 15 overs/);
  assert.match(sum, /not counted/);
  assert.match(rep, /not counted/);
  assert.match(V.liveHTML(1), /Undo target reached/);
  assert.doesNotMatch(set, /fullFinish|redExtra|s\.perOver|s\.bbl\.perOver/);
  assert.match(set, /78:45/);
});

test('the Target reached button shows on the 2nd innings between overs, not on the 1st', () => {
  const m = match(); const s = t(19, 0);
  bowl(m.inn[0], s, 20, 225); rs.recalc();
  assert.doesNotMatch(rs.views.liveHTML(0), /Target reached/);
  bowl(m.inn[1], rs.secondStart(), 14, 225); rs.recalc();
  assert.match(rs.views.liveHTML(1), /end innings after over 14/);
  assert.doesNotMatch(rs.views.liveHTML(0), /end innings after/);
});
