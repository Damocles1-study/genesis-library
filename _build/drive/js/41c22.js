/* ---------- 第二十二章：挑难例、算硬盘 ---------- */
dev('#mineFig', fig => {
  const svg = $('svg', fig);
  let tb = 5, tt = 1.0, ts = 3.0;
  const KN = ['平常', '加塞', '鬼探头', '急刹', '静止车'];
  function draw(){
    const sel = FLEET22.map(r => r[1] > tb || r[2] < tt || r[3] > ts);
    const n = FLEET22.length, m = sel.filter(Boolean).length, hits = FLEET22.filter(r => r[4]).length, caught = FLEET22.filter((r, i) => r[4] && sel[i]).length;
    // 散点：横轴最小碰撞时间，纵轴最大减速度
    const X = v => 40 + Math.min(v, 6) / 6 * 500, Y = v => 230 - Math.min(v, 8) / 8 * 200;
    let h = '<rect x="40" y="30" width="500" height="200" fill="none" stroke="var(--rule)"/>';
    h += '<rect x="40" y="30" width="' + (X(tt) - 40) + '" height="200" fill="var(--main)" opacity=".08"/><rect x="40" y="30" width="500" height="' + (Y(tb) - 30) + '" fill="var(--main)" opacity=".08"/>';
    h += '<line x1="' + X(tt) + '" x2="' + X(tt) + '" y1="30" y2="230" stroke="var(--main)" stroke-dasharray="4 3"/><line x1="40" x2="540" y1="' + Y(tb) + '" y2="' + Y(tb) + '" stroke="var(--main)" stroke-dasharray="4 3"/>';
    FLEET22.forEach((r, i) => { h += '<circle cx="' + X(r[2]).toFixed(1) + '" cy="' + Y(r[1]).toFixed(1) + '" r="' + (r[4] ? 3.4 : 2) + '" fill="' + (r[4] ? 'var(--red)' : sel[i] ? 'var(--main)' : 'var(--ink-3)') + '" opacity="' + (r[4] || sel[i] ? .9 : .35) + '"/>'; });
    [0, 1, 2, 3, 4, 5, 6].forEach(v => { h += txt(X(v), 246, v === 6 ? '6+' : v, {s: 10, c: 'var(--ink-3)', halo: false}); });
    [0, 2, 4, 6, 8].forEach(v => { h += txt(34, Y(v) + 4, v, {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}); });
    h += txt(290, 262, '全程最小碰撞时间（秒）', {s: 11, c: 'var(--ink-3)', halo: false}) + txt(44, 22, '最大减速度（米/秒²）', {s: 11, a: 'start', c: 'var(--ink-3)', halo: false});
    svg.innerHTML = h;
    const by = KN.map((k, j) => FLEET22.filter((r, i) => sel[i] && r[0] === j).length);
    $('.say', fig).innerHTML = '挑出 <b>' + m + '</b> 段（' + (100 * m / n).toFixed(1) + '%），撞了的 ' + hits + ' 段里抓住 <b>' + caught + '</b> 段；只存挑出来的，硬盘省下 ' + (100 - 100 * m / n).toFixed(0) + '%。按场景：' + KN.map((k, j) => k + ' ' + by[j]).join('，') + '。红点是撞了的，橙点是被挑中的。';
  }
  slider('mnB', v => v + ' 米/秒²', v => { tb = +v; draw(); });
  slider('mnT', v => (+v).toFixed(1) + ' 秒', v => { tt = +v; draw(); });
  slider('mnS', v => (+v).toFixed(1) + ' 米/秒²', v => { ts = +v; draw(); });
});

dev('#diskFig', fig => {
  let cam = 6, camR = 1, lid = 1, lidR = 8, hrs = 2, keep = 0.11, disk = 256;
  function draw(){
    const mbps = cam * camR + lid * lidR, perDay = mbps * 3600 * hrs * keep / 1000;
    const days = disk / perDay;
    $('.say', fig).innerHTML = '每秒 <b>' + mbps.toFixed(1) + ' MB</b>；每天开 ' + hrs + ' 小时、只留 ' + Math.round(keep * 100) + '% 的片段，一天写 <b>' + perDay.toFixed(1) + ' GB</b>，' + disk + ' GB 的硬盘能撑 <b>' + (days >= 1 ? days.toFixed(days < 10 ? 1 : 0) + ' 天' : (days * 24).toFixed(1) + ' 小时') + '</b>。' + (keep >= 1 ? '全都留下的话，很快就满了：所以要靠触发条件挑。' : '');
  }
  slider('dkC', v => v + ' 个', v => { cam = +v; draw(); });
  slider('dkR', v => (+v).toFixed(1) + ' MB/秒', v => { camR = +v; draw(); });
  slider('dkL', v => v + ' 个', v => { lid = +v; draw(); });
  slider('dkH', v => v + ' 小时', v => { hrs = +v; draw(); });
  slider('dkK', v => Math.round(v * 100) + '%', v => { keep = +v; draw(); });
});
