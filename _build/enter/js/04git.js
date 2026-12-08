/* ===================== git 模拟器 =====================
   每个仓库是 .git 文件夹节点上挂着的 _repo 对象：
     objs  提交表 {hash: {h, tree:{路径: 内容}, parents, msg, author, t}}
     refs  分支 {main: hash}；tags；head 当前分支名（分离头指针时为 null，detached 是 hash）
     index 暂存区 {路径: 内容}；merging 合并进行中；stash；remotes；rrefs 远程分支 {'origin/main': hash}；reflog
   GitHub 是 world.gh：{authed, repos: {'you/carpath': {objs, refs, prs, issues}}}
   git 的命令都写成 SH.cmds.git，界面上的提交图用 gitGraph(svg, sh) 画。 */
const GIT_T0 = Date.UTC(2026, 11, 8, 2, 0, 0);
function ghash(s){
  let out = '', h = 2166136261 >>> 0;
  for (let r = 0; r < 5; r++) { for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } h ^= r * 0x9e3779b9; h = Math.imul(h, 16777619) >>> 0; out += pad(h.toString(16), 8); }
  return out;
}
const short = h => h ? h.slice(0, 7) : '0000000';
function gitDate(t){ const d = new Date(t); const W = 'Sun Mon Tue Wed Thu Fri Sat'.split(' '), M = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '); return W[d.getUTCDay()] + ' ' + M[d.getUTCMonth()] + ' ' + d.getUTCDate() + ' ' + pad(d.getUTCHours(), 2) + ':' + pad(d.getUTCMinutes(), 2) + ':' + pad(d.getUTCSeconds(), 2) + ' ' + d.getUTCFullYear() + ' +0800'; }
function newRepo(){ return {objs: {}, refs: {}, tags: {}, head: 'main', detached: null, index: {}, merging: null, conflicts: [], stash: [], remotes: {}, rrefs: {}, tracking: {}, reflog: [], created: ['main'], n: 0}; }
/* 找到 path 所在的仓库：从 path 一层层往上找 .git */
function findRepo(sh, path){
  let p = path;
  while (true) { const n = sh.node(p); if (n && n.t === 'd' && n.c['.git'] && n.c['.git']._repo) return {root: p, repo: n.c['.git']._repo}; if (p === '/') return null; p = P.dir(p); }
}
function gitWorld(w){ if (!w.gh) w.gh = {authed: false, user: 'you', repos: {}, nextPR: 1}; if (!w.gitcfg) w.gitcfg = {}; return w; }
function ignoreRules(sh, root){ const n = sh.node(P.join(root, '.gitignore')); if (!n || n.t !== 'f') return []; return n.s.split('\n').map(l => l.trim()).filter(l => l && !l.startsWith('#')); }
function ignored(rules, rel){
  return rules.some(r => { const dir = r.endsWith('/'); const pat = r.replace(/\/$/, '').replace(/^\//, ''); const re = globRe(pat); const parts = rel.split('/'); if (pat.includes('/')) return re.test(rel) || rel.startsWith(pat + '/'); return parts.some((x, i) => re.test(x) && (!dir || i < parts.length - 1)); });
}
/* 工作区：仓库根下所有文件（不含 .git） */
function workTree(sh, root){
  const out = {}, base = sh.node(root);
  const walk = (n, pre) => Object.keys(n.c).forEach(k => { if (!pre && k === '.git') return; const c = n.c[k], rel = pre + k; if (c.t === 'd') walk(c, rel + '/'); else out[rel] = c.s; });
  if (base) walk(base, '');
  return out;
}
function writeTree(sh, root, tree, prev){
  Object.keys(prev || {}).forEach(rel => { if (tree[rel] === undefined) { const p = P.join(root, rel), d = sh.node(P.dir(p)); if (d && d.c[P.base(p)]) { delete d.c[P.base(p)]; sh.w.emit('fs', {sh, path: p, op: 'rm'}); let q = P.dir(p); while (q !== root && q.startsWith(root + '/')) { const n = sh.node(q); if (!n || n.t !== 'd' || Object.keys(n.c).length) break; delete sh.node(P.dir(q)).c[P.base(q)]; q = P.dir(q); } } } });
  Object.keys(tree).forEach(rel => {
    const parts = rel.split('/'); let d = sh.node(root);
    for (let i = 0; i < parts.length - 1; i++) { if (!d.c[parts[i]] || d.c[parts[i]].t !== 'd') d.c[parts[i]] = dnode({}, {owner: sh.user}); d = d.c[parts[i]]; }
    const f = d.c[parts[parts.length - 1]];
    if (f && f.t === 'f') { if (f.s !== tree[rel]) { f.s = tree[rel]; f.mt = FDATE[5]; sh.w.emit('fs', {sh, path: P.join(root, rel), op: 'write'}); } }
    else { d.c[parts[parts.length - 1]] = fnode(tree[rel], {owner: sh.user, mt: FDATE[5]}); sh.w.emit('fs', {sh, path: P.join(root, rel), op: 'create'}); }
  });
}
const headHash = R => R.head ? R.refs[R.head] : R.detached;
const treeOf = (R, h) => h && R.objs[h] ? R.objs[h].tree : {};
function ancestors(objs, h){ const seen = new Set(), q = h ? [h] : []; while (q.length) { const x = q.shift(); if (!x || seen.has(x) || !objs[x]) continue; seen.add(x); objs[x].parents.forEach(p => q.push(p)); } return seen; }
function mergeBase(objs, a, b){ const A = ancestors(objs, a), q = [b], seen = new Set(); while (q.length) { const x = q.shift(); if (!x || seen.has(x)) continue; seen.add(x); if (A.has(x)) return x; (objs[x] ? objs[x].parents : []).forEach(p => q.push(p)); } return null; }
let GIT_CLOCK = 0;
function makeCommit(R, tree, parents, msg, author){
  R.n++; GIT_CLOCK++;
  const t = GIT_T0 + GIT_CLOCK * 61000;
  const h = ghash(JSON.stringify([tree, parents, msg, author, t, GIT_CLOCK]));
  R.objs[h] = {h, tree: Object.assign({}, tree), parents, msg, author, t};
  return h;
}
function moveHead(R, h, why){ if (R.head) R.refs[R.head] = h; else R.detached = h; R.reflog.unshift({h, why}); }
/* 解析一个版本名：HEAD、HEAD~2、HEAD^、main、origin/main、v1、哈希前缀、HEAD@{1} */
function revParse(R, s){
  if (!s) return null;
  let m = s.match(/^(.*?)((?:[~^]\d*)*)$/); let base = m[1], suf = m[2];
  let h = null;
  const rl = base.match(/^HEAD@\{(\d+)\}$/);
  if (rl) h = R.reflog[+rl[1]] ? R.reflog[+rl[1]].h : null;
  else if (base === 'HEAD' || base === '@') h = headHash(R);
  else if (R.refs[base]) h = R.refs[base];
  else if (R.tags[base]) h = R.tags[base];
  else if (R.rrefs[base]) h = R.rrefs[base];
  else if (/^[0-9a-f]{4,40}$/.test(base)) { const c = Object.keys(R.objs).filter(k => k.startsWith(base)); if (c.length === 1) h = c[0]; }
  if (!h) return null;
  const re = /([~^])(\d*)/g; let mm;
  while ((mm = re.exec(suf))) { const n = mm[2] === '' ? 1 : +mm[2]; if (mm[1] === '~') { for (let i = 0; i < n; i++) { h = R.objs[h] && R.objs[h].parents[0]; if (!h) return null; } } else { h = R.objs[h] && R.objs[h].parents[n - 1]; if (!h) return null; } }
  return h;
}
/* ---- 行级 diff（最长公共子序列），返回 [{op:' '|'-'|'+', l}] ---- */
function lineDiff(a, b){
  const A = a === undefined || a === '' ? [] : a.replace(/\n$/, '').split('\n'), B = b === undefined || b === '' ? [] : b.replace(/\n$/, '').split('\n');
  const n = A.length, m = B.length, L = [];
  for (let i = 0; i <= n; i++) L.push(new Int32Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = A[i] === B[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const out = []; let i = 0, j = 0;
  while (i < n && j < m) { if (A[i] === B[j]) { out.push({op: ' ', l: A[i], i, j}); i++; j++; } else if (L[i + 1][j] >= L[i][j + 1]) { out.push({op: '-', l: A[i], i}); i++; } else { out.push({op: '+', l: B[j], j}); j++; } }
  while (i < n) { out.push({op: '-', l: A[i], i}); i++; }
  while (j < m) { out.push({op: '+', l: B[j], j}); j++; }
  return out;
}
/* 把 diff 变成带 @@ 的块（上下文 3 行） */
function hunks(d, ctx){
  ctx = ctx === undefined ? 3 : ctx;
  const ch = d.map((x, k) => x.op !== ' ' ? k : -1).filter(k => k >= 0);
  if (!ch.length) return [];
  const groups = []; let s = ch[0], e = ch[0];
  ch.slice(1).forEach(k => { if (k - e <= ctx * 2) e = k; else { groups.push([s, e]); s = e = k; } }); groups.push([s, e]);
  return groups.map(([s0, e0]) => {
    const s = Math.max(0, s0 - ctx), e = Math.min(d.length - 1, e0 + ctx), part = d.slice(s, e + 1);
    let ai = 0, bi = 0; for (let k = 0; k < s; k++) { if (d[k].op !== '+') ai++; if (d[k].op !== '-') bi++; }
    const ac = part.filter(x => x.op !== '+').length, bc = part.filter(x => x.op !== '-').length;
    return {head: '@@ -' + (ac ? ai + 1 : ai) + (ac === 1 ? '' : ',' + ac) + ' +' + (bc ? bi + 1 : bi) + (bc === 1 ? '' : ',' + bc) + ' @@', lines: part};
  });
}
function blobId(s){ return s === undefined ? '0000000' : short(ghash('blob ' + s)); }
function printDiff(out, tA, tB, paths, color){
  let any = false;
  const all = [...new Set(Object.keys(tA).concat(Object.keys(tB)))].sort();
  all.filter(p => !paths || !paths.length || paths.some(q => p === q || p.startsWith(q.replace(/\/$/, '') + '/') || q === '.')).forEach(p => {
    const a = tA[p], b = tB[p]; if (a === b) return; any = true;
    out('diff --git a/' + p + ' b/' + p + '\n', color ? 'yl' : '');
    if (a === undefined) out('new file mode 100644\n', color ? 'yl' : '');
    if (b === undefined) out('deleted file mode 100644\n', color ? 'yl' : '');
    out('index ' + blobId(a) + '..' + blobId(b) + (a !== undefined && b !== undefined ? ' 100644' : '') + '\n', color ? 'yl' : '');
    out((a === undefined ? '--- /dev/null' : '--- a/' + p) + '\n' + (b === undefined ? '+++ /dev/null' : '+++ b/' + p) + '\n', color ? 'yl' : '');
    hunks(lineDiff(a, b)).forEach(h => { out(h.head + '\n', color ? 'di' : ''); h.lines.forEach(x => out(x.op + x.l + '\n', color ? (x.op === '+' ? 'ex' : x.op === '-' ? 'er' : '') : '')); });
  });
  return any;
}
function diffStat(tA, tB){
  const all = [...new Set(Object.keys(tA).concat(Object.keys(tB)))].sort().filter(p => tA[p] !== tB[p]);
  let ins = 0, del = 0; const rows = [];
  all.forEach(p => { const d = lineDiff(tA[p], tB[p]); const a = d.filter(x => x.op === '+').length, r = d.filter(x => x.op === '-').length; ins += a; del += r; rows.push([p, a, r, tA[p] === undefined ? 'create' : tB[p] === undefined ? 'delete' : '']); });
  return {rows, ins, del, files: all.length};
}
function statText(st, withRows){
  if (!st.files) return '';
  const w = Math.max(...st.rows.map(r => r[0].length));
  const cw = Math.max(...st.rows.map(r => String(r[1] + r[2]).length)), room = Math.max(10, 80 - w - 4 - cw), mx = Math.max(...st.rows.map(r => r[1] + r[2])), k = mx > room ? room / mx : 1;
  const bar = r => { let a = Math.round(r[1] * k), d = Math.round(r[2] * k); if (r[1] && !a) a = 1; if (r[2] && !d) d = 1; return '+'.repeat(a) + '-'.repeat(d); };
  let s = withRows ? st.rows.map(r => (' ' + r[0].padEnd(w) + ' | ' + String(r[1] + r[2]).padStart(cw) + ' ' + bar(r)).replace(/ +$/, '') + '\n').join('') : '';
  s += ' ' + st.files + ' file' + (st.files > 1 ? 's' : '') + ' changed' + (st.ins ? ', ' + st.ins + ' insertion' + (st.ins > 1 ? 's' : '') + '(+)' : '') + (st.del ? ', ' + st.del + ' deletion' + (st.del > 1 ? 's' : '') + '(-)' : '') + '\n';
  st.rows.forEach(r => { if (r[3]) s += ' ' + r[3] + ' mode 100644 ' + r[0] + '\n'; });
  return s;
}
/* ---- 三方合并：一个文件 ---- */
function merge3(base, ours, theirs, nameT){
  if (ours === theirs) return {s: ours, ok: true};
  if (base === ours) return {s: theirs, ok: true};
  if (base === theirs) return {s: ours, ok: true};
  if (ours === undefined || theirs === undefined) return {s: ours === undefined ? theirs : ours, ok: false, kind: 'modify/delete'};
  const B = base === undefined ? [] : base.replace(/\n$/, '').split('\n');
  const toHunks = s => { const d = lineDiff(base, s), hs = []; let bi = 0, cur = null; d.forEach(x => { if (x.op === ' ') { if (cur) { hs.push(cur); cur = null; } bi++; } else { if (!cur) cur = {s: bi, e: bi, add: []}; if (x.op === '-') { bi++; cur.e = bi; } else cur.add.push(x.l); } }); if (cur) hs.push(cur); return hs; };
  const ho = toHunks(ours).map(h => Object.assign(h, {side: 'o'})), ht = toHunks(theirs).map(h => Object.assign(h, {side: 't'}));
  const all = ho.concat(ht).sort((a, b) => a.s - b.s || a.e - b.e);
  const regions = [];
  all.forEach(h => { const r = regions[regions.length - 1]; if (r && (h.s < r.e || (h.s === r.s && h.e === r.e) || (h.s === r.e && h.s === h.e && r.s === r.e))) { r.e = Math.max(r.e, h.e); r.hs.push(h); } else regions.push({s: h.s, e: h.e, hs: [h]}); });
  const out = []; let pos = 0, ok = true;
  const apply = (hs, s, e) => { const res = []; let p = s; hs.forEach(h => { for (; p < h.s; p++) res.push(B[p]); res.push(...h.add); p = h.e; }); for (; p < e; p++) res.push(B[p]); return res; };
  regions.forEach(r => {
    for (; pos < r.s; pos++) out.push(B[pos]);
    const o = r.hs.filter(h => h.side === 'o'), t = r.hs.filter(h => h.side === 't');
    if (!o.length) out.push(...apply(t, r.s, r.e));
    else if (!t.length) out.push(...apply(o, r.s, r.e));
    else { const a = apply(o, r.s, r.e), b = apply(t, r.s, r.e); if (a.join('\n') === b.join('\n')) out.push(...a); else { ok = false; out.push('<<<<<<< HEAD', ...a, '=======', ...b, '>>>>>>> ' + nameT); } }
    pos = r.e;
  });
  for (; pos < B.length; pos++) out.push(B[pos]);
  return {s: out.length ? out.join('\n') + '\n' : '', ok};
}
function mergeTrees(tb, to, tt, nameT){
  const res = {}, bad = [];
  [...new Set(Object.keys(tb).concat(Object.keys(to), Object.keys(tt)))].sort().forEach(p => { const m = merge3(tb[p], to[p], tt[p], nameT); if (m.s !== undefined) res[p] = m.s; if (!m.ok) bad.push(p); });
  return {tree: res, bad};
}
/* ---- 状态 ---- */
function gitStatus(sh, root, R){
  const H = treeOf(R, headHash(R)), I = R.index, W = workTree(sh, root), rules = ignoreRules(sh, root);
  const staged = [], unstaged = [], untracked = [], conflict = R.conflicts.slice();
  [...new Set(Object.keys(H).concat(Object.keys(I)))].sort().forEach(p => { if (conflict.includes(p)) return; if (H[p] === undefined && I[p] !== undefined) staged.push(['new file', p]); else if (H[p] !== undefined && I[p] === undefined) staged.push(['deleted', p]); else if (H[p] !== I[p]) staged.push(['modified', p]); });
  Object.keys(I).sort().forEach(p => { if (conflict.includes(p)) return; if (W[p] === undefined) unstaged.push(['deleted', p]); else if (W[p] !== I[p]) unstaged.push(['modified', p]); });
  const ut = Object.keys(W).filter(p => I[p] === undefined && !conflict.includes(p) && !ignored(rules, p)).sort();
  // 和真 git 一样：整个没被跟踪的文件夹只显示文件夹名
  const shownDirs = new Set();
  ut.forEach(p => { const top = p.split('/')[0]; const allNew = !Object.keys(I).some(q => q.startsWith(top + '/')) && p.includes('/'); if (allNew) { if (!shownDirs.has(top)) { shownDirs.add(top); untracked.push(top + '/'); } } else untracked.push(p); });
  return {staged, unstaged, untracked, conflict, H, I, W};
}
function gitUser(sh){ const c = sh.w.gitcfg; return {name: c['user.name'], email: c['user.email']}; }
function stashTree(sh, root, R){ return workTree(sh, root); }

SH.cmds.git = function(a, x){
  const sh = x.sh; gitWorld(sh.w);
  const sub = a[0], args = a.slice(1);
  const out = (s, c) => x.out(s, x.tty ? c : undefined), err = s => x.err(s);
  const fr = findRepo(sh, sh.cwd);
  const need = () => { if (!fr) { err('fatal: not a git repository (or any of the parent directories): .git\n'); return false; } return true; };
  const R = fr && fr.repo, root = fr && fr.root;
  const relOf = t => { const p = sh.abs(t); if (p === root) return '.'; return p.startsWith(root + '/') ? p.slice(root.length + 1) : null; };
  const emit = () => sh.w.emit('git', {sh, root, repo: R});
  const fl = f => args.includes(f);
  const optv = (...names) => { for (const n of names) { const i = args.indexOf(n); if (i >= 0) return args[i + 1]; } return undefined; };
  const pos = (skipVals) => { const r = []; for (let i = 0; i < args.length; i++) { if (args[i] === '--') { r.push(...args.slice(i + 1)); break; } if (args[i].startsWith('-')) { if ((skipVals || []).includes(args[i])) i++; continue; } r.push(args[i]); } return r; };
  if (!sub || sub === 'help' || sub === '--help') { out('usage: git [-v | --version] [-h | --help] <command> [<args>]\n\n这本书里用到的命令：\n   init  clone  status  add  restore  rm  commit  log  show  diff\n   branch  switch  checkout  merge  reset  revert  stash  tag  reflog\n   remote  push  fetch  pull  config\n'); return sub ? 0 : 1; }
  if (sub === '--version' || sub === 'version') { out('git version 2.39.5 (Apple Git-154)\n'); return 0; }
  if (sub === 'config') {
    const c = sh.w.gitcfg;
    if (fl('--list') || fl('-l')) { Object.keys(c).forEach(k => out(k + '=' + c[k] + '\n')); return 0; }
    const p = pos(); if (!p.length) { err('usage: git config [<options>]\n'); return 129; }
    if (p.length === 1) { if (c[p[0]] === undefined) return 1; out(c[p[0]] + '\n'); return 0; }
    c[p[0]] = p.slice(1).join(' '); return 0;
  }
  if (sub === 'init') {
    const t = pos()[0]; const dir = t ? sh.abs(t) : sh.cwd;
    if (t && !sh.node(dir)) C.mkdir(['-p', t], x);
    const d = sh.node(dir);
    if (d.c['.git'] && d.c['.git']._repo) { out('Reinitialized existing Git repository in ' + dir + '/.git/\n'); return 0; }
    const g = dnode({HEAD: fnode('ref: refs/heads/main\n'), config: fnode('[core]\n\trepositoryformatversion = 0\n'), objects: dnode({}), refs: dnode({heads: dnode({}), tags: dnode({})})});
    g._repo = newRepo(); d.c['.git'] = g;
    out('Initialized empty Git repository in ' + dir + '/.git/\n');
    sh.w.emit('fs', {sh, path: dir + '/.git', op: 'mkdir'}); sh.w.emit('git', {sh, root: dir, repo: g._repo});
    return 0;
  }
  if (sub === 'clone') return gitClone(sh, x, pos());
  if (!need()) return 128;
  if (sub === 'status') {
    const s = gitStatus(sh, root, R);
    if (fl('-s') || fl('--short')) {
      const all = {}; s.staged.forEach(([k, p]) => all[p] = [k === 'new file' ? 'A' : k[0].toUpperCase(), ' ']); s.unstaged.forEach(([k, p]) => all[p] = [(all[p] || [' '])[0], k[0].toUpperCase()]);
      s.conflict.forEach(p => out('UU ' + p + '\n', 'er'));
      Object.keys(all).sort().forEach(p => { out(all[p][0], 'ex'); out(all[p][1], 'er'); out(' ' + p + '\n'); });
      s.untracked.forEach(p => out('?? ' + p + '\n', 'er'));
      return 0;
    }
    out(R.head ? 'On branch ' + R.head + '\n' : 'HEAD detached at ' + short(R.detached) + '\n');
    const tr = R.head && R.tracking[R.head];
    if (tr && R.rrefs[tr] && headHash(R)) { const A = ancestors(R.objs, headHash(R)), B = ancestors(R.objs, R.rrefs[tr]); const ahead = [...A].filter(h => !B.has(h)).length, behind = [...B].filter(h => !A.has(h)).length; out(ahead && behind ? "Your branch and '" + tr + "' have diverged,\nand have " + ahead + ' and ' + behind + ' different commits each, respectively.\n' : ahead ? "Your branch is ahead of '" + tr + "' by " + ahead + ' commit' + (ahead > 1 ? 's' : '') + '.\n  (use "git push" to publish your local commits)\n' : behind ? "Your branch is behind '" + tr + "' by " + behind + ' commit' + (behind > 1 ? 's' : '') + ', and can be fast-forwarded.\n  (use "git pull" to update your local branch)\n' : "Your branch is up to date with '" + tr + "'.\n"); }
    if (!headHash(R)) out('\nNo commits yet\n');
    if (R.merging) out(s.conflict.length ? 'You have unmerged paths.\n  (fix conflicts and run "git commit")\n  (use "git merge --abort" to abort the merge)\n' : 'All conflicts fixed but you are still merging.\n  (use "git commit" to conclude merge)\n');
    if (s.staged.length) { out('\nChanges to be committed:\n' + (R.merging ? '' : '  (use "git ' + (headHash(R) ? 'restore --staged' : 'rm --cached') + ' <file>..." to unstage)\n')); s.staged.forEach(([k, p]) => out('\t' + (k + ':').padEnd(12) + p + '\n', 'ex')); }
    if (s.conflict.length) { out('\nUnmerged paths:\n  (use "git add <file>..." to mark resolution)\n'); s.conflict.forEach(p => out('\tboth modified:   ' + p + '\n', 'er')); }
    if (s.unstaged.length) { out('\nChanges not staged for commit:\n  (use "git add' + (s.unstaged.some(u => u[0] === 'deleted') ? '/rm' : '') + ' <file>..." to update what will be committed)\n  (use "git restore <file>..." to discard changes in working directory)\n'); s.unstaged.forEach(([k, p]) => out('\t' + (k + ':').padEnd(12) + p + '\n', 'er')); }
    if (s.untracked.length) { out('\nUntracked files:\n  (use "git add <file>..." to include in what will be committed)\n'); s.untracked.forEach(p => out('\t' + p + '\n', 'er')); }
    if (!s.staged.length && !s.unstaged.length && !s.untracked.length && !s.conflict.length) out(headHash(R) || Object.keys(s.W).length ? (R.merging ? '' : 'nothing to commit, working tree clean\n') : 'nothing to commit (create/copy files and use "git add" to track)\n');
    else if (!s.staged.length) out('\n' + (s.unstaged.length || s.conflict.length ? 'no changes added to commit (use "git add" and/or "git commit -a")\n' : 'nothing added to commit but untracked files present (use "git add" to track)\n'));
    return 0;
  }
  if (sub === 'add') {
    const p = pos(); if (!p.length && !fl('-A') && !fl('--all')) { out('Nothing specified, nothing added.\nhint: Maybe you wanted to say \'git add .\'?\n'); return 0; }
    const W = workTree(sh, root), rules = ignoreRules(sh, root);
    const targets = (fl('-A') || fl('--all')) ? ['.'] : p;
    let code = 0;
    for (const t of targets) {
      const rel = relOf(t); if (rel === null) { err("fatal: " + t + ": '" + t + "' is outside repository at '" + root + "'\n"); return 128; }
      const match = q => rel === '.' || q === rel || q.startsWith(rel + '/');
      const hits = Object.keys(W).filter(q => match(q) && (R.index[q] !== undefined || !ignored(rules, q) || q === rel));
      const gone = Object.keys(R.index).filter(q => match(q) && W[q] === undefined);
      if (!hits.length && !gone.length) { if (Object.keys(W).some(q => match(q))) { out('The following paths are ignored by one of your .gitignore files:\n' + rel + '\nhint: Use -f if you really want to add them.\n'); code = 1; continue; } err("fatal: pathspec '" + t + "' did not match any files\n"); return 128; }
      hits.forEach(q => { R.index[q] = W[q]; R.conflicts = R.conflicts.filter(c => c !== q); });
      gone.forEach(q => delete R.index[q]);
    }
    emit(); return code;
  }
  if (sub === 'rm') {
    const cached = fl('--cached'); const p = pos();
    p.forEach(t => { const rel = relOf(t); if (R.index[rel] === undefined) { err("fatal: pathspec '" + t + "' did not match any files\n"); return; } delete R.index[rel]; out("rm '" + rel + "'\n"); if (!cached) { const fp = P.join(root, rel), d = sh.node(P.dir(fp)); if (d) { delete d.c[P.base(fp)]; sh.w.emit('fs', {sh, path: fp, op: 'rm'}); } } });
    emit(); return 0;
  }
  if (sub === 'restore') {
    const staged = fl('--staged') || fl('-S'), src = optv('--source', '-s'); const p = pos(['--source', '-s']);
    if (!p.length) { err('fatal: you must specify path(s) to restore\n'); return 128; }
    const H = treeOf(R, src ? revParse(R, src) : headHash(R));
    for (const t of p) {
      const rel = relOf(t); const match = q => rel === '.' || q === rel || q.startsWith(rel + '/');
      if (staged) { const ks = [...new Set(Object.keys(R.index).concat(Object.keys(H)))].filter(match); if (!ks.length) { err("error: pathspec '" + t + "' did not match any file(s) known to git\n"); return 1; } ks.forEach(q => { if (H[q] === undefined) delete R.index[q]; else R.index[q] = H[q]; }); }
      else { const from = src ? H : R.index; const ks = Object.keys(from).filter(match); if (!ks.length) { err("error: pathspec '" + t + "' did not match any file(s) known to git\n"); return 1; } const tr = {}; ks.forEach(q => tr[q] = from[q]); writeTree(sh, root, tr, {}); }
    }
    emit(); return 0;
  }
  if (sub === 'commit') {
    if (fl('-a') || fl('-am') || args.some(v => /^-[a-z]*a[a-z]*$/.test(v) && v !== '--amend')) { const W = workTree(sh, root); Object.keys(R.index).forEach(q => { if (W[q] === undefined) delete R.index[q]; else R.index[q] = W[q]; }); }
    if (R.conflicts.length) { err('error: Committing is not possible because you have unmerged files.\nhint: Fix them up in the work tree, and then use \'git add/rm <file>\'\nhint: as appropriate to mark resolution and make a commit.\nfatal: Exiting because of an unresolved conflict.\n'); return 128; }
    const amend = fl('--amend');
    let msg = optv('-m', '-am', '--message');
    if (msg === undefined) { const k = args.findIndex(v => /^-[a-z]*m$/.test(v)); if (k >= 0) msg = args[k + 1]; }
    const H = treeOf(R, headHash(R));
    const same = JSON.stringify(Object.entries(H).sort()) === JSON.stringify(Object.entries(R.index).sort());
    if (same && !amend && !R.merging) { const s = gitStatus(sh, root, R); out((R.head ? 'On branch ' + R.head + '\n' : '') + (s.unstaged.length ? 'Changes not staged for commit:\n' + s.unstaged.map(u => '\t' + (u[0] + ':').padEnd(12) + u[1] + '\n').join('') + '\nno changes added to commit (use "git add" and/or "git commit -a")\n' : s.untracked.length ? 'Untracked files:\n' + s.untracked.map(u => '\t' + u + '\n').join('') + '\nnothing added to commit but untracked files present (use "git add" to track)\n' : 'nothing to commit, working tree clean\n')); return 1; }
    const finish = (m) => {
      m = (m || '').split('\n').filter(l => !l.startsWith('#')).join('\n').trim();
      if (!m) { err('Aborting commit due to empty commit message.\n'); return 1; }
      let u = gitUser(sh), warn = false;
      if (!u.name || !u.email) { u = {name: sh.user, email: sh.user + '@' + sh.h.name + '.local'}; warn = true; }
      const author = u.name + ' <' + u.email + '>';
      const old = headHash(R);
      const parents = amend ? (old ? R.objs[old].parents.slice() : []) : (old ? [old] : []);
      if (R.merging) parents.push(R.merging.theirs);
      const h = makeCommit(R, R.index, parents, m, author);
      moveHead(R, h, (amend ? 'commit (amend): ' : R.merging ? 'commit (merge): ' : !old ? 'commit (initial): ' : 'commit: ') + m.split('\n')[0]);
      const st = diffStat(amend && old ? treeOf(R, R.objs[old].parents[0]) : treeOf(R, old), R.index);
      const wasMerge = !!R.merging; R.merging = null;
      const lines = ['[' + (R.head || 'detached HEAD') + (old || amend ? '' : ' (root-commit)') + ' ' + short(h) + '] ' + m.split('\n')[0] + '\n'];
      if (warn) lines.push(' Committer: ' + author + '\nYour name and email address were configured automatically based\non your username and hostname. Please check that they are accurate.\nYou can suppress this message by setting them explicitly:\n\n    git config --global user.name "Your Name"\n    git config --global user.email you@example.com\n\nAfter doing this, you may fix the identity used for this commit with:\n\n    git commit --amend --reset-author\n\n');
      if (!wasMerge) lines.push(statText(st, false));
      return {text: lines.join(''), h};
    };
    if (msg !== undefined) { const r = finish(msg); if (r === 1) return 1; out(r.text); emit(); return 0; }
    // 没写 -m：打开编辑器写提交说明（真 git 默认是 vim）
    const ed = sh.env.GIT_EDITOR || sh.w.gitcfg['core.editor'] || sh.env.EDITOR || 'vim';
    const tmpl = (R.merging ? R.merging.msg + '\n' + (R.merging.had && R.merging.had.length ? '\n# Conflicts:\n' + R.merging.had.map(q => '#\t' + q + '\n').join('') : '') : amend && headHash(R) ? R.objs[headHash(R)].msg + '\n' : '\n') + '# Please enter the commit message for your changes. Lines starting\n# with \'#\' will be ignored, and an empty message aborts the commit.\n#\n# On branch ' + (R.head || 'HEAD') + '\n# Changes to be committed:\n' + gitStatus(sh, root, R).staged.map(([k, p]) => '#\t' + (k + ':').padEnd(12) + p).join('\n') + '\n#\n';
    sh._edit = {kind: /nano|pico/.test(ed) ? 'nano' : 'vim', path: root + '/.git/COMMIT_EDITMSG', text: tmpl, title: 'COMMIT_EDITMSG', done: (text, o) => { if (text === null) { o('Aborting commit due to empty commit message.\n', 'er'); return; } const r = finish(text); if (r === 1) { o('Aborting commit due to empty commit message.\n', 'er'); return; } o(r.text); emit(); }};
    return 0;
  }
  if (sub === 'log' || sub === 'reflog' || sub === 'show') return gitLog(sh, x, R, sub, args, out, err);
  if (sub === 'diff') {
    const staged = fl('--staged') || fl('--cached'); const p = pos(); const stat = fl('--stat');
    const revs = [], paths = []; let dash = args.indexOf('--');
    p.forEach(t => { if ((dash < 0 || args.indexOf(t) < dash) && revParse(R, t) && revs.length < 2 && !sh.node(sh.abs(t))) revs.push(revParse(R, t)); else paths.push(relOf(t) || t); });
    let A, B;
    if (revs.length === 2) { A = treeOf(R, revs[0]); B = treeOf(R, revs[1]); }
    else if (revs.length === 1) { A = treeOf(R, revs[0]); B = staged ? R.index : workTree(sh, root); if (!staged) { const W = B; B = {}; Object.keys(W).forEach(q => { if (R.index[q] !== undefined || A[q] !== undefined) B[q] = W[q]; }); } }
    else if (staged) { A = treeOf(R, headHash(R)); B = R.index; }
    else { A = R.index; const W = workTree(sh, root); B = {}; Object.keys(R.index).forEach(q => { if (W[q] !== undefined) B[q] = W[q]; }); R.conflicts.forEach(q => { if (W[q] !== undefined) B[q] = W[q]; }); }
    if (stat) { out(statText(diffStat(A, B), true)); return 0; }
    printDiff(out, A, B, paths, true); return 0;
  }
  if (sub === 'branch') {
    const p = pos();
    if (fl('-d') || fl('-D')) { const b = p[0]; if (!R.refs[b]) { err("error: branch '" + b + "' not found.\n"); return 1; } if (b === R.head) { err("error: Cannot delete branch '" + b + "' checked out at '" + root + "'\n"); return 1; } if (fl('-d') && !ancestors(R.objs, headHash(R)).has(R.refs[b])) { err("error: The branch '" + b + "' is not fully merged.\nIf you are sure you want to delete it, run 'git branch -D " + b + "'.\n"); return 1; } out('Deleted branch ' + b + ' (was ' + short(R.refs[b]) + ').\n'); delete R.refs[b]; emit(); return 0; }
    if (fl('-m')) { const [o, n] = p.length === 2 ? p : [R.head, p[0]]; R.refs[n] = R.refs[o]; delete R.refs[o]; if (R.head === o) R.head = n; R.created = R.created.map(c => c === o ? n : c); emit(); return 0; }
    if (!p.length) { const names = Object.keys(R.refs).sort(); if (!headHash(R)) return 0; if (!R.head) out('* (HEAD detached at ' + short(R.detached) + ')\n', 'ex'); names.forEach(b => b === R.head ? out('* ' + b + '\n', 'ex') : out('  ' + b + '\n')); if (fl('-a')) Object.keys(R.rrefs).sort().forEach(b => out('  remotes/' + b + '\n', 'er')); return 0; }
    if (!headHash(R)) { err("fatal: not a valid object name: 'main'\n"); return 128; }
    if (R.refs[p[0]]) { err("fatal: a branch named '" + p[0] + "' already exists\n"); return 128; }
    R.refs[p[0]] = p[1] ? revParse(R, p[1]) : headHash(R); R.created.push(p[0]); emit(); return 0;
  }
  if (sub === 'switch' || sub === 'checkout') return gitSwitch(sh, x, R, root, sub, args, pos, out, err, emit, relOf);
  if (sub === 'merge') {
    if (fl('--abort')) { if (!R.merging) { err('fatal: There is no merge to abort (MERGE_HEAD missing).\n'); return 128; } writeTree(sh, root, treeOf(R, headHash(R)), workTree(sh, root)); R.index = Object.assign({}, treeOf(R, headHash(R))); R.merging = null; R.conflicts = []; emit(); return 0; }
    const name = pos()[0]; const th = revParse(R, name); if (!th) { err('merge: ' + name + ' - not something we can merge\n'); return 1; }
    return gitMerge(sh, x, R, root, th, name, fl('--no-ff'), out, err, emit, optv('-m'));
  }
  if (sub === 'reset') {
    const mode = fl('--hard') ? 'hard' : fl('--soft') ? 'soft' : 'mixed'; const p = pos();
    if (p.length && !revParse(R, p[0]) && (/[~^@]/.test(p[0]) || !sh.node(sh.abs(p[0])))) { err("fatal: ambiguous argument '" + p[0] + "': unknown revision or path not in the working tree.\nUse '--' to separate paths from revisions, like this:\n'git <command> [<revision>...] -- [<file>...]'\n"); return 128; }
    const target = p.length && revParse(R, p[0]) ? revParse(R, p[0]) : headHash(R);
    const paths = p.filter(t => !revParse(R, t));
    if (paths.length && mode === 'mixed') { const H = treeOf(R, headHash(R)); paths.forEach(t => { const rel = relOf(t); Object.keys(Object.assign({}, R.index, H)).filter(q => rel === '.' || q === rel || q.startsWith(rel + '/')).forEach(q => { if (H[q] === undefined) delete R.index[q]; else R.index[q] = H[q]; }); }); out('Unstaged changes after reset:\n'); gitStatus(sh, root, R).unstaged.forEach(u => out(u[0][0].toUpperCase() + '\t' + u[1] + '\n')); emit(); return 0; }
    if (!target) { err("fatal: ambiguous argument '" + p[0] + "': unknown revision or path not in the working tree.\n"); return 128; }
    const T = treeOf(R, target), oldTracked = Object.assign({}, treeOf(R, headHash(R)), R.index);
    moveHead(R, target, 'reset: moving to ' + (p[0] || 'HEAD'));
    if (mode !== 'soft') R.index = Object.assign({}, T);
    R.merging = null; R.conflicts = [];
    if (mode === 'hard') { const prev = {}; Object.keys(oldTracked).forEach(q => { if (T[q] === undefined) prev[q] = 1; }); writeTree(sh, root, T, prev); out('HEAD is now at ' + short(target) + ' ' + R.objs[target].msg.split('\n')[0] + '\n'); }
    else if (mode === 'mixed') { const u = gitStatus(sh, root, R).unstaged; if (u.length) { out('Unstaged changes after reset:\n'); u.forEach(v => out(v[0][0].toUpperCase() + '\t' + v[1] + '\n')); } }
    emit(); return 0;
  }
  if (sub === 'revert') {
    const t = revParse(R, pos()[0]); if (!t) { err('fatal: bad revision \'' + pos()[0] + '\'\n'); return 128; }
    const c = R.objs[t], par = c.parents[0];
    const m = mergeTrees(c.tree, treeOf(R, headHash(R)), treeOf(R, par), 'parent of ' + short(t) + ' (' + c.msg.split('\n')[0] + ')');
    if (m.bad.length) { writeTree(sh, root, m.tree, workTree(sh, root)); R.conflicts = m.bad; R.merging = {theirs: null, msg: 'Revert "' + c.msg + '"'}; err('error: could not revert ' + short(t) + '... ' + c.msg + '\nhint: after resolving the conflicts, mark the corrected paths\nhint: with \'git add <paths>\' or \'git rm <paths>\'\n'); emit(); return 1; }
    const prev = treeOf(R, headHash(R));
    writeTree(sh, root, m.tree, prev); R.index = Object.assign({}, m.tree);
    const msg = 'Revert "' + c.msg.split('\n')[0] + '"\n\nThis reverts commit ' + t + '.';
    const u = gitUser(sh); const h = makeCommit(R, m.tree, [headHash(R)], msg, (u.name || sh.user) + ' <' + (u.email || sh.user + '@example.com') + '>');
    moveHead(R, h, 'revert: ' + msg.split('\n')[0]);
    out('[' + R.head + ' ' + short(h) + '] Revert "' + c.msg.split('\n')[0] + '"\n' + statText(diffStat(prev, m.tree), false)); emit(); return 0;
  }
  if (sub === 'stash') {
    const op = args[0] || 'push';
    if (op === 'list') { R.stash.forEach((s, i) => out('stash@{' + i + '}: ' + s.label + '\n')); return 0; }
    if (op === 'push' || op === 'save' || op.startsWith('-')) {
      const s = gitStatus(sh, root, R); if (!s.staged.length && !s.unstaged.length) { out('No local changes to save\n'); return 0; }
      const H = treeOf(R, headHash(R)), W = workTree(sh, root), keep = {};
      Object.keys(Object.assign({}, R.index, H)).forEach(q => { if (W[q] !== undefined) keep[q] = W[q]; });
      const label = 'WIP on ' + R.head + ': ' + short(headHash(R)) + ' ' + R.objs[headHash(R)].msg.split('\n')[0];
      R.stash.unshift({label, work: keep, index: Object.assign({}, R.index), base: headHash(R)});
      writeTree(sh, root, H, keep); Object.keys(H).forEach(q => { if (W[q] === undefined) {} }); R.index = Object.assign({}, H);
      out('Saved working directory and index state ' + label + '\n'); emit(); return 0;
    }
    if (op === 'pop' || op === 'apply') { const s = R.stash[0]; if (!s) { err('No stash entries found.\n'); return 1; } const W = workTree(sh, root); writeTree(sh, root, Object.assign({}, W, s.work), {}); if (op === 'pop') { R.stash.shift(); } const st = gitStatus(sh, root, R); out((R.head ? 'On branch ' + R.head + '\n' : '') + 'Changes not staged for commit:\n  (use "git add <file>..." to update what will be committed)\n  (use "git restore <file>..." to discard changes in working directory)\n' + st.unstaged.map(u => '\t' + (u[0] + ':').padEnd(12) + u[1] + '\n').join('') + '\nno changes added to commit (use "git add" and/or "git commit -a")\n' + (op === 'pop' ? 'Dropped refs/stash@{0} (' + ghash('stash' + JSON.stringify(s.work) + (s.msg || '')) + ')\n' : '')); emit(); return 0; }
    if (op === 'drop') { if (!R.stash.length) { err('No stash entries found.\n'); return 1; } R.stash.shift(); out('Dropped refs/stash@{0}\n'); return 0; }
    err('error: unknown subcommand: `' + op + "'\n"); return 1;
  }
  if (sub === 'tag') { const p = pos(); if (!p.length) { Object.keys(R.tags).sort().forEach(t => out(t + '\n')); return 0; } R.tags[p[0]] = p[1] ? revParse(R, p[1]) : headHash(R); emit(); return 0; }
  if (sub === 'remote' || sub === 'push' || sub === 'fetch' || sub === 'pull') return gitRemote(sh, x, R, root, sub, args, pos, out, err, emit);
  if (sub === 'rev-parse') { const p = pos(); if (fl('--show-toplevel')) { out(root + '\n'); return 0; } const h = revParse(R, p[0]); if (!h) { err(p[0] + '\nfatal: ambiguous argument\n'); return 128; } out((fl('--short') ? short(h) : h) + '\n'); return 0; }
  if (sub === 'blame') { const rel = relOf(pos()[0]); const H = headHash(R); if (!H || treeOf(R, H)[rel] === undefined) { err("fatal: no such path '" + pos()[0] + "' in HEAD\n"); return 128; } const lines = treeOf(R, H)[rel].replace(/\n$/, '').split('\n'); lines.forEach((l, i) => { let h = H; let c = h; while (R.objs[c] && R.objs[c].parents[0] && (treeOf(R, R.objs[c].parents[0])[rel] || '').split('\n').includes(l)) c = R.objs[c].parents[0]; const o = R.objs[c]; out(short(c) + ' (' + o.author.split(' <')[0].padEnd(6) + ' ' + new Date(o.t).toISOString().slice(0, 10) + ' ' + String(i + 1).padStart(2) + ') ' + l + '\n'); }); return 0; }
  err("git: '" + sub + "' is not a git command. See 'git --help'.\n（模拟器只认书里用到的命令）\n"); return 1;
};

function gitLog(sh, x, R, sub, args, out, err){
  const fl = f => args.includes(f);
  if (sub === 'reflog') { R.reflog.forEach((r, i) => { out(short(r.h), 'yl'); out(' HEAD@{' + i + '}: ' + r.why + '\n'); }); return 0; }
  const nameAt = h => { const n = []; if (headHash(R) === h) n.push(R.head ? 'HEAD -> ' + R.head : 'HEAD'); Object.keys(R.refs).forEach(b => { if (R.refs[b] === h && b !== R.head) n.push(b); }); Object.keys(R.rrefs).forEach(b => { if (R.rrefs[b] === h) n.push(b); }); Object.keys(R.tags).forEach(t => { if (R.tags[t] === h) n.push('tag: ' + t); }); return n.length ? ' (' + n.join(', ') + ')' : ''; };
  if (sub === 'show') {
    const h = revParse(R, args.filter(v => !v.startsWith('-'))[0] || 'HEAD'); if (!h) { err('fatal: bad revision\n'); return 128; }
    const c = R.objs[h]; out('commit ' + h + nameAt(h) + '\n', 'yl'); if (c.parents.length > 1) out('Merge: ' + c.parents.map(short).join(' ') + '\n'); out('Author: ' + c.author + '\nDate:   ' + gitDate(c.t) + '\n\n' + c.msg.split('\n').map(l => '    ' + l).join('\n') + '\n\n');
    if (c.parents.length < 2) { if (fl('--stat')) out(statText(diffStat(treeOf(R, c.parents[0]), c.tree), true)); else printDiff(out, treeOf(R, c.parents[0]), c.tree, null, true); }
    return 0;
  }
  if (!headHash(R)) { err("fatal: your current branch '" + R.head + "' does not have any commits yet\n"); return 128; }
  let starts = [headHash(R)];
  if (fl('--all')) starts = starts.concat(Object.values(R.refs), Object.values(R.rrefs), Object.values(R.tags));
  const revArg = args.filter(v => !v.startsWith('-') && !/^\d+$/.test(v))[0];
  if (revArg && revParse(R, revArg)) starts = [revParse(R, revArg)];
  let n = Infinity; const ni = args.findIndex(v => v === '-n'); if (ni >= 0) n = +args[ni + 1]; const nm = args.find(v => /^-\d+$/.test(v)); if (nm) n = +nm.slice(1);
  const set = new Set(); starts.forEach(s => ancestors(R.objs, s).forEach(h => set.add(h)));
  const list = [...set].map(h => R.objs[h]).sort((a, b) => b.t - a.t).slice(0, n);
  const oneline = fl('--oneline'), graph = fl('--graph');
  if (graph) {
    // --graph 隐含 --topo-order：孩子都印完才印父亲；第二个父亲那一支先印
    const ins = {}; list.forEach(c => ins[c.h] = 0); list.forEach(c => c.parents.forEach(p => { if (p in ins) ins[p]++; }));
    const stack = list.filter(c => !ins[c.h]).sort((a, b) => a.t - b.t), topo = [];
    while (stack.length) { const c = stack.pop(); topo.push(c); c.parents.forEach(p => { if (p in ins && --ins[p] === 0) stack.push(R.objs[p]); }); }
    list.length = 0; topo.forEach(c => list.push(c));
  }
  if (graph) { gitGraphText(R, list).forEach(([g, c]) => { if (c) { out(g); if (oneline) { out(short(c.h), 'yl'); out(nameAt(c.h) + ' ' + c.msg.split('\n')[0] + '\n'); } else { out('commit ' + c.h, 'yl'); out(nameAt(c.h) + '\n'); } } else out(g.replace(/\s+$/, '') + '\n'); }); return 0; }
  list.forEach((c, i) => {
    if (oneline) { out(short(c.h), 'yl'); out(nameAt(c.h) + ' ' + c.msg.split('\n')[0] + '\n'); return; }
    out('commit ' + c.h, 'yl'); out(nameAt(c.h) + '\n'); if (c.parents.length > 1) out('Merge: ' + c.parents.map(short).join(' ') + '\n'); out('Author: ' + c.author + '\nDate:   ' + gitDate(c.t) + '\n\n' + c.msg.split('\n').map(l => '    ' + l).join('\n') + '\n' + (i < list.length - 1 ? '\n' : ''));
  });
  return 0;
}
/* 文字版的分叉图：cols 是“每一列正在等哪个提交” */
function gitGraphText(R, list){
  const rows = []; let cols = [];
  const line = (n, f) => { const ch = []; for (let i = 0; i < n; i++) { ch[2 * i] = '|'; ch[2 * i + 1] = ' '; } f(ch); return ch.join('').replace(/\s+$/, '') + ' '; };
  list.forEach(c => {
    let k = cols.indexOf(c.h); if (k < 0) { cols.push(c.h); k = cols.length - 1; }
    for (let d = cols.length - 1; d > k; d--) if (cols[d] === c.h) { const n = cols.length; rows.push([line(n, ch => { for (let i = d; i < n; i++) { ch[2 * i] = ' '; ch[2 * i - 1] = '/'; } }), null]); cols.splice(d, 1); }
    rows.push([line(cols.length, ch => { ch[2 * k] = '*'; }) + (c.parents[1] && !cols.includes(c.parents[1]) ? '  ' : ''), c]);
    if (!c.parents.length) { cols.splice(k, 1); return; }
    cols[k] = c.parents[0];
    if (c.parents[1] && !cols.includes(c.parents[1])) { const n = cols.length; rows.push([line(n, ch => { ch[2 * k + 1] = '\\'; for (let i = k + 1; i < n; i++) { ch[2 * i] = ' '; ch[2 * i + 1] = '\\'; } }), null]); cols.splice(k + 1, 0, c.parents[1]); }
  });
  return rows;
}
function gitSwitch(sh, x, R, root, sub, args, pos, out, err, emit, relOf){
  const p = pos(['-c', '-b', '-C', '-B']);
  const dd = args.indexOf('--');
  if (sub === 'checkout' && (dd >= 0 || (p.length === 1 && !revParse(R, p[0]) && !R.refs[p[0]] && sh.node(sh.abs(p[0]))))) {
    const files = dd >= 0 ? args.slice(dd + 1) : p; const src = dd > 0 && !args[0].startsWith('-') && args[0] !== '--' ? treeOf(R, revParse(R, args[0])) : R.index;
    const tr = {}; files.forEach(t => { const rel = relOf(t); Object.keys(src).filter(q => q === rel || q.startsWith(rel + '/') || rel === '.').forEach(q => tr[q] = src[q]); }); writeTree(sh, root, tr, {}); out('Updated ' + Object.keys(tr).length + ' path' + (Object.keys(tr).length === 1 ? '' : 's') + ' from the index\n'); emit(); return 0;
  }
  let create = null; ['-c', '-b', '-C', '-B'].forEach(f => { const i = args.indexOf(f); if (i >= 0) create = args[i + 1]; });
  let target = create || p[0];
  if (target === '-') { const prev = R.reflog.find(r => /^checkout: moving from /.test(r.why)); target = prev ? prev.why.match(/moving from (\S+)/)[1] : null; if (!target) { err('fatal: invalid reference: @{-1}\n'); return 128; } }
  if (!target) { err('fatal: missing branch or commit argument\n'); return 128; }
  const from = R.head || short(R.detached);
  if (create) { if (R.refs[create]) { err("fatal: a branch named '" + create + "' already exists\n"); return 128; } if (!headHash(R)) { R.head = create; R.created.push(create); out("Switched to a new branch '" + create + "'\n"); emit(); return 0; } R.refs[create] = p[0] ? revParse(R, p[0]) : headHash(R); R.created.push(create); }
  let th = R.refs[target], detach = false;
  if (!th && R.rrefs['origin/' + target]) { R.refs[target] = R.rrefs['origin/' + target]; R.tracking[target] = 'origin/' + target; R.created.push(target); th = R.refs[target]; out("branch '" + target + "' set up to track 'origin/" + target + "'.\n"); }
  if (!th) { const h = revParse(R, target); if (h && (sub === 'checkout' || args.includes('--detach'))) { th = h; detach = true; } else if (h) { err('fatal: a branch is expected, got commit \'' + target + '\'\nhint: If you want to detach HEAD at the commit, try again with the --detach option.\n'); return 128; } else { err(sub === 'switch' ? "fatal: invalid reference: " + target + "\n" : "error: pathspec '" + target + "' did not match any file(s) known to git\n"); return 1; } }
  // 未提交的改动会不会被覆盖
  const H = treeOf(R, headHash(R)), T = treeOf(R, th), W = workTree(sh, root);
  const dirty = [...new Set(Object.keys(R.index).concat(Object.keys(H)))].filter(q => (W[q] !== R.index[q] || R.index[q] !== H[q]) && H[q] !== T[q]);
  const clob = Object.keys(W).filter(q => R.index[q] === undefined && T[q] !== undefined && T[q] !== W[q]);
  if (clob.length) { if (create) { delete R.refs[create]; R.created.pop(); } err('error: The following untracked working tree files would be overwritten by checkout:\n' + clob.map(q => '\t' + q + '\n').join('') + 'Please move or remove them before you switch branches.\nAborting\n'); return 1; }
  if (dirty.length) { if (create) { delete R.refs[create]; R.created.pop(); } err('error: Your local changes to the following files would be overwritten by checkout:\n' + dirty.map(q => '\t' + q + '\n').join('') + 'Please commit your changes or stash them before you switch branches.\nAborting\n'); return 1; }
  // 只替换两边不同的文件，你没提交的其他改动留着
  const nextW = {}; Object.keys(T).forEach(q => nextW[q] = (H[q] === T[q] && W[q] !== undefined) ? W[q] : T[q]);
  const prevTracked = {}; Object.keys(H).forEach(q => { if (T[q] === undefined) prevTracked[q] = 1; });
  writeTree(sh, root, nextW, prevTracked);
  const newIndex = Object.assign({}, T); Object.keys(R.index).forEach(q => { if (H[q] === T[q] && R.index[q] !== H[q]) newIndex[q] = R.index[q]; }); R.index = newIndex;
  if (detach) { R.head = null; R.detached = th; } else { R.head = target; R.detached = null; }
  R.reflog.unshift({h: th, why: 'checkout: moving from ' + from + ' to ' + target});
  if (detach) out("Note: switching to '" + target + "'.\n\nYou are in 'detached HEAD' state. You can look around, make experimental\nchanges and commit them, and you can discard any commits you make in this\nstate without impacting any branches by switching back to a branch.\n\nHEAD is now at " + short(th) + ' ' + R.objs[th].msg.split('\n')[0] + '\n');
  else out((create ? "Switched to a new branch '" : "Switched to branch '") + target + "'\n");
  emit(); return 0;
}
function gitMerge(sh, x, R, root, th, name, noff, out, err, emit, msgArg){
  const hh = headHash(R);
  if (hh === th || ancestors(R.objs, hh).has(th)) { out('Already up to date.\n'); return 0; }
  const s = gitStatus(sh, root, R); if (s.staged.length || s.unstaged.length) { err('error: Your local changes to the following files would be overwritten by merge:\n' + s.staged.concat(s.unstaged).map(u => '\t' + u[1] + '\n').join('') + 'Please commit your changes or stash them before you merge.\nAborting\n'); return 1; }
  const H = treeOf(R, hh), T = treeOf(R, th);
  if (ancestors(R.objs, th).has(hh) && !noff) {
    writeTree(sh, root, T, H); R.index = Object.assign({}, T); moveHead(R, th, 'merge ' + name + ': Fast-forward');
    out('Updating ' + short(hh) + '..' + short(th) + '\nFast-forward\n' + statText(diffStat(H, T), true)); emit(); return 0;
  }
  const base = mergeBase(R.objs, hh, th);
  const m = mergeTrees(treeOf(R, base), H, T, name);
  writeTree(sh, root, m.tree, H);
  const msg = msgArg || "Merge branch '" + name.replace(/^origin\//, '') + "'" + (/^origin\//.test(name) && R.remotes.origin ? ' of ' + R.remotes.origin.replace(/\.git$/, '') : '');
  m.tree && Object.keys(m.tree).forEach(q => { if (!m.bad.includes(q)) R.index[q] = m.tree[q]; }); Object.keys(R.index).forEach(q => { if (m.tree[q] === undefined) delete R.index[q]; });
  Object.keys(H).forEach(q => { if (m.tree[q] !== undefined && !(q in T) && !m.bad.includes(q)) R.index[q] = m.tree[q]; });
  const TB = treeOf(R, base); [...new Set(Object.keys(H).concat(Object.keys(T)))].filter(q => H[q] !== T[q] && H[q] !== undefined && T[q] !== undefined && H[q] !== TB[q] && T[q] !== TB[q]).forEach(q => { if (!m.bad.includes(q)) out('Auto-merging ' + q + '\n'); });
  if (m.bad.length) { R.merging = {theirs: th, msg, had: m.bad.slice()}; R.conflicts = m.bad; m.bad.forEach(q => out('Auto-merging ' + q + '\nCONFLICT (content): Merge conflict in ' + q + '\n')); out('Automatic merge failed; fix conflicts and then commit the result.\n'); emit(); return 1; }
  const u = gitUser(sh); const h = makeCommit(R, m.tree, [hh, th], msg, (u.name || sh.user) + ' <' + (u.email || sh.user + '@example.com') + '>');
  R.index = Object.assign({}, m.tree); moveHead(R, h, 'merge ' + name + ": Merge made by the 'ort' strategy.");
  out("Merge made by the 'ort' strategy.\n" + statText(diffStat(H, m.tree), true)); emit(); return 0;
}
/* ---- 远程和 GitHub ---- */
function ghKey(url){ const m = String(url || '').match(/github\.com[:/]([^/]+)\/([^/]+?)(\.git)?\/?$/); return m ? m[1] + '/' + m[2] : null; }
function ghRepo(w, url){ const k = ghKey(url); return k ? w.gh.repos[k] || null : null; }
function copyObjs(from, to){ Object.keys(from).forEach(h => { if (!to[h]) to[h] = from[h]; }); }
function gitRemote(sh, x, R, root, sub, args, pos, out, err, emit){
  const w = sh.w, p = pos(), fl = f => args.includes(f);
  if (sub === 'remote') {
    if (!p.length || fl('-v')) { Object.keys(R.remotes).forEach(r => { out(r + '\t' + R.remotes[r] + ' (fetch)\n' + (fl('-v') ? r + '\t' + R.remotes[r] + ' (push)\n' : '')); }); if (!fl('-v')) {} return 0; }
    if (p[0] === 'add') { if (R.remotes[p[1]]) { err('error: remote ' + p[1] + ' already exists.\n'); return 3; } R.remotes[p[1]] = p[2]; return 0; }
    if (p[0] === 'remove' || p[0] === 'rm') { delete R.remotes[p[1]]; Object.keys(R.rrefs).forEach(k => { if (k.startsWith(p[1] + '/')) delete R.rrefs[k]; }); emit(); return 0; }
    if (p[0] === 'set-url') { R.remotes[p[1]] = p[2]; return 0; }
    return 0;
  }
  const rname = p[0] && R.remotes[p[0]] ? p[0] : 'origin';
  const url = R.remotes[rname];
  if (!url) { err("fatal: '" + (p[0] || 'origin') + "' does not appear to be a git repository\nfatal: Could not read from remote repository.\n\nPlease make sure you have the correct access rights\nand the repository exists.\n"); return 128; }
  const gr = ghRepo(w, url);
  const fail404 = () => { err('remote: Repository not found.\nfatal: repository \'' + url.replace(/\.git$/, '') + '/\' not found\n'); return 128; };
  if (!gr) return fail404();
  const needAuth = () => { if (w.gh.authed) return true; if (/^git@/.test(url) && w.gh.sshKey) return true; if (/^git@/.test(url)) { err('git@github.com: Permission denied (publickey).\nfatal: Could not read from remote repository.\n\nPlease make sure you have the correct access rights\nand the repository exists.\n'); return false; } err("Username for 'https://github.com': " + sh.user + "\nPassword for 'https://" + sh.user + "@github.com': \nremote: Support for password authentication was removed on August 13, 2021.\nremote: Please see https://docs.github.com/get-started/getting-started-with-git/about-remote-repositories#cloning-with-https-urls for information on currently recommended modes of authentication.\nfatal: Authentication failed for '" + url.replace(/\.git$/, '') + "/'\n"); return false; };
  const fetchAll = () => { copyObjs(gr.objs, R.objs); const lines = []; Object.keys(gr.refs).forEach(b => { const k = rname + '/' + b, old = R.rrefs[k]; if (old !== gr.refs[b]) lines.push(old ? '   ' + short(old) + '..' + short(gr.refs[b]) + '  ' + b.padEnd(10) + ' -> ' + k : ' * [new branch]      ' + b.padEnd(10) + ' -> ' + k); R.rrefs[k] = gr.refs[b]; }); if (lines.length) out('From ' + url.replace(/\.git$/, '') + '\n' + lines.join('\n') + '\n'); return lines.length; };
  if (sub === 'fetch') { fetchAll(); emit(); return 0; }
  if (sub === 'pull') {
    fetchAll();
    const b = R.head, th = R.rrefs[rname + '/' + b]; if (!th) { err('There is no tracking information for the current branch.\n'); return 1; }
    const hh = headHash(R);
    const ff = !hh || ancestors(R.objs, th).has(hh);
    if (!ff && !ancestors(R.objs, hh).has(th) && !fl('--no-rebase') && !fl('--rebase') && w.gitcfg['pull.rebase'] === undefined) { err("hint: You have divergent branches and need to specify how to reconcile them.\nhint: You can do so by running one of the following commands sometime before\nhint: your next pull:\nhint:\nhint:   git config pull.rebase false  # merge\nhint:   git config pull.rebase true   # rebase\nhint:   git config pull.ff only       # fast-forward only\nhint:\nhint: You can replace \"git config\" with \"git config --global\" to set a default\nhint: preference for all repositories. You can also pass --rebase, --no-rebase,\nhint: or --ff-only on the command line to override the configured default per\nhint: invocation.\nfatal: Need to specify how to reconcile divergent branches.\n"); emit(); return 128; }
    if (!hh) { const T = treeOf(R, th); writeTree(sh, root, T, {}); R.index = Object.assign({}, T); moveHead(R, th, 'pull'); emit(); return 0; }
    return gitMerge(sh, x, R, root, th, rname + '/' + b, false, out, err, emit);
  }
  // push
  if (!needAuth()) return 128;
  const b = p[1] || R.head; const lh = R.refs[b];
  if (!lh) { err("error: src refspec " + b + " does not match any\nerror: failed to push some refs to '" + url + "'\n"); return 1; }
  const rh = gr.refs[b], force = fl('--force') || fl('-f') || fl('--force-with-lease');
  const host = 'To ' + url + '\n';
  if (rh === lh) { out('Everything up-to-date\n'); return 0; }
  if (rh && !ancestors(R.objs, lh).has(rh) && !force) { err(host + ' ! [rejected]        ' + b + ' -> ' + b + ' (' + (R.objs[rh] ? 'non-fast-forward' : 'fetch first') + ')\nerror: failed to push some refs to \'' + url + '\'\nhint: Updates were rejected because the remote contains work that you do\nhint: not have locally. This is usually caused by another repository pushing\nhint: to the same ref. You may want to first integrate the remote changes\nhint: (e.g., \'git pull ...\') before pushing again.\nhint: See the \'Note about fast-forwards\' in \'git push --help\' for details.\n'); return 1; }
  copyObjs(R.objs, gr.objs); gr.refs[b] = lh; R.rrefs[rname + '/' + b] = lh;
  out(host + (rh ? (force && !ancestors(R.objs, lh).has(rh) ? ' + ' + short(rh) + '...' + short(lh) + ' ' + b + ' -> ' + b + ' (forced update)' : '   ' + short(rh) + '..' + short(lh) + '  ' + b + ' -> ' + b) : ' * [new branch]      ' + b + ' -> ' + b) + '\n');
  if (fl('-u') || fl('--set-upstream')) { R.tracking[b] = rname + '/' + b; out("branch '" + b + "' set up to track '" + rname + '/' + b + "'.\n"); }
  if (!rh && b !== 'main') out("remote: \nremote: Create a pull request for '" + b + "' on GitHub by visiting:\nremote:      https://github.com/" + ghKey(url) + '/pull/new/' + b + '\nremote: \n');
  w.emit('gh', {repo: ghKey(url)}); emit(); return 0;
}
function gitClone(sh, x, p){
  const url = p[0]; if (!url) { x.err('fatal: You must specify a repository to clone.\n'); return 128; }
  gitWorld(sh.w); const gr = ghRepo(sh.w, url);
  const name = p[1] || P.base(url.replace(/\.git$/, '').replace(/:/, '/'));
  x.out("Cloning into '" + name + "'...\n");
  if (!gr) { x.err('remote: Repository not found.\nfatal: repository \'' + url + '\' not found\n'); return 128; }
  const dir = sh.abs(name); if (sh.node(dir)) { x.err("fatal: destination path '" + name + "' already exists and is not an empty directory.\n"); return 128; }
  C.mkdir([name], x);
  const R = newRepo(); copyObjs(gr.objs, R.objs); R.remotes.origin = url;
  Object.keys(gr.refs).forEach(b => R.rrefs['origin/' + b] = gr.refs[b]);
  const def = gr.refs.main ? 'main' : Object.keys(gr.refs)[0];
  const d = sh.node(dir); const g = dnode({HEAD: fnode('ref: refs/heads/' + def + '\n'), objects: dnode({}), refs: dnode({})}); g._repo = R; d.c['.git'] = g;
  if (def) { R.refs[def] = gr.refs[def]; R.head = def; R.tracking[def] = 'origin/' + def; R.created = [def]; const T = treeOf(R, R.refs[def]); writeTree(sh, dir, T, {}); R.index = Object.assign({}, T); R.reflog.unshift({h: R.refs[def], why: 'clone: from ' + url}); const n = Object.keys(R.objs).length; x.out('remote: Enumerating objects: ' + (n * 3) + ', done.\nReceiving objects: 100% (' + (n * 3) + '/' + (n * 3) + '), done.\n'); }
  else x.out('warning: You appear to have cloned an empty repository.\n');
  sh.w.emit('git', {sh, root: dir, repo: R}); return 0;
}
/* GitHub 那边的人直接往远程仓库提交（用来演示“别人也在改”） */
function ghCommit(w, key, files, msg, author, branch){
  const gr = w.gh.repos[key]; branch = branch || 'main';
  const base = gr.refs[branch] ? gr.objs[gr.refs[branch]].tree : {};
  const tree = Object.assign({}, base, files); Object.keys(files).forEach(k => { if (files[k] === null) delete tree[k]; });
  const fake = {objs: gr.objs, n: (gr.n = (gr.n || 100) + 1)};
  const h = makeCommit(fake, tree, gr.refs[branch] ? [gr.refs[branch]] : [], msg, author);
  gr.refs[branch] = h; w.emit('gh', {repo: key}); return h;
}
function ghCreate(w, key, opts){ gitWorld(w); if (w.gh.repos[key]) return false; w.gh.repos[key] = {objs: {}, refs: {}, prs: [], issues: [], public: !(opts && opts.private), n: 100}; w.emit('gh', {repo: key}); return true; }

/* ---- 提交图：SVG ---- */
function gitGraph(svg, sh, opt){
  opt = opt || {};
  function draw(){
    const fr = opt.root ? {root: opt.root, repo: (sh.node(opt.root + '/.git') || {})._repo} : findRepo(sh, sh.cwd);
    const R = fr && fr.repo;
    if (!R) { svg.setAttribute('viewBox', '0 0 600 70'); svg.innerHTML = txt(300, 40, opt.empty || '（这里还不是一个 git 仓库：先 git init）', {c: 'var(--ink-3)', s: 13}); return; }
    const starts = [headHash(R)].concat(Object.values(R.refs), Object.values(R.rrefs), Object.values(R.tags)).filter(Boolean);
    const set = new Set(); starts.forEach(s => ancestors(R.objs, s).forEach(h => set.add(h)));
    const list = [...set].map(h => R.objs[h]).sort((a, b) => a.t - b.t);
    if (!list.length) { svg.setAttribute('viewBox', '0 0 600 70'); svg.innerHTML = txt(300, 40, '（还没有提交。HEAD 指向 ' + (R.head || '?') + '，它还是空的）', {c: 'var(--ink-3)', s: 13}); return; }
    const lane = {}, laneName = [];
    const order = (R.head ? [R.head] : []).concat(['main'], R.created, Object.keys(R.refs), Object.keys(R.rrefs).map(k => k)).filter((v, i, a) => a.indexOf(v) === i);
    const tipOf = n => R.refs[n] || R.rrefs[n];
    // main 永远在第一条
    const ord2 = ['main'].concat(order.filter(n => n !== 'main'));
    ord2.forEach(nm => { let h = tipOf(nm); if (!h) return; let used = false; while (h && R.objs[h] && lane[h] === undefined) { if (!used) { laneName.push(nm); used = true; } lane[h] = laneName.length - 1; h = R.objs[h].parents[0]; } });
    if (R.detached && lane[R.detached] === undefined) { let h = R.detached; laneName.push('HEAD'); while (h && lane[h] === undefined) { lane[h] = laneName.length - 1; h = R.objs[h].parents[0]; } }
    list.slice().reverse().forEach(c => { if (lane[c.h] !== undefined) return; laneName.push(''); const L2 = laneName.length - 1; let h = c.h; while (h && R.objs[h] && lane[h] === undefined) { lane[h] = L2; h = R.objs[h].parents[0]; } });
    const step = 58, L = 60, top = 26, lh = 46;
    let W = Math.max(600, L + list.length * step + 80); const H = top + Math.max(1, laneName.length) * lh + 34;
    const X = {}, Y = {}; list.forEach((c, i) => { X[c.h] = L + i * step; Y[c.h] = top + 18 + lane[c.h] * lh; });
    const COL = ['var(--main)', 'var(--ter)', 'var(--blue)', 'var(--amber)', '#8a5bb0', '#4c8f8f'];
    let s = '';
    laneName.forEach((n, i) => { s += '<text x="6" y="' + (top + 22 + i * lh) + '" font-size="11.5" fill="' + COL[i % 6] + '" font-family="JetBrains Mono,monospace">' + esc(n.length > 8 ? n.slice(0, 8) + '…' : n) + '</text>'; });
    list.forEach(c => c.parents.forEach((p, k) => { if (X[p] === undefined) return; const x1 = X[p], y1 = Y[p], x2 = X[c.h], y2 = Y[c.h]; const col = COL[lane[k ? p : c.h] % 6]; s += y1 === y2 ? '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + col + '" stroke-width="3"/>' : '<path d="M' + x1 + ' ' + y1 + ' C' + (x1 + step * .6) + ' ' + y1 + ' ' + (x2 - step * .6) + ' ' + y2 + ' ' + x2 + ' ' + y2 + '" fill="none" stroke="' + COL[lane[c.parents.length > 1 && k ? p : c.h] % 6] + '" stroke-width="3"/>'; }));
    const hh = headHash(R);
    list.forEach(c => {
      const x = X[c.h], y = Y[c.h], col = COL[lane[c.h] % 6];
      s += '<g class="gc" data-h="' + c.h + '" style="cursor:pointer"><title>' + esc(short(c.h) + ' ' + c.msg.split('\n')[0] + '\n' + c.author + '\n' + gitDate(c.t)) + '</title><circle cx="' + x + '" cy="' + y + '" r="' + (c.parents.length > 1 ? 9 : 8) + '" fill="' + (c.h === hh ? col : 'var(--card)') + '" stroke="' + col + '" stroke-width="3"/>';
      s += '<text x="' + x + '" y="' + (y + 24) + '" font-size="10.5" text-anchor="middle" fill="var(--ink-3)" font-family="JetBrains Mono,monospace">' + short(c.h).slice(0, 5) + '</text></g>';
    });
    // 标签：分支、远程分支、标签、HEAD
    const labs = {};
    const addLab = (h, t, kind) => { if (!h || X[h] === undefined) return; (labs[h] = labs[h] || []).push([t, kind]); };
    Object.keys(R.refs).forEach(b => addLab(R.refs[b], b, b === R.head ? 'head' : 'br'));
    Object.keys(R.rrefs).forEach(b => addLab(R.rrefs[b], b, 'rr'));
    Object.keys(R.tags).forEach(t => addLab(R.tags[t], '🏷 ' + t, 'tag'));
    if (!R.head) addLab(R.detached, 'HEAD（分离）', 'head');
    Object.keys(labs).forEach(h => {
      let yy = Y[h] - 16;
      labs[h].forEach(([t, k]) => {
        const cw = [...t].reduce((a, ch) => a + (ch.charCodeAt(0) > 0x2e80 ? 11 : 6.6), 0); const w2 = Math.max(30, cw + (k === 'head' ? 36 : 12)); W = Math.max(W, X[h] + w2 / 2 + 8);
        const fill = k === 'head' ? 'var(--main)' : k === 'rr' ? 'var(--paper-2)' : k === 'tag' ? 'var(--hl)' : 'var(--paper)';
        s += '<g><rect x="' + (X[h] - w2 / 2) + '" y="' + (yy - 13) + '" width="' + w2 + '" height="16" rx="8" fill="' + fill + '" stroke="' + (k === 'rr' ? 'var(--ink-3)' : 'var(--main)') + '" stroke-dasharray="' + (k === 'rr' ? '3 2' : '') + '"/><text x="' + X[h] + '" y="' + (yy - 1) + '" font-size="10.5" text-anchor="middle" fill="' + (k === 'head' ? 'var(--paper)' : 'var(--ink)') + '" font-family="JetBrains Mono,monospace">' + (k === 'head' ? 'HEAD→' : '') + esc(t) + '</text></g>';
        yy -= 18;
      });
    });
    const minY = Math.min(0, ...Object.keys(labs).map(h => Y[h] - 18 * labs[h].length - 16));
    svg.setAttribute('viewBox', '0 ' + minY + ' ' + W + ' ' + (H - minY));
    svg.style.minWidth = Math.min(W, 900) + 'px';
    svg.innerHTML = s;
    if (opt.onDraw) opt.onDraw(R, list);
  }
  sh.w.on((k) => { if (k === 'git' || k === 'cd' || k === 'host') draw(); });
  draw();
  return {draw};
}
