#!/usr/bin/env python3
"""Builds docs/index.html (the generic running sheet) from the WBBL/BBL sheet.
Run from the repo root:  python3 -I tools/make_generic.py
Every edit must match exactly once, so a change in the source stops the build instead of silently skipping.
"""
import re, sys, json

SRC = 'Running Sheet.swiftpm/Resources/running-sheet.html'
OUT = 'docs/index.html'
t = open(SRC, encoding='utf-8').read()

def rep(old, new, n=1):
    global t
    c = t.count(old)
    if c != n:
        sys.exit(f'rep: expected {n} got {c}: {old[:90]!r}')
    t = t.replace(old, new)

def cut(a, b, new, keep_b=True):
    """Replace from anchor a (inclusive) up to anchor b (b kept unless keep_b=False)."""
    global t
    if t.count(a) != 1: sys.exit(f'cut: start {t.count(a)}: {a[:80]!r}')
    i = t.index(a); j = t.index(b, i)
    if not keep_b: j += len(b)
    t = t[:i] + new + t[j:]

def rx(pat, new, n=1, flags=re.S):
    global t
    m = re.findall(pat, t, flags)
    if len(m) != n: sys.exit(f'rx: expected {n} got {len(m)}: {pat[:80]!r}')
    t = re.sub(pat, lambda _: new, t, flags=flags)

# ---------------------------------------------------------------- header
rep('<button data-act="goto-tab" data-b="pcs">📖 PCs</button>', '')

# ---------------------------------------------------------------- 1. DLS engine script out
rx(r'<script>\n/\* DLS Standard Edition engine.*?</script>\n', '')

# ---------------------------------------------------------------- 2. data: no squads, grounds or fixtures
s = t.index('const DATA = ') + len('const DATA = '); e = t.index(';\nconst TEAMS', s)
d = json.loads(t[s:e])
newdata = json.dumps({'players': {}, 'reasons': d['reasons'], 'leave': d['leave'], 'venues': []}, ensure_ascii=False)
cut('const DATA = ', "const THIRD = 'Riki Wessels';", f'const DATA = {newdata};\nconst TEAMS = [];\nconst FIX = [], BFIX = [];\n\n', keep_b=False)
rep("const KEY = 'wbbl-running-sheet-v1';", "const KEY = 'over-rate-running-sheet-v1';\nconst THIRD = '';")
rx(r"const TEAM_COL=\{[^\n]*\};", 'const TEAM_COL={};')

# ---------------------------------------------------------------- 3. rules model replaces the WBBL/BBL table
RULES = r'''/* ---------- Match rules: every match keeps its own copy, set on the Match setup tab ---------- */
// Times are in seconds. Presets are only a starting point – check every figure against the playing conditions for your match.
const RULE_BASE={name:'',overs:20,per:240,full:4800,red:0,redAllow:false,brk:900,intRed:600,intThr:0,minOv:5,maxOut:5,pp:6,ppOut:2,penOn:false,penOut:4,wk:'none',dk:0,dkLen:120,dkMin:10,penMaxMin:90,xi:11,so:true,drs:false};
const PRESETS=[
  {id:'icc-m',label:'ICC men’s T20I',src:'From the ICC Men’s T20 World Cup 2024 Playing Conditions: 14.11 overs an hour (12.8.1), 20-minute interval (11.2.1), one 2:30 drinks break mid-innings (11.5.1), 1 minute for each of the 6th to 9th wickets (12.8.5.1), and from the next over a maximum of 4 fielders outside the circle if the final over isn’t started on time (13.8). Bilateral series and events can differ – check yours.',
   r:{per:255,full:5100,red:0,brk:1200,intRed:600,maxOut:5,pp:6,ppOut:2,penOn:true,penOut:4,wk:'icc',dk:1,dkLen:150,dkMin:10,so:true,drs:false}},
  {id:'icc-w',label:'ICC women’s T20I',src:'From the ICC Women’s T20 World Cup 2026 Playing Conditions: 16 overs an hour (12.8.1), 15-minute interval (11.2.1), two 2:45 drinks breaks after overs 6 and 14 (11.5.1), 1 minute for each of the 6th to 9th wickets (12.8.5.1) and the in-match over-rate penalty (13.8). Check the fielder figure after the penalty against your playing conditions.',
   r:{per:225,full:4500,red:0,brk:900,intRed:600,maxOut:5,pp:6,ppOut:2,penOn:true,penOut:4,wk:'icc',dk:2,dkLen:165,dkMin:10,so:true,drs:false}},
  {id:'laws',label:'Laws of Cricket only',src:'The Laws set no over rate, so these are neutral figures (4:00 an over, 15-minute interval, no in-match penalty). Change them to your league’s rules.',
   r:{per:240,full:4800,red:0,brk:900,intRed:600,maxOut:5,pp:0,ppOut:2,penOn:false,penOut:4,wk:'none',dk:0,dkLen:120,dkMin:10,so:false,drs:false}}
];
const WK_RULES=[['none','No wicket allowance'],['icc','1 minute for each of the 6th, 7th, 8th and 9th wickets'],['last3','45 s for each wicket in the last 3 overs (max 3 min, not the last wicket or a wicket on the last ball)']];
const ROLES=['3rd umpire','Umpire','Match referee','Reserve umpire','Scorer','Umpire coach','Other'];
const rulesOf=m=>{ m=m||M; return Object.assign({},RULE_BASE,(m&&m.rules)||{}); };
const RL=m=>rulesOf(m);
const roleOf=m=>{ m=m||M; return (m&&m.role)||(S&&S.settings&&S.settings.role)||'3rd umpire'; };
const nameOf=m=>{ m=m||M; return (m&&m.third!=null&&m.third!=='')?m.third:((S&&S.settings&&S.settings.me)||''); };
const compKey=()=>'GEN';
const CP=m=>{ const r=rulesOf(m), nm=r.name||'Match'; return {key:'GEN',name:nm,label:nm,file:nm.replace(/[\\/:*?"<>|]+/g,' ').trim()||'Match',per:r.per,full:r.full,red:r.red,brk:r.brk,maxOut:r.maxOut,xi:r.xi,clOR:'playing conditions',clOR2:'playing conditions',clMap:{},timerNote:'Official timer set to the full innings time ('+fmtD(r.full)+')'}; };
const isBBL=()=>false;
const csFor=()=>CS();
const CS=m=>{ const r=rulesOf(m); return {perOver:r.per,brk:r.brk,fullFinish:r.full,redExtra:r.red}; };
const clx=c=>c;
const drinkOvers=N=>{ const r=RL(); if(!r.dk||N<=r.dkMin) return []; return r.dk>=2?[Math.round(N*0.3),Math.round(N*0.7)]:[Math.floor(N/2)]; };
const dkLenNow=()=>RL().dkLen||120;
const obDec=s=>{ const [o,b]=String(s||'0').split('.'); return (+o||0)+(+b||0)/6; };
const obBalls=s=>{ const [o,b]=String(s||'0').split('.'); return (+o||0)*6+(+b||0); };
'''
cut('/* ---------- Competitions: WBBL|12 and BBL|16', 'const defaultSettings', RULES)
rep("const defaultSettings = ()=>({ players:clone(DATA.players), playersBBL:clone(BBL_SQ), venues:clone(DATA.venues), autoNext:true, skin:'navy', chain:false, sound:false, big:false, lefty:false, runs:false, bbl:clone(BBL_DEF), lastComp:'WBBL', focus:true, lastVenue:'' });",
    "const defaultSettings = ()=>({ teams:{}, venues:[], autoNext:true, skin:'navy', chain:false, sound:false, big:false, lefty:false, runs:false, focus:true, lastVenue:'', me:'', role:'3rd umpire', reportTo:'', reportCc:'', lastRules:null });")
# new match takes the rules used last time
rep("""  const ck=S.settings.lastComp==='BBL'?'BBL':'WBBL', cs=csFor(ck);
  return { id:uid(), created:Date.now(), comp:ck, date:iso, teamA:'', teamB:'', venue:S.settings.lastVenue||'', matchOvers:20, brk:cs.brk,
    inn:[blankInn(cs),blankInn(cs)], dlsOv:null, dlsWk:null, so:[blankSO(),blankSO()], xi:{}, xtra:{}, subs:[] };""",
"""  const rules=Object.assign({},RULE_BASE,S.settings.lastRules||{}), cs={perOver:rules.per,brk:rules.brk,fullFinish:rules.full,redExtra:rules.red};
  return { id:uid(), created:Date.now(), comp:'GEN', rules, date:iso, teamA:'', teamB:'', venue:S.settings.lastVenue||'', matchOvers:rules.overs, brk:rules.brk, role:S.settings.role||'3rd umpire', third:S.settings.me||'',
    inn:[blankInn(cs),blankInn(cs)], so:[blankSO(),blankSO()], xi:{}, xtra:{}, subs:[] };""")
rx(r"  if\(S\.settings\.venueVer!==DATA\.venueVer\).*?S\.settings\.bblSqVer=BBL_SQ_VER; \}\n", '')
rep("  M=S.matches[S.current]; tab=S.tab||'i0'; save(); applyTheme();",
    "  M=S.matches[S.current]; tab=S.tab||'setup'; if(!M.rules) M.rules=Object.assign({},RULE_BASE); save(); applyTheme();")

# ---------------------------------------------------------------- 4. over-rate sums: full innings and wicket allowance from the rules
rep("const base=s1k==null?null:s1k+(N===20?set.fullFinish:N*per+set.redExtra)+(inn.extra||0);",
    "const R0=RL(), base=s1k==null?null:s1k+(N>=R0.overs?set.fullFinish:N*per+set.redExtra)+(inn.extra||0);")
# wickets: 'last3' keeps the old rule; 'icc' = 60 s for each of the 6th-9th wickets; 'none' = no allowance
rep("const wkFor=man=>inn.rWk?Math.max(0,Math.min(180,wkL3*45+man)-man):0, isWkR=a=>/^Wicket Falling/i.test(a.reason||'');",
    "const WKR=R0.wk, wkOn=inn.rWk!==false&&WKR!=='none', wk69=WKR==='icc'?wl.filter((w,x)=>x>=5&&x<=8).length:0;\n  const wkFor=man=>!wkOn?0:WKR==='icc'?wk69*60:Math.max(0,Math.min(180,wkL3*45+man)-man), isWkR=a=>WKR==='last3'&&/^Wicket Falling/i.test(a.reason||'');")
rep("const rdA=inn.rRed?(set.perOver||CP().per):0, dkA=0;", "const rdA=inn.rRed?(set.perOver||CP().per):0, dkA=0;")
rep("""  for(let k=0;k<N;k++){ nW+=wl.filter(w=>w.k===k&&k>=N-3&&!(w.last||(wk>=10&&w===wl[wl.length-1]))).length;
    inn.allow.forEach((a,r)=>{ if(aOv[r]===k&&isWkR(a)) manW+=aCnt[r]; });
    const w=inn.rWk?Math.max(0,Math.min(180,nW*45+manW)-manW):0; alw[k]+=w-wkPrev; wkPrev=w; run+=alw[k]; cumA.push(run); }""",
"""  for(let k=0;k<N;k++){ nW+=WKR==='icc'?wl.filter((w,x)=>w.k===k&&x>=5&&x<=8).length:wl.filter(w=>w.k===k&&k>=N-3&&!(w.last||(wk>=10&&w===wl[wl.length-1]))).length;
    inn.allow.forEach((a,r)=>{ if(aOv[r]===k&&isWkR(a)) manW+=aCnt[r]; });
    const w=!wkOn?0:WKR==='icc'?nW*60:Math.max(0,Math.min(180,nW*45+manW)-manW); alw[k]+=w-wkPrev; wkPrev=w; run+=alw[k]; cumA.push(run); }""")
rep("return {n:cnt[nm], consec:k>0&&norm(ov[k-1].bowler)===nm, over4:cnt[nm]>4}; });",
    "return {n:cnt[nm], consec:k>0&&norm(ov[k-1].bowler)===nm, over4:cnt[nm]>Math.ceil(N/5)}; });")
rep("return {N,aOv,s1,s1k,wk,wkL3,wkEx,", "return {N,aOv,s1,s1k,wk,wkL3:WKR==='icc'?wk69:wkL3,wkEx:WKR==='icc'?0:wkEx,wkRule:WKR,")

# ---------------------------------------------------------------- 5. DLS out (keep innPos, OB_RE, secondStart)
rep("const blankDL=()=>({n1:null,n2:null,pen:null,min:null,s1:[],s2:[]});\n", '')
rep("/* ---------- DLS (port of DLS 5.0 Standard Edition maths) ---------- */", "/* ---------- innings position ---------- */")
cut('const minOv=(d,n1)=>', 'const OB_RE=', '')
cut('function dlsInput(){', 'function secondStart(){', '')
cut('/* ---------- official DLS sheet: photo or typed', 'function bowlSplit(o)', '')
cut('function revDlsPlan(rvc){', 'function sumData(){', '')

# ---------------------------------------------------------------- 6. teams: typed names, saved player lists
rep("const sideTeams=()=>(M.teamA&&M.teamB)?[M.teamA,M.teamB]:TEAMS;", "const sideTeams=()=>[M.teamA,M.teamB].filter(Boolean);")
rep("const sqKey=()=>isBBL()?'playersBBL':'players', adKey=()=>isBBL()?'addedBBL':'added';", "const sqKey=()=>'teams', adKey=()=>'added';")
rep("return isBBL()?(n===11&&!d.bat&&!d.fld)||(n===12&&!!d.bat&&!!d.fld):n===11; };", "return n===RL().xi; };")
# fixtures gone
cut('const fxDate=f=>', 'const fxTime=t=>', '')
cut('function fxUpcoming(){', 'function umpLine(m){', '')
rep("""function umpLine(m){ const u=(m.umps||[]).filter(Boolean); return [u.length?'Umpires: '+u.join(' & '):'', m.third&&u.length?'3rd umpire: '+m.third:'', m.fourth?'4th umpire: '+m.fourth:'', m.referee?'Match referee: '+m.referee:''].filter(Boolean).join(' · '); }""",
"""function umpLine(m){ const u=(m.umps||[]).filter(Boolean), me=nameOf(m), role=roleOf(m); return [u.length?'Umpires: '+u.join(' & '):'', me&&!(role==='Umpire'&&u.includes(me))?role+': '+me:'', m.fourth?'4th umpire: '+m.fourth:'', m.referee&&!(role==='Match referee'&&m.referee===me)?'Match referee: '+m.referee:''].filter(Boolean).join(' · '); }""")

