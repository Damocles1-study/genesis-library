/* ---------- 第二十三章 · 多版本和隔离级别 ---------- */
/* 和主线第 23 步的 MV 同一套规则：versions[键] = [[值, 提交时刻或 null, 谁写的], ...] */
function MVdb(start){
  this.clock = 0; this.v = {}; this.active = {};
  for (const k in start) this.v[k] = [[start[k], 0, 0]];
}
MVdb.prototype.begin = function(level){
  this.clock++;
  const t = {id: this.clock, start: this.clock, level: level, writes: {}, reads: new Set(), scans: [], ok: true, done: false};
  this.active[t.id] = t; return t;
};
MVdb.prototype.vis = function(t, ver){
  const c = ver[1], w = ver[2];
  if (w === t.id) return true;
  if (t.level === 'RU') return true;
  if (c === null) return false;
  if (t.level === 'RC') return true;
  return c <= t.start;
};
MVdb.prototype.read = function(t, k){
  t.reads.add(k);
  const vs = this.v[k] || [];
  for (let i = vs.length - 1; i >= 0; i--) if (this.vis(t, vs[i])) return vs[i][0];
  return null;
};
MVdb.prototype.scan = function(t, pred){
  const ks = Object.keys(this.v).filter(k => { const x = this.read(t, k); return x !== null && pred(k, x); }).sort();
  t.scans.push(pred); return ks;
};
MVdb.prototype.write = function(t, k, val){
  this.v[k] = (this.v[k] || []).filter(x => !(x[2] === t.id && x[1] === null));
  this.v[k].push([val, null, t.id]); t.writes[k] = val;
};
MVdb.prototype.newer = function(t, k){ return (this.v[k] || []).some(x => x[1] !== null && x[1] > t.start && x[2] !== t.id); };
MVdb.prototype.commit = function(t){
  this.clock++;
  let bad = null;
  if (t.level === 'SI' || t.level === 'SER') {
    const k = Object.keys(t.writes).find(k => this.newer(t, k));
    if (k) bad = '“' + k + '”已经被别人先改了';
  }
  if (t.level === 'SER' && !bad) {
    const k = [...t.reads].sort().find(k => this.newer(t, k));
    if (k) bad = '读过的“' + k + '”被别人改了';
    t.scans.forEach(p => { for (const key in this.v) if (!bad && this.v[key].some(x => x[1] !== null && x[1] > t.start && x[2] !== t.id && x[0] !== null && p(key, x[0]))) bad = '查过的范围里多了“' + key + '”'; });
  }
  if (bad) { this.abort(t); return bad; }
  for (const k in this.v) this.v[k] = this.v[k].map(x => [x[0], (x[2] === t.id && x[1] === null) ? this.clock : x[1], x[2]]);
  delete this.active[t.id]; t.done = true; return null;
};
MVdb.prototype.abort = function(t){
  for (const k in this.v) this.v[k] = this.v[k].filter(x => !(x[2] === t.id && x[1] === null));
  t.ok = false; t.done = true; delete this.active[t.id];
};
MVdb.prototype.latest = function(k){ const vs = (this.v[k] || []).filter(x => x[1] !== null); return vs.length ? vs[vs.length - 1][0] : null; };

