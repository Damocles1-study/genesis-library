/* ===================== 虚构的 Mac 桌面和访达 =====================
   finderView(box, world, opt)  一个访达窗口，显示世界里某个文件夹；终端里的 cd、mkdir、rm 会让它跟着变
   macDesk(box, opt)            整个桌面：菜单栏、程序坞、聚焦搜索、访达窗口、终端窗口 */
const ZH_NAME = {Desktop: '桌面', Documents: '文稿', Downloads: '下载', Pictures: '图片', Music: '音乐', Movies: '影片', Public: '公共', Applications: '应用程序', Library: '资源库', projects: 'projects'};
function fIcon(name, n){
  if (n.t === 'd') return /\.app$/.test(name) ? (/Safari/.test(name) ? '🧭' : /Terminal/.test(name) ? '⬛' : /Code/.test(name) ? '🟦' : '🗂') : name === 'Desktop' ? '🖥' : name === 'Downloads' ? '📥' : name === 'Pictures' ? '🏞' : name === 'Music' ? '🎵' : name === 'Movies' ? '🎬' : '📁';
  if (/\.(jpg|png|jpeg|gif)$/i.test(name)) return '🖼';
  if (/\.pdf$/i.test(name)) return '📕';
  if (/\.(zip|gz|tar)$/i.test(name)) return '🗜';
  if (/\.(docx?|pages)$/i.test(name)) return '📘';
  if (/\.(csv|xlsx?)$/i.test(name)) return '📊';
  if (/\.(py|js|sh|html|css|json|md)$/i.test(name) || n.mode[2] === 'x') return '📜';
  if (name.startsWith('.')) return '⚙️';
  return '📄';
}
function finderView(box, world, opt){
  opt = opt || {};
  const sh = opt.shell || new Shell(world, 'mac');
  let cur = opt.start || sh.home, showHidden = false, flash = {};
  const home = sh.home;
  const side = [['个人收藏', null], ['桌面', home + '/Desktop'], ['文稿', home + '/Documents'], ['下载', home + '/Downloads'], ['图片', home + '/Pictures'], [sh.user, home], ['应用程序', '/Applications'], ['位置', null], ['Macintosh HD', '/']];
  box.innerHTML = '<div class="win"><div class="wbar"><i></i><i></i><i></i><span></span></div><div class="finder"><div class="side"></div><div class="main"></div><div class="path"></div></div></div>';
  const title = $('.wbar span', box), sd = $('.side', box), mn = $('.main', box), pb = $('.path', box);
  const disp = p => { if (p === '/') return 'Macintosh HD'; const b = P.base(p); return P.dir(p) === home ? (ZH_NAME[b] || b) : p === home ? sh.user : b; };
  function draw(){
    const n = sh.node(cur);
    if (!n || n.t !== 'd') { cur = home; return draw(); }
    title.textContent = disp(cur);
    sd.innerHTML = side.map(([t, p]) => p ? '<div data-p="' + esc(p) + '"' + (p === cur ? ' class="on"' : '') + '>' + esc(t) + '</div>' : '<h6>' + t + '</h6>').join('');
    const names = Object.keys(n.c).filter(k => showHidden || (!k.startsWith('.') && !(cur === home && k === 'Library'))).sort((p, q) => p.localeCompare(q, 'en'));
    mn.innerHTML = names.length ? names.map(k => { const c = n.c[k], hid = k.startsWith('.') || (cur === home && k === 'Library'); const shown = cur === home && ZH_NAME[k] && opt.zh !== false ? ZH_NAME[k] : k; return '<div class="it' + (hid ? ' hid' : '') + (flash[P.join(cur, k)] ? ' new' : '') + '" data-k="' + esc(k) + '" title="' + esc(k) + '"><span class="g">' + fIcon(k, c) + '</span>' + esc(shown) + '</div>'; }).join('') : '<div class="dim" style="padding:20px;font-size:13px">（空文件夹）</div>';
    const crumbs = []; let p = cur; while (true) { crumbs.unshift(disp(p)); if (p === '/') break; p = P.dir(p); }
    pb.textContent = crumbs.join(' › ');
    flash = {};
    if (opt.onDraw) opt.onDraw(cur);
  }
  sd.addEventListener('click', e => { const d = e.target.closest('[data-p]'); if (!d) return; cur = d.dataset.p; draw(); if (opt.onNav) opt.onNav(cur); });
  mn.addEventListener('dblclick', e => { const d = e.target.closest('.it'); if (!d) return; const p = P.join(cur, d.dataset.k), n = sh.node(p); if (n && n.t === 'd' && !/\.app$/.test(p)) { cur = p; draw(); if (opt.onNav) opt.onNav(cur); } });
  mn.addEventListener('click', e => { const d = e.target.closest('.it'); $$('.it', mn).forEach(x => x.style.background = ''); if (d) d.style.background = 'color-mix(in srgb,var(--main) 16%,transparent)'; if (d && opt.onPick) opt.onPick(P.join(cur, d.dataset.k)); });
  world.on((k, d) => {
    if (k === 'cd' && opt.follow) { cur = d.path; draw(); }
    else if (k === 'fs') { if (d.op === 'create' || d.op === 'mkdir' || d.op === 'move') flash[d.path] = 1; draw(); }
    else if (k === 'open' && d.path) { const n = sh.node(d.path); if (n && n.t === 'd') { cur = d.path; draw(); box.classList.add('front'); setTimeout(() => box.classList.remove('front'), 900); } }
  });
  draw();
  return {go: p => { cur = p; draw(); }, get cur(){ return cur; }, hidden: on => { showHidden = on; draw(); }, redraw: draw};
}
/* 整个桌面。opt: {tasks:[{t, ok(state)}], intro} */
function macDesk(box, opt){
  opt = opt || {};
  const world = makeWorld();
  box.innerHTML = '<div class="mac"><div class="menubar"><b></b><span class="app">访达</span><span>文件</span><span>编辑</span><span>显示</span><span>前往</span><span>窗口</span><span class="r"><span class="sp" style="cursor:pointer" title="聚焦搜索（⌘ 空格）">🔍</span><span class="clk"></span></span></div>' +
    '<div class="desk"><div class="icon" style="right:14px;top:8px" data-open="hd"><span class="g">💽</span>Macintosh HD</div><div class="icon" style="right:14px;top:84px" data-open="shot"><span class="g">🖼</span>截屏 2026-12-08.png</div></div>' +
    '<div class="mw fw" style="left:18px;top:40px;width:min(520px,70%)"></div><div class="mw tw" style="left:24%;top:120px;width:min(560px,72%);display:none"></div>' +
    '<div class="dock"><button title="访达" data-app="finder" class="run">🙂</button><button title="Safari 浏览器" data-app="safari">🧭</button><button title="终端" data-app="term">⬛</button><button title="系统设置" data-app="set">⚙️</button><button title="废纸篓" data-app="trash">🗑</button></div></div>';
  const mac = $('.mac', box), fw = $('.fw', box), tw = $('.tw', box), appName = $('.app', box);
  $('.menubar b', box).textContent = '';
  const clk = $('.clk', box); const tick = () => { const d = new Date(); clk.textContent = '周' + '日一二三四五六'[d.getDay()] + ' ' + pad(d.getHours(), 2) + ':' + pad(d.getMinutes(), 2); }; tick(); setInterval(tick, 30000);
  const state = {termOpen: false, spot: false, cmds: 0};
  const fv = finderView(fw, world, {follow: true});
  let tv = null;
  const front = el => { [fw, tw].forEach(x => x.classList.toggle('front', x === el)); appName.textContent = el === tw ? '终端' : '访达'; };
  const openTerm = () => {
    if (!tv) { tv = term(tw, {world, cls: 'short', onRun: (s, l) => { state.cmds++; check(); }}); $('[data-app="term"]', box).classList.add('run'); }
    tw.style.display = ''; state.termOpen = true; front(tw); setTimeout(() => tv.focus(), 30); check();
  };
  fw.addEventListener('mousedown', () => front(fw)); tw.addEventListener('mousedown', () => front(tw));
  // 拖动窗口（宽屏）
  [fw, tw].forEach(w => w.addEventListener('pointerdown', e => {
    const bar = e.target.closest('.wbar'); if (!bar || innerWidth < 620) return;
    const r = mac.getBoundingClientRect(), x0 = e.clientX - w.offsetLeft, y0 = e.clientY - w.offsetTop;
    const mv = ev => { w.style.left = clamp(ev.clientX - x0, -100, r.width - 80) + 'px'; w.style.top = clamp(ev.clientY - y0, 24, r.height - 60) + 'px'; };
    const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); };
    addEventListener('pointermove', mv); addEventListener('pointerup', up);
  }));
  $('.dock', box).addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const a = b.dataset.app;
    if (a === 'term') openTerm();
    else if (a === 'finder') { fw.style.display = ''; front(fw); }
    else say(b.title + '：这一章用不上它。');
  });
  $('.desk', box).addEventListener('dblclick', e => { const ic = e.target.closest('[data-open]'); if (!ic) return; if (ic.dataset.open === 'hd') { fv.go('/'); front(fw); } else say('预览打开了一张截图。'); });
  // 聚焦搜索
  let spot = null;
  const APPS = [['终端', 'Terminal.app', 'term'], ['Safari 浏览器', 'Safari.app', 'safari'], ['访达', 'Finder', 'finder'], ['文本编辑', 'TextEdit.app', 'x'], ['系统设置', 'System Settings.app', 'x'], ['活动监视器', 'Activity Monitor.app', 'x']];
  const openSpot = () => {
    if (spot) return; state.spot = true;
    spot = document.createElement('div'); spot.className = 'spot';
    spot.innerHTML = '<input placeholder="聚焦搜索" aria-label="聚焦搜索"><div class="hits"></div>';
    mac.appendChild(spot);
    const inp = $('input', spot), hits = $('.hits', spot); let sel = 0, list = [];
    const draw = () => { const q = inp.value.trim().toLowerCase(); list = q ? APPS.filter(a => a[0].toLowerCase().includes(q) || a[1].toLowerCase().includes(q)) : []; sel = Math.min(sel, Math.max(0, list.length - 1)); hits.innerHTML = list.map((a, i) => '<div class="hit' + (i === sel ? ' on' : '') + '" data-i="' + i + '">' + a[0] + ' <span style="opacity:.6">' + a[1] + '</span></div>').join(''); };
    const go = i => { const a = list[i]; close(); if (!a) return; if (a[2] === 'term') openTerm(); else if (a[2] === 'finder') front(fw); else say(a[0] + '：这一章用不上它。'); };
    const close = () => { if (spot) spot.remove(); spot = null; };
    inp.addEventListener('input', () => { sel = 0; draw(); });
    inp.addEventListener('keydown', e => { if (e.key === 'ArrowDown') { sel = Math.min(sel + 1, list.length - 1); draw(); e.preventDefault(); } else if (e.key === 'ArrowUp') { sel = Math.max(0, sel - 1); draw(); e.preventDefault(); } else if (e.key === 'Enter') go(sel); else if (e.key === 'Escape') close(); });
    hits.addEventListener('click', e => { const h = e.target.closest('.hit'); if (h) go(+h.dataset.i); });
    setTimeout(() => inp.focus(), 20);
    check();
  };
  $('.sp', box).addEventListener('click', openSpot);
  mac.addEventListener('keydown', e => { if (e.key === ' ' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); openSpot(); } });
  const toast = document.createElement('div');
  toast.style.cssText = 'position:absolute;left:50%;top:34px;transform:translateX(-50%);background:rgba(30,26,20,.85);color:#fff;padding:3px 12px;border-radius:6px;font-size:12.5px;display:none;z-index:10';
  mac.appendChild(toast);
  function say(t){ toast.textContent = t; toast.style.display = ''; clearTimeout(toast._t); toast._t = setTimeout(() => toast.style.display = 'none', 2200); }
  const tl = opt.tasks ? document.createElement('ul') : null;
  if (tl) { tl.className = 'tasks'; tl.innerHTML = opt.tasks.map(t => '<li>' + t.t + '</li>').join(''); box.appendChild(tl); }
  function check(){ if (!opt.tasks) return; opt.tasks.forEach((t, i) => { if (!t.done && t.ok(state, tv && tv.sh, fv)) { t.done = true; $$('li', tl)[i].classList.add('ok'); } }); }
  world.on((k, d) => { if (k === 'ran') { state.last = d.line; check(); } });
  return {world, openTerm, openSpot, finder: fv, state};
}