# ---------------------------------------------------------------- 7. powerplay: one fixed block from the rules, worked in balls for a shorter innings
rep("function ppInfo(N){ const p=PP[N]; if(!p) return null; return {fixed:p[0],float:p[1],after:p[2],between:p[3]}; }",
"""function ppInfo(N){ const r=RL(); if(!r.pp) return null; const balls=N>=r.overs?r.pp*6:Math.floor(r.pp*6*N/r.overs); if(!balls) return null; return {balls,fixed:balls/6,ob:Math.floor(balls/6)+(balls%6?'.'+balls%6:''),full:Math.floor(balls/6),part:balls%6,float:0}; }
const ppText=p=>p?(p.part?`first ${p.ob} overs (${p.balls} balls)`:`overs 1–${p.full}`):'none';""")

# ---------------------------------------------------------------- 8. header card: the match details now live on Match setup
cut('function headerCard(i){', 'function lineupCard(i){', r'''function headerCard(i){
  const inn=M.inn[i];
  return `<section class="card"><details class="hdrd" data-i="${i}"${(UI.hdr[i]||!(M.teamA&&M.teamB&&inn.bowling))?' open':''}><summary><span>${RL().name?`<b class="comptag">${esc(RL().name)}</b> `:''}${esc(M.teamA||'Team A')} v ${esc(M.teamB||'Team B')} · bowling: ${esc(inn.bowling||'—')} · ${IN(i)} overs${M.inn[i].N!=null?" (this innings)":""}${(M.umps&&M.umps.some(Boolean))||nameOf()?'<br><small class="note">'+esc(umpLine(M))+'</small>':''}</span></summary>
  ${(!M.teamA||!M.teamB)?`<p class="note" style="margin:8px 0">Add the teams on <button type="button" class="btn ghost sm" data-act="goto-tab" data-b="setup">Match setup</button> first.</p>`:''}<div class="grid">
    <label>Bowling side (inns ${i+1})<select data-p="m.inn.${i}.bowling" data-k="sel">${opts(sideTeams(),inn.bowling,true)}</select></label>
    <label>Target per over (m:ss)<input data-p="m.inn.${i}.perOver" data-k="dur" value="${fmtD(inn.perOver)}"></label>
    <label>Extra over time (m:ss)<input data-p="m.inn.${i}.extra" data-k="dur" value="${fmtD(inn.extra)}"></label>
    <label>Runs adjustment (penalty runs etc.)<input type="number" data-p="m.inn.${i}.adj" data-k="num" value="${inn.adj==null?'':inn.adj}" placeholder="0"></label>
  </div><p class="note" style="margin-top:8px">Teams, ground, start time, overs, officials and the over-rate rules are on <button type="button" class="btn ghost sm" data-act="goto-tab" data-b="setup">Match setup</button>.</p>${(i===0&&M.teamA&&M.teamB&&!inn.bowling)?`<div class="toss"><b>Who's bowling first?</b>${[M.teamA,M.teamB].map(t=>`<button type="button" class="big2" data-act="toss" data-a="${esc(t)}">${esc(t)}</button>`).join('')}</div>`:''}</details><div class="chips" data-b="chips:${i}"></div></section>`;
}

/* ---------- Match setup: teams, ground, timings, length and the over-rate rules for this match ---------- */
function setupView(){
  const r=RL(), st=S.settings, saved=Object.keys(st.teams||{}).sort(), started=M.inn[0].overs[0].start!=null;
  const fld=(lab,html,note)=>`<label>${lab}${html}${note?`<small class="note" style="text-transform:none;letter-spacing:0">${note}</small>`:''}</label>`;
  const dur=(p,v,ph)=>`<input data-p="${p}" data-k="dur" value="${v==null?'':fmtD(v)}" placeholder="${ph||'m:ss'}" inputmode="numeric">`;
  const num=(p,v,mn,mx)=>`<input type="number" inputmode="numeric" min="${mn}" max="${mx}" data-p="${p}" data-k="num" value="${v==null?'':v}">`;
  const chk=(p,v,lab)=>`<label style="flex-direction:row;align-items:center;gap:8px;text-transform:none;font-size:14px;color:var(--ink)"><input type="checkbox" style="width:auto;min-height:0" data-p="${p}" data-k="chk"${v?' checked':''}> ${lab}</label>`;
  const players=t=>t?`<label>${esc(t)} players (optional, one per line)<textarea class="pl" data-p="s.teams.${esc(t)}" data-k="plist" placeholder="Leave empty to type bowlers as you go">${esc(((st.teams||{})[t]||[]).join('\n'))}</textarea></label>`:'';
  const pre=PRESETS.map(p=>`<button type="button" class="chipb${M.preset===p.id?' sel':''}" data-act="preset" data-a="${p.id}">${esc(p.label)}</button>`).join('');
  const ps=PRESETS.find(p=>p.id===M.preset);
  return lockBar()+`<section class="card"><h3>Match setup</h3>
    ${!M.teamA||!M.teamB?'<p class="note">Fill this in before the toss. Everything here is kept with this match, so later changes to your defaults never alter a finished report.</p>':''}
    <div class="grid">
      ${fld('Competition or match name',`<input data-p="m.rules.name" data-k="text" value="${esc(r.name)}" placeholder="e.g. Club T20 final">`)}
      ${fld('Date',`<input type="date" data-p="m.date" data-k="text" value="${esc(M.date)}">`)}
      ${fld('Scheduled start (24-hour, e.g. 19:10)',`<input data-p="m.time" data-k="hm" value="${esc(M.time||'')}" placeholder="hh:mm" inputmode="numeric">`)}
      ${fld('Ground',`<input list="dl-grounds" data-p="m.venue" data-k="text" value="${esc(M.venue||'')}" placeholder="Ground name">`)}
      ${fld('Team A',`<input list="dl-teams" data-p="m.teamA" data-k="team" value="${esc(M.teamA||'')}" placeholder="Team name">`)}
      ${fld('Team B',`<input list="dl-teams" data-p="m.teamB" data-k="team" value="${esc(M.teamB||'')}" placeholder="Team name">`)}
      ${fld('Overs per side',`<select data-p="m.rules.overs" data-k="int"${started?' disabled':''}>${Array.from({length:16},(_,k)=>20-k).map(n=>`<option${n===r.overs?' selected':''}>${n}</option>`).join('')}</select>`,started?'Locked once the match starts – use Reduced overs for rain.':'')}
      ${fld('Players in each XI',num('m.rules.xi',r.xi,1,15))}
    </div>
    ${dl('dl-teams',saved)}${dl('dl-grounds',st.venues||[])}</section>
  <section class="card"><h3>Officials</h3><div class="grid">
      ${fld('Your name (goes on the report)',`<input data-p="m.third" data-k="ump" value="${esc(nameOf())}">`)}
      ${fld('Your role',`<select data-p="m.role" data-k="sel">${opts(ROLES,roleOf(),false)}</select>`)}
      ${fld('Umpire 1',`<input data-p="m.umps.0" data-k="ump" value="${esc((M.umps&&M.umps[0])||'')}" placeholder="On-field">`)}
      ${fld('Umpire 2',`<input data-p="m.umps.1" data-k="ump" value="${esc((M.umps&&M.umps[1])||'')}" placeholder="On-field">`)}
      ${fld('4th / reserve umpire',`<input data-p="m.fourth" data-k="ump" value="${esc(M.fourth||'')}">`)}
      ${fld('Match referee',`<input data-p="m.referee" data-k="ump" value="${esc(M.referee||'')}">`)}
    </div></section>
  <section class="card"><h3>Over-rate rules</h3>
    <p class="note">Start from a preset, then change anything that differs in your playing conditions.</p>
    <div class="chips2 wrap" style="margin:8px 0 10px">${pre}</div>
    ${ps?`<p class="note">${esc(ps.src)}</p>`:''}
    <div class="grid">
      ${fld('Time per over (m:ss)',dur('m.rules.per',r.per),'Sets the target end of each over.')}
      ${fld('Time for a full innings (m:ss)',dur('m.rules.full',r.full),`${r.overs} overs × ${fmtD(r.per)} = ${fmtD(r.overs*r.per)}`)}
      ${fld('Extra time for a reduced innings (m:ss)',dur('m.rules.red',r.red),'Added to overs × time per over when an innings is shortened.')}
      ${fld('Interval between innings (m:ss)',dur('m.rules.brk',r.brk))}
      ${fld('Wicket allowance',`<select data-p="m.rules.wk" data-k="sel">${WK_RULES.map(([k,l])=>`<option value="${k}"${r.wk===k?' selected':''}>${esc(l)}</option>`).join('')}</select>`)}
      ${fld('Drinks breaks each innings',`<select data-p="m.rules.dk" data-k="int">${[[0,'None'],[1,'One, mid-innings'],[2,'Two (after 30% and 70% of the overs)']].map(([k,l])=>`<option value="${k}"${r.dk===k?' selected':''}>${l}</option>`).join('')}</select>`)}
      ${r.dk?fld('Drinks allowance each (m:ss)',dur('m.rules.dkLen',r.dkLen)):''}
      ${r.dk?fld('No drinks in an innings of this many overs or fewer',num('m.rules.dkMin',r.dkMin,0,20)):''}
      ${fld('Unserved penalty time cap (minutes)',num('m.rules.penMaxMin',r.penMaxMin,1,120),'Laws of Cricket: 90 (24.2.3).')}
    </div>
    <p style="margin-top:10px">${chk('m.rules.redAllow',r.redAllow,'Add one over’s time as an allowance when an innings is reduced')}</p></section>
  <section class="card"><h3>Fielding restrictions and the in-match penalty</h3><div class="grid">
      ${fld('Powerplay overs in a full innings',num('m.rules.pp',r.pp,0,20),'Shorter innings get the same share, worked in balls.')}
      ${fld('Max fielders outside the circle in the powerplay',num('m.rules.ppOut',r.ppOut,0,9))}
      ${fld('Max fielders outside the circle in other overs',num('m.rules.maxOut',r.maxOut,0,9))}
      ${r.penOn?fld('Max fielders outside after the over-rate penalty',num('m.rules.penOut',r.penOut,0,9)):''}
    </div><p style="margin-top:10px">${chk('m.rules.penOn',r.penOn,'In-match over-rate penalty: fewer fielders outside if the innings isn’t finished by the finish time')}</p></section>
  <section class="card"><h3>Rain and reduced overs</h3><div class="grid">
      ${fld('Minimum overs per side for a result',num('m.rules.minOv',r.minOv,1,20))}
      ${fld('Interval cut to (m:ss) after a delay',dur('m.rules.intRed',r.intRed))}
      ${fld('…once this many minutes are lost (0 = never)',num('m.rules.intThr',r.intThr,0,240))}
    </div></section>
  <section class="card"><h3>Extra panels</h3><p style="display:flex;flex-wrap:wrap;gap:18px">${chk('m.rules.so',r.so,'Super Over')}${chk('m.rules.drs',r.drs,'Player reviews (DRS)')}</p></section>
  ${M.teamA||M.teamB?`<section class="card"><h3>Players</h3><p class="note">Saved for these team names, so they’re ready next time. Bowler and fielder buttons use them.</p><div class="two">${players(M.teamA)}${players(M.teamB)}</div></section>`:''}
  <p style="margin:0 4px 16px"><button class="btn" data-act="goto-tab" data-b="i0">Go to the 1st innings →</button></p>`;
}

''')

# ---------------------------------------------------------------- 9. line-up and innings table
rep("""Starting XI${ok?' ✓ both teams set':' – tap the 11 players for each team'}""", """Starting XI${ok?' ✓ both teams set':' – tap the '+RL().xi+' players for each team'}""")
rep("""const inn=M.inn[i], N=IN(i), pp=ppInfo(N), fp=parseRange(inn.fp);
  let rows='';""", """const inn=M.inn[i], N=IN(i), pp=ppInfo(N);
  let rows='';""")
rep("""const tags=(pp&&n<=pp.fixed?'<small>PP</small>':'')+(fp&&n>=fp[0]&&n<=fp[1]?'<small style="color:var(--warn)">FP</small>':'');""",
    """const tags=(pp&&(n-1)*6<pp.balls?'<small>PP</small>':'');""")
rep("""<input type="checkbox" style="width:auto;min-height:0" data-p="m.inn.${i}.rWk" data-k="chk"${inn.rWk?' checked':''}> Wickets in last 3 overs: 45 s each, max 3 min – not the last wicket or a wicket on the last ball (<span data-b="wkn:${i}"></span>)</label></td><td data-b="wka:${i}"></td><td></td></tr>""",
    """<input type="checkbox" style="width:auto;min-height:0" data-p="m.inn.${i}.rWk" data-k="chk"${inn.rWk!==false&&RL().wk!=='none'?' checked':''}${RL().wk==='none'?' disabled':''}> ${RL().wk==='icc'?'Wickets: 1 min for each of the 6th–9th wickets':RL().wk==='last3'?'Wickets in last 3 overs: 45 s each, max 3 min – not the last wicket or a wicket on the last ball':'No wicket allowance in this match (Match setup)'} (<span data-b="wkn:${i}"></span>)</label></td><td data-b="wka:${i}"></td><td></td></tr>""")