const MV_LV = [['RU', '读未提交'], ['RC', '读已提交'], ['SI', '快照'], ['SER', '可串行化']];
function mvCommitText(db, t){
  const bad = db.commit(t);
  return bad ? 'T' + t.id + ' 提交失败：' + bad + '，被撤销，要重来。' : 'T' + t.id + ' 提交成功（第 ' + db.clock + ' 刻）。';
}
function mvScripts(){
  return [
    {name: '脏读', start: {'小格木头': 12}, steps: [
      [1, '写 小格木头 = 100', (db, T) => { db.write(T[1], '小格木头', 100); return 'T1 把小格的木头写成 100，还没提交。'; }],
      [2, '读 小格木头', (db, T, L) => { L.seen = db.read(T[2], '小格木头'); return 'T2 读到 ' + L.seen + '。'; }],
      [1, '撤销', (db, T) => { db.abort(T[1]); return 'T1 撤销了，100 作废。'; }]],
      bad: L => L.seen === 100,
      say: (L, b) => b ? 'T2 读到的 100 后来被撤销了，它根本没存在过：脏读（✗）。' : 'T2 读到的是已经提交的 12，没有脏读（✓）。'},
    {name: '不可重复读', start: {'小格木头': 12}, steps: [
      [1, '读 小格木头', (db, T, L) => { L.a1 = db.read(T[1], '小格木头'); return 'T1 读到 ' + L.a1 + '。'; }],
      [2, '写 小格木头 = 7', (db, T) => { db.write(T[2], '小格木头', 7); return 'T2 把它写成 7。'; }],
      [2, '提交', (db, T) => mvCommitText(db, T[2])],
      [1, '再读 小格木头', (db, T, L) => { L.a2 = db.read(T[1], '小格木头'); return 'T1 再读，读到 ' + L.a2 + '。'; }]],
      bad: L => L.a2 !== L.a1,
      say: (L, b) => b ? '同一个事务里读两次，' + L.a1 + ' 变成了 ' + L.a2 + '：不可重复读（✗）。' : 'T1 两次都读到 ' + L.a1 + '（✓）。'},
    {name: '幻读', start: {'第1局': 12, '第2局': 7}, steps: [
      [1, '查 得分 ≥ 5 的局', (db, T, L) => { const r = db.scan(T[1], (k, v) => v >= 5); L.n1 = r.length; return 'T1 查到 ' + r.length + ' 局：' + r.join('、') + '。'; }],
      [2, '插入 第3局 = 30', (db, T) => { db.write(T[2], '第3局', 30); return 'T2 插入一局 30 分的。'; }],
      [2, '提交', (db, T) => mvCommitText(db, T[2])],
      [1, '再查 得分 ≥ 5 的局', (db, T, L) => { const r = db.scan(T[1], (k, v) => v >= 5); L.n2 = r.length; return 'T1 再查，查到 ' + r.length + ' 局：' + r.join('、') + '。'; }]],
      bad: L => L.n2 !== L.n1,
      say: (L, b) => b ? '同样的条件查两次，凭空多了一行：幻读（✗）。' : '两次都是 ' + L.n1 + ' 局（✓）。'},
    {name: '丢失更新', start: {'豆子木头': 30}, steps: [
      [1, '读 豆子木头', (db, T, L) => { L.x = db.read(T[1], '豆子木头'); return 'T1 读到 ' + L.x + '。'; }],
      [2, '读 豆子木头', (db, T, L) => { L.y = db.read(T[2], '豆子木头'); return 'T2 读到 ' + L.y + '。'; }],
      [1, '写 豆子木头 = 读到的 + 5', (db, T, L) => { db.write(T[1], '豆子木头', L.x + 5); return 'T1 写成 ' + (L.x + 5) + '。'; }],
      [2, '写 豆子木头 = 读到的 − 3', (db, T, L) => { db.write(T[2], '豆子木头', L.y - 3); return 'T2 写成 ' + (L.y - 3) + '。'; }],
      [1, '提交', (db, T, L) => { const s = mvCommitText(db, T[1]); L.ra = T[1].ok; return s; }],
      [2, '提交', (db, T, L) => { const s = mvCommitText(db, T[2]); L.rb = T[2].ok; return s; }]],
      bad: (L, db) => db.latest('豆子木头') !== 32 && L.ra && L.rb,
      say: (L, b, db) => b ? '两个都提交了，最后是 ' + db.latest('豆子木头') + '，应该是 30 + 5 − 3 = 32：有一个人的改动丢了（✗）。' : '最后是 ' + db.latest('豆子木头') + '。' + (L.rb === false ? '后提交的 T2 被撤销了，重来一次就会读到新值，改动不会丢（✓）。' : '（✓）')},
    {name: '写偏斜', start: {'小格守夜': 1, '豆子守夜': 1}, steps: [
      [1, '读 小格守夜 + 豆子守夜', (db, T, L) => { L.s1 = db.read(T[1], '小格守夜') + db.read(T[1], '豆子守夜'); return 'T1（小格）看到守夜的有 ' + L.s1 + ' 个人。'; }],
      [1, '若 ≥ 2：小格守夜 = 0', (db, T, L) => { if (L.s1 >= 2) { db.write(T[1], '小格守夜', 0); return '还有别人守，小格请假。'; } return '只剩他一个，小格不请假。'; }],
      [2, '读 小格守夜 + 豆子守夜', (db, T, L) => { L.s2 = db.read(T[2], '小格守夜') + db.read(T[2], '豆子守夜'); return 'T2（豆子）看到守夜的有 ' + L.s2 + ' 个人。'; }],
      [2, '若 ≥ 2：豆子守夜 = 0', (db, T, L) => { if (L.s2 >= 2) { db.write(T[2], '豆子守夜', 0); return '还有别人守，豆子请假。'; } return '只剩他一个，豆子不请假。'; }],
      [1, '提交', (db, T) => mvCommitText(db, T[1])],
      [2, '提交', (db, T) => mvCommitText(db, T[2])]],
      bad: (L, db) => db.latest('小格守夜') + db.latest('豆子守夜') === 0,
      say: (L, b, db) => b ? '两个人都请了假，夜里没人守：写偏斜（✗）。他们改的是不同的行，快照隔离看不出冲突。' : '最后还有 ' + (db.latest('小格守夜') + db.latest('豆子守夜')) + ' 个人守夜（✓）。' + (L.s2 < 2 ? '豆子读到了“小格不守了”，就没请假' + (MV_LAST_LV === 'RU' ? '——他读的是小格还没提交的改动，这次是碰巧。' : '。') : '')}
  ];
}
let MV_LAST_LV = 'SI';
function mvRun(si, lv, upto){
  const S = mvScripts()[si];
  const db = new MVdb(S.start), T = {1: db.begin(lv), 2: db.begin(lv)}, L = {}, log = [];
  const n = upto === undefined ? S.steps.length : upto;
  for (let i = 0; i < n; i++) {
    const [t, , f] = S.steps[i];
    if (T[t].done) { log.push('T' + t + ' 已经结束了，跳过。'); continue; }
    log.push(f(db, T, L));
  }
  return {S: S, db: db, T: T, L: L, log: log, end: n === S.steps.length};
}

