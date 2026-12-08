/* ---------- 第二十五章 · 复制 ---------- */
/* 和主线第 25 步的 Raft 同一套规则（只有选领导和复制日志），时间单位毫秒 */
function RaftSim(n, seed){
  this.n = n; this.R = rng(seed); this.now = 0; this.seq = 0; this.ev = []; this.cut = new Set(); this.leaders = {}; this.bad = 0;
  this.N = []; for (let i = 0; i < n; i++) this.N.push({id: i, term: 0, voted: null, log: [], commit: 0, role: '跟随者', votes: new Set(), next: {}, match: {}, alive: true, gen: 0, t0: 0, t1: 0});
  for (let i = 0; i < n; i++) this.resetTimer(i);
}
RaftSim.prototype.uni = function(a, b){ return a + (b - a) * this.R(); };
RaftSim.prototype.push = function(t, kind, data){
  this.seq++; const e = [t, this.seq, kind, data];
  let lo = 0, hi = this.ev.length; while (lo < hi) { const m = (lo + hi) >> 1; const x = this.ev[m]; if (x[0] < t || (x[0] === t && x[1] < e[1])) lo = m + 1; else hi = m; }
  this.ev.splice(lo, 0, e);
};
RaftSim.prototype.resetTimer = function(i){ const nd = this.N[i]; nd.gen++; const d = this.uni(150, 300); nd.t0 = this.now; nd.t1 = this.now + d; this.push(nd.t1, 'timeout', [i, nd.gen]); };
RaftSim.prototype.isCut = function(a, b){ return this.cut.has(a + '-' + b) || this.cut.has(b + '-' + a); };
RaftSim.prototype.send = function(a, b, msg){ if (this.isCut(a, b)) return; this.push(this.now + this.uni(5, 15), 'msg', [a, b, msg, this.now]); };
RaftSim.prototype.last = function(nd){ return [nd.log.length, nd.log.length ? nd.log[nd.log.length - 1][0] : 0]; };
RaftSim.prototype.stepDown = function(nd, term){ if (term > nd.term) { nd.term = term; nd.voted = null; if (nd.role !== '跟随者') { nd.role = '跟随者'; this.resetTimer(nd.id); } } };
RaftSim.prototype.heartbeat = function(i){
  const nd = this.N[i];
  for (let p = 0; p < this.n; p++) if (p !== i) { const nx = nd.next[p], pt = nx >= 2 ? nd.log[nx - 2][0] : 0; this.send(i, p, ['append', nd.term, nx - 1, pt, nd.log.slice(nx - 1), nd.commit]); }
};
RaftSim.prototype.handle = function(kind, data){
  if (kind === 'timeout') {
    const [i, gen] = data, nd = this.N[i];
    if (!nd.alive || gen !== nd.gen || nd.role === '领导') return;
    nd.term++; nd.role = '候选人'; nd.voted = i; nd.votes = new Set([i]); this.resetTimer(i);
    const [li, lt] = this.last(nd);
    for (let p = 0; p < this.n; p++) if (p !== i) this.send(i, p, ['vote?', nd.term, li, lt]);
  } else if (kind === 'beat') {
    const [i, term] = data, nd = this.N[i];
    if (nd.alive && nd.role === '领导' && nd.term === term) { this.heartbeat(i); this.push(this.now + 50, 'beat', [i, term]); }
  } else if (kind === 'msg') {
    const [a, b, msg] = data, nd = this.N[b];
    if (!nd.alive) return;
    this.stepDown(nd, msg[1]);
    if (msg[0] === 'vote?') {
      const [, term, li, lt] = msg, [mi, mt] = this.last(nd);
      const ok = term === nd.term && (nd.voted === null || nd.voted === a) && (lt > mt || (lt === mt && li >= mi));
      if (ok) { nd.voted = a; this.resetTimer(b); }
      this.send(b, a, ['vote', nd.term, ok]);
    } else if (msg[0] === 'vote') {
      if (nd.role === '候选人' && msg[1] === nd.term && msg[2]) {
        nd.votes.add(a);
        if (nd.votes.size * 2 > this.n) {
          nd.role = '领导';
          if (this.leaders[nd.term] !== undefined && this.leaders[nd.term] !== b) this.bad++;
          this.leaders[nd.term] = b;
          nd.next = {}; nd.match = {}; for (let p = 0; p < this.n; p++) { nd.next[p] = nd.log.length + 1; nd.match[p] = 0; }
          this.push(this.now, 'beat', [b, nd.term]);
        }
      }
    } else if (msg[0] === 'append') {
      const [, term, prev, pt, ents, lc] = msg;
      if (term < nd.term) { this.send(b, a, ['ack', nd.term, false, 0]); return; }
      if (nd.role !== '跟随者') nd.role = '跟随者';
      this.resetTimer(b);
      if (prev > nd.log.length || (prev >= 1 && nd.log[prev - 1][0] !== pt)) { this.send(b, a, ['ack', nd.term, false, 0]); return; }
      ents.forEach((e, j) => { const k = prev + 1 + j; if (k <= nd.log.length && nd.log[k - 1][0] !== e[0]) nd.log.length = k - 1; if (k > nd.log.length) nd.log.push(e); });
      nd.commit = Math.max(nd.commit, Math.min(lc, prev + ents.length));
      this.send(b, a, ['ack', nd.term, true, prev + ents.length]);
    } else if (msg[0] === 'ack') {
      const [, term, ok, m] = msg;
      if (nd.role !== '领导' || term !== nd.term) return;
      if (ok) {
        nd.match[a] = Math.max(nd.match[a], m); nd.next[a] = nd.match[a] + 1;
        for (let k = nd.log.length; k > nd.commit; k--) {
          let c = 1; for (let p = 0; p < this.n; p++) if (p !== b && nd.match[p] >= k) c++;
          if (nd.log[k - 1][0] === nd.term && c > Math.floor(this.n / 2)) { nd.commit = k; break; }
        }
      } else nd.next[a] = Math.max(1, nd.next[a] - 1);
    }
  }
};
RaftSim.prototype.run = function(until){ while (this.ev.length && this.ev[0][0] <= until) { const e = this.ev.shift(); this.now = e[0]; this.handle(e[2], e[3]); if (!this.safe()) this.bad++; } this.now = until; };
RaftSim.prototype.leader = function(){ let L = null; this.N.forEach(nd => { if (nd.alive && nd.role === '领导' && (L === null || nd.term > this.N[L].term)) L = nd.id; }); return L; };
RaftSim.prototype.write = function(i, cmd){ const nd = this.N[i]; if (nd.role !== '领导') return false; nd.log.push([nd.term, cmd]); nd.match[i] = nd.log.length; return true; };
RaftSim.prototype.crash = function(i){ this.N[i].alive = false; };
RaftSim.prototype.restart = function(i){ const nd = this.N[i]; nd.alive = true; nd.role = '跟随者'; nd.commit = 0; this.resetTimer(i); };
RaftSim.prototype.safe = function(){
  for (const x of this.N) for (const y of this.N) {
    const a = x.log.slice(0, x.commit), b = y.log.slice(0, y.commit), m = Math.min(a.length, b.length);
    for (let i = 0; i < m; i++) if (a[i][0] !== b[i][0] || a[i][1] !== b[i][1]) return false;
  }
  return true;
};