rep("""<p class="note" style="margin-top:8px">Time to bowl = Time on + time spent off (penalty time capped at 40 minutes).</p>""",
    """<p class="note" style="margin-top:8px">Time to bowl = Time on + time spent off (unserved penalty time capped at ${RL().penMaxMin} minutes – Match setup).</p>""")
rx(r"""    <ul class="rules" style="margin:12px 0 0;padding-left:18px">.*?      </ul>""",
"""    <ul class="rules" style="margin:12px 0 0;padding-left:18px">
      <li>Fielders outside the fielding restriction area: powerplay ${ppText(ppInfo(IN(i)))} max ${RL().ppOut}; other overs max ${RL().maxOut}${RL().penOn?`; after the over-rate penalty max ${RL().penOut}`:''} (Match setup)</li>
      <li>At the instant of delivery, no more than 2 fielders other than the wicket-keeper behind the popping crease on the on side (Law 28.4)</li>
      <li>A fielder who is off the field can’t bowl until they have been back on for the same playing time (Law 24.2). Not for an external blow or another wholly acceptable reason – illness and internal injury don’t count (Law 24.3)</li>
      <li>Over rate: finish time is ${fmtD(CS().fullFinish)} of playing time plus allowances (reduced innings: overs × ${fmtD(CS().perOver)}${CS().redExtra?' + '+fmtD(CS().redExtra):''}).${RL().penOn?` If the innings isn’t finished in time, from the next over max ${RL().penOut} fielders outside the circle.`:''}</li>
      </ul>""")
rep("""<label style="flex-direction:row;align-items:center;gap:8px;text-transform:none;font-size:13px;color:var(--ink)"><input type="checkbox" style="width:auto;min-height:0" data-p="m.inn.${i}.rRed" data-k="chk"${inn.rRed?' checked':''}> Reduced overs: 1 over allowance, ${fmtD(CS().perOver)}</label>""",
    """<label style="flex-direction:row;align-items:center;gap:8px;text-transform:none;font-size:13px;color:var(--ink)"><input type="checkbox" style="width:auto;min-height:0" data-p="m.inn.${i}.rRed" data-k="chk"${inn.rRed?' checked':''}> Reduced overs: 1 over allowance, ${fmtD(CS().perOver)} (only if your playing conditions give it)</label>""")

# ---------------------------------------------------------------- 10. field banner
cut('function fieldBanner(i,c){', 'function liveHTML(i){', r'''function fieldBanner(i,c){
  const N=c.N, n=c.cur; if(n>N) return '';
  const r=RL(), pp=ppInfo(N), inn=M.inn[i], pen=r.penOn&&c.keys&&inn.overs[0].start!=null&&nowSec()>c.keys.finish&&N>=10;
  let txt=`Max ${r.maxOut} fielders outside the circle`, cls='';
  if(pp&&n*6<=pp.balls){ txt=`Powerplay (over ${n} of ${pp.ob}) – max ${r.ppOut} outside`; cls='fx2'; }
  else if(pp&&(n-1)*6<pp.balls){ txt=`Powerplay ends after ball ${pp.balls-(n-1)*6} of this over – max ${r.ppOut} outside until then, then ${r.maxOut}`; cls='fx2'; }
  if(pen) { txt=`⚠ Past the finish time – over-rate penalty: max ${r.penOut} outside from the next over`; cls='fxa'; }
  return `<div class="fbar ${cls}" id="fbar"><span class="ft">${txt}</span></div>`;
}
''')

# ---------------------------------------------------------------- 11. live panel: target from the 1st innings score (or a revised target typed in), drinks from the rules
cut('  const dls=i===1?dlsState():null;', '  const mid=Math.floor(N/2); let drinkBar=\'\';', r'''  const scoreNow=`<div class="stat tgtbox scorebig"><small>Score${c.anyBall?' · '+innPos(i).ob+' ov':''}</small><b>${c.R}/${c.wk}</b>${+inn.adj?`<small>incl. ${+inn.adj>0?'+':''}${+inn.adj} adj.</small>`:''}</div>`;
  const RUNS=S.settings.runs!==false, s1Box=(RUNS&&c.anyBall)?scoreNow:`<label class="stat scorebox"><small>1st innings score</small><input type="number" inputmode="numeric" min="0" max="400" data-p="m.s1Runs" data-k="num" value="${M.s1Runs==null?'':M.s1Runs}" placeholder="runs"></label>`;
  let tgtStat='';
  if(i===0) tgtStat=(RUNS&&c.anyBall)?scoreNow+((done||c.wk>=10)?`<div class="stat reqbox"><small>Target for 2nd innings</small><b>${c.R+1}</b></div>`:''):((done||c.wk>=10)?s1Box:'');
  else {
    const runs=(RUNS&&c.anyBall)?c.R:M.s2Runs, scoreBox=(RUNS&&c.anyBall)?scoreNow:`<label class="stat scorebox"><small>Score</small><input type="number" inputmode="numeric" min="0" max="400" data-p="m.s2Runs" data-k="num" value="${runs==null?'':runs}" placeholder="runs"></label>`;
    const rev=M.tgt!=null&&M.tgt!=='', target=rev?+M.tgt:(M.s1Runs!=null?M.s1Runs+1:null);
    const tbox=`<label class="stat tgtbox"><small>Target${rev?' (revised)':''}</small><input type="number" inputmode="numeric" min="1" max="500" data-p="m.tgt" data-k="num" value="${rev?M.tgt:''}" placeholder="${M.s1Runs!=null?M.s1Runs+1:'runs'}" title="Type a revised target if the umpires or scorers give one"></label>`;
    if(M.s1Runs==null&&!rev) tgtStat=s1Box+tbox;
    else {
      const ballsLeft=Math.max(0,N*6-obBalls(innPos(1).ob)), need=(runs!=null&&target!=null)?target-runs:null;
      let req='';
      if(need!=null) req=need<=0?`<div class="stat reqbox won"><small>Required</small><b>Target reached</b></div>`:`<div class="stat reqbox"><small>Required</small><b>${need} <span>off ${ballsLeft} ball${ballsLeft===1?'':'s'}</span></b></div>`;
      tgtStat=tbox+scoreBox+req;
    }
  }
''')
rx(r"""  const mid=Math\.floor\(N/2\); let drinkBar='';\n  if\(!done&&N>15\)\{.*?\n(?=  const stopBig=)""", r'''  let drinkBar='';
  { const DO=drinkOvers(N), taken=inn.allow.filter(a=>a.auto==='drinks').length, due=DO[taken], L=dkLenNow();
    if(!done&&(DO.length||inn.drinksAt)){ const nw0=nowSec();
      if(inn.drinksAt&&inn.drinksAt+L>nw0) drinkBar=`<div class="fbar drinkbar on"><b>🥤 Drinks break</b><span>${fmtD(L)} allowance added · back to play in</span><b class="lcd" data-target="${inn.drinksAt+L}">–</b></div>`;
      else if(due!=null&&(n===due+1||(n===due&&legal>=3))) drinkBar=`<div class="fbar drinkbar"><b>🥤 Drinks break ${n===due+1?'due now (end of over '+due+')':'due at the end of this over'}</b><button type="button" class="big2 drink" data-act="drinks" data-a="${i}">Start drinks break · +${fmtD(L)}</button><small>Check your playing conditions for when drinks are taken after a wicket.</small></div>`; } }
''')
rep("${status}${captBtn}${dlsStat}<div class=\"stat alwstat\">", "${status}${captBtn}${tgtStat}<div class=\"stat alwstat\">")
# the above-shoulder counter is a playing condition, not a Law: take it off the ball panel
rx(r"function fsdHTML\(i,n\)\{.*?\n(?=function fsdComment)", "function fsdHTML(i,n){ return `<div class=\"fsdrow\"><button type=\"button\" class=\"bb2 penb\" data-act=\"pen-open\" data-a=\"${i}\"><span>⚖ Penalty</span><small>5 runs / warning / No ball</small></button></div>`; }\n")

# chips
rep("""  const pp=ppInfo(c.N); if(pp) arr.push(`<span class="chip">PP: ${pp.fixed} fixed${pp.float?`, ${pp.float} Surge after ov ${pp.after}`:''}</span>`);
  if(i===1&&M.dlsOff) arr.push(`<span class="chip warn">Official DLS target ${M.dlsOff.target}${offStale()?' · ⚠ check for a new sheet':''}</span>`);
  else if(i===1){ const d=dlsState(); if(d.r&&!d.r.err) arr.push(`<span class="chip warn">DLS target ${d.r.target}${d.par?` · par ${d.par.next} (${esc(d.ov)} ov, ${d.wk} wkt)`:''}</span>`); }""",
"""  const pp=ppInfo(c.N); if(pp) arr.push(`<span class="chip">Powerplay: ${ppText(pp)}</span>`);
  if(i===1&&M.tgt!=null&&M.tgt!=='') arr.push(`<span class="chip warn">Revised target ${esc(M.tgt)}</span>`);""")
rep("bad.push('over '+(k+1)+': '+o.bowler+' has bowled more than 4 overs')", "bad.push('over '+(k+1)+': '+o.bowler+' has bowled more than '+Math.ceil(c.N/5)+' overs')")
rep("""  return h+'</div><p class="note" style="margin:8px 0 0">If the innings isn’t finished by the finish time, from the next delivery a maximum of 2 fielders may be outside the fielding restriction area (cl. '+CP().clOR+').</p>';""",
    """  return h+'</div>'+(RL().penOn?'<p class="note" style="margin:8px 0 0">If the innings isn’t finished by the finish time, from the next over a maximum of '+RL().penOut+' fielders may be outside the fielding restriction area.</p>':'');""")
rep("function syncScores(){ if(S.settings.runs===false) return; const a=CC[0], b=CC[1];", "function syncScores(){ if(S.settings.runs===false) return; const a=CC[0], b=CC[1];")

# drinks
rep("""function addDrinks(i){ const inn=M.inn[i]; if(IN(i)<=15||inn.allow.some(a=>a.auto==='drinks')) return false;
  let e=inn.allow.find(a=>a.start==null&&a.stop==null&&a.min==null&&!a.reason); if(!e){ e=blankAllow(); inn.allow.push(e); }
  e.reason='Drinks'; e.min=1.5; e.auto='drinks'; e.at=nowSec(); inn.drinksAt=nowSec(); return true; }""",
"""function addDrinks(i){ const inn=M.inn[i]; if(inn.allow.filter(a=>a.auto==='drinks').length>=drinkOvers(IN(i)).length) return false;
  let e=inn.allow.find(a=>a.start==null&&a.stop==null&&a.min==null&&!a.reason); if(!e){ e=blankAllow(); inn.allow.push(e); }
  e.reason='Drinks'; e.min=dkLenNow()/60; e.auto='drinks'; e.at=nowSec(); inn.drinksAt=nowSec(); return true; }""")
rx(r"// cl\. 11\.4\.1: drinks at the end.*?\nfunction autoDrinks\(i,overNo,wicket\)\{[^\n]*\n",
"""// drinks at the end of the over(s) set on Match setup
function autoDrinks(i,overNo,wicket){ const DO=drinkOvers(IN(i)), inn=M.inn[i], taken=inn.allow.filter(a=>a.auto==='drinks').length; if(DO[taken]!==overNo) return; if(addDrinks(i)){ beep(2,700,.15); setTimeout(()=>toast('End of over '+overNo+' – drinks, clocks paused '+fmtD(dkLenNow())),60); } }
""")
rep("const DKLEN=90;", "")
t_ = None
t = t.replace('DKLEN', 'dkLenNow()')
rep("else if(a.auto==='drinks'&&inn.drinksAt>=o.start) el-=90; });", "else if(a.auto==='drinks'&&inn.drinksAt>=o.start) el-=dkLenNow(); });")

