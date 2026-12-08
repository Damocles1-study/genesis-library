/* ===================== 第二部的公用界面 =====================
   gitAreas(box, sh)：工作区 / 暂存区 / 仓库 三栏，跟着终端变
   gitPanel(fig, opt)：终端 + 提交图（+ 三栏，+ GitHub 网页） */
function gitAreas(box, sh, opt){
  opt = opt || {};
  function draw(){
    const fr = findRepo(sh(), sh().cwd);
    if (!fr) { box.innerHTML = '<div class="areas"><div><b>工作区（你看到的文件）</b><code class="u">（这里还不是仓库）</code></div><div><b>暂存区（下一张存档的草稿）</b></div><div><b>仓库（存档）</b></div></div>'; return; }
    const R = fr.repo, s = gitStatus(sh(), fr.root, R);
    const H = s.H, I = s.I, W = s.W, rules = ignoreRules(sh(), fr.root);
    const list = (obj, cls) => Object.keys(obj).sort().slice(0, opt.max || 12).map(p => '<code class="' + (cls(p) || '') + '" title="' + esc(p) + '">' + esc(p) + '</code>').join('') + (Object.keys(obj).length > (opt.max || 12) ? '<code class="u">… 共 ' + Object.keys(obj).length + ' 个</code>' : '');
    const wcls = p => ignored(rules, p) && I[p] === undefined ? 'u' : I[p] === undefined ? 'n' : W[p] !== I[p] ? 'm' : '';
    const icls = p => H[p] === undefined ? 'n' : H[p] !== I[p] ? 'm' : '';
    const deletedW = {}; Object.keys(I).forEach(p => { if (W[p] === undefined) deletedW[p] = 1; });
    const deletedI = {}; Object.keys(H).forEach(p => { if (I[p] === undefined) deletedI[p] = 1; });
    const hh = headHash(R);
    box.innerHTML = '<div class="areas">' +
      '<div><b>工作区（你看到的文件）</b>' + list(W, wcls) + Object.keys(deletedW).map(p => '<code class="d">' + esc(p) + '</code>').join('') + '</div>' +
      '<div><b>暂存区（下一张存档的草稿）</b>' + list(I, icls) + Object.keys(deletedI).map(p => '<code class="d">' + esc(p) + '</code>').join('') + (Object.keys(I).length ? '' : '<code class="u">（空）</code>') + '</div>' +
      '<div><b>仓库：' + (hh ? short(hh) + ' ' + esc(R.objs[hh].msg.split('\n')[0]).slice(0, 18) : '还没有存档') + '</b>' + (hh ? list(H, () => '') : '<code class="u">（空）</code>') + '</div></div>' +
      '<p class="note" style="margin:.3em 0 0;font-size:12px;color:var(--ink-3)"><code class="n" style="display:inline;padding:0 4px">绿</code> 新的 · <code class="m" style="display:inline;padding:0 4px">黄</code> 和右边一栏不一样 · <code class="d" style="display:inline;padding:0 4px">划掉</code> 删了 · 灰色是被 .gitignore 忽略的</p>';
  }
  return {draw};
}
function gitPanel(fig, opt){
  const box = $('.tbox', fig);
  let gsvg, areas, gv;
  const w = opt.world;
  const t = term(box, Object.assign({cls: opt.cls || ''}, opt, {world: w, shell: opt.shell}));
  if (opt.areas) { const a = document.createElement('div'); a.className = 'abox'; box.after(a); areas = gitAreas(a, () => t.sh, opt.areasOpt); }
  if (opt.graph !== false) { const g = document.createElement('div'); g.className = 'ggraph'; g.innerHTML = '<svg role="img" aria-label="提交图"></svg>'; (areas ? $('.abox', fig) : box).after(g); gsvg = gitGraph($('svg', g), t.sh, {empty: opt.empty}); }
  if (opt.gh) { const h = document.createElement('div'); h.className = 'ghbox'; h.style.marginTop = '8px'; (opt.ghAt ? $(opt.ghAt, fig) : fig).appendChild(h); gv = ghView(h, w, opt.gh); }
  const redraw = () => { if (areas) areas.draw(); if (gsvg) gsvg.draw(); };
  w.on(k => { if (k === 'fs' || k === 'git' || k === 'ran' || k === 'edited' || k === 'gh') redraw(); });
  redraw();
  return {t, redraw, get sh(){ return t.sh; }};
}
/* 读出某个终端所在仓库 */
const repoAt = sh => { const f = findRepo(sh, sh.cwd); return f ? f.repo : null; };
const fileAt = (sh, rel) => { const f = findRepo(sh, sh.cwd); const n = f && sh.node(f.root + '/' + rel); return n && n.t === 'f' ? n.s : null; };
