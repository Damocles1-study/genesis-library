/* ---------- 第二十四章 · 日志和恢复 ---------- */
/* 和主线第 24 步的 WalDB 同一套规则（ARIES 的简化版） */
function WalDB(np, kp, rules){
  this.rules = rules; this.disk = {}; this.pageOf = {};
  for (let p = 0; p < np; p++) { const d = {}; for (let i = 0; i < kp; i++) { d['k' + (p * kp + i)] = 20; this.pageOf['k' + (p * kp + i)] = p; } this.disk[p] = {lsn: 0, d: d}; }
  this.logDisk = []; this.logMem = []; this.buf = {}; this.last = {}; this.lsn = 0;
}
WalDB.prototype.page = function(p){ if (!this.buf[p]) this.buf[p] = {lsn: this.disk[p].lsn, d: Object.assign({}, this.disk[p].d)}; return this.buf[p]; };
WalDB.prototype.append = function(r){ this.lsn++; r.lsn = r.lsn || this.lsn; r.prev = this.last[r.t]; this.last[r.t] = r.lsn; this.logMem.push(r); return r.lsn; };
WalDB.prototype.flushLog = function(upto){ const keep = []; this.logMem.forEach(r => (upto === undefined || r.lsn <= upto ? this.logDisk : keep).push(r)); this.logMem = keep; };
WalDB.prototype.begin = function(t){ this.append({t: t, type: 'begin'}); };
WalDB.prototype.update = function(t, k, v){ const pg = this.page(this.pageOf[k]); const n = this.append({t: t, type: 'upd', k: k, old: pg.d[k], nw: v}); pg.d[k] = v; pg.lsn = n; };
WalDB.prototype.commit = function(t){ this.append({t: t, type: 'commit'}); this.flushLog(); };
WalDB.prototype.flushPage = function(p){ if (!this.buf[p]) return; if (this.rules.includes('wal')) this.flushLog(this.buf[p].lsn); this.disk[p] = {lsn: this.buf[p].lsn, d: Object.assign({}, this.buf[p].d)}; };
WalDB.prototype.checkpoint = function(){
  const all = this.logDisk.concat(this.logMem), done = new Set(all.filter(r => r.type === 'commit' || r.type === 'end').map(r => r.t));
  const act = {}; [...new Set(all.map(r => r.t))].filter(t => t !== 0 && !done.has(t)).sort((a, b) => a - b).forEach(t => act[t] = this.last[t]);
  this.append({t: 0, type: 'ckpt', active: act}); this.flushLog();
};
WalDB.prototype.crash = function(){ this.buf = {}; this.logMem = []; this.last = {}; };
WalDB.prototype.recover = function(crashAt){
  const log = this.logDisk, by = {}; log.forEach(r => by[r.lsn] = r);
  const cks = log.filter(r => r.type === 'ckpt'), ck = cks.length ? cks[cks.length - 1] : null;
  const start = ck ? ck.lsn : 0, att = ck ? Object.assign({}, ck.active) : {};
  log.forEach(r => { if (r.lsn <= start || r.t === 0) return; if (r.type === 'commit' || r.type === 'end') delete att[r.t]; else att[r.t] = r.lsn; });
  const st = {redo: 0, skip: 0, undo: 0, losers: Object.keys(att).map(Number), news: []};
  log.forEach(r => { if (r.type !== 'upd' && r.type !== 'clr') return; const pg = this.page(this.pageOf[r.k]); if (pg.lsn < r.lsn) { pg.d[r.k] = r.nw; pg.lsn = r.lsn; st.redo++; } else st.skip++; });
  this.lsn = Math.max(0, ...log.map(r => r.lsn)); this.last = Object.assign({}, att);
  if (!this.rules.includes('undo')) { this.flushLog(); Object.keys(this.buf).forEach(p => this.flushPage(+p)); return st; }
  const todo = Object.assign({}, att);
  while (Object.keys(todo).length) {
    const t = +Object.keys(todo).reduce((a, b) => todo[a] >= todo[b] ? a : b), n = todo[t], r = by[n];
    if (!r || r.type === 'begin') { this.append({t: t, type: 'end'}); st.news.push(this.logMem[this.logMem.length - 1]); delete todo[t]; continue; }
    if (r.type === 'clr') { todo[t] = r.undoNext; continue; }
    if (r.type === 'upd') {
      const pg = this.page(this.pageOf[r.k]);
      const m = this.append({t: t, type: 'clr', k: r.k, nw: r.old, undoNext: r.prev});
      by[m] = this.logMem[this.logMem.length - 1]; st.news.push(by[m]);
      pg.d[r.k] = r.old; pg.lsn = m; st.undo++;
      if (crashAt !== undefined) { crashAt--; if (crashAt === 0) { this.flushLog(); return null; } }
    }
    todo[t] = r.prev;
  }
  this.flushLog(); Object.keys(this.buf).forEach(p => this.flushPage(+p));
  return st;
};
WalDB.prototype.state = function(){ const o = {}; Object.keys(this.disk).forEach(p => Object.assign(o, (this.buf[p] || this.disk[p]).d)); return o; };
function walRec(r){
  return r.lsn + ' ' + (r.t ? 'T' + r.t + ' ' : '') + (r.type === 'upd' ? 'upd ' + r.k + ' ' + r.old + '→' + r.nw : r.type === 'clr' ? 'clr ' + r.k + '←' + r.nw : r.type === 'ckpt' ? '检查点' : r.type);
}
function walTrial(seed, rules, dbl){
  const R = rng(seed), ri = (a, b) => a + Math.floor(R() * (b - a + 1)), pick = a => a[Math.floor(R() * a.length)];
  const db = new WalDB(4, 5, rules), truth = db.state(), keys = Object.keys(truth).sort();
  const owner = {}, live = {}; let nxt = 1;
  const steps = ri(5, 80);
  for (let s = 0; s < steps; s++) {
    const r = R(), ids = Object.keys(live).map(Number).sort((a, b) => a - b);
    if (r < 0.25 || !ids.length) { live[nxt] = {}; db.begin(nxt); nxt++; }
    else if (r < 0.75) {
      const t = pick(ids), free = keys.filter(k => owner[k] === undefined || owner[k] === t);
      if (free.length >= 2) {
        const i = Math.floor(R() * free.length); let j = Math.floor(R() * (free.length - 1)); if (j >= i) j++;
        const a = free[i], b = free[j], cur = db.state(), k = ri(1, 3);
        [[a, cur[a] - k], [b, cur[b] + k]].forEach(([x, v]) => { owner[x] = t; live[t][x] = v; db.update(t, x, v); });
      }
    } else if (r < 0.85) {
      const t = pick(ids); db.commit(t); Object.assign(truth, live[t]); delete live[t];
      Object.keys(owner).forEach(x => { if (owner[x] === t) delete owner[x]; });
    } else if (r < 0.97) db.flushPage(Math.floor(R() * 4));
    else db.checkpoint();
  }
  db.crash();
  if (dbl) { db.recover(ri(1, 3)); db.crash(); }
  db.recover();
  const s = db.state(); return keys.every(k => s[k] === truth[k]);
}