# ---------------------------------------------------------------- 12. rain tool works from the match rules
rx(r"const WB=new Proxy\(\{\},\{get:\(t,k\)=>\{[^\n]*\n", """const WB=new Proxy({},{get:(t,k)=>{ const r=RL(), mpo=r.per/60, net=Math.round(2*r.overs*r.per/60);
  return {mpo:Math.round(mpo*100)/100, net, int:Math.round(r.brk/60), intRed:Math.round(r.intRed/60), intThr:r.intThr>0?r.intThr:Infinity, max:r.overs, minOv:r.minOv, window:net+Math.round(r.brk/60), five:Math.floor(r.minOv*mpo)}[k]; }});
""")
rx(r"const bblRuleNote=\(\)=>\{[^\n]*\n", '')
rep("const plan=restart!=null?eqPlan(target,restart,B,I0,interval)", "const plan=restart!=null?eqPlan(target,restart,B,I0,interval)")
rep("  // Latest first ball for a 5-over match (CA WBBL interpretation 18 + 10 + 18 = 46 min)\n", "  // Latest first ball for a match of the minimum length: two innings of that length plus the shortened interval\n")
rep("const inp=dlsInput(), Hs=Math.min(WB.max,R.h2!=null?R.h2:inp.n2);", "const Hs=Math.min(WB.max,R.h2!=null?R.h2:(M.inn[1].N!=null?M.inn[1].N:M.matchOvers));")
rx(r"""  let sc='';\n  if\(i===1&&M\.dlsS1!=null\)\{.*?\n(?=  return `<div class="rstbox">)""", """  let sc='';
  if(i===1){ const c1=CC[1], RUNS=S.settings.runs!==false&&c1.anyBall, runs=RUNS?c1.R:M.s2Runs;
    sc=`<div class="rstscore"><label><small>Score at the stoppage</small>${RUNS?`<b class="rbig">${runs}/${c1.wk}</b>`:`<input type="number" inputmode="numeric" min="0" max="400" data-p="m.s2Runs" data-k="num" value="${runs==null?'':runs}" placeholder="runs">`}</label><span class="note">Any revised target comes from the match officials – type it in the Target box.</span></div>`; }
""")
rep("""${c.J<WB.minOv?'<span class="chip warn">Under 5 overs – no match</span>':''}""", """${c.J<WB.minOv?'<span class="chip warn">Under '+WB.minOv+' overs – no match</span>':''}""")
rep("""${P.overs<WB.minOv?'<span class="chip warn">Under 5 overs – no match</span>':''}""", """${P.overs<WB.minOv?'<span class="chip warn">Under '+WB.minOv+' overs – no match</span>':''}""")
rx(r"function chennaiNote\(\)\{[^\n]*\n", "function chennaiNote(){ return ''; }\n")
rep("""max="20" data-p="m.rev.h2" data-k="num\"""", """max="${RL().overs}" data-p="m.rev.h2" data-k="num\"""")
rep("""<h3>Late start – latest first ball for a 5-over match</h3>""", """<h3>Late start – latest first ball for a ${WB.minOv}-over match</h3>""")
rep("""<p class="note">${CP().lateNote}${isBBL()?bblRuleNote():''}""", """<p class="note">${WB.five} + ${WB.intRed} + ${WB.five} = ${WB.five*2+WB.intRed} minutes inside the ${WB.window}-minute window from the scheduled start (two ${WB.minOv}-over innings and the shortened interval). Confirm with the match referee.""")
rep("<h3>Reduced overs · ${CP().name} · late start / 1st innings</h3>", "<h3>Reduced overs · late start / 1st innings</h3>")
rep("A late start is a stoppage from the scheduled start to the first ball. Worked in whole minutes, Appendix J.1.1.</p>", "A late start is a stoppage from the scheduled start to the first ball. Worked in whole minutes.</p>")
rep("""<em>${valid?'✓ Valid match – at least 5 overs':'✗ Under 5 overs – not a match'}</em>""", """<em>${valid?'✓ Valid match – at least '+WB.minOv+' overs':'✗ Under '+WB.minOv+' overs – not a match'}</em>""")
rep("<span>Termination check (J.1.2): ", "<span>Termination check: ")
rep("<span>The 1st innings ends. The 2nd innings is ${c.term.S} overs (J.1.3).</span>", "<span>The 1st innings ends. The 2nd innings is ${c.term.S} overs.</span>")
rep("<h3>Working (Appendix J.1.1)</h3>", "<h3>Working</h3>")
rep("<div>Extra time (D) – none in ${CP().name}, cl. 12.6</div><div>0</div><div>From reduced interval (E) – cl. 11.3.3</div>", "<div>Extra time (D) – not used here</div><div>0</div><div>From reduced interval (E)</div>")
rep("<h3>Reduced overs · ${CP().name} · 2nd innings</h3>", "<h3>Reduced overs · 2nd innings</h3>")
rep("never from an already-reduced figure (Appendix J.1.4). Additional time = any time within the stoppage that doesn't count as lost, e.g. the 2nd innings started early (cl. 13.7.2.2.2).</p>", "never from an already-reduced figure. Additional time = any time within the stoppage that doesn't count as lost, e.g. the 2nd innings started early.</p>")
rep("""<em>${valid?'✓ Valid match – at least 5 overs (cl. 13.7.2.2.3)':'✗ Under 5 overs – not a match'}</em>""", """<em>${valid?'✓ Valid match – at least '+WB.minOv+' overs':'✗ Under '+WB.minOv+' overs – not a match'}</em>""")
rep("""<span class="chip warn">Play must resume by ${fmtHM(c.latest5)} for a 5-over innings</span>""", """<span class="chip warn">Play must resume by ${fmtHM(c.latest5)} for a ${WB.minOv}-over innings</span>""")
rep("<h3>Working (Appendix J.1.4)</h3>", "<h3>Working</h3>")
rep("const ok=!c.none&&c.v!=null&&!(mode===2&&c.exceeds), rvc=ok?Math.min(c.v,20):null;", "const ok=!c.none&&c.v!=null&&!(mode===2&&c.exceeds), rvc=ok?Math.min(c.v,RL().overs):null;")
rep("""${ppSummaryHTML(Math.max(5,rvc))}
      <p style="margin-top:14px"><button class="btn" data-act="rev-apply" data-b="${rvc}"${rvc<5?' disabled':''}>Apply ${rvc} overs (over rate, powerplays, bowlers, drinks + DLS)</button>${(()=>{ const pl=revDlsPlan(rvc); return pl?`<br><span class="note">DLS will get: ${esc(pl.text)}</span>`:''; })()}</p></section>`;""",
"""${ppSummaryHTML(Math.max(1,rvc))}
      <p style="margin-top:14px"><button class="btn" data-act="rev-apply" data-b="${rvc}"${rvc<WB.minOv?' disabled':''}>Apply ${rvc} overs (over rate, powerplays, bowlers, drinks)</button><br><span class="note">Any revised target comes from the match officials – type it in the Target box on the 2nd innings.</span></p></section>`;""")
rep("""  return body+(mode===1?lateCard:'')+`<p class="note">${CP().revSrc} Confirm any revision with the match referee.</p>`;""",
    """  return body+(mode===1?lateCard:'')+`<p class="note">Worked from the rules on Match setup (${fmtD(RL().per)} an over, ${fmtD(RL().brk)} interval, minimum ${RL().minOv} overs a side). Confirm any revision with the match referee.</p>`;""")
rep("""function ppSummaryHTML(o){ const p=ppInfo(o), w=ppWin(o); if(!p) return '';
  return `<div class="kv ppkv"><div>Fixed powerplay</div><div>Overs 1–${p.fixed}</div><div>Power Surge</div><div>${w?`${w.float} over${w.float>1?'s':''}, start from over ${w.lo} to ${w.hi}`:'None'}</div><div>Max overs per bowler</div><div>${Math.ceil(o/5)}</div><div>Bowling split</div><div>${bowlSplit(o)}</div><div>Drinks break</div><div>${o>15?'Yes – mid-way (cl. 11.4.1.1)':'No (15 overs or less)'}</div><div>Over-rate penalty</div><div>${o>=10?'Applies':'Not applied – under 10 overs'}</div></div>`; }""",
"""function ppSummaryHTML(o){ const p=ppInfo(o), DO=drinkOvers(o);
  return `<div class="kv ppkv"><div>Powerplay</div><div>${ppText(p)}</div><div>Max overs per bowler</div><div>${Math.ceil(o/5)}</div><div>Bowling split</div><div>${bowlSplit(o)}</div><div>Drinks</div><div>${DO.length?'After over '+DO.join(' and '):'None'}</div>${RL().penOn?`<div>Over-rate penalty</div><div>${o>=10?'Applies':'Check your playing conditions – often not used under 10 overs'}</div>`:''}</div>`; }""")

# powerplay tool
cut('function ppWin(N){', '/* ---------- Super Over (Appendix G)', r'''function ppWin(N){ return null; }
function ppView(){
  const N=M.matchOvers, sel=UI.ppOv||N, r=RL(), p=ppInfo(sel), top=r.overs;
  const step=`<div class="ppstep"><button class="sm2" data-act="pp-ov" data-a="${Math.max(1,sel-1)}"${sel<=1?' disabled':''}>−</button><b>${sel}</b><span>overs</span><button class="sm2" data-act="pp-ov" data-a="${Math.min(top,sel+1)}"${sel>=top?' disabled':''}>+</button>${sel!==N?`<button class="chipb" data-act="pp-ov" data-a="${N}">Back to this match (${N})</button>`:'<span class="note">this match</span>'}</div>`;
  const summ=`<div class="kv ppkv">
      <div>Powerplay</div><div>${ppText(p)}${p?' · max '+r.ppOut+' outside':''}</div>
      <div>All other overs</div><div>Max ${r.maxOut} outside</div>
      <div>Max overs per bowler</div><div>${Math.ceil(sel/5)}</div>
      <div>Bowling split</div><div>${bowlSplit(sel)}</div></div>`;
  let rows=''; for(let n=top;n>=1;n--){ const q=ppInfo(n);
    rows+=`<tr class="${n===sel?'hl':''}" data-act="pp-ov" data-a="${n}" style="cursor:pointer"><td><b>${n}</b>${n===N?' <span class="tag">match</span>':''}</td><td>${q?q.ob:'—'}</td><td>${Math.ceil(n/5)}</td></tr>`; }
  return `<section class="card"><h3>Powerplays</h3>${step}${summ}</section>
    <section class="card"><h3>Reference table</h3><div class="scroll"><table><thead><tr><th>Overs</th><th>Powerplay overs</th><th>Max / bowler</th></tr></thead><tbody>${rows}</tbody></table></div>
    <p class="note" style="margin-top:8px">${r.pp?`A ${r.overs}-over innings has ${r.pp} powerplay overs; a shorter innings gets the same share, worked in balls and rounded down (Match setup). Check your playing conditions – some use their own table.`:'No powerplay set for this match (Match setup).'}</p></section>`;
}
''')

# ---------------------------------------------------------------- 13. Super Over and reviews follow the setup
rep("""<b>Super Over ${n} is tied.</b> Finals: keep playing Super Overs until there is a winner (${gc('13.2')}), unless Cricket Australia has limited the number. Home &amp; away: the match is a tie (${gc('13.1')}).</p><button type="button" class="big2" data-act="so-add">+ Super Over ${n+1} (finals)</button>""",
    """<b>Super Over ${n} is tied.</b> Your playing conditions say whether another Super Over is played or the match is a tie.</p><button type="button" class="big2" data-act="so-add">+ Super Over ${n+1}</button>""")
rep("""<p class="note">Appendix G: the team batting second in the match bats first in the Super Over (${gc(9)}). Each side faces one over, or until 2 wickets fall. One unsuccessful player review per team per innings in each Super Over (${gc(10)}). Subsequent Super Overs start 5 minutes after the one before (${gc('13.2.1')}). Finals: 30 minutes extra time in total, from the start of the first Super Over (${gc(2)}).</p>`""",
    """<p class="note">Usually the team batting second in the match bats first in the Super Over, and each side faces one over or until 2 wickets fall. Check your playing conditions for the order, reviews, time between Super Overs and what happens after a tie.</p>`""")
rep("const curFx=()=>FIX.concat(BFIX).find(f=>f.id===M.fx)||null;\nconst noDRS=()=>{ const f=curFx(); return !!(f&&f.drs===false); };",
    "const curFx=()=>null;\nconst noDRS=()=>!RL().drs;")
rx(r"function chkItems\(\)\{.*?\{k:'ipad',l:'iPad charged or on charge'\} \]; \}",
"""function chkItems(){ const tm=[M.teamA,M.teamB], r=RL();
  return [
    {k:'setup',l:'Match setup checked against this match’s playing conditions'},
    {k:'timer',l:CP().timerNote},
    ...(r.drs?[{k:'drs',l:'Player reviews (DRS) working – reviews tracked'}]:[]),
    {k:'xi',l:'Starting XIs entered after the toss',auto:tm.every(t=>t&&xiOk(t))},
    {k:'bowl',l:'Bowling side chosen',auto:!!M.inn[0].bowling},
    {k:'radio',l:'Radio check with the umpires'},
    {k:'ipad',l:'Device charged or on charge'} ]; }""")

# ---------------------------------------------------------------- 14. over-rate report: plain wording, any address
rep("const TEAM_FULL={Heat:'Brisbane Heat',Hurricanes:'Hobart Hurricanes',Renegades:'Melbourne Renegades',Scorchers:'Perth Scorchers',Sixers:'Sydney Sixers',Stars:'Melbourne Stars',Strikers:'Adelaide Strikers',Thunder:'Sydney Thunder'};", "const TEAM_FULL={};")
rep("const e=esc, D=sumData(), fx=FIX.find(f=>f.id===M.fx), no=fx&&fx.no, RUNS=S.settings.runs!==false;", "const e=esc, D=sumData(), no=null, RUNS=S.settings.runs!==false;")
rep("const r=i===0?(M.dlsS1!=null?M.dlsS1:(RUNS&&c.anyBall?c.R:null))", "const r=i===0?(M.s1Runs!=null?M.s1Runs:(RUNS&&c.anyBall?c.R:null))")
rep("In-game over-rate penalty not applied.`", "${RL().penOn?'In-match over-rate penalty not applied.':''}`")
rep("(allowances ${fmtD(d.c.tot)}). In-game over-rate penalty applied from the next delivery after ${T(k.finish)} (cl. 12.7.3).`; };", "(allowances ${fmtD(d.c.tot)}).${RL().penOn?' In-match over-rate penalty applied after '+T(k.finish)+'.':''}`; };")
rep("""+(c.wkA?`<tr><td class=l>Wickets in last 3 overs (${c.wkL3} counted${c.wkEx?', '+c.wkEx+' excluded':''})</td>""",
    """+(c.wkA?`<tr><td class=l>${c.wkRule==='icc'?'6th–9th wickets ('+c.wkL3+' × 1 min)':'Wickets in last 3 overs ('+c.wkL3+' counted'+(c.wkEx?', '+c.wkEx+' excluded':'')+')'}</td>""")
