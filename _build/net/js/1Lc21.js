/* ---------- 第二十一章 ---------- */
dev('#chatFig', fig => {
  const grid = $('.chatgrid', fig), say = $('.say', fig), who = $('#chWho'), inp = $('#chText'), cb = $('[data-x="cut"]', fig);
  const P = ['小格', '豆子', '阿浪'];
  let cur = 0, cut = false, inRoom, names, bufs, scr, log;
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\n/g, '<b style="color:var(--main)">⏎</b>');
  function reset(){ inRoom = new Set(); names = {}; bufs = {}; scr = {}; log = []; P.forEach(p => { scr[p] = []; bufs[p] = ''; }); }
  function bcast(msg){ const to = P.filter(p => inRoom.has(p)); to.forEach(p => scr[p].push(msg)); log.push('　发给 ' + to.join('、') + '：<code>' + esc(msg) + '</code>'); }
  function handle(p, line){ const sp = line.indexOf(' '), cmd = sp < 0 ? line : line.slice(0, sp), rest = sp < 0 ? '' : line.slice(sp + 1); log.push('　切出一行：<code>' + esc(line) + '</code>'); if (cmd === 'NICK') { names[p] = rest; bcast('*** ' + rest + ' 进来了'); } else if (cmd === 'SAY') bcast('<' + (names[p] || '?') + '> ' + rest); }
  function arrive(p, data){
    let parts = [data];
    if (cut && data.length > 3) { const k = 1 + Math.floor(Math.random() * (data.length - 2)); parts = [data.slice(0, k), data.slice(k)]; }
    parts.forEach((d, i) => {
      log.push((i ? '（过了一会儿）' : '') + 'select：<b>' + p + '</b> 的套接字有动静 → recv 得到 <code>' + esc(d) + '</code>');
      bufs[p] += d;
      while (bufs[p].includes('\n')) { const j = bufs[p].indexOf('\n'), line = bufs[p].slice(0, j); bufs[p] = bufs[p].slice(j + 1); handle(p, line); }
      if (bufs[p]) log.push('　缓存里攒着 <code>' + esc(bufs[p]) + '</code>：还没有换行，先不管');
    });
  }
  function draw(note){
    who.innerHTML = P.map((p, i) => '<button class="btn' + (i === cur ? ' on' : '') + '" data-p="' + i + '">' + p + (inRoom.has(p) ? ' · 在屋里' : '') + '</button>').join('');
    const box = (t, lines, wide) => '<div style="background:var(--paper-2);border:1px solid var(--rule);border-radius:6px;padding:6px 8px;font-size:13px;min-height:90px' + (wide ? ';grid-column:1/-1' : '') + '"><b style="font-size:12px;color:var(--ink-3)">' + t + '</b><div style="font-family:IBM Plex Mono,monospace;font-size:12px;line-height:1.55;overflow-wrap:anywhere">' + (lines.length ? lines.join('<br>') : '<span style="color:var(--ink-3)">（空）</span>') + '</div></div>';
    grid.innerHTML = P.map(p => box(p + ' 的屏幕', scr[p].slice(-6).map(esc))).join('') + box('服务器的记录（最近的在下面）', log.slice(-12), true);
    cb.classList.toggle('on', cut);
    say.innerHTML = note || '';
  }
  who.addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (b) { cur = +b.dataset.p; draw(); } });
  $('[data-x="in"]', fig).addEventListener('click', () => { const p = P[cur]; if (inRoom.has(p)) return draw(p + ' 已经在屋里了。'); log.push('select：<b>在听的套接字</b>有动静 → accept，' + p + ' 连进来了'); inRoom.add(p); arrive(p, 'NICK ' + p + '\n'); draw('新连接先让“在听的套接字”有动静；之后 ' + p + ' 发来 NICK 那一行。'); });
  $('[data-x="say"]', fig).addEventListener('click', () => { const p = P[cur]; if (!inRoom.has(p)) return draw('先点“进来”。'); const t = inp.value.trim() || '……'; arrive(p, 'SAY ' + t + '\n'); draw(cut ? '打开了“随便切开”：这一行可能分两次到达，第一次只有半行，服务器先攒着，等第二块带着换行来了才切出来。' : ''); });
  $('[data-x="out"]', fig).addEventListener('click', () => { const p = P[cur]; if (!inRoom.has(p)) return draw(p + ' 不在屋里。'); log.push('select：<b>' + p + '</b> 的套接字有动静 → recv 返回空：' + p + ' 挂了'); inRoom.delete(p); bufs[p] = ''; bcast('*** ' + (names[p] || p) + ' 走了'); draw('对方关闭连接，select 也会报“可读”，recv 返回空。'); });
  cb.addEventListener('click', () => { cut = !cut; draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { reset(); draw(); });
  reset(); draw('先选一个人，点“进来”。');
});
dev('#frameFig', fig => {
  const box = $('.frw', fig), say = $('.say', fig);
  const M = ['hi', 'two\nlines', 'bye'];
  const tokNL = () => { const t = []; M.forEach(m => { for (const ch of m) t.push(ch); t.push('\n'); }); return t; };
  const tokLP = () => { const t = []; M.forEach(m => { t.push({h: 0}, {h: m.length}); for (const ch of m) t.push(ch); }); return t; };
  const chop = t => { const cuts = new Set(); while (cuts.size < 3) cuts.add(1 + Math.floor(Math.random() * (t.length - 1))); const c = [0, ...[...cuts].sort((a, b) => a - b), t.length]; const out = []; for (let i = 0; i < c.length - 1; i++) out.push(t.slice(c[i], c[i + 1])); return out; };
  let A, B, k;
  const show = x => typeof x === 'object' ? '<span style="background:var(--l2);color:var(--paper);padding:0 3px;border-radius:3px">' + x.h.toString(16).padStart(2, '0') + '</span>' : x === '\n' ? '<b style="color:var(--main)">⏎</b>' : x === ' ' ? '␣' : x;
  function decode(chunks, lp){
    let buf = [], msgs = [];
    chunks.forEach(c => { buf = buf.concat(c); if (lp) { while (buf.length >= 2 && buf.length >= 2 + buf[0].h * 256 + buf[1].h) { const n = buf[0].h * 256 + buf[1].h; msgs.push(buf.slice(2, 2 + n).join('')); buf = buf.slice(2 + n); } } else { let j; while ((j = buf.indexOf('\n')) >= 0) { msgs.push(buf.slice(0, j).join('')); buf = buf.slice(j + 1); } } });
    return {buf, msgs};
  }
  function draw(){
    const col = (title, chunks, lp) => {
      const got = chunks.slice(0, k), r = decode(got, lp), bad = !lp && r.msgs.length > 0 && r.msgs.some((m, i) => m !== M[i]);
      return '<div style="flex:1 1 260px;background:var(--paper-2);border:1px solid var(--rule);border-radius:6px;padding:8px"><b>' + title + '</b>' +
        '<div style="font-size:12px;color:var(--ink-3);margin-top:4px">到了的块：</div><div style="font-family:IBM Plex Mono,monospace;font-size:13px">' + (got.length ? got.map(c => '<span style="border:1px dashed var(--ink-3);padding:1px 3px;margin:2px;display:inline-block">' + c.map(show).join('') + '</span>').join('') : '（还没有）') + '</div>' +
        '<div style="font-size:12px;color:var(--ink-3);margin-top:4px">缓存里攒着：</div><div style="font-family:IBM Plex Mono,monospace;font-size:13px">' + (r.buf.length ? r.buf.map(show).join('') : '（空）') + '</div>' +
        '<div style="font-size:12px;color:var(--ink-3);margin-top:4px">切出来的消息：</div><div style="font-family:IBM Plex Mono,monospace;font-size:13px">' + (r.msgs.length ? r.msgs.map((m, i) => '<span style="background:' + (m === M[i] ? 'var(--ter)' : 'var(--red)') + ';color:var(--paper);padding:1px 5px;border-radius:3px;margin:2px;display:inline-block">' + m.replace('\n', '⏎') + '</span>').join('') : '（还没有）') + '</div>' +
        (bad ? '<div style="color:var(--red);font-size:13px;margin-top:4px">第二条消息里本来就有换行，被错切成了两条！</div>' : '') + '</div>';
    };
    box.innerHTML = '<div style="font-size:13px;margin:4px 0">发送方发的三条：' + M.map(m => '<code>' + m.replace('\n', '⏎') + '</code>').join('　') + '</div><div style="display:flex;flex-wrap:wrap;gap:8px">' + col('按换行切', A, false) + col('按长度前缀切（蓝色两格是长度）', B, true) + '</div>';
    say.innerHTML = k === 0 ? '点“到一块”。' : k < 4 ? '没切完的部分都先攒在缓存里：换行那边等换行，长度前缀那边先等够 2 个字节知道长度，再等够那么多字节。' : '全到了。换行分帧要给消息里的换行“转义”（比如写成 \\n）才不会错切；长度前缀不管内容是什么都不会错，只是肉眼读不懂。';
  }
  function reset(){ A = chop(tokNL()); B = chop(tokLP()); k = 0; draw(); }
  $('[data-x="step"]', fig).addEventListener('click', () => { k = Math.min(4, k + 1); draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', reset);
  reset();
});