dev('#walFig', box => {
  const RULES = [['两条都守', ['wal', 'undo']], ['不守“先写日志”', ['undo']], ['只重做、不撤销', ['wal']]];
  const ACT = [
    ['T1 开始', d => d.begin(1)], ['T1：k0 = 15', d => d.update(1, 'k0', 15)], ['T1：k5 = 25', d => d.update(1, 'k5', 25)], ['T1 提交', d => d.commit(1), 1],
    ['T2 开始', d => d.begin(2)], ['T2：k1 = 99', d => d.update(2, 'k1', 99)], ['写回第 0 页', d => d.flushPage(0)],
    ['T3 开始', d => d.begin(3)], ['T3：k6 = 1', d => d.update(3, 'k6', 1)], ['写回第 1 页', d => d.flushPage(1)], ['T3 提交', d => d.commit(3), 3],
    ['T2：k2 = 50', d => d.update(2, 'k2', 50)], ['写回第 0 页', d => d.flushPage(0)]
  ];
  let rule = 0, db, pos, phase, truth, st, msg;
  const reset = () => { db = new WalDB(2, 5, RULES[rule][1]); pos = 0; phase = 'run'; truth = db.state(); st = null; msg = '按“下一步”开始。'; };
  const pend = {1: {k0: 15, k5: 25}, 3: {k6: 1}};
  const pages = (src, label) => Object.keys(db.disk).map(p => {
    const pg = src[p]; if (!pg) return ' 第 ' + p + ' 页：（不在这里）';
    return ' 第 ' + p + ' 页（页号 ' + pg.lsn + '）\n  ' + Object.entries(pg.d).map(([k, v]) => k + '=' + (v !== 20 ? '<span class="hi">' + v + '</span>' : v)).join(' ');
  }).join('\n');
  const draw = () => {
    $('[data-k="script"]', box).innerHTML = ACT.map((a, i) => (i < pos ? '✓' : i === pos && phase === 'run' ? '▶' : ' ') + ' ' + (i + 1) + ' ' + a[0]).join('\n');
    $('[data-k="mem"]', box).innerHTML = '内存' + (phase === 'crashed' ? '（断电，全空了）' : '') + '\n' + pages(db.buf) + '\n\n内存里的日志\n ' + (db.logMem.length ? db.logMem.map(walRec).join('\n ') : '（空）');
    $('[data-k="disk"]', box).innerHTML = '磁盘\n' + pages(db.disk) + '\n\n磁盘上的日志\n ' + (db.logDisk.length ? db.logDisk.map(r => st && st.news.includes(r) ? '<span class="hi">' + walRec(r) + '</span>' : walRec(r)).join('\n ') : '（空）');
    const s = db.state(), keys = ['k0', 'k1', 'k2', 'k5', 'k6'];
    const rows = [['应该是（只算已提交的）', keys.map(k => k + '=' + truth[k]).join(' ')]];
    if (phase === 'done') {
      const ok = Object.keys(truth).every(k => s[k] === truth[k]);
      rows.push(['恢复以后', keys.map(k => k + '=' + s[k]).join(' ')], ['对不对', ok ? '对' : '错：' + Object.keys(truth).filter(k => s[k] !== truth[k]).map(k => k + ' 应该是 ' + truth[k] + '，现在是 ' + s[k]).join('；')]);
    }
    kv($('[data-k="kv"]', box), rows);
    $('.say', box).textContent = msg;
  };
  btnRow($('[data-k="rule"]', box), RULES.map(r => r[0]), 0, i => { rule = i; reset(); draw(); });
  box.addEventListener('click', e => {
    const b = e.target.closest('button[data-x]'); if (!b || !box.contains(b)) return;
    const x = b.dataset.x;
    if (x === 'reset') reset();
    else if (x === 'next') {
      if (phase !== 'run') msg = phase === 'crashed' ? '已经断电了，按“恢复”。' : '恢复完了，按“重来”再试一次。';
      else if (pos >= ACT.length) msg = '走完了，按“断电”。';
      else {
        const a = ACT[pos]; a[1](db); if (a[2]) Object.assign(truth, pend[a[2]]);
        msg = '第 ' + (pos + 1) + ' 步：' + a[0] + '。' + (a[2] ? '提交：日志全部写到磁盘，数据页没动。' : a[0].startsWith('写回') ? (RULES[rule][1].includes('wal') ? '按“先写日志”，先把改这一页的日志刷到磁盘，再写页。' : '没守“先写日志”：页直接写回，日志可能还在内存里。') : a[0].includes('=') ? '改的是内存里的页，日志也先记在内存里。' : '');
        pos++;
      }
    } else if (x === 'crash') {
      if (phase !== 'run') msg = '已经断过电了。';
      else { db.crash(); phase = 'crashed'; msg = '断电！内存里的页和还没写到磁盘的日志全没了。磁盘上剩下的页，有的旧、有的含着没提交的改动。按“恢复”。'; }
    } else if (x === 'rec') {
      if (phase !== 'crashed') msg = phase === 'run' ? '先按“断电”。' : '已经恢复过了。';
      else {
        st = db.recover(); phase = 'done';
        msg = '分析：输家是 ' + (st.losers.length ? st.losers.map(t => 'T' + t).join('、') : '（没有）') + '。重做 ' + st.redo + ' 条、跳过 ' + st.skip + ' 条（页上的号已经够新），撤销 ' + st.undo + ' 条' + (st.news.length ? '，新写的补偿日志标了颜色' : '') + '。' + (RULES[rule][1].includes('undo') ? '' : '这次没撤销，输家的改动留在了页上。');
      }
    }
    draw();
  });
  reset(); draw();
});