rep("<h1>${M.practice?'PRACTICE – NOT FOR CA – ':''}${CP().label} Over-Rate Report${no?' – Match '+no:''}</h1>", "<h1>${M.practice?'PRACTICE – ':''}${RL().name?e(RL().name)+' ':''}Over-Rate Report</h1>")
rep("Finish time = innings start + ${fmtD(CS().fullFinish)} playing time + allowances (cl. ${CP().clOR}).", "Finish time = innings start + ${fmtD(CS().fullFinish)} playing time + allowances (reduced innings: overs × ${fmtD(CS().perOver)}${CS().redExtra?' + '+fmtD(CS().redExtra):''}).")
rep("Wicket allowance 45 s per wicket in the last 3 overs, max 3 min, excluding the last wicket of the innings and a wicket on the last ball (cl. 12.8.2.4).</div>", "${RL().wk==='icc'?'Wicket allowance: 1 min for each of the 6th–9th wickets.':RL().wk==='last3'?'Wicket allowance: 45 s per wicket in the last 3 overs, max 3 min, not the last wicket or a wicket on the last ball.':''}</div>")
rep("<footer>Prepared by ${e(M.third||THIRD)} (3rd umpire) from the match running sheet.</footer>", "<footer>Prepared by ${e(nameOf()||'—')} (${e(roleOf())}) from the match running sheet.</footer>")
rep("function caReportName(){ return `${CP().file} Over-Rate Report - ${M.teamA||'Team A'} v ${M.teamB||'Team B'} ${M.date}.pdf`; }",
    "function caReportName(){ return `${RL().name?CP().file+' ':''}Over-Rate Report - ${M.teamA||'Team A'} v ${M.teamB||'Team B'} ${M.date}.pdf`; }")
rx(r"function caMailParts\(\)\{.*?\n(?=const splitMails)",
"""function caMailParts(){ const D=sumData();
  const dt=(()=>{ try{ return new Date(M.date+'T12:00:00').toLocaleDateString(undefined,{weekday:'long',day:'numeric',month:'long',year:'numeric'}); }catch(x){ return M.date; } })();
  const title=`${tFull(M.teamA)} v ${tFull(M.teamB)}`;
  const lines=D.filter(d=>d.c.s1!=null).map(d=>`Innings ${d.i+1} (${tFull(d.inn.bowling)} bowling): ${d.result}.`);
  return {subject:`${RL().name?RL().name+' ':''}Over-Rate Report – ${title}, ${M.date.split('-').reverse().join('/')}`,
    body:`Hi,\\n\\nPlease find attached the over-rate report for ${title}${M.venue?' at '+M.venue.split(',')[0]:''} on ${dt}.\\n\\n${lines.join('\\n')}\\n\\nRegards,\\n${nameOf()}\\n${roleOf()}`}; }
""")
rep("function caMail(){ if(M.practice){ toast('Practice match – nothing to send to CA'); return; } const p=caMailParts(); appPost({type:'pdfmail',name:caReportName(),html:caReportHTML(),to:splitMails(S.settings.caTo),cc:splitMails(S.settings.caCc),subject:p.subject,body:p.body}); toast('Making the PDF…'); }",
    "function caMail(){ if(M.practice){ toast('Practice match – nothing to send'); return; } const p=caMailParts(), to=splitMails(S.settings.reportTo), cc=splitMails(S.settings.reportCc);\n  if(APP()){ appPost({type:'pdfmail',name:caReportName(),html:caReportHTML(),to,cc,subject:p.subject,body:p.body}); toast('Making the PDF…'); return; }\n  caReport(); setTimeout(()=>{ location.href='mailto:'+encodeURIComponent(to.join(','))+'?'+(cc.length?'cc='+encodeURIComponent(cc.join(','))+'&':'')+'subject='+encodeURIComponent(p.subject)+'&body='+encodeURIComponent(p.body.replace('Please find attached','Attached is')); },900); toast('Save the report as a PDF, then attach it to the email'); }")

# ---------------------------------------------------------------- 15. summary
rep("""    ${ap?'<button class="btn" data-act="ca-mail">✉ Email CA report</button>':''}<button class="btn${ap?' ghost':''}" data-act="ca-report">CA report (PDF)</button>""",
    """    <button class="btn" data-act="ca-mail">✉ Email report</button><button class="btn ghost" data-act="ca-report">Report (PDF)</button>""")
rep("title=\"Locks the times once the game is done, so a stray tap can’t change what you send to CA\"", "title=\"Locks the times once the game is done, so a stray tap can’t change the report\"")
rep("${M.locked?'':'<p class=\"note sumnote\">Finalise once the game is done – it locks the times so a stray tap can’t change what you send to CA.</p>'}",
    "${M.locked?'':'<p class=\"note sumnote\">Finalise once the game is done – it locks the times so a stray tap can’t change the report.</p>'}")
rep("${ap&&!S.settings.caTo?'<p class=\"note sumnote\">Add the CA email address in Settings → CA report email to fill in the “To” line automatically.</p>':''}",
    "${!S.settings.reportTo?'<p class=\"note sumnote\">Add the address the report goes to in Settings → Report email to fill in the “To” line.</p>':''}${ap?'':'<p class=\"note sumnote\">In a browser, Email report opens the report to save as a PDF and starts an email for you to attach it to.</p>'}")
rep("${M.time?' '+fxTime(M.time):''}${M.venue?' · '+esc(M.venue):''} · ${M.matchOvers} overs${M.umps?'<br>'+esc(umpLine(M)):''}</p>`;",
    "${M.time?' '+fxTime(M.time):''}${M.venue?' · '+esc(M.venue):''} · ${M.matchOvers} overs${umpLine(M)?'<br>'+esc(umpLine(M)):''}</p>`;")
rep("""      ${c.wkA?`<tr><td class="l">Wickets in last 3 overs (${c.wkL3} counted${c.wkEx?', '+c.wkEx+' excluded':''})</td><td></td><td></td><td></td><td>${fmtD(c.wkA)}</td></tr>`:''}""",
    """      ${c.wkA?`<tr><td class="l">${c.wkRule==='icc'?'6th–9th wickets ('+c.wkL3+' × 1 min)':'Wickets in last 3 overs ('+c.wkL3+' counted'+(c.wkEx?', '+c.wkEx+' excluded':'')+')'}</td><td></td><td></td><td></td><td>${fmtD(c.wkA)}</td></tr>`:''}""")
rep("<td>${l.off!=null&&l.on!=null?T(l.on+Math.min(2400,l.on-l.off)):''}</td>", "<td>${l.off!=null&&l.on!=null?T(l.on+Math.min(RL().penMaxMin*60,l.on-l.off)):''}</td>")
rep("""  if(M.dlsOff) h+=`<section class="card"><h3>DLS</h3><p>${esc(offText())}</p>${(M.dlsOffPast||[]).length?`<p class="note">Earlier sheets: ${M.dlsOffPast.map(a=>'target '+a.target+' ('+fmtHMS(a.at)+')').join(' · ')}</p>`:''}</section>`;\n""",
    """  if(M.tgt!=null&&M.tgt!=='') h+=`<section class="card"><h3>Revised target</h3><p>${esc(M.tgt)} (typed in on the 2nd innings)</p></section>`;\n""")
rep("const L=[`${CP().name} over-rate summary: ", "const L=[`${RL().name?RL().name+' ':''}Over-rate summary: ")
rep("if(M.umps) L.push(umpLine(M));", "if(umpLine(M)) L.push(umpLine(M));")
rep("    if(c.wkA) L.push(`  Wickets in last 3 overs: ${c.wkL3} counted = ${fmtD(c.wkA)}`);", "    if(c.wkA) L.push(`  Wicket allowance: ${c.wkL3} counted = ${fmtD(c.wkA)}`);")
rep("  if(M.dlsOff) L.push(offText());\n", "  if(M.tgt!=null&&M.tgt!=='') L.push('Revised target: '+M.tgt);\n")

# ---------------------------------------------------------------- 16. settings
cut('function settingsView(){', '/* ---------- live + key panels', r'''function settingsView(){
  const st=S.settings, ck=(p,v,l)=>`<label style="flex-direction:row;align-items:center;gap:8px;text-transform:none;font-size:14px;color:var(--ink)"><input type="checkbox" style="width:auto;min-height:0" data-p="${p}" data-k="chk"${v?' checked':''}> ${l}</label>`;
  const teams=Object.keys(st.teams||{}).sort();
  return `<section class="card verline"><b>Over-Rate Running Sheet</b> · ${SHEET_VER}${APP()?' · iPad app':''}</section>
  <section class="card"><h3>You</h3><div class="grid">
    <label>Your name (for new matches)<input data-p="s.me" data-k="text" value="${esc(st.me||'')}"></label>
    <label>Your usual role<select data-p="s.role" data-k="sel">${opts(ROLES,st.role||'3rd umpire',false)}</select></label></div>
    <p class="note">New matches start with the over-rate rules you used last. Change them for each match on Match setup.</p></section>
  <section class="card"><h3>Behaviour</h3>
    <p style="display:flex;flex-wrap:wrap;gap:18px">
      ${ck('s.runs',st.runs!==false,'Score every ball (runs). Off = Dot / Wicket / Wide / No ball only and type the score in yourself')}
      ${ck('s.sound',st.sound,'Sound alerts (over target, 1 min to finish time, finish time)')}
      ${ck('s.big',st.big,'Large text mode')}</p></section>
  <section class="card"><h3>Report email</h3><div class="grid">
    <label>Send to<input type="email" data-p="s.reportTo" data-k="text" value="${esc(st.reportTo||'')}" placeholder="name@example.com" autocomplete="off"></label>
    <label>CC (optional – separate with commas)<input type="email" data-p="s.reportCc" data-k="text" value="${esc(st.reportCc||'')}" placeholder="referee@…" autocomplete="off"></label></div>
    <p class="note">Used by “Email report” on the Summary tab. In the iPad app the PDF is attached for you; in a browser you save the report as a PDF and attach it.</p></section>
  ${backupCard()}
  <section class="card"><h3>Saved grounds (one per line)</h3>
    <textarea class="pl" data-p="s.venues" data-k="plist">${esc((st.venues||[]).join('\n'))}</textarea>
    <p class="note">Grounds you type on Match setup are added here, so you can pick them next time.</p></section>
  <section class="card"><h3>Saved teams</h3>${teams.length?`<p class="note">Player lists are edited on Match setup when that team is playing.</p><div class="chips2 wrap">${teams.map(t=>`<span class="chipb">${esc(t)} (${(st.teams[t]||[]).length}) <button class="x" data-act="team-del" data-a="${esc(t)}" aria-label="Remove">×</button></span>`).join('')}</div>`:'<p class="note">Teams you type on Match setup are kept here.</p>'}</section>
  <section class="card"><h3>Data &amp; backup</h3>
    <p class="note">Everything is stored on this device only${APP()?'':' (in this browser)'}. Tap Share backup after each match and send it to yourself.</p>
    <p>    <label class="btn ghost sm" style="display:inline-flex;flex-direction:row;cursor:pointer;text-transform:none;letter-spacing:0;font-size:13px;color:var(--acc)">Import file<input type="file" accept=".json,application/json" id="impfile" hidden></label>
    <button class="btn sm" data-act="share-backup">Share backup</button> <button class="btn danger sm" data-act="clear-match">Clear this match</button> <button class="btn ghost sm" data-act="theme">Toggle dark / light</button></p></section>`;
}
''')
rep("const SHEET_VER='v50 · 26 Dec 2026';", "const SHEET_VER='Generic v1 · 29 Dec 2026';")

# ---------------------------------------------------------------- 17. Playing Conditions reader out
cut('/* ---------- Playing Conditions reader', '/* ---------- Penalties quick sheet', '')

