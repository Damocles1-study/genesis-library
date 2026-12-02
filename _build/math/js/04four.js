/* ---------- 第四部封面：转动一个方块 ---------- */
function mat3mul(A, B){ return A.map(r => B[0].map((_, j) => r.reduce((s, x, k) => s + x * B[k][j], 0))); }
function mat3vec(A, v){ return A.map(r => r.reduce((s, x, k) => s + x * v[k], 0)); }
function fmtMat(M, d){ return '<span class="mx" style="grid-template-columns:repeat(' + M[0].length + ',auto)">' + M.map(r => r.map(x => '<span>' + (Math.abs(x) < 5e-4 ? 0 : +x.toFixed(d === undefined ? 2 : d)) + '</span>').join('')).join('') + '</span>'; }
dev('#cubeFig', fig => {
  const svg = $('svg', fig), mat = $('[data-k="mat"]', fig);
  let ay = 35, ax = -25;
  const V = []; for (let i = 0; i < 8; i++) V.push([(i & 1) ? 1 : -1, (i & 2) ? 1 : -1, (i & 4) ? 1 : -1]);
  const E = []; for (let i = 0; i < 8; i++) for (let k = 0; k < 3; k++) { const j = i ^ (1 << k); if (j > i) E.push([i, j]); }
  const F = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]];
  const FC = ['var(--t-g)', 'var(--t-s)', 'var(--t-d)', 'var(--t-g)', 'var(--t-t)', 'var(--t-t)'];
  function draw(){
    const a = ay * Math.PI / 180, b = ax * Math.PI / 180;
    const Ry = [[Math.cos(a), 0, Math.sin(a)], [0, 1, 0], [-Math.sin(a), 0, Math.cos(a)]], Rx = [[1, 0, 0], [0, Math.cos(b), -Math.sin(b)], [0, Math.sin(b), Math.cos(b)]];
    const R = mat3mul(Rx, Ry), P = V.map(v => mat3vec(R, v));
    const proj = p => { const s = 330 / (p[2] + 5.5); return [320 + p[0] * s, 150 - p[1] * s]; };
    const S = P.map(proj);
    let h = '';
    F.map((f, i) => [f, i, f.reduce((s, k) => s + P[k][2], 0)]).sort((x, y) => x[2] - y[2]).forEach(([f, i]) => {
      const n = mat3vec(R, [[0, 0, -1], [0, 0, 1], [0, -1, 0], [0, 1, 0], [-1, 0, 0], [1, 0, 0]][i]);
      if (n[2] > 0) return;
      h += '<polygon points="' + f.map(k => S[k].map(x => x.toFixed(1)).join(',')).join(' ') + '" fill="' + FC[i] + '" opacity=".85" stroke="var(--ink)" stroke-width="1.5"/>';
    });
    S.forEach((s, i) => { if (P[i][2] < 0.3) h += txt(s[0], s[1] - 6, '(' + V[i].join(',') + ')', {s: 10, c: 'var(--ink-2)'}); });
    svg.innerHTML = h;
    mat.innerHTML = '旋转矩阵 R = ' + fmtMat(R) + '　角 (1, 1, 1) → R × (1, 1, 1) = (' + mat3vec(R, [1, 1, 1]).map(x => x.toFixed(2)).join(', ') + ')';
  }
  const ry = slider('cbY', v => v + '°', v => { ay = v; draw(); }), rx = slider('cbX', v => v + '°', v => { ax = v; draw(); });
  let drag = null;
  svg.addEventListener('pointerdown', e => { drag = [e.clientX, e.clientY, ay, ax]; svg.setPointerCapture(e.pointerId); });
  svg.addEventListener('pointermove', e => { if (!drag) return; ay = ((drag[2] + (e.clientX - drag[0]) * .6 + 540) % 360) - 180; ax = clamp(drag[3] - (e.clientY - drag[1]) * .6, -90, 90); $('#cbY').value = Math.round(ay); $('#cbX').value = Math.round(ax); $('#cbYO').textContent = Math.round(ay) + '°'; $('#cbXO').textContent = Math.round(ax) + '°'; draw(); });
  svg.addEventListener('pointerup', () => { drag = null; });
});