dev('#mvFig', box => {
  let an = 4, lv = 2, pos = 0;
  const lvText = t => t.level === 'RU' ? '看得见所有版本，连没提交的' : t.level === 'RC' ? '每次读都看最新提交的' : '只看第 ' + t.start + ' 刻以前提交的';
  const draw = () => {
    MV_LAST_LV = MV_LV[lv][0];
    const R = mvRun(an, MV_LV[lv][0], pos);
    $('[data-k="pos"]', box).textContent = pos + ' / ' + R.S.steps.length;
    $('[data-k="steps"]', box).innerHTML = [1, 2].map(t => {
      const st = R.T[t];
      return 'T' + t + '（' + MV_LV[lv][1] + '，第 ' + st.start + ' 刻开始）\n' + R.S.steps.map((s, i) => s[0] !== t ? null :
        ' ' + (i < pos ? '✓' : i === pos ? '▶' : ' ') + ' ' + s[1]).filter(Boolean).join('\n') +
        (st.done ? '\n ' + (st.ok ? '<span class="hi">已提交</span>' : '<span class="dim">已撤销</span>') : '');
    }).join('\n\n');
    $('[data-k="ver"]', box).innerHTML = '仓库里的版本（从旧到新）\n' + Object.keys(R.db.v).map(k => ' ' + k + '：' + (R.db.v[k].length ? R.db.v[k].map(x =>
      x[0] + (x[1] === null ? '<span class="dim">（未·T' + x[2] + '）</span>' : '（第 ' + x[1] + ' 刻）')).join(' → ') : '（空）')).join('\n') +
      '\n\n各看什么\n' + [1, 2].map(t => ' T' + t + '：' + lvText(R.T[t])).join('\n') +
      '\n\n刚才\n ' + (R.log.length ? R.log[R.log.length - 1] : '两个事务刚开始。');
    let say = '';
    if (R.end) { const b = R.S.bad(R.L, R.db); say = R.S.say(R.L, b, R.db); }
    else say = '按“下一步”，第 ' + (pos + 1) + ' 步由 T' + R.S.steps[pos][0] + ' 做：' + R.S.steps[pos][1] + '。';
    $('.say', box).textContent = say;
  };
  const anBox = $('[data-k="an"]', box), lvBox = $('[data-k="lv"]', box);
  btnRow(anBox, mvScripts().map(s => s.name), an, i => { an = i; pos = 0; draw(); });
  btnRow(lvBox, MV_LV.map(x => x[1]), lv, i => { lv = i; pos = 0; draw(); });
  box.addEventListener('click', e => {
    const b = e.target.closest('button[data-x]'); if (!b) return;
    if (b.dataset.x === 'next') { if (pos < mvScripts()[an].steps.length) pos++; }
    else pos = 0;
    draw();
  });
  window.addEventListener('mv-load', e => {
    an = e.detail.an; lv = e.detail.lv; pos = mvScripts()[an].steps.length;
    $$('button', anBox).forEach((x, i) => x.classList.toggle('on', i === an));
    $$('button', lvBox).forEach((x, i) => x.classList.toggle('on', i === lv));
    draw();
  });
  draw();
});

dev('#isoFig', box => {
  const SS = mvScripts();
  const cell = (si, li) => { MV_LAST_LV = MV_LV[li][0]; const R = mvRun(si, MV_LV[li][0]); return R.S.bad(R.L, R.db); };
  $('[data-k="tab"]', box).innerHTML = '<div class="scroll-x"><table class="t tt"><tr><th></th>' + MV_LV.map(x => '<th>' + x[1] + '</th>').join('') + '</tr>' +
    SS.map((s, si) => '<tr><th>' + s.name + '</th>' + MV_LV.map((x, li) => {
      const b = cell(si, li);
      return '<td><button class="btn" data-a="' + si + '" data-v="' + li + '" style="min-width:3em;color:' + (b ? 'var(--ter)' : 'var(--l1)') + '">' + (b ? '✗' : '✓') + '</button></td>';
    }).join('') + '</tr>').join('') + '</table></div>';
  $('.say', box).textContent = '从左往右，挡住的怪事越来越多；快照这一列只剩写偏斜。读未提交那一格写偏斜是 ✓，是碰巧：点它看看为什么。';
  box.addEventListener('click', e => {
    const b = e.target.closest('button[data-a]'); if (!b || !box.contains(b)) return;
    const si = +b.dataset.a, li = +b.dataset.v;
    MV_LAST_LV = MV_LV[li][0];
    const R = mvRun(si, MV_LV[li][0]);
    $('.say', box).textContent = SS[si].name + ' · ' + MV_LV[li][1] + '：' + R.S.say(R.L, R.S.bad(R.L, R.db), R.db) + ' 上面的装置已经换成这个剧本，可以按“重来”一步一步看。';
    window.dispatchEvent(new CustomEvent('mv-load', {detail: {an: si, lv: li}}));
  });
});