dev('#raftFig', box => {
  const SPD = [['慢', 15], ['中', 40], ['快', 120]];
  let sim, playing = false, spd = 1, last = 0, cnt = 0, side = null, msg = '';
  const svg = $('[data-k="svg"]', box), CX = 180, CY = 112, RR = 82;
  const pos = i => [CX + RR * Math.sin(i * 2 * Math.PI / 5), CY - RR * Math.cos(i * 2 * Math.PI / 5)];
  const reset = () => { sim = new RaftSim(5, 7); cnt = 0; side = null; msg = '谁都还不是领导。按“播放”。'; };
  const draw = () => {
    let s = '';
    for (let a = 0; a < 5; a++) for (let b = a + 1; b < 5; b++) {
      const [x1, y1] = pos(a), [x2, y2] = pos(b);
      s += '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + (sim.isCut(a, b) ? 'var(--ter)' : 'var(--rule)') + '" stroke-width="1" ' + (sim.isCut(a, b) ? 'stroke-dasharray="3 4"' : '') + '/>';
    }
    sim.ev.forEach(e => {
      if (e[2] !== 'msg') return;
      const [a, b, m, t0] = e[3], f = Math.max(0, Math.min(1, (sim.now - t0) / (e[0] - t0)));
      const [x1, y1] = pos(a), [x2, y2] = pos(b);
      const c = m[0] === 'append' ? 'var(--main)' : m[0] === 'ack' ? 'var(--ter)' : 'var(--gold)';
      s += '<circle cx="' + (x1 + (x2 - x1) * f) + '" cy="' + (y1 + (y2 - y1) * f) + '" r="3.2" fill="' + c + '"/>';
    });
    sim.N.forEach(nd => {
      const [x, y] = pos(nd.id);
      const fill = !nd.alive ? 'var(--paper-2)' : nd.role === '领导' ? 'var(--main)' : nd.role === '候选人' ? 'var(--gold)' : 'var(--card)';
      if (nd.alive && nd.role !== '领导') {
        const f = Math.max(0, Math.min(1, (sim.now - nd.t0) / (nd.t1 - nd.t0))), a = f * 2 * Math.PI, r = 25;
        const ex = x + r * Math.sin(a), ey = y - r * Math.cos(a);
        s += '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="none" stroke="var(--rule)" stroke-width="3"/>';
        if (f > 0.001) s += f >= 0.999 ? '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="none" stroke="var(--gold)" stroke-width="3"/>' :
          '<path d="M' + x + ' ' + (y - r) + ' A' + r + ' ' + r + ' 0 ' + (a > Math.PI ? 1 : 0) + ' 1 ' + ex + ' ' + ey + '" fill="none" stroke="var(--gold)" stroke-width="3"/>';
      }
      s += '<circle cx="' + x + '" cy="' + y + '" r="20" fill="' + fill + '" stroke="var(--ink-2)" stroke-width="1.2"' + (nd.alive ? '' : ' stroke-dasharray="3 3"') + '/>';
      s += txt(x, y + 5, nd.id + '号', {s: 13, w: true, c: nd.alive && nd.role === '领导' ? 'var(--paper)' : 'var(--ink)', halo: false});
      s += txt(x, y + (nd.id === 0 ? -30 : 36), (nd.alive ? '任期 ' + nd.term : '断电') + (nd.alive && nd.role !== '跟随者' ? ' · ' + nd.role : ''), {s: 11, c: 'var(--ink-2)'});
    });
    s += txt(CX, 236, '第 ' + Math.round(sim.now) + ' 毫秒', {s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = s;
    $('[data-k="log"]', box).innerHTML = sim.N.map(nd => nd.id + '号 ' + (nd.alive ? '' : '✗ ') + '提交到 ' + nd.commit + '｜' + (nd.log.length ? nd.log.map((e, i) => (i < nd.commit ? '<span class="hi">' : '<span class="dim">') + e[1] + '·' + e[0] + '</span>').join(' ') : '（空）')).join('\n');
    const L = sim.leader();
    kv($('[data-k="kv"]', box), [['领导', L === null ? '（还没有）' : L + ' 号，任期 ' + sim.N[L].term], ['出过的领导（任期 → 几号）', Object.entries(sim.leaders).map(([t, i]) => t + ' → ' + i).join('，') || '（没有）'], ['提交了的日志各台一致', sim.bad ? '出错 ' + sim.bad + ' 次' : '是']]);
    $('.say', box).textContent = msg;
  };
  const tick = t => {
    if (!playing) return;
    const dt = last ? Math.min(100, t - last) : 0; last = t;
    sim.run(sim.now + dt / 1000 * SPD[spd][1]);
    const L = sim.leader();
    if (L !== null && /还不是领导|选不出|正在选/.test(msg)) msg = L + ' 号拿到了过半数的票，当上任期 ' + sim.N[L].term + ' 的领导。可以按“写一条”了。';
    draw(); requestAnimationFrame(tick);
  };
  btnRow($('[data-k="spd"]', box), SPD.map(x => x[0]), spd, i => { spd = i; });
  box.addEventListener('click', e => {
    const b = e.target.closest('button[data-x]'); if (!b || !box.contains(b)) return;
    const x = b.dataset.x, L = sim.leader();
    if (x === 'play') { playing = !playing; b.textContent = playing ? '暂停' : '播放'; last = 0; if (playing) requestAnimationFrame(tick); }
    else if (x === 'reset') reset();
    else if (x === 'write') {
      if (L === null) msg = '现在没有领导，写不进去，等选出来。';
      else { cnt++; sim.write(L, (side && side.includes(L) ? '小岛' : '存档') + cnt); msg = L + ' 号领导把“' + sim.N[L].log[sim.N[L].log.length - 1][1] + '”记进日志（灰色），发给大家；过半数记下了才变成提交（深色）。' + (side && side.includes(L) ? '它在少数那边，凑不够过半数，这条一直提交不了。' : ''); }
    } else if (x === 'kill') {
      if (L === null) msg = '现在没有领导。';
      else { sim.crash(L); msg = L + ' 号领导断电了。心跳停了，等其他机器的圈走完，会有人站出来拉票，任期加一。正在选……'; }
    } else if (x === 'up') {
      const d = sim.N.filter(nd => !nd.alive); d.forEach(nd => sim.restart(nd.id));
      msg = d.length ? d.map(nd => nd.id + ' 号').join('、') + '重启了：任期和日志存在磁盘上，提交号从 0 重新学，跟着领导补上落下的日志。' : '没有断电的机器。';
    } else if (x === 'cut') {
      if (side) msg = '网已经断了。';
      else {
        const a = L === null ? 0 : L, bb = (a + 1) % 5; side = [a, bb];
        for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) if (side.includes(i) && !side.includes(j)) sim.cut.add(i + '-' + j);
        msg = '网断成两半：' + a + '、' + bb + ' 号在少数那边，另外三台在多数那边。' + (L !== null ? '旧领导还以为自己是领导，可它收的写凑不够过半数；多数那边会选出新领导（任期更大）。' : '');
      }
    } else if (x === 'heal') {
      if (!side) msg = '网本来就是通的。';
      else { sim.cut.clear(); side = null; msg = '网通了。旧领导一收到更大的任期就退回跟随者；它那边没提交的日志，会被新领导的日志盖掉。'; }
    }
    draw();
  });
  reset(); draw();
});

dev('#quorumFig', box => {
  let N = 3, W = 1, R = 1, pick = null;
  const svg = $('[data-k="svg"]', box), rr = rng(25);
  const sample = (n, k, f) => { const a = [...Array(n).keys()]; for (let i = n - 1; i > 0; i--) { const j = Math.floor(f() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a.slice(0, k); };
  const draw = () => {
    W = Math.min(W, N); R = Math.min(R, N);
    $('#qrWO').textContent = W; $('#qrRO').textContent = R;
    const f = rng(N * 100 + W * 10 + R); let stale = 0;
    for (let t = 0; t < 10000; t++) { const w = new Set(sample(N, W, f)); if (!sample(N, R, f).some(p => w.has(p))) stale++; }
    let s = ''; const bw = Math.min(46, 320 / N - 6), gap = (360 - N * bw) / (N + 1);
    for (let i = 0; i < N; i++) {
      const x = gap + i * (bw + gap), wr = pick && pick.w.includes(i), rd = pick && pick.r.includes(i);
      s += '<rect x="' + x + '" y="18" width="' + bw + '" height="40" rx="5" fill="' + (wr ? 'var(--main)' : 'var(--card)') + '" stroke="' + (rd ? 'var(--ter)' : 'var(--ink-3)') + '" stroke-width="' + (rd ? 4 : 1.2) + '"/>';
      s += txt(x + bw / 2, 44, wr ? '新' : '旧', {s: 14, w: true, c: wr ? 'var(--paper)' : 'var(--ink-2)', halo: false});
      s += txt(x + bw / 2, 76, '副本 ' + (i + 1), {s: 10, c: 'var(--ink-3)'});
    }
    svg.innerHTML = s;
    const got = pick ? pick.r.some(p => pick.w.includes(p)) : null;
    kv($('[data-k="kv"]', box), [['R + W', R + W + (R + W > N ? ' > ' : ' ≤ ') + N], ['读到旧值的比例（一万次）', (stale / 100).toFixed(1) + '%'], ['这一次', pick === null ? '（还没试）' : got ? '读到了新值' : '读到的全是旧值']]);
    $('.say', box).textContent = R + W > N ? '读的 ' + R + ' 份和写的 ' + W + ' 份加起来超过 ' + N + '，一定有一份重叠，所以一定读得到新值。' + (W === N ? '可是 W = N：坏一台就写不进去了。' : R === N ? '可是 R = N：坏一台就读不了了。' : '') : '加起来不超过 ' + N + '，可能正好错开，读到的全是旧的。';
  };
  slider('qrN', null, v => { N = v; pick = null; $('#qrW').max = v; $('#qrR').max = v; draw(); });
  slider('qrW', null, v => { W = v; pick = null; draw(); });
  slider('qrR', null, v => { R = v; pick = null; draw(); });
  box.addEventListener('click', e => { if (!e.target.closest('button[data-x="go"]')) return; pick = {w: sample(N, Math.min(W, N), rr), r: sample(N, Math.min(R, N), rr)}; draw(); });
});
