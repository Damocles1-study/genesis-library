/* ===================== 主线 carpath 在网页终端里 =====================
   cpWorld(opt) 造一个已经走到某一步的世界：~/projects/carpath 里放着第一版代码。
   python3 -m carpath / python3 -m unittest 按文件内容挑出真实运行过的结果（CP_RUN）。
   curl -fLO 和 tar -xzf 只认书里的几个压缩包。 */
const CP_URL = 'https://damocles1-study.github.io/genesis-library/enter/main/';
const CP_TODO = '# 要做的事\n- [ ] 加 A* 找路\n- [ ] 写测试\n- [ ] 放到 GitHub\n';
const CP_CI = 'name: test\non: [push, pull_request]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v5\n      - uses: actions/setup-python@v6\n        with:\n          python-version: "3.12"\n      - run: python -m unittest -v\n';
const CP_TARS = {'carpath-v1.tar.gz': CP_V1, 'carpath-v2.tar.gz': CP_V2};
function cpPut(sh, dir, files, skip){
  Object.keys(files).forEach(rel => {
    if (skip && skip.includes(rel)) return;
    const parts = rel.split('/'); let d = sh.node(dir);
    for (let i = 0; i < parts.length - 1; i++) { if (!d.c[parts[i]]) d.c[parts[i]] = dnode({}, {owner: sh.user}); d = d.c[parts[i]]; }
    const name = parts[parts.length - 1], f = d.c[name];
    if (f && f.t === 'f') f.s = files[rel]; else d.c[name] = fnode(files[rel], {owner: sh.user, mt: FDATE[5]});
  });
  sh.w.emit('fs', {sh, path: dir, op: 'write'});
}
function cpWorld(opt){
  opt = opt || {};
  const w = makeWorld(); gitWorld(w);
  const sh = new Shell(w);
  const home = sh.home;
  sh.node(home).c.projects = dnode({}, {owner: 'you'});
  const proj = home + '/projects';
  ['carpath-v1.tar.gz'].concat(opt.v2tar ? ['carpath-v2.tar.gz'] : []).forEach(n => sh.node(proj).c[n] = fnode('\u001f\u008b（压缩包）', {owner: 'you', mt: FDATE[4]}));
  if (opt.project !== false) {
    sh.node(proj).c.carpath = dnode({}, {owner: 'you'});
    const root = proj + '/carpath';
    cpPut(sh, root, CP_V1);
    sh.node(root).c.bin = dnode({carpath: fnode('#!/bin/zsh\n# carpath：在任何文件夹里都能用\nPYTHONPATH="$HOME/projects/carpath" exec python3 -m carpath "$@"\n', {mode: 'rwxr-xr-x', owner: 'you'})}, {owner: 'you'});
    sh.node(root + '/carpath').c.__pycache__ = dnode({'plan.cpython-39.pyc': fnode('\u0000（编译好的字节码）', {owner: 'you'}), 'gridmap.cpython-39.pyc': fnode('\u0000（编译好的字节码）', {owner: 'you'})}, {owner: 'you'});
    if (opt.todo) sh.node(root).c['TODO.md'] = fnode(CP_TODO, {owner: 'you'});
    sh.env.PATH = '$HOME/projects/carpath/bin:'.replace('$HOME', home) + sh.env.PATH;
  }
  if (opt.cfg !== false) Object.assign(w.gitcfg, {'user.name': 'You', 'user.email': 'you@example.com', 'init.defaultBranch': 'main'});
  if (opt.git) {
    const root = proj + '/carpath';
    sh.cwd = root;
    const q = {sh, tty: false, out: () => {}, err: e => console.warn(e)};
    const G = (...a) => SH.cmds.git(a, q);
    sh.node(root).c['TODO.md'] = fnode(CP_TODO, {owner: 'you'});
    G('init');
    sh.node(root).c['.gitignore'] = fnode('__pycache__/\n.DS_Store\n', {owner: 'you'});
    G('add', '.'); G('commit', '-m', '小车找路：第一版，广度优先');
    if (opt.git >= 2) { const r = sh.node(root + '/README.md'); r.s = r.s.replace('小车在方格地图上找路。', '小车在方格地图上找路。我的第一个 git 项目。'); G('commit', '-am', 'README：说一句这是谁的项目'); }
    if (opt.git >= 3) { const g = sh.node(root + '/grid.txt'); const old = g.s; g.s += '临时：这一行不该提交\n'; G('commit', '-am', '试试改地图'); G('revert', '--no-edit', 'HEAD'); }
    if (opt.git >= 4) { G('switch', '-c', 'astar'); cpPut(sh, root, CP_V2, ['README.md']); G('add', '.'); G('commit', '-m', '加 A* 和测试'); G('switch', 'main'); G('merge', 'astar'); G('branch', '-d', 'astar'); }
    if (opt.gh) { w.gh.authed = true; ghCreate(w, 'you/carpath', {private: true}); const R = sh.node(root + '/.git')._repo; R.remotes.origin = 'https://github.com/you/carpath.git'; G('push', '-u', 'origin', 'main'); sh.node('/opt/homebrew/bin').c.gh = fnode('', {mode: 'rwxr-xr-x'}); }
    if (opt.git >= 5 && opt.gh) {
      SH.cmds.gh(['issue', 'create', '--title', '每次推送自动跑测试', '--body', '用 GitHub Actions 跑 python -m unittest'], q);
      G('switch', '-c', 'ci'); cpPut(sh, root, {'.github/workflows/test.yml': CP_CI}); G('add', '.'); G('commit', '-m', '加 CI：每次推送都跑测试'); G('push', '-u', 'origin', 'ci');
      SH.cmds.gh(['pr', 'create', '--title', '加 CI：每次推送都跑测试', '--body', 'Closes #1'], q);
      SH.cmds.gh(['pr', 'merge', '2', '--merge', '--delete-branch'], q);
    }
  }
  sh.cwd = opt.cwd || (opt.project === false ? proj : proj + '/carpath');
  return {w, sh};
}
/* python3：只认主线的两种跑法 */
const _py0 = SH.cmds.python3;
SH.cmds.python3 = SH.cmds.python = function(a, x){
  const sh = x.sh;
  const mod = a[0] === '-m' ? a[1] : null;
  const has = p => sh.node(sh.abs(p));
  const show = r => { if (r.out) x.out(r.out); if (r.err) x.err(r.err); return r.code; };
  if (mod === 'carpath' && has('carpath/plan.py')) {
    if (!has('carpath/__main__.py')) { x.err(sh.env.SHELL ? '/usr/bin/python3: No module named carpath.__main__; \'carpath\' is a package and cannot be directly executed\n' : ''); return 1; }
    const map = a.slice(3).find(v => !v.startsWith('-') && !/^(bfs|astar)$/.test(v)) || a[3];
    if (a[2] !== 'plan') { x.err('usage: carpath [-h] {plan} ...\ncarpath: error: argument cmd: invalid choice: \'' + (a[2] || '') + '\' (choose from \'plan\')\n'); return 2; }
    const g = has(map || '');
    if (!g) return show(Object.assign({}, CP_RUN.nomap, {err: CP_RUN.nomap.err.replace('gird.txt', map || '')}));
    const rows = g.s.split('\n').filter(l => l.trim()).map(l => l.trim().split(/\s+/).length);
    if (rows.some(n => n !== rows[0])) return show(CP_RUN.badgrid);
    const plan = has('carpath/plan.py').s, algo = a.includes('--algo') ? a[a.indexOf('--algo') + 1] : null;
    const v2 = /def astar/.test(plan);
    if (algo === 'astar' && !v2) { x.err('usage: carpath plan [-h] [--algo {bfs}] map\ncarpath plan: error: argument --algo: invalid choice: \'astar\' (choose from \'bfs\')\n'); return 2; }
    if (g.s !== CP_V1['grid.txt']) x.out('（模拟器只存了原版地图的运行结果；你改过地图，真终端里的路会不一样）\n', 'dm');
    return show(v2 && algo !== 'bfs' ? CP_RUN.astar : v2 ? CP_RUN.bfs2 : CP_RUN.bfs);
  }
  if (mod === 'unittest') {
    const t = has('tests');
    if (!t || !Object.keys(t.c).some(n => /^test_.*\.py$/.test(n))) { x.err('\n----------------------------------------------------------------------\nRan 0 tests in 0.000s\n\nNO TESTS RAN\n'); return 5; }
    const bad = [];
    const walk = (n, p) => Object.keys(n.c).forEach(k => { const c = n.c[k]; if (k === '.git') return; if (c.t === 'd') walk(c, p + k + '/'); else if (/\.py$/.test(k) && /# BUG/.test(c.s)) bad.push(p + k); });
    walk(sh.node(sh.cwd), '');
    if (bad.length) { x.err('..F.\n======================================================================\nFAIL: test_bfs_finds_shortest (tests.test_plan.PlanTest)\n----------------------------------------------------------------------\nTraceback (most recent call last):\n  File "/Users/you/projects/carpath/tests/test_plan.py", line 17, in test_bfs_finds_shortest\n    self.assertEqual(len(path) - 1, 6)\nAssertionError: 8 != 6\n\n----------------------------------------------------------------------\nRan 4 tests in 0.001s\n\nFAILED (failures=1)\n'); return 1; }
    return show(CP_RUN.test);
  }
  return _py0(a, x);
};
SH.cmds.curl = function(a, x){
  const url = a.find(v => /^https?:/.test(v));
  if (!url) { x.err('curl: try \'curl --help\' or \'curl --manual\' for more information\n'); return 2; }
  const name = url.split('/').pop();
  if (url.startsWith(CP_URL) && CP_TARS[name]) {
    if (a.some(v => /^-[a-zA-Z]*O/.test(v))) { x.sh.writeFile(name, '\u001f\u008b（压缩包）', false, (s, c) => x.err(s)); x.err('  % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current\n                                 Dload  Upload   Total   Spent    Left  Speed\n100  ' + (name.includes('v1') ? '2304' : '3398') + '  100  ' + (name.includes('v1') ? '2304' : '3398') + '    0     0  21540      0 --:--:-- --:--:-- --:--:-- 21730\n'); return 0; }
    x.out('（压缩包是二进制，直接印在屏幕上是一堆乱码。加 -O 存成文件）\n', 'dm'); return 0;
  }
  if (/127\.0\.0\.1|localhost/.test(url)) { x.err('curl: (7) Failed to connect to ' + url.replace(/^https?:\/\//, '').split('/')[0] + ' after 0 ms: Couldn\'t connect to server\n'); return 7; }
  x.out('（模拟器不能真的上网。真终端里 curl ' + url + ' 会把网页内容印出来）\n', 'dm'); return 0;
};
SH.cmds.tar = function(a, x){
  const sh = x.sh, f = a.find(v => /\.tar\.gz$|\.tgz$/.test(v));
  const ex = []; a.forEach((v, i) => { if (v === '--exclude') ex.push(a[i + 1]); else if (v.startsWith('--exclude=')) ex.push(v.slice(10)); });
  const fl = a.find(v => /^-?[xtczvf]+$/.test(v)) || '';
  if (!f) { x.err('tar: Must specify one of -c, -r, -t, -u, -x\n'); return 1; }
  const n = sh.node(sh.abs(f)); if (!n) { x.err('tar: Error opening archive: Failed to open \'' + f + '\'\n'); return 1; }
  const files = CP_TARS[P.base(f)]; if (!files) { x.err('（模拟器只认书里的 carpath 压缩包）\n'); return 1; }
  const list = Object.keys(files).map(r => 'carpath/' + r).filter(r => !ex.includes(r));
  if (fl.includes('t')) { list.forEach(r => x.out(r + '\n')); return 0; }
  if (!fl.includes('x')) { x.err('tar: Must specify one of -c, -r, -t, -u, -x\n'); return 1; }
  const root = P.join(sh.cwd, 'carpath'); if (!sh.node(root)) sh.node(sh.cwd).c.carpath = dnode({}, {owner: sh.user});
  cpPut(sh, root, files, Object.keys(files).filter(r => ex.includes('carpath/' + r)));
  if (fl.includes('v')) list.forEach(r => x.err('x ' + r + '\n'));
  return 0;
};
SH.cmds.code = (a, x) => { x.out('（模拟器：真 Mac 上这会用 VS Code 打开 ' + (a[0] || '.') + '。前提是装了 VS Code，并在它的命令面板里运行过 “Shell Command: Install \'code\' command in PATH”）\n', 'dm'); return 0; };
