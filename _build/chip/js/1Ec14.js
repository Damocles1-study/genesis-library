/* ---------- 第十四章：磁盘要等多久；固态硬盘的写放大 ---------- */
dev('#diskFig', fig => {
  const tl = $('.tl', fig), box = $('.kv', fig), say = $('.say', fig);
  const v = {r: 7200, s: 5, n: 400};
  const calc = () => {
    const rev = 60000 / v.r, half = rev / 2, xf = rev / v.n, ctl = 0.2, tot = v.s + half + xf + ctl;
    const seg = (w, c, t) => '<span class="seg ' + c + '" style="left:' + w[0] / tot * 100 + '%;width:' + w[1] / tot * 100 + '%">' + t + '</span>';
    let x = 0; const parts = [[v.s, '', '寻道'], [half, 't', '等它转过来'], [xf + ctl, 'g', '']];
    tl.innerHTML = '<div class="row"><b>读一块</b><div class="track">' + parts.map(p => { const s = seg([x, p[0]], p[1], p[2]); x += p[0]; return s; }).join('') + '</div></div>';
    kv(box, [['转一圈', rev.toFixed(2) + ' 毫秒'], ['平均读一块', tot.toFixed(2) + ' 毫秒'], ['其中传输', xf.toFixed(3) + ' 毫秒'], ['传输率', (v.n * 512 / rev / 1000).toFixed(1) + ' MB/s']]);
    return {rev, half, xf, ctl, tot};
  };
  slider('dkR', x => x, x => { v.r = x; calc(); say.textContent = '寻道和等待占了几乎全部时间，传输只是最右边一小段。'; });
  slider('dkS', x => x, x => { v.s = x; calc(); });
  slider('dkN', x => x, x => { v.n = x; calc(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const c = calc();
    if (b.dataset.x === 'seq') { const t = v.s + c.half + c.ctl + 100 * c.xf; say.textContent = '挨着读 100 块：挪一次臂、等一次，然后一块接一块滑过去：约 ' + t.toFixed(1) + ' 毫秒。'; }
    else say.textContent = '随便读 100 块：每块都要挪臂、等半圈：约 ' + (100 * c.tot).toFixed(0) + ' 毫秒，是挨着读的 ' + (100 * c.tot / (v.s + c.half + c.ctl + 100 * c.xf)).toFixed(0) + ' 倍。';
  });
});
dev('#ssdFig', fig => {
  const grid = $('#ssG'), box = $('.kv', fig), say = $('.say', fig);
  const NB = 16, NP = 8;
  let s, util = 75, rnd = rng(14);
  function reset(){
    s = {st: Array.from({length: NB}, () => new Array(NP).fill(0)), own: Array.from({length: NB}, () => new Array(NP).fill(-1)), map: {}, free: Array.from({length: NB - 1}, (_, i) => i + 1), cur: 0, next: 0, erase: new Array(NB).fill(0), host: 0, flash: 0};
    s.logical = Math.round(util / 100 * NB * NP);
    for (let l = 0; l < s.logical; l++) write(l);
    s.host = 0; s.flash = 0; draw('装好了 ' + s.logical + ' 页有用的数据。');
  }
  function put(l){
    if (s.next === NP) { if (s.free.length <= 1) gc(); if (s.next === NP) { s.cur = s.free.shift(); s.next = 0; } }
    s.st[s.cur][s.next] = 1; s.own[s.cur][s.next] = l; s.map[l] = [s.cur, s.next]; s.next++; s.flash++;
  }
  function write(l){ s.host++; if (s.map[l]) { const [b, p] = s.map[l]; s.st[b][p] = 2; } put(l); }
  function gc(){
    let best = -1, most = -1;
    for (let b = 0; b < NB; b++) { if (b === s.cur || s.free.includes(b)) continue; const k = s.st[b].filter(x => x === 2).length; if (k > most) { most = k; best = b; } }
    s.cur = s.free.shift(); s.next = 0;
    for (let p = 0; p < NP; p++) if (s.st[best][p] === 1) put(s.own[best][p]);
    s.st[best] = new Array(NP).fill(0); s.own[best] = new Array(NP).fill(-1); s.erase[best]++; s.free.push(best);
  }
  function draw(msg){
    let h = '';
    for (let p = 0; p < NP; p++) for (let b = 0; b < NB; b++) { const x = s.st[b][p]; h += '<span style="' + (x === 1 ? 'background:color-mix(in srgb,var(--l1) 40%,var(--card))' : x === 2 ? 'background:color-mix(in srgb,var(--red) 30%,var(--card))' : '') + '">' + (p === 0 ? '<small>' + s.erase[b] + '</small>' : '&nbsp;') + '</span>'; }
    grid.innerHTML = h;
    kv(box, [['电脑写了', s.host + ' 页'], ['闪存实际写了', s.flash + ' 页'], ['写放大', s.host ? (s.flash / s.host).toFixed(2) : '—'], ['擦得最多 / 最少', Math.max(...s.erase) + ' / ' + Math.min(...s.erase) + ' 次']]);
    say.textContent = (msg || '') + ' 一列是一块，第一行的小数字是这一块被擦了几次。';
  }
  slider('ssU', x => x + '%', x => { util = x; reset(); });
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 're') return reset(); for (let k = 0; k < 500; k++) write(Math.floor(rnd() * s.logical)); draw('随机改写了 500 次。'); });
});
