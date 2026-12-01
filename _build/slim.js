/* ===== 书房瘦身（_build/slim.js；build.py 自动插进每一本分部的书，别在各书里复制）=====
   分了好几部的书，每一部的封面都有全书目录，右上角的“目录”抽屉里也有一份。
   这里让两份目录都只展开“这一部”，别的部只留一行部名，点一下展开；
   封面目录下面加一个“展开全书目录”按钮；抽屉顶上加一个找章节的小框。
   依赖各书 00core.js 里的 TOC（x.p 是部名）、chapPage、PAGE。 */
(function slim(){
  if (typeof TOC === 'undefined' || typeof chapPage === 'undefined' || typeof PAGE === 'undefined') return;
  const part = []; let n = 0;
  TOC.forEach((x, i) => { if (x.p) n++; part[i] = n; });
  if (n < 2) return;
  let cur = 0;
  TOC.forEach((x, i) => { if (!cur && x.id && chapPage[x.id] === PAGE) cur = part[i]; });
  if (!cur) return;
  const st = document.createElement('style');
  st.textContent =
    '.slim-h{cursor:pointer;user-select:none}' +
    '.slim-h::before{content:"\\25B8";display:inline-block;width:1.1em;transition:transform .15s}' +
    '.slim-h.slim-open::before{transform:rotate(90deg)}' +
    '.slim-hide{display:none!important}' +
    '.slim-tog{margin:.7em 0 0;font:inherit;font-size:13px;background:transparent;border:1px solid var(--rule);border-radius:6px;padding:3px 12px;color:var(--ink-2);cursor:pointer}' +
    '.slim-find{display:block;width:100%;box-sizing:border-box;margin:0 0 10px;padding:6px 10px;font:inherit;font-size:14px;border:1px solid var(--rule);border-radius:6px;background:var(--paper);color:var(--ink)}' +
    '.slim-none{font-size:13px;color:var(--ink-3);margin:.4em 0}';
  document.head.appendChild(st);

  function fold(ul){
    if (!ul) return null;
    const lis = [...ul.children];
    if (lis.length !== TOC.length) return null;
    const heads = {};
    lis.forEach((li, i) => {
      if (TOC[i].p) { heads[part[i]] = li; li.classList.add('slim-h'); li.setAttribute('role', 'button'); li.tabIndex = 0; return; }
    });
    function setPart(p, on){
      if (!heads[p]) return;
      heads[p].classList.toggle('slim-open', on);
      heads[p].setAttribute('aria-expanded', on ? 'true' : 'false');
      lis.forEach((li, i) => { if (part[i] === p && !TOC[i].p) li.classList.toggle('slim-hide', !on); });
    }
    const keys = Object.keys(heads).map(Number);
    keys.forEach(k => setPart(k, k === cur));
    const toggle = k => setPart(k, !heads[k].classList.contains('slim-open'));
    keys.forEach(k => {
      heads[k].addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); toggle(k); ul.dispatchEvent(new Event('slim')); });
      heads[k].addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(k); ul.dispatchEvent(new Event('slim')); } });
    });
    return {lis, heads, keys, setPart};
  }

  /* 封面目录 */
  const toc = fold(document.getElementById('toc'));
  if (toc) {
    const ul = document.getElementById('toc');
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'slim-tog';
    const allOpen = () => toc.keys.every(k => toc.heads[k].classList.contains('slim-open'));
    const upd = () => { b.textContent = allOpen() ? '只看这一部的目录' : '展开全书目录（点部名也能单独展开）'; };
    b.addEventListener('click', () => { const all = allOpen(); toc.keys.forEach(k => toc.setPart(k, all ? k === cur : true)); upd(); });
    ul.addEventListener('slim', upd);
    ul.after(b); upd();
  }

  /* 目录抽屉 + 找章节 */
  const dl = document.getElementById('drawerList');
  const dr = fold(dl);
  if (dr) {
    const box = document.createElement('input');
    box.type = 'search'; box.className = 'slim-find'; box.placeholder = '找章节：输入一个词，比如“缓存”';
    box.setAttribute('aria-label', '在全书目录里找章节');
    const none = document.createElement('p'); none.className = 'slim-none'; none.textContent = '没找到。换一个词试试。'; none.hidden = true;
    dl.before(box); dl.before(none);
    const state = {};
    box.addEventListener('input', () => {
      const q = box.value.trim().toLowerCase();
      if (!q) {
        dr.lis.forEach(li => li.classList.remove('slim-hide'));
        dr.keys.forEach(k => dr.setPart(k, state[k] !== undefined ? state[k] : k === cur));
        none.hidden = true; box.dataset.fresh = ''; return;
      }
      if (box.dataset.fresh !== '1') { dr.keys.forEach(k => { state[k] = dr.heads[k].classList.contains('slim-open'); }); box.dataset.fresh = '1'; }
      const hitPart = {}; let hits = 0;
      dr.lis.forEach((li, i) => {
        const x = TOC[i];
        if (x.p || x.v) return;
        const ok = li.textContent.toLowerCase().includes(q);
        li.classList.toggle('slim-hide', !ok);
        if (ok) { hitPart[part[i]] = 1; hits++; }
      });
      /* 部名：这一部有找到的才留；卷名：这一卷（到下一个卷名或部名为止）有找到的才留 */
      dr.lis.forEach((li, i) => {
        const x = TOC[i];
        if (x.p) li.classList.toggle('slim-hide', !hitPart[part[i]]);
        else if (x.v) { let any = false; for (let j = i + 1; j < TOC.length && !TOC[j].p && !TOC[j].v; j++) if (!dr.lis[j].classList.contains('slim-hide')) { any = true; break; } li.classList.toggle('slim-hide', !any); }
      });
      none.hidden = hits > 0;
    });
  }
})();