# ---------------------------------------------------------------- 18. penalties from the 2026 Laws of Cricket
PEN = r'''/* ---------- Penalties quick sheet – MCC Laws of Cricket (2017 Code, 4th edition 2026), in our own words ---------- */
// g: bat = 5 to batting side, fld = 5 to fielding side, either = 5 to the opposing side, bowl = bowler action, nb = No ball, time = over rate / penalty time
const PEN=[
 {g:'fld',t:'Deliberate short run',cl:'18.5',k:'short run running',when:'A batter deliberately fails to ground their bat at one end to deceive the umpires that more runs were scored.',
  seq:['Immediate – no warning.'],
  act:['Call and signal Short run when the ball is dead; tell the other umpire','Disallow ALL runs; any not out batter goes back to their original end','Signal No ball or Wide if applicable; 5 Penalty runs to the FIELDING side','Award any other 5-run penalty that applies, except helmet runs (28.3)','Tell both captains why','Fielding captain chooses which batter faces the next ball'],
  note:'Not deliberate if the batters abandon a run with no intent to deceive (18.5.1.2). Reported after the match (18.5.3).'},
 {g:'fld',t:'Batters stealing a run',cl:'41.16',k:'steal run-up',when:'Batters try to steal a run during the bowler’s run-up – unless the bowler tries to run out the non-striker (38.3).',
  seq:['Immediate – no warning.'],
  act:['Dead ball as soon as the batters cross','Disallow the run; batters back to their original ends','5 Penalty runs to the FIELDING side, plus any other 5-run penalty that applies','Tell the batters, fielding captain and batting captain'],note:'Reported after the match.'},
 {g:'fld',t:'Batter wasting time',cl:'41.10',k:'time wasting batter not ready',when:'The striker isn’t ready when the bowler is ready to run in, or either batter wastes time in another way.',
  seq:['1st: first and final warning to both batters – it applies for the rest of the innings; tell each incoming batter','Any further time wasting by any batter that innings: 5 Penalty runs to the FIELDING side'],
  act:['Tell the other umpire, the fielding captain and the batting captain each time'],note:'Reported after the match.'},
 {g:'fld',t:'Batter damaging the pitch',cl:'41.14',k:'protected area damage pitch running',when:'A batter causes deliberate or avoidable damage to the pitch, e.g. being on it without reasonable cause.',
  seq:['1st: first and final warning to both batters – rest of the innings; tell each incoming batter','Any further instance by any batter that innings: penalty'],
  act:['Disallow ALL runs; any not out batter back to their original end','Signal No ball or Wide if applicable','5 Penalty runs to the FIELDING side, plus any other 5-run penalty except helmet runs (28.3)'],note:'Reported after the match.'},
 {g:'fld',t:'Striker standing in the protected area',cl:'41.15',k:'stance guard protected area',when:'The striker takes guard in, or so close to, the protected area that frequent encroachment is inevitable.',
  seq:['1st: first and final warning to the striker – rest of the innings; tell the non-striker and each incoming batter','Any further breach by any batter that innings: penalty'],
  act:['Dead ball if the bowler hasn’t entered the delivery stride, otherwise wait until the ball is dead','Disallow ALL runs; any not out batter back to their original end','5 Penalty runs to the FIELDING side, plus any other 5-run penalty except helmet runs (28.3)'],note:'Reported after the match.'},

 {g:'bat',t:'Fielding the ball illegally',cl:'28.2',k:'cap hat clothing equipment field discarded object',when:'A fielder wilfully fields with anything other than their person or with extended clothing, or the ball touches clothing, equipment or any other object that was deliberately discarded.',
  seq:['Immediate – no warning.'],
  act:['Ball dead; a No ball or Wide still stands','Runs completed + the run in progress if the batters had crossed','Ball does not count in the over','5 Penalty runs to the BATTING side','Tell the other umpire, the fielding captain, the batters and the batting captain'],note:'Not illegal if the item fell off by accident or an umpire dropped it (28.2.2). Reported after the match.'},
 {g:'bat',t:'Ball hits a fielding helmet on the ground',cl:'28.3',k:'helmet behind keeper',when:'The ball in play hits a fielding side’s helmet placed on the ground behind the keeper.',
  seq:['Immediate – no warning.'],
  act:['Ball dead; signal No ball or Wide if applicable','5 Penalty runs to the BATTING side','Runs completed before it hit the helmet + the run in progress if the batters had crossed'],note:'If leg byes aren’t allowed (23.3), the runner restriction applies (25.7) or the ball was hit twice (34): no helmet runs, disallow all runs and send the batters back (28.3.3). The only penalty that isn’t reported (41.17.5).'},
 {g:'bat',t:'Wicket-keeper moves unfairly',cl:'27.4',k:'keeper movement',when:'After the ball comes into play and before it reaches the striker, the keeper significantly changes position. Allowed: a few paces forward unless it brings the keeper within reach of the wicket, moving sideways to the line of the ball, or reacting to the stroke.',
  seq:['Immediate – no warning.'],
  act:['Dead ball','One-run penalty for a No ball or Wide if applicable','5 Penalty runs to the BATTING side','Tell the fielding captain, the batters and the batting captain'],note:'Reported after the match.'},
 {g:'bat',t:'Fielder moves unfairly',cl:'28.6',k:'fielder movement close fielder',when:'A fielder other than the keeper moves after the ball comes into play and before it reaches the striker.',
  seq:['Immediate – no warning.'],
  act:['Dead ball','One-run penalty for a No ball or Wide if applicable','5 Penalty runs to the BATTING side','Tell the fielding captain, the batters and the batting captain'],note:'Allowed: minor adjustments, a fielder who isn’t close moving towards the striker without significantly changing position, and reacting to the stroke (28.6.1). Reported after the match.'},
 {g:'bat',t:'Distracting or obstructing the striker',cl:'41.4',k:'distract obstruct striker',when:'A fielder deliberately tries to distract or obstruct the striker while they prepare to receive or receive a delivery.',
  seq:['Immediate – no warning.'],
  act:['Dead ball straight away; tell the other umpire','5 Penalty runs to the BATTING side','Neither batter is out and the ball doesn’t count in the over (a No ball call still stands)'],note:'Reported after the match. A delivered ball that touches a fielder before it reaches the striker is also a No ball (21.9).'},
 {g:'bat',t:'Fake fielding – distracting, deceiving or obstructing a batter',cl:'41.5',k:'fake fielding deception obstruction',when:'A fielder wilfully tries, by word or action, to distract, deceive or obstruct either batter after the striker has received the ball.',
  seq:['Immediate – no warning.'],
  act:['Dead ball straight away; neither batter is out','Signal No ball or Wide if applicable; 5 Penalty runs to the BATTING side','Runs completed PLUS the run in progress, crossed or not','Ball doesn’t count in the over; the batters choose who faces'],note:'If there was physical contact, the umpires decide whether it’s also a Law 42 offence (41.5.5). Reported after the match.'},
 {g:'bat',t:'Fielding side wasting time',cl:'41.9',k:'time wasting slow over field',when:'An over is unnecessarily slow, or the captain or any fielder wastes time in another way.',
  seq:['1st: dead ball if in play; first and final warning to the fielding captain; tell the batters','Any further time wasting that innings, NOT during an over: 5 Penalty runs to the BATTING side','Any further time wasting that innings, DURING an over: bowler suspended for the rest of the innings (no penalty runs); another bowler finishes the over'],
  act:['Tell the other umpire, the batters and the batting captain'],note:'Reported after the match. Separate from any over-rate penalty in your playing conditions.'},
 {g:'bat',t:'Fielder damaging the pitch',cl:'41.12',k:'damage pitch fielder',when:'A fielder causes deliberate or avoidable damage to the pitch (other than a bowler running on the protected area, 41.13).',
  seq:['1st: first and final warning to the fielding captain – rest of the innings; tell the batters','Any further instance by any fielder that innings: penalty'],
  act:['Signal No ball or Wide if applicable','5 Penalty runs to the BATTING side, plus any other 5-run penalty that applies'],note:'Reported after the match.'},
 {g:'bat',t:'Player returning without permission',cl:'24.4',k:'substitute return field permission',when:'A player comes onto the field without the umpire’s consent and touches the ball while it’s in play.',
  seq:['Immediate – no warning.'],
  act:['Ball dead; signal No ball or Wide if applicable','5 Penalty runs to the BATTING side','Runs completed + the run in progress if the batters had crossed','Ball doesn’t count in the over'],note:'Reported after the match.'},

 {g:'either',t:'Changing the condition of the ball',cl:'41.3',k:'ball tampering condition saliva spit polish',when:'The umpires agree a player has changed the ball’s condition – e.g. polishing with anything but sweat (so saliva too), or wilfully damaging it (41.3.2–41.3.3).',
  seq:['Every time: 5 Penalty runs to the OPPOSING side – no warning','2nd or later time by the fielding side in the match: the bowler of the last ball is also suspended for the rest of the MATCH; another bowler finishes the over'],
  act:['Ask the other captain whether they want the ball replaced – if so, the umpires choose one with similar wear','Tell the batters, the fielding captain and the batting captain why'],note:'Reported after the match.'},
 {g:'either',t:'Unfair play not covered elsewhere',cl:'41.2',k:'unfair play other',when:'Any unfair action not covered by the Laws.',
  seq:['1st by that team: first and final warning to the captain – applies to the whole team for the match','2nd and later: 5 Penalty runs to the OPPOSING side'],
  act:['Dead ball when it won’t disadvantage the non-offending side'],note:'Reported after the match.'},
 {g:'either',t:'Practice on the field',cl:'26.4',k:'practice pitch outfield',when:'Practice on the pitch or square, or on the outfield, that breaks 26.1 or 26.2.',
  seq:['1st: warning – applies to that team for the match','Any further breach by that team: 5 Penalty runs to the OPPOSING side'],
  act:['Tell the other umpire, the scorers and both captains (and the batters if during play)'],note:'Reported after the match.'},
 {g:'either',t:'Level 1 conduct offence',cl:'42.2',k:'level 1 dissent language gesture appealing',when:'Wilfully mistreating the ground or equipment, dissent, obscene or offensive language or gesture, excessive appealing, or advancing aggressively on an umpire when appealing.',
  seq:['First offence at any Level by that team: first and final warning to the captain – applies to the whole team for the match','After any earlier offence at any Level by that team: 5 Penalty runs to the OPPOSING side'],
  act:['Dead ball when it won’t disadvantage the non-offending side; call Time if needed','Summon the offending player’s captain (not a batter deputising)'],note:'Reported after the match. Your playing conditions may use a Code of Conduct instead of Law 42.'},
 {g:'either',t:'Level 2 conduct offence',cl:'42.3',k:'level 2 serious dissent contact throw',when:'Serious dissent, inappropriate and deliberate physical contact with another player, throwing the ball at or near anyone in an inappropriate and dangerous way, or seriously insulting language or gesture.',
  seq:['Immediate: 5 Penalty runs to the OPPOSING side','Warn the captain that any further Level 1 offence brings 5 runs'],
  act:['Call Time if needed; summon the captain'],note:'Reported after the match.'},
 {g:'either',t:'Level 3 conduct offence',cl:'42.4',k:'level 3 intimidate threaten',when:'Intimidating an umpire by language or gesture, or threatening to assault a player or anyone other than an umpire.',
  seq:['Immediate: player off the field for one fifth of the overs allocated to this innings (a part over counts as a whole over); 5 Penalty runs to the OPPOSING side'],
  act:['A fielder gets no substitute; a suspended bowler’s over is finished by another bowler','A suspended batter is replaced and may only come back at the fall of a wicket','Warn the captain that any further Level 1 offence brings 5 runs'],note:'Penalty time doesn’t build up or count while suspended (42.4.2.3.3). Reported after the match.'},
 {g:'either',t:'Level 4 conduct offence',cl:'42.5',k:'level 4 assault threaten violence conduct',when:'Threatening to assault an umpire, deliberate physical contact with an umpire, assaulting anyone, or any other act of violence.',
  seq:['Immediate: player removed for the rest of the match; 5 Penalty runs to the OPPOSING side'],
  act:['A fielder gets no substitute and is Retired – out when their team bats','A batter is Retired – out','Warn the captain that any further Level 1 offence brings 5 runs'],note:'If the captain refuses to remove the player, the umpires award the match (42.6, 16.3). Reported after the match.'},

 {g:'bowl',t:'Dangerous or unfair short balls',cl:'41.6',k:'bouncer short head height dangerous',when:'Short balls that are dangerous given the striker’s skill (ignore protective equipment), or unfair because they repeatedly pass above head height of the striker standing upright.',
  seq:['1st: No ball + first and final warning to the bowler (rest of the innings); tell the other umpire, fielding captain and batters','Next one by that bowler that innings: No ball + bowler suspended for the rest of the INNINGS; another bowler finishes the over'],act:[],note:'Separate from the non-landing sequence (41.6.5). Reported after the match. Limits on short balls per over come from playing conditions, not the Laws.'},
 {g:'bowl',t:'Non-landing ball above the waist (beamer)',cl:'41.7',k:'beamer full toss waist high',when:'A ball that passes, or would pass, above the waist of the striker standing upright without landing.',
  seq:['Every one: No ball','Dangerous one: first and final warning to the bowler (rest of the innings)','Next dangerous one: bowler suspended for the rest of the INNINGS','Deliberate: no warning – suspended for the rest of the MATCH'],act:[],note:'Separate from the short-ball sequence (41.7.5). Reported after the match.'},
 {g:'bowl',t:'Deliberate front-foot No ball',cl:'41.8',k:'deliberate front foot no ball',when:'The umpire considers a front-foot No ball was deliberate.',
  seq:['Immediate: No ball, bowler suspended for the rest of the MATCH; another bowler finishes the over'],act:[],note:'Reported after the match.'},
 {g:'bowl',t:'Bowler running on the protected area',cl:'41.13',k:'follow through protected area bowler',when:'The bowler enters the protected area in the follow-through without reasonable cause.',
  seq:['1st: caution (rest of the innings)','2nd: final warning','3rd: bowler suspended for the rest of the INNINGS; another bowler finishes the over'],act:['No penalty runs and no No ball'],note:'Reported after the match.'},

 {g:'nb',t:'Delivered ball touches a fielder',cl:'21.9',k:'fielder touches ball before striker no ball',when:'A delivered ball touches any part of a fielder before it reaches the striker’s bat or person, or passes the striker’s wicket.',
  seq:['Call and signal No ball, then Dead ball straight away'],act:[],note:'If it was a deliberate obstruction, also apply 41.4 (5 runs to the batting side).'},

 {g:'time',t:'In-match over-rate penalty',cl:'PC',k:'over rate finish time fielders circle',when:'The innings isn’t finished by the finish time. This comes from your playing conditions, not the Laws – set it on Match setup.',
  seq:['From the next over: fewer fielders allowed outside the fielding restriction area for the rest of the innings (the number is on Match setup)'],
  act:[],note:'Check your playing conditions for when it doesn’t apply, e.g. short innings.'},
 {g:'time',t:'Fielder off the field – Penalty time',cl:'24.2',k:'penalty time absent bowl',when:'A fielder leaves the field or doesn’t take it, other than for an external blow or another wholly acceptable reason (illness and internal injury don’t count, 24.3).',
  seq:['They can’t bowl until they have been back on the field for the playing time they were off','Unserved time carries into later innings and days of the match'],
  act:['Unserved Penalty time is capped at 90 minutes in the Laws (24.2.3) – your playing conditions may set less (Match setup)'],note:'Time in an unscheduled break usually counts as served (24.2.6). Time off for a Level 3 suspension isn’t added (24.2.8).'}
];
'''
cut('/* ---------- Penalties quick sheet (2026-27 WBBL PCs)', 'const DEADB=', PEN)
rx(r"const PEN_BC=\{.*?\};\n", """const PEN_BC={'18.5':COUNTS,'41.16':'✗ Does NOT count – no ball was delivered (17.3.1)','41.10':NA,'41.14':COUNTS,'41.15':'✓ Counts in the over – unless the umpire called Dead ball before the bowler’s delivery stride, then no ball was bowled (17.3.1)',
 '28.2':NOCOUNT,'28.3':COUNTS,'27.4':DEADB,'28.6':DEADB,'41.4':NOCOUNT,'41.5':NOCOUNT,'41.9':NA,'41.12':COUNTS,'24.4':NOCOUNT,
 '41.3':NA,'41.2':SEP,'26.4':NA,'42.2':SEP,'42.3':SEP,'42.4':SEP,'42.5':SEP,'41.6':NBX,'41.7':NBX,'41.8':NBX,'41.13':'✓ Counts as normal – no No ball for this (20.7)','21.9':'✗ Does NOT count – it’s a No ball (21.9)','PC':NA,'24.2':NA};
""")
rep("const PEN_G=[['all','All'],['fld','5 runs → fielding side'],['bat','5 runs → batting side'],['either','5 runs → opposing side'],['bowl','Bowler removed'],['time','Over rate / time']];",
    "const PEN_G=[['all','All'],['fld','5 runs → fielding side'],['bat','5 runs → batting side'],['either','5 runs → opposing side'],['bowl','Bowler'],['nb','No ball'],['time','Over rate / time']];")
