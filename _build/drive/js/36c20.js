/* ---------- 第二十章：流水线的延迟、CAN 帧 ---------- */
dev('#lagFig', fig => {
  const svg = $('svg', fig);
  let phase = 33, spike = .02;
  function sim(){
    // 离散事件：激光每 100 毫秒，检测 40±10 毫秒（偶尔卡 150），跟踪 5 毫秒；规划每 100 毫秒在 phase 毫秒醒；控制每 20 毫秒
    const r = rng(7), g = () => { let s = 0; for (let i = 0; i < 6; i++) s += r(); return s - 3; };
    const tracks = [];
    for (let k = 0; k < 600; k++) { const t = k * 100, d = Math.max(0, 40 + 10 * g() * .7) + (r() < spike ? 150 : 0); tracks.push([t + d + 5, t]); }
    tracks.sort((a, b) => a[0] - b[0]);
    const plans = []; let ti = -1;
    for (let t = phase; t < 60000; t += 100) { while (ti + 1 < tracks.length && tracks[ti + 1][0] <= t) ti++; if (ti >= 0) plans.push([t, tracks[ti][1]]); }
    const lat = []; let pi = -1;
    for (let t = 11; t < 60000; t += 20) { while (pi + 1 < plans.length && plans[pi + 1][0] <= t) pi++; if (pi >= 0) lat.push(t - plans[pi][1]); }
    return {lat: lat.sort((a, b) => a - b), tracks: tracks.slice(0, 6), plans: plans.slice(0, 6)};
  }
  function draw(){
    const s = sim(), q = p => s.lat[Math.floor(p * (s.lat.length - 1))];
    // 上：前 500 毫秒的时间线
    const X = t => 20 + t / 600 * 520;
    let h = '';
    [['激光', 30], ['跟踪结果', 60], ['规划', 90], ['控制', 120]].forEach(([n, y]) => { h += txt(18, y + 4, n, {s: 10.5, a: 'end', c: 'var(--ink-3)', halo: false}) + '<line x1="20" x2="540" y1="' + y + '" y2="' + y + '" stroke="var(--rule)"/>'; });
    for (let t = 0; t <= 500; t += 100) h += '<circle cx="' + X(t) + '" cy="30" r="4" fill="var(--ter)"/>';
    s.tracks.forEach(([ta, src]) => { if (ta < 600) h += '<line x1="' + X(src) + '" y1="30" x2="' + X(ta) + '" y2="60" stroke="var(--ter)" stroke-width="1"/><circle cx="' + X(ta) + '" cy="60" r="3.5" fill="var(--ter)"/>'; });
    s.plans.forEach(([tp, src]) => { if (tp < 600) h += '<line x1="' + X(src) + '" y1="30" x2="' + X(tp) + '" y2="90" stroke="var(--main)" stroke-width="1" stroke-dasharray="3 2" opacity=".6"/><rect x="' + (X(tp) - 3) + '" y="86" width="6" height="8" fill="var(--main)"/>'; });
    for (let t = 11; t < 600; t += 20) h += '<line x1="' + X(t) + '" x2="' + X(t) + '" y1="116" y2="124" stroke="var(--ink-2)"/>';
    [0, 100, 200, 300, 400, 500].forEach(t => { h += txt(X(t), 140, t + ' 毫秒', {s: 9.5, c: 'var(--ink-3)', halo: false}); });
    // 下：延迟的分布
    const bins = new Array(36).fill(0); s.lat.forEach(v => bins[Math.min(35, Math.floor(v / 10))]++); const mx = Math.max(...bins);
    bins.forEach((b, i) => { h += '<rect x="' + (20 + i * 14.4) + '" y="' + (250 - b / mx * 90) + '" width="13" height="' + (b / mx * 90) + '" fill="var(--main)" opacity=".7"/>'; });
    [0, 100, 200, 300].forEach(v => { h += txt(20 + v / 10 * 14.4, 266, v, {s: 9.5, c: 'var(--ink-3)', halo: false}); });
    h += txt(300, 156, '从激光采集到控制用上，这份数据有多“老”（毫秒）', {s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    $('.say', fig).textContent = '中位数 ' + q(.5) + ' 毫秒，95% 分位 ' + q(.95) + '，99% 分位 ' + q(.99) + '，最长 ' + s.lat[s.lat.length - 1] + ' 毫秒。' + (phase < 46 ? '规划醒得比跟踪结果早，总是用上一帧。' : '规划在跟踪结果到了以后才醒，少等一帧。');
  }
  slider('ppP', v => v + ' 毫秒', v => { phase = +v; draw(); });
  slider('ppS', v => Math.round(v * 100) + '%', v => { spike = +v; draw(); });
});

dev('#canFig', fig => {
  const box = $('.canv', fig);
  let ang = 12.5, spd = 8.33, cnt = 0, last = null, flip = false, log = [];
  const enc = (a, v, c) => { let raw = BigInt(Math.round((a + 780) / .1)) | (BigInt(Math.round(v / .01)) << 16n) | (1n << 32n) | (BigInt(c & 15) << 48n); const b = []; for (let i = 0; i < 8; i++) b.push(Number((raw >> BigInt(8 * i)) & 255n)); b[7] = (b.slice(0, 7).reduce((s, x) => s + x, 0) + 0x101) & 255; return b; };
  function send(drop){
    const b = enc(ang, spd, cnt);
    if (flip) { b[1] ^= 0x10; flip = false; }
    if (drop) { log.unshift('第 ' + cnt + ' 帧在路上丢了'); cnt = (cnt + 1) & 15; show(b); return; }
    if (((b.slice(0, 7).reduce((s, x) => s + x, 0) + 0x101) & 255) !== b[7]) log.unshift('收到一帧：校验和不对，扔掉，不执行');
    else {
      const c = b[6] & 15, a = (b[0] | b[1] << 8) * .1 - 780, v = (b[2] | b[3] << 8) * .01;
      log.unshift('收到：转角 ' + a.toFixed(1) + '°、车速 ' + v.toFixed(2) + '、计数 ' + c + (last !== null && c !== ((last + 1) & 15) ? '　← 计数从 ' + last + ' 跳到 ' + c + '，中间丢了 ' + ((c - last - 1) & 15) + ' 帧' : ''));
      last = c;
    }
    cnt = (cnt + 1) & 15; show(b);
  }
  function show(b){
    b = b || enc(ang, spd, cnt);
    box.innerHTML = '<div style="font-family:JetBrains Mono,monospace;font-size:14px;margin:6px 0">ID 0x101　' + b.map((x, i) => '<span title="第 ' + i + ' 字节" style="display:inline-block;padding:2px 5px;margin:1px;border:1px solid var(--rule);background:' + (i < 2 ? 'var(--card)' : i < 4 ? 'var(--paper-2)' : i === 7 ? 'var(--paper-2)' : 'var(--card)') + '">' + x.toString(16).padStart(2, '0') + '</span>').join('') + '</div><div class="dim" style="font-size:12.5px">字节 0—1：转角（×0.1 − 780）；2—3：车速（×0.01）；4：使能；6 低 4 位：滚动计数；7：校验和</div><pre class="out" style="max-height:160px;overflow:auto">' + log.slice(0, 8).join('\n') + '</pre>';
  }
  slider('cnA', v => (+v).toFixed(1) + '°', v => { ang = +v; show(); });
  slider('cnV', v => (+v).toFixed(2) + ' 米/秒', v => { spd = +v; show(); });
  btnRow($('.btns', fig), ['发一帧', '这一帧丢了', '下一帧翻一位'], -1, i => { if (i === 2) { flip = true; log.unshift('（下一帧在线上会翻掉 1 位）'); show(); } else send(i === 1); });
  show();
});