dev('#crashFig', box => {
  const CFG = [['两条规矩都守', ['wal', 'undo'], false], ['两条都守，恢复到一半又断电', ['wal', 'undo'], true], ['不守“先写日志”', ['undo'], false], ['只重做、不撤销', ['wal'], false]];
  const MAIN = [0, 0, 242, 901];
  let base = 1;
  const run = () => {
    const res = CFG.map(c => { let bad = 0; for (let s = 0; s < 1000; s++) if (!walTrial(base * 1000 + s, c[1], c[2])) bad++; return bad; });
    $('[data-k="bars"]', box).innerHTML = CFG.map((c, i) => '<div><span>' + c[0] + '</span><i class="' + (res[i] ? 't' : '') + '" style="width:' + Math.max(0.3, res[i] / 10) + '%"></i><b>错 ' + res[i] + '</b></div>').join('');
    $('[data-k="seed"]', box).textContent = '第 ' + base + ' 组随机数';
    $('.say', box).textContent = '错的次数（主线用 Python 的随机数跑出来是 ' + MAIN.join('、') + '）。守住两条规矩，怎样断电都对；少一条，就会有一部分断电时刻出错。';
    base++;
  };
  box.addEventListener('click', e => { if (e.target.closest('button[data-x="go"]')) run(); });
  run();
});