rep("const PEN_TAG={fld:'+5 FIELDING',bat:'+5 BATTING',either:'+5 OPPOSING',bowl:'BOWLER',time:'TIME'};", "const PEN_TAG={fld:'+5 FIELDING',bat:'+5 BATTING',either:'+5 OPPOSING',bowl:'BOWLER',nb:'NO BALL',time:'TIME'};\nconst PENS=()=>PEN.filter(p=>p.cl!=='PC'||RL().penOn);")
rep("const list=PEN.filter(p=>(f.g==='all'||p.g===f.g)", "const list=PENS().filter(p=>(f.g==='all'||p.g===f.g)")
rep("if(!list.length) return '<p class=\"note\">Nothing matches – try another word, or search the full PCs.</p>';", "if(!list.length) return '<p class=\"note\">Nothing matches – try another word.</p>';")
rep("<span class=\"pencl\">${clx(p.cl)}</span>", "<span class=\"pencl\">${p.cl==='PC'?'PCs':'Law '+p.cl}</span>")
rep("""    ${p.note?`<p class="note">${esc(p.note)}</p>`:''}
    <button class="sm2" data-act="pen-pc" data-b="${clx(p.cl)}">Read clause ${clx(p.cl)} →</button></details>`).join(''); }""",
    """    ${p.note?`<p class="note">${esc(p.note)}</p>`:''}</details>`).join(''); }""")
rep("""Awarded right up until the umpires leave the field, even after the result (41.17).<br>""", """Awarded right up until the umpires leave the field, even after the result (41.17.2). Every award except helmet runs (28.3) is reported after the match (41.17.5).<br>""")
rep("""    <p class="note">Summarised from the 2026-27 WBBL and BBL Playing Conditions – the penalties and which balls count are the same in both. Tap “Read clause” for the full ${CP().name} wording.</p>`; }""",
    """    <p class="note">Summarised in our own words from the MCC Laws of Cricket (2017 Code, 4th edition, 2026). Law numbers are given so you can check the full wording at lawsofcricket.lords.org. Your playing conditions can change some of these.</p>`; }""")
rep("""  if(p.g==='bowl') return p.cl==='41.13'?'P':'NB';""", """  if(p.g==='bowl') return p.cl==='41.13'?'P':'NB';
  if(p.g==='nb') return 'NB';""")
rep("""function penPrior(i,p,team){ const scope=(p.cl==='41.2'||p.cl==='26.4'||p.cl==='41.3')?[0,1]:[i];
  return scope.flatMap(j=>(M.inn[j].pens||[]).filter(r=>r.cl===p.cl&&(!team||r.off===team)).map(r=>Object.assign({inn:j},r))); }
function penWarnsNeeded(p){ if(p.cl==='41.3.7') return 2; if(p.g==='bowl'||p.g==='time') return 0; return /^Immediate/.test(p.seq[0])?0:1; }""",
"""const MATCH_SCOPE=c=>c==='41.2'||c==='26.4'||c==='41.3'||/^42\\./.test(c);
function penPrior(i,p,team){ const scope=MATCH_SCOPE(p.cl)?[0,1]:[i], same=r=>/^42\\./.test(p.cl)?/^42\\./.test(r.cl):r.cl===p.cl;
  return scope.flatMap(j=>(M.inn[j].pens||[]).filter(r=>same(r)&&(!team||r.off===team)).map(r=>Object.assign({inn:j},r))); }
function penWarnsNeeded(p,prior){ if(p.g==='bowl'||p.g==='time'||p.g==='nb') return 0; if(p.cl==='42.2') return (prior||[]).length?0:1; return /^(Immediate|Every time)/.test(p.seq[0])?0:1; }""")
rep("""    const G=[['bat','5 runs to the batting side'],['fld','5 runs to the fielding side'],['either','5 runs to the other team'],['bowl','Bowler – no ball / warning']];""",
    """    const G=[['bat','5 runs to the batting side'],['fld','5 runs to the fielding side'],['either','5 runs to the other team'],['bowl','Bowler – no ball / warning'],['nb','No ball – no penalty runs']];""")
rep("PEN.filter(p=>p.g===g).map(p=>`<button type=\"button\" class=\"penopt\" data-act=\"pen-pick\" data-b=\"${p.cl}\"><b>${esc(p.t)}</b><small>${p.cl}</small></button>`)",
    "PENS().filter(p=>p.g===g).map(p=>`<button type=\"button\" class=\"penopt\" data-act=\"pen-pick\" data-b=\"${p.cl}\"><b>${esc(p.t)}</b><small>Law ${p.cl}</small></button>`)")
rep("""    if(!u.off) u.off=p.g==='bat'||p.g==='bowl'?bowl:p.g==='fld'?bat:null;
    const prior=u.off?penPrior(u.i,p,u.off):[], need=penWarnsNeeded(p), warns=prior.filter(r=>r.kind==='warn').length;
    if(u.kind===undefined) u.kind=need&&warns<need?'warn':(p.g==='bowl'?'note':'pen');""",
"""    if(!u.off) u.off=p.g==='bat'||p.g==='bowl'||p.g==='nb'?bowl:p.g==='fld'?bat:null;
    const prior=u.off?penPrior(u.i,p,u.off):[], need=penWarnsNeeded(p,prior), warns=prior.filter(r=>r.kind==='warn').length;
    if(u.kind===undefined) u.kind=need&&warns<need?'warn':(p.g==='bowl'||p.g==='nb'?'note':'pen');""")
rep("""      ${prior.length?`<p class="penprior">Already this ${p.cl==='41.2'||p.cl==='26.4'||p.cl==='41.3'?'match':'innings'} (${esc(u.off)}): ${prior.map(r=>`${r.kind==='warn'?'warning':r.kind==='pen'?'5 penalty runs':'recorded'} – over ${r.over}${p.cl==='41.2'||p.cl==='26.4'||p.cl==='41.3'?' (inns '+(r.inn+1)+')':''}`).join('; ')}</p>`:''}""",
    """      ${prior.length?`<p class="penprior">Already this ${MATCH_SCOPE(p.cl)?'match':'innings'} (${esc(u.off)}): ${prior.map(r=>`${r.kind==='warn'?'warning':r.kind==='pen'?'5 penalty runs':'recorded'}${r.cl!==p.cl?' (Law '+r.cl+')':''} – over ${r.over}${MATCH_SCOPE(p.cl)?' (inns '+(r.inn+1)+')':''}`).join('; ')}</p>`:''}""")
rep("""${p.g!=='bowl'?`<div class="penstep"><small>Action</small><div class="chips2 wrap">${need?`<button type="button" class="chipb${u.kind==='warn'?' sel':''}" data-act="pen-kind" data-b="warn">Warning only${need===2?' ('+(warns===0?'first':'second and final')+')':' (first and final)'}</button>`:''}<button type="button" class="chipb${u.kind==='pen'?' sel':''}" data-act="pen-kind" data-b="pen">5 penalty runs${recv?' to '+esc(recv):''}</button></div></div>`:`<p class="note">No penalty runs – the bowler is cautioned, given a final warning, or taken off (see above).</p>`}""",
    """${p.g!=='bowl'&&p.g!=='nb'?`<div class="penstep"><small>Action</small><div class="chips2 wrap">${need?`<button type="button" class="chipb${u.kind==='warn'?' sel':''}" data-act="pen-kind" data-b="warn">Warning only (first and final)</button>`:''}<button type="button" class="chipb${u.kind==='pen'?' sel':''}" data-act="pen-kind" data-b="pen">5 penalty runs${recv?' to '+esc(recv):''}</button>${p.cl==='41.9'?`<button type="button" class="chipb${u.kind==='note'?' sel':''}" data-act="pen-kind" data-b="note">Bowler suspended (during an over)</button>`:''}</div></div>`:p.g==='nb'?`<p class="note">No penalty runs – a No ball.</p>`:`<p class="note">No penalty runs – the bowler is cautioned, given a final warning, or suspended (see above).</p>`}""")
rep("<div class=\"penhd\"><h2>${esc(p.t)} <small>${p.cl}</small></h2>", "<div class=\"penhd\"><h2>${esc(p.t)} <small>Law ${p.cl}</small></h2>")

# ---------------------------------------------------------------- 19. tabs, render
rep("const TABS = [['i0','1st Innings'],['i1','2nd Innings'],['sum','Summary'],['tools','Tools'],['set','Settings']];", "const TABS = [['setup','Match setup'],['i0','1st Innings'],['i1','2nd Innings'],['sum','Summary'],['tools','Tools'],['set','Settings']];")
rep("const TOOLS=[['dls','DLS'],['rev','Reduced overs'],['pp','Powerplay'],['so','Super Over'],['pen','Penalties'],['pcs','PCs']];", "const TOOLS_ALL=[['rev','Reduced overs'],['pp','Powerplay'],['so','Super Over'],['pen','Penalties']];\nconst TOOLS={ some:f=>TOOLS_ALL.filter(t=>t[0]!=='so'||RL().so).some(f), map:f=>TOOLS_ALL.filter(t=>t[0]!=='so'||RL().so).map(f) };")
rep("M.rev=M.rev||{}; M.rev.s1=M.rev.s1||[]; M.rev.s2=M.rev.s2||[]; if(M.rev.sched==null&&M.time){ const [h,m]=M.time.split(':').map(Number); M.rev.sched=h*3600+m*60; } M.dl=M.dl||blankDL(); M.xi=M.xi||{};",
    "M.rev=M.rev||{}; M.rev.s1=M.rev.s1||[]; M.rev.s2=M.rev.s2||[]; if(M.rev.sched==null&&M.time){ const [h,m]=M.time.split(':').map(Number); M.rev.sched=h*3600+m*60; } if(!M.rules) M.rules=Object.assign({},RULE_BASE); M.xi=M.xi||{};")
rep("$('#mname').textContent=CP().label+' · '+(M.teamA||'Team A')", "$('#mname').textContent=(RL().name?RL().name+' · ':'')+(M.teamA||'Team A')", 2)
rep("if(tab==='tools'){ tab=UI.lastTool||'dls'; S.tab=tab; }", "if(tab==='tools'||(tab==='so'&&!RL().so)){ tab=UI.lastTool&&(UI.lastTool!=='so'||RL().so)?UI.lastTool:'rev'; S.tab=tab; }")
rep("k==='tools'?`<button data-tab=\"${UI.lastTool||'dls'}\"", "k==='tools'?`<button data-tab=\"${UI.lastTool&&(UI.lastTool!=='so'||RL().so)?UI.lastTool:'rev'}\"")
rep("  if(tab==='i0') h+=inningsView(0); else if(tab==='i1') h+=inningsView(1);\n  else if(tab==='dls') h+=dlsView(); else if(tab==='pp') h+=ppView(); else if(tab==='rev') h+=revView(); else if(tab==='so') h+=soView(); else if(tab==='sum') h+=sumView(); else if(tab==='pcs') h+=pcView(); else if(tab==='pen') h+=penView(); else h+=settingsView();",
    "  if(tab==='setup') h+=setupView(); else if(tab==='i0') h+=inningsView(0); else if(tab==='i1') h+=inningsView(1);\n  else if(tab==='pp') h+=ppView(); else if(tab==='rev') h+=revView(); else if(tab==='so') h+=soView(); else if(tab==='sum') h+=sumView(); else if(tab==='pen') h+=penView(); else h+=settingsView();")
rx(r"      case 'dlsout': \{[^\n]*\n      case 'dlstbl': \{[^\n]*\n", '')

# ---------------------------------------------------------------- 20. actions
rep("case 'new-match': { appSnap('before new match'); UNDO.length=0; const m=newMatch(); S.matches[m.id]=m; S.order.unshift(m.id); S.current=m.id; M=m; tab='i0';",
    "case 'new-match': { appSnap('before new match'); UNDO.length=0; const m=newMatch(); S.matches[m.id]=m; S.order.unshift(m.id); S.current=m.id; M=m; tab='setup';")
rx(r"        const pz=innPos\(i\); let dmsg=''; if\(pz\.started\)\{ const d=M\.dl\|\|\(M\.dl=blankDL\(\)\);[^\n]*\n", "        const dmsg='';\n")
rx(r"    case 'drinks': \{ snap\(\); const inn=M\.inn\[\+x\];\n.*?addDrinks\(\+x\); save\(\); render\(\); toast\('Drinks: clocks paused for 90 s'\); break; \}",
"""    case 'drinks': { snap(); const inn=M.inn[+x], DO=drinkOvers(IN(+x));
        if(!DO.length){ toast('No drinks break set for this innings (Match setup)'); break; }
        if(inn.allow.filter(a=>a.auto==='drinks').length>=DO.length){ toast('Drinks already added – remove its row in Time allowances to undo'); break; }
        addDrinks(+x); save(); render(); toast('Drinks: clocks paused for '+fmtD(dkLenNow())); break; }""")
