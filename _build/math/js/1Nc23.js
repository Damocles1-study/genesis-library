/* ---------- 第二十三章：变一变、先做哪个 ---------- */
const HOUSE = [[0, 0], [2, 0], [2, 2], [1, 3], [0, 2], [0, 0]], DOOR = [[0.7, 0], [0.7, 1], [1.3, 1], [1.3, 0]];
function polyPts(pts, M, O, S){ return pts.map(p => { const x = M[0][0] * p[0] + M[0][1] * p[1] + (M[0][2] || 0), y = M[1][0] * p[0] + M[1][1] * p[1] + (M[1][2] || 0); return (O[0] + x * S).toFixed(1) + ',' + (O[1] - y * S).toFixed(1); }).join(' '); }
function gridSvg(O, S, W0, W1, H0, H1){ let h = ''; for (let x = W0; x <= W1; x++) h += '<line x1="' + (O[0] + x * S) + '" x2="' + (O[0] + x * S) + '" y1="' + (O[1] - H1 * S) + '" y2="' + (O[1] - H0 * S) + '" stroke="var(--rule)" stroke-width="' + (x ? .5 : 1.2) + '"/>'; for (let y = H0; y <= H1; y++) h += '<line x1="' + (O[0] + W0 * S) + '" x2="' + (O[0] + W1 * S) + '" y1="' + (O[1] - y * S) + '" y2="' + (O[1] - y * S) + '" stroke="var(--rule)" stroke-width="' + (y ? .5 : 1.2) + '"/>'; return h; }
dev('#xformFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), nums = $('[data-k="nums"]', fig);
  const c45 = Math.SQRT1_2;
  const PRE = [['不变', [1, 0, 0, 1]], ['转 90°', [0, -1, 1, 0]], ['转 45°', [c45, -c45, c45, c45]], ['放大 2 倍', [2, 0, 0, 2]], ['左右翻转', [-1, 0, 0, 1]], ['错切', [1, 1, 0, 1]], ['压扁', [1, 0.5, 2, 1]]];
  let m = [0, -1, 1, 0];
  nums.innerHTML = ['a', 'b', 'c', 'd'].map((k, i) => '<label style="display:inline-flex;gap:4px;align-items:center;margin-right:8px">' + k + '<input class="tx" type="number" step="0.5" data-i="' + i + '" style="width:5em"></label>').join('');
  const inputs = $$('input', nums);
  btnRow($('[data-k="pre"]', fig), PRE.map(p => p[0]), 1, i => { m = PRE[i][1].slice(); sync(); draw(); });
  const sync = () => inputs.forEach((e, i) => e.value = +m[i].toFixed(3));
  nums.addEventListener('input', e => { const i = +e.target.dataset.i; m[i] = +e.target.value || 0; draw(); });
  function draw(){
    const O = [320, 170], S = 34, M = [[m[0], m[1]], [m[2], m[3]]];
    let h = arrowDefs('xfA', 'var(--red)') + arrowDefs('xfB', 'var(--ter)') + gridSvg(O, S, -9, 9, -4, 4);
    h += '<polyline points="' + polyPts(HOUSE, [[1, 0], [0, 1]], O, S) + '" fill="var(--paper-2)" stroke="var(--ink-3)" stroke-width="1.5"/>';
    h += '<polyline points="' + polyPts(HOUSE, M, O, S) + '" fill="color-mix(in srgb,var(--main) 25%,transparent)" stroke="var(--main)" stroke-width="2.5"/><polyline points="' + polyPts(DOOR, M, O, S) + '" fill="none" stroke="var(--main)" stroke-width="1.5"/>';
    h += '<line x1="' + O[0] + '" y1="' + O[1] + '" x2="' + (O[0] + m[0] * S) + '" y2="' + (O[1] - m[2] * S) + '" stroke="var(--red)" stroke-width="2.5" marker-end="url(#xfA)"/><line x1="' + O[0] + '" y1="' + O[1] + '" x2="' + (O[0] + m[1] * S) + '" y2="' + (O[1] - m[3] * S) + '" stroke="var(--ter)" stroke-width="2.5" marker-end="url(#xfB)"/>';
    svg.innerHTML = h;
    const det = m[0] * m[3] - m[1] * m[2];
    say.innerHTML = '矩阵 ' + fmtMat(M) + ' 把 (1, 0) 送到 (' + +m[0].toFixed(2) + ', ' + +m[2].toFixed(2) + ')（红），把 (0, 1) 送到 (' + +m[1].toFixed(2) + ', ' + +m[3].toFixed(2) + ')（青）。房子的面积变成原来的 ' + +Math.abs(det).toFixed(2) + ' 倍' + (det < 0 ? '，而且翻了个面' : '') + (Math.abs(det) < 1e-9 ? '：被压成了一条线，再也变不回去了（第二十五章）' : '') + '。';
  }
  sync(); draw();
});
dev('#orderFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const T = [['转 90°', [[0, -1, 0], [1, 0, 0], [0, 0, 1]]], ['放大 2 倍', [[2, 0, 0], [0, 2, 0], [0, 0, 1]]], ['左右翻转', [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]], ['往右挪 3', [[1, 0, 3], [0, 1, 0], [0, 0, 1]]], ['错切', [[1, 1, 0], [0, 1, 0], [0, 0, 1]]]];
  let a = 0, b = 3;
  btnRow($('[data-k="a"]', fig), T.map(t => t[0]), 0, i => { a = i; draw(); });
  btnRow($('[data-k="b"]', fig), T.map(t => t[0]), 3, i => { b = i; draw(); });
  function draw(){
    const A = T[a][1], B = T[b][1], AB = mat3mul(B, A), BA = mat3mul(A, B), S = 15;
    let h = '';
    [[160, AB, '先' + T[a][0] + '，再' + T[b][0]], [480, BA, '先' + T[b][0] + '，再' + T[a][0]]].forEach(([cx, M, lab]) => {
      const O = [cx, 140];
      h += gridSvg(O, S, -9, 9, -7, 7) + '<polyline points="' + polyPts(HOUSE, [[1, 0, 0], [0, 1, 0]], O, S) + '" fill="var(--paper-2)" stroke="var(--ink-3)"/>';
      h += '<polyline points="' + polyPts(HOUSE, M, O, S) + '" fill="color-mix(in srgb,var(--main) 25%,transparent)" stroke="var(--main)" stroke-width="2"/>' + txt(cx, 254, lab, {s: 12, w: true});
    });
    svg.innerHTML = h;
    const same = AB.every((r, i) => r.every((x, j) => Math.abs(x - BA[i][j]) < 1e-9));
    say.innerHTML = same ? '<b>两边一样！</b>这两种变换可以交换顺序（比如放大和旋转、或者同一种做两次）。' : '两边不一样：先后顺序不能换。左边的矩阵是 乙 × 甲 = ' + fmtMat(AB, 0) + '，右边是 甲 × 乙 = ' + fmtMat(BA, 0) + '（写在右边的先做）。';
  }
  draw();
});
