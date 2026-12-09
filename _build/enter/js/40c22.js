/* ---------- 第二十二章：token 和温度 ---------- */
dev('#tokFig', fig => {
  const WORDS = new Set('the a an of to in on is it and or for with car finds path grid map return def if else true false not you we this that from import print shortest'.split(' '));
  const BI = ['我们', '程序', '地图', '小车', '终端', '命令', '文件', '最短', '方格', '一个', '什么', '因为', '所以', '可以', '没有', '时候'];
  const cut = s => {
    const out = []; let i = 0;
    while (i < s.length) {
      const ch = s[i];
      if (/[一-鿿]/.test(ch)) { const two = s.slice(i, i + 2); if (BI.includes(two)) { out.push(two); i += 2; } else { out.push(ch); i++; } continue; }
      if (/[A-Za-z]/.test(ch) || (ch === ' ' && /[A-Za-z]/.test(s[i + 1] || ''))) {
        let j = i + (ch === ' ' ? 1 : 0); while (j < s.length && /[A-Za-z_]/.test(s[j])) j++;
        const w = s.slice(i, j), core = w.trim().toLowerCase();
        if (WORDS.has(core) || core.length <= 4) out.push(w);
        else { let k = 0; const lead = w.startsWith(' ') ? ' ' : ''; const body = w.trim(); while (k < body.length) { out.push((k === 0 ? lead : '') + body.slice(k, k + 4)); k += 4; } }
        i = j; continue;
      }
      if (/[0-9]/.test(ch)) { let j = i; while (j < s.length && j - i < 3 && /[0-9]/.test(s[j])) j++; out.push(s.slice(i, j)); i = j; continue; }
      if (ch === ' ') { let j = i; while (s[j] === ' ') j++; out.push(s.slice(i, j)); i = j; continue; }
      out.push(ch); i++;
    }
    return out;
  };
  const ta = $('textarea', fig), box = $('.toks', fig), k = $('.kv', fig);
  const draw = () => {
    const s = ta.value, t = cut(s), n = t.length;
    box.innerHTML = t.slice(0, 400).map(x => '<i>' + esc(x).replace(/ /g, '·') + '</i>').join('') + (n > 400 ? '<span>……</span>' : '');
    const bytes = new TextEncoder().encode(s).length;
    kv(k, [['字符', s.length], ['字节（UTF-8）', bytes], ['token（这套简化规则）', n], ['二十万 token 能装多少份', n ? Math.floor(200000 / n).toLocaleString() : '—']]);
  };
  ta.addEventListener('input', draw); draw();
});

dev('#tempFig', fig => {
  const P = [['路', .55], ['最短的路', .2], ['出口', .1], ['终点', .07], ['宝藏', .04], ['充电桩', .025], ['对象', .015]];
  let T = 1;
  const probs = () => {
    if (T < .05) return P.map((p, i) => i === 0 ? 1 : 0);
    const w = P.map(p => Math.pow(p[1], 1 / T)), s = w.reduce((a, b) => a + b, 0);
    return w.map(x => x / s);
  };
  const bars = $('.pbars', fig), sm = $('.samples', fig);
  const draw = () => {
    const q = probs();
    bars.innerHTML = P.map((p, i) => '<span>' + p[0] + '</span><div><div class="b" style="width:' + (q[i] * 100) + '%"></div></div><span class="v">' + (q[i] * 100).toFixed(1) + '%</span>').join('');
  };
  slider('tempT', v => v.toFixed(1) + (v < .05 ? '（总挑第一个）' : v < .6 ? '（保守）' : v > 1.4 ? '（放得开）' : ''), v => { T = v; draw(); });
  let seed = 7;
  $('[data-x=s]', fig).addEventListener('click', () => {
    const r = rng(seed++), q = probs(), out = [];
    for (let k = 0; k < 12; k++) { let x = r(), i = 0; while (i < q.length - 1 && x > q[i]) { x -= q[i]; i++; } out.push(P[i][0]); }
    const kinds = new Set(out).size;
    sm.innerHTML = out.map(w => '小车在方格地图上找<b>' + w + '</b>').join('；') + '。<br><span style="color:var(--ink-3);font-size:13px">十二次里出现了 ' + kinds + ' 种不同的接法。</span>';
  });
});
