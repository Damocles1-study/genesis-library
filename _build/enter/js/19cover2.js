/* ---------- 第二部封面：一台时间机器 ---------- */
dev('#histFig', fig => {
  const {w, sh} = cpWorld({git: 5, gh: true});
  const R = repoAt(sh);
  const svg = $('svg', fig), pick = $('.hpick', fig), out = $('.hout', fig);
  let cur = headHash(R);
  const g = gitGraph(svg, sh, {onDraw: () => { $$('.gc', svg).forEach(n => n.classList.toggle('sel', n.dataset.h === cur)); $$('.gc circle', svg).forEach(c => c.setAttribute('stroke-width', c.parentNode.dataset.h === cur ? 5 : 3)); }});
  function show(){
    const c = R.objs[cur], par = c.parents[0];
    const st = diffStat(treeOf(R, par), c.tree);
    const files = Object.keys(c.tree).sort();
    let s = '<p style="margin:.6em 0 .3em"><code>' + short(c.h) + '</code> <b>' + esc(c.msg.split('\n')[0]) + '</b> <span style="color:var(--ink-3);font-size:12.5px">' + esc(c.author.split(' <')[0]) + ' · ' + gitDate(c.t).replace(/^\w+ (\w+ \d+) (\d+:\d+).*$/, '$1 $2') + (c.parents.length > 1 ? ' · 合并提交，有两个“上一次”' : '') + '</span></p>';
    s += '<div class="gitduo"><div><b style="font-size:12.5px">这一次改了什么（和上一次比）</b><div class="dlines">';
    let lines = [];
    printDiff((t, cls) => lines.push([t, cls]), treeOf(R, par), c.tree, null, true);
    const html = lines.map(([t, cls]) => t.split('\n').map((l, i, arr) => i === arr.length - 1 ? '' : '<span class="' + (cls === 'ex' ? 'a' : cls === 'er' ? 'r' : cls === 'di' ? 'h' : cls === 'yl' ? 'f' : '') + '">' + esc(l) + '</span>\n').join('')).join('');
    s += (html.length > 6000 ? html.slice(0, 6000) + '\n…（太长，省略了）' : html) || '（没有改动）';
    s += '</div><p class="note" style="font-size:12px;margin:.3em 0 0">' + (st.files ? st.files + ' 个文件，+' + st.ins + ' −' + st.del + ' 行' : '') + '</p></div><div><b style="font-size:12.5px">那一刻项目里有哪些文件</b><div class="areas" style="grid-template-columns:1fr"><div>' + files.map(f => '<code class="' + (treeOf(R, par)[f] === undefined ? 'n' : treeOf(R, par)[f] !== c.tree[f] ? 'm' : '') + '">' + esc(f) + '</code>').join('') + '</div></div></div></div>';
    out.innerHTML = s;
    g.draw();
  }
  svg.addEventListener('click', e => { const n = e.target.closest('.gc'); if (!n) return; cur = n.dataset.h; show(); });
  const list = [...ancestors(R.objs, headHash(R))].map(h => R.objs[h]).sort((a, b) => a.t - b.t);
  pick.innerHTML = '<div class="btns">' + list.map((c, i) => '<button class="btn" data-h="' + c.h + '">' + (i + 1) + ' · ' + esc(c.msg.split('\n')[0].slice(0, 12)) + '</button>').join('') + '</div>';
  pick.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; cur = b.dataset.h; show(); });
  show();
});
