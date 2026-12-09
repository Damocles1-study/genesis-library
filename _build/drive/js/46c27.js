/* ---------- 第二十七章：金标准和 AI 的改动（数据来自主线第 27 步的输出） ---------- */
dev('#goldFig', fig => {
  const G = [['第 15 步 路线长度（米）', '221'], ['第 15 步 前车急刹、反应 0.5 秒，IDM 最小车距（米）', '2.0'], ['第 18 步 纯追踪横向误差均方根（米）', '0.14'],
    ['第 18 步 带延迟补偿的 MPC，延迟 0.4 秒（米）', '0.13'], ['第 19 步 IDM 跟车 撞车（加塞/鬼探头/急刹/静止）', '1/5/0/0'], ['第 19 步 IDM + 小心 撞车', '0/3/0/0'], ['第 23 步 小心开法 100 个场景的综合分数', '0.817']];
  const C = [
    {say: '只改了变量名和注释，逻辑没动', diff: '- def idm(v, v0, gap, dv, ...)\n+ def idm(speed, target, gap, closing, ...)', ch: {}},
    {say: '“让跟车更顺”：把 IDM 的最小车距从 2 米改成 1 米', diff: '- def idm(v, v0, gap, dv, T=1.5, s0=2.0, a=1.5, b=2.0):\n+ def idm(v, v0, gap, dv, T=1.5, s0=1.0, a=1.5, b=2.0):', ch: {1: '0.97', 6: '0.820'}},
    {say: '“让车开快一点”：弯道横向加速度上限从 2.5 提到 3.5', diff: '- def __init__(self, pts, v_set=10.0, a_lat=2.5, a_dec=2.0):\n+ def __init__(self, pts, v_set=10.0, a_lat=3.5, a_dec=2.0):', ch: {2: '0.18'}}];
  let cur = -1;
  btnRow($('.btns', fig), ['改动一', '改动二', '改动三'], -1, i => { cur = i; draw(); });
  function draw(){
    const c = C[cur];
    $('.gdiff', fig).innerHTML = c ? '<p><b>AI 说</b>：' + c.say + '</p><pre class="out">' + c.diff.replace(/</g, '&lt;') + '</pre>' : '<p class="dim">点一个改动。</p>';
    $('.gtab', fig).innerHTML = '<table class="t tt"><tr><th>金标准</th><th>原来</th><th>改了以后</th></tr>' + G.map(([k, v], i) => { const n = c && c.ch[i]; return '<tr' + (n ? ' style="background:var(--paper-2)"' : '') + '><td>' + k + '</td><td>' + v + '</td><td' + (n ? ' style="color:var(--red);font-weight:700"' : '') + '>' + (c ? (n || v) : '') + '</td></tr>'; }).join('') + '</table>';
    $('.say', fig).textContent = !c ? '' : Object.keys(c.ch).length ? '变了 ' + Object.keys(c.ch).length + ' 项。改动本身也许是对的，但要有人看见、写下为什么，再决定要不要更新金标准。' : '全部通过：重构不改行为，金标准就不会响。';
  }
  draw();
});