rx(r"    case 'fixture': \{.*?toast\(f\.a\+' v '\+f\.b\+' – '\+fxDate\(f\)\); break; \}\n", "")
rx(r"    case 'pen-pc': \{[^\n]*\n    case 'pc-page':[^\n]*\n    case 'pc-close':[^\n]*\n", "")
rx(r"    case 'rev-term': \{ const S=\+y; snap\(\);.*?toast\('1st innings ended – 2nd innings '\+S\+' overs'\); break; \}",
"""    case 'rev-term': { const S=+y; snap(); const p0=innPos(0);
        M.rev.h2=S; M.rev.mode=2; M.inn[0].N=Math.max(1,Math.ceil(obDec(p0.ob)-1e-9)); M.inn[1].N=S; M.inn[1].rRed=RL().redAllow; M.inn[0].rRed=RL().redAllow; save(); render(); toast('1st innings ended – 2nd innings '+S+' overs'); break; }""")
rx(r"    case 'off-photo':[^\n]*\n    case 'off-type':[^\n]*\n    case 'off-x':[^\n]*\n    case 'off-save':.*?\n    case 'off-remove':[^\n]*\n", "")
rx(r"    case 'rev-dls': \{.*?toast\('Added to DLS – '\+pl\.text\); break; \}\n", "")
rx(r"    case 'rev-apply': \{ const v=\+y; if\(v>=5&&v<=20\)\{ snap\(\);.*?\n        M\.inn\.forEach\(z=>z\.gwlPrompt=null\);",
"""    case 'rev-apply': { const v=+y; if(v>=1&&v<=RL().overs){ snap();
        { const md=revMode(), kk=md===2?'s2':'s1'; (M.rev[kk]||[]).forEach(r=>{ if(r.from!=null&&r.to==null) r.applied=v; }); }
        M.inn.forEach(z=>z.gwlPrompt=null);""")
rep("if(revMode()===2){ M.inn[1].N=v; M.inn[1].rRed=v<20; } else { M.matchOvers=v; M.inn.forEach(inn=>{ inn.rRed=v<20; inn.N=null; }); }",
    "if(revMode()===2){ M.inn[1].N=v; M.inn[1].rRed=RL().redAllow&&v<RL().overs; } else { M.matchOvers=v; M.inn.forEach(inn=>{ inn.rRed=RL().redAllow&&v<RL().overs; inn.N=null; }); }")
rx(r"    case 'dl-add':[^\n]*\n    case 'dl-del':[^\n]*\n", "")
rep("    case 'reset-venues': S.settings.venues=clone(DATA.venues); save(); render(); break;\n", "    case 'team-del': confirmBox('Remove '+x+' and its players from your saved teams?','Remove',()=>{ delete S.settings.teams[x]; save(); render(); }); break;\n")
rx(r"    case 'reset-squads':[^\n]*\n", "")
rep("location.href='mailto:?subject='+encodeURIComponent(CP().name+' over-rate summary – '+matchLabel(M)+' '+M.date)", "location.href='mailto:?subject='+encodeURIComponent((RL().name?RL().name+' ':'')+'Over-rate summary – '+matchLabel(M)+' '+M.date)")
rep("navigator.share({title:CP().name+' over-rate summary',text:txt})", "navigator.share({title:'Over-rate summary',text:txt})")
# presets
rep("    case 'toss': {", """    case 'preset': { const p=PRESETS.find(z=>z.id===x); if(!p) break; snap(); const keep={name:RL().name,overs:RL().overs,xi:RL().xi};
        M.rules=Object.assign({},RULE_BASE,p.r,keep); M.preset=p.id; syncRules(); save(); render(); toast(p.label+' rules loaded – check them against your playing conditions'); break; }
    case 'toss': {""")
rep("const LOCK_OK=new Set(['all-allow',", "const LOCK_OK=new Set(['team-del','all-allow',")
rep("'pp-ov','reset-venues','reset-squads','added-del',", "'pp-ov','added-del',")
rep("'goto-tab','focus','more','sound','pc-page','pc-close','pen-g','pen-pc',", "'goto-tab','focus','more','sound','pen-g',")

# ---------------------------------------------------------------- 21. fields
rep("""    case 'bblfx': { const f=BFIX.find(x=>x.id===el.value); if(f){ applyFixture(M,f); M.inn[0].bowling=''; M.inn[1].bowling=''; save(); applyTheme(); render(); toast('BBL|16 '+(typeof f.no==='number'?'Match '+f.no:f.no)+' loaded'); } return; }
    case 'venue': if(el.value==='__other'){ el.value=M.venue||''; ask('Ground name',nm=>{ M.venue=nm; S.settings.lastVenue=nm; save(); render(); }); return; } else v=el.value; break;""",
"""    case 'hm': { const s=el.value.trim(), m=s.match(/^(\\d{1,2})[:.]?(\\d{2})$/); if(s&&(!m||+m[1]>23||+m[2]>59)){ el.classList.add('bad'); return; } el.classList.remove('bad'); v=s?p2(+m[1])+':'+m[2]:''; if(p==='m.time'){ M.rev=M.rev||{}; M.rev.sched=v?(+m[1])*3600+(+m[2])*60:null; } break; }
    case 'team': { v=el.value.trim(); const old=getPath(p); if(old&&old!==v) M.inn.forEach(inn=>{ if(inn.bowling===old) inn.bowling=v; }); if(v){ S.settings.teams=S.settings.teams||{}; if(!S.settings.teams[v]) S.settings.teams[v]=[]; } break; }""")
rep("  if(k==='dur'&&v==null&&/perOver|brk/.test(p)&&p.startsWith('m.')) v=/brk$/.test(p)?CS().brk:CS().perOver;",
    "  if(k==='dur'&&v==null&&/perOver|brk/.test(p)&&p.startsWith('m.')) v=/brk$/.test(p)?CS().brk:CS().perOver;\n  if(/^m\\.rules\\./.test(p)&&!M.rules) M.rules=Object.assign({},RULE_BASE);\n  if(/^m\\.rules\\.(per|full|brk|dkLen)$/.test(p)&&v==null){ el.value=fmtD(getPath(p)); return; }")
rep("  if(p==='m.matchOvers'){ M.inn.forEach(inn=>{ inn.N=null; inn.rRed = v<20; inn.rDrinks = v>15; }); rerender=true; }",
    "  if(p==='m.matchOvers'){ M.inn.forEach(inn=>{ inn.N=null; inn.rRed = RL().redAllow&&v<RL().overs; }); rerender=true; }\n  if(/^m\\.rules\\./.test(p)){ if(p!=='m.rules.name') M.preset=null; if(p==='m.rules.overs'){ M.matchOvers=v; M.inn.forEach(inn=>{ inn.N=null; inn.rRed=false; }); } syncRules(); rerender=true; if(el.tagName!=='SELECT'&&k!=='chk'&&k!=='int'){ save(); updateComputed(); return; } }")
rep("  else if(/^m\\.(teamA|teamB)$|^m\\.inn\\.\\d\\.bowling$|^m\\.so\\.\\d\\.team$|^m\\.(date|venue)$/.test(p)) rerender=true;",
    "  else if(/^m\\.(teamA|teamB)$|^m\\.inn\\.\\d\\.bowling$|^m\\.so\\.\\d\\.team$|^m\\.(date|venue|role)$/.test(p)) rerender=true;")
rep("  if(p==='m.venue') S.settings.lastVenue=v||'';", "  if(p==='m.venue'){ S.settings.lastVenue=v||''; if(v){ S.settings.venues=S.settings.venues||[]; if(!S.settings.venues.includes(v)) S.settings.venues.push(v); } }\n  if(p==='m.third'&&v&&!S.settings.me) S.settings.me=v;")
rx(r"  if\(p==='m\.comp'\)\{[^\n]*\n", "")
rep("if((rerender&&(el.tagName==='SELECT'||k==='int'||k==='chk'))||/^m\\.rev\\./.test(p)||/^m\\.(dl\\.n[12]|dlsS1)$/.test(p)) render(); else updateComputed();",
    "if((rerender&&(el.tagName==='SELECT'||k==='int'||k==='chk'||k==='team'))||/^m\\.rev\\./.test(p)||/^m\\.(s1Runs|tgt)$/.test(p)) render(); else updateComputed();")
rep("if(/^m\\.(teamA|teamB|date|venue)$/.test(p)) $('#mname').textContent=", "if(/^m\\.(teamA|teamB|date|venue|rules\\.name)$/.test(p)) $('#mname').textContent=")
rep("if(el&&el.dataset.k==='text'&&el.tagName==='INPUT'&&el.type!=='date'&&!/^m\\.(date|venue)$/.test(el.dataset.p)) onField(el);",
    "if(el&&el.dataset.k==='text'&&el.tagName==='INPUT'&&el.type!=='date'&&!/^m\\.(date|venue)$/.test(el.dataset.p)&&!/^s\\.report/.test(el.dataset.p)) onField(el);")
# keep the rules in step: interval, target per over for innings not started, and remember them for the next match
rep("function onField(el){", """function syncRules(){ const r=RL(); M.brk=M.inn[1].overs[0].start==null?r.brk:M.brk; M.inn.forEach(inn=>{ if(inn.overs[0].start==null) inn.perOver=r.per; }); if(M.inn[0].overs[0].start==null) M.matchOvers=r.overs; S.settings.lastRules=Object.assign({},M.rules,{name:''}); }
function onField(el){""")

# ---------------------------------------------------------------- 22. names: no DLS left anywhere
t = t.replace('dlsS1', 's1Runs')
t = t.replace("data-p=\"m.dl.", "data-p=\"m.x.")


# ---------------------------------------------------------------- 23. odds and ends
rep("    ${fxUpcoming().map(f=>{ const id=fxMatch(f.id); return `<div class=\"mrow\"><div class=\"nm\"><b>${esc(f.a)} v ${esc(f.b)}</b><small>Fixture · ${fxDate(f)} ${fxTime(f.time)} · ${esc(f.venue)}</small></div><button class=\"btn sm\" data-act=\"fixture\" data-a=\"${f.id}\">${id?'Open':'Start'}</button></div>`; }).join('')}\n", "")
rep("m.teamA='Heat'; m.teamB='Thunder'; m.venue='Practice';", "m.teamA='Practice A'; m.teamB='Practice B'; m.venue='Practice';")
rep("m.third=THIRD;\n", "m.third=nameOf(m);\n")
rep("toast('Practice match – not backed up, not for CA'); }", "toast('Practice match – not backed up, not for sending'); }")
rep("🧪 PRACTICE MATCH – kept out of backups and not for CA.", "🧪 PRACTICE MATCH – kept out of backups and not for sending.")
rep("It’s kept out of backups and the CA report.", "It’s kept out of backups and the report.")
rep("/* ---------- Super Over (Appendix G) – live-panel style ---------- */", "/* ---------- Super Over – live-panel style ---------- */")
rep("const gc=n=>(isBBL()?'G.1.':'G.')+n;", "")
rep("/* ---------- App bridge (Swift Playgrounds wrapper) + CA over-rate report ---------- */", "/* ---------- App bridge (Swift Playgrounds wrapper) + over-rate report ---------- */")
rep("/* ---------- Pre-match checklist, double header, finalise, backups, CA email ---------- */", "/* ---------- Pre-match checklist, double header, finalise, backups, report email ---------- */")
rep("/* Reduced overs – WBBL logic ported from BoundaryLine Rain & Overs v7.4 (WBBL12 2026-27: cl. 11.3.3, 12.6, 13.7.2, Appendix J.1).", "/* Reduced overs – the usual lost-time method (as in BoundaryLine Rain & Overs v7.4), worked from the rules on Match setup.")
rep("if(M.third==null) M.third=THIRD; }", "if(M.third==null) M.third=nameOf(); }")
rep(":'11'}${sel.length>MX?' – too many':''}", ":RL().xi}${sel.length>MX?' – too many':''}")
rx(r"    case 'fp-take': \{[^\n]*\n", "")
rx(r"    case 'fp-set': \{[^\n]*\n", "")
rep("// the reduced-innings over (cl. 12.8.2.6) applies from the first over", "// the reduced-innings over allowance applies from the first over")
rep("<meta name=\"apple-mobile-web-app-title\" content=\"Running Sheet\">", "<meta name=\"apple-mobile-web-app-title\" content=\"Running Sheet\"><meta name=\"description\" content=\"Offline over-rate running sheet for cricket umpires – any T20 match, any playing conditions.\">")

rep("""+`<button type="button" class="big2 drink" data-act="drinks" data-a="${i}">${hasD?'Drinks ✓ +90s':'Drinks +90s'}</button><span class="qsep"></span>`+""",
    """+(drinkOvers(IN(i)).length?`<button type="button" class="big2 drink" data-act="drinks" data-a="${i}">${hasD?'Drinks ✓ +'+fmtD(dkLenNow()):'Drinks +'+fmtD(dkLenNow())}</button><span class="qsep"></span>`:'')+""")

rep("  if(!S || !S.matches){ S={matches:{},order:[],current:null,settings:defaultSettings(),tab:'i0'}; }", "  if(!S || !S.matches){ S={matches:{},order:[],current:null,settings:defaultSettings(),tab:'setup'}; }")

rx(r"\$\{isBBL\(\)\?' BBL: pick 12 if a team names a Designated Batter[^}]*\}", "")

# web page: manifest + service worker so the hosted page works offline after its first visit
rep('<meta name="description" content="Offline over-rate running sheet for cricket umpires – any T20 match, any playing conditions.">',
    '<meta name="description" content="Offline over-rate running sheet for cricket umpires – any T20 match, any playing conditions."><link rel="manifest" href="manifest.webmanifest">')
rep("  if(!S || !S.matches){ S={matches:{},order:[],current:null,settings:defaultSettings(),tab:'setup'}; }",
    "  if(!S || !S.matches){ S={matches:{},order:[],current:null,settings:defaultSettings(),tab:'setup'}; }\n  if(location.protocol==='https:' && 'serviceWorker' in navigator){ navigator.serviceWorker.register('sw.js').catch(()=>{}); }")

open(OUT, 'w', encoding='utf-8').write(t)
print('ok', len(t))
