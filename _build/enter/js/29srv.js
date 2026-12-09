/* ===================== 第三部：服务、日志、防火墙、软件包、Python、容器、tmux =====================
   都是照 Ubuntu 24.04（systemd 255、ufw 0.36、Python 3.12）写的示意。 */
if (SH.builtin) { SH.builtin.add('deactivate'); }

/* ---------- 进程：前台、后台、tmux 里 ---------- */
function lProc(sh, o){
  const h = sh.h; h.nextPid = (h.nextPid || 1200) + 11;
  const p = Object.assign({pid: h.nextPid, sh, alive: true, logs: [], user: sh.root_ ? 'root' : sh.user}, o);
  (h.procs = h.procs || []).push(p);
  return p;
}
/* 程序往外写一行：前台和终端上的后台 → 插进终端；文件 → 追加；tmux 没人看 → 存着 */
function lProcLog(p, text){
  if (!p.alive) return;
  p.logs.push(text);
  if (p.file) { const n = p.sh.node(p.file); if (n) n.s += text + '\n'; return; }
  if (p.kind === 'tmux') { const s = p.sh.h.tmux[p.tmux]; if (s && s.attached && s.attached.alive) p.sh.w.emit('tlog', {sh: s.attached, text}); return; }
  if (p.sh.alive === false) { p.alive = false; if (p.job) p.job.dead = true; return; }
  p.sh.w.emit('tlog', {sh: p.sh, text});
}
/* 让终端停在“前台程序在跑”的状态，直到 Ctrl-C */
function lBlock(sh, p, onStop){
  sh.fgProc = p;
  const hold = () => { sh.pending = {fn: (line, out) => {
    if (/^\^B ?d$|^C-b d$/.test(line.trim()) && sh.tmuxIn) { const s = sh.h.tmux[sh.tmuxIn]; out('[detached (from session ' + sh.tmuxIn + ')]\n'); if (s) s.attached = null; sh.tmuxIn = null; sh.fgProc = null; sh.onInt = null; return; }
    if (line.trim()) out('（' + (p.label || '前台程序') + '还在跑，终端被它占着：你敲的字它不理。按 Ctrl-C 停掉它' + (sh.tmuxIn ? '，或者按 Ctrl-b 再按 d 离开 tmux 让它接着跑' : '') + '）\n', 'dm');
    hold(); }}; };
  hold();
  sh.onInt = out => { p.alive = false; sh.fgProc = null; if (onStop) onStop(out); };
}

/* ---------- carpath 的网页服务 ---------- */
function cpServeHandle(l, method, path){
  if (method === 'HEAD') return {code: 501, body: '', ctype: 'text/html;charset=utf-8', reason: 'Unsupported method (\'HEAD\')'};
  const u = path.split('?')[0];
  if (u === '/') return {code: 200, ctype: 'text/html; charset=utf-8', body: '<!doctype html><meta charset="utf-8"><title>小车找路</title>\n<style>body{font:15px sans-serif;background:#ece3cf;color:#1d1a16;margin:24px}…</style>\n<h1>小车找路</h1>…（后面是画图的脚本）\n', page: true};
  if (u === '/api/plan') { const algo = (path.match(/algo=(\w+)/) || [])[1] || 'astar'; if (!/^(astar|bfs)$/.test(algo)) return {code: 400, ctype: 'application/json', body: '{"error": "unknown algo"}'}; const seen = algo === 'bfs' ? 97 : 84; return {code: 200, ctype: 'application/json', body: '{"w": 16, "h": 10, "rows": [["S", ".", ".", ".", "#", …]], "path": [[0, 0], [0, 1], [0, 2], [0, 3], [1, 3], …], "seen": ' + seen + ', "track": [], "report": {}}\n'}; }
  if (u === '/health') return {code: 200, ctype: 'text/plain', body: 'ok\n'};
  return {code: 404, ctype: 'text/plain', body: 'not found\n'};
}
function cpLogLine(w, method, path, code, from){ const d = new Date(lnow(w)); const M = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '); return (from || '127.0.0.1') + ' - - [' + pad(d.getUTCDate(), 2) + '/' + M[d.getUTCMonth()] + '/' + d.getUTCFullYear() + ' ' + pad(d.getUTCHours(), 2) + ':' + pad(d.getUTCMinutes(), 2) + ':' + pad(d.getUTCSeconds(), 2) + '] "' + method + ' ' + path + ' HTTP/1.1" ' + code + ' -'; }
/* 把一次请求记到对应的日志里 */
function lRequestLog(r, method, path, code, from){
  const l = r.l, w = r.h.w, line = cpLogLine(w, method, path, code, from);
  if (l.procObj) lProcLog(l.procObj, line);
  else if (l.unit) jlog(r.h, l.unit, 'python3[' + l.pid + ']', line);
  else if (l.docker) l.docker.logs.push(line);
}
/* 网页请求：返回 {err} 或 {code, body, ...} */
function lHttp(sh, url, method){
  const m = url.match(/^https?:\/\/([^/:]+)(?::(\d+))?(\/.*)?$/); if (!m) return {err: 'url'};
  const host = m[1], port = +(m[2] || (url.startsWith('https') ? 443 : 80)), path = m[3] || '/';
  const r = reach(sh, host, port);
  if (r.err) return Object.assign(r, {host, port});
  const l = r.l;
  if (l.ssh) return {err: 'ssh', host, port};
  if (l.docker && l.bindIn === '127.0.0.1') return {err: 'reset', host, port};
  if (l.app !== 'carpath') return {err: 'empty', host, port};
  const res = cpServeHandle(l, method || 'GET', path);
  const from = r.h === sh.h || r.tunnel ? '127.0.0.1' : (l.docker ? '172.17.0.1' : (sh.h.ip || '192.168.64.1'));
  lRequestLog(r, method || 'GET', path, res.code, from);
  return Object.assign(res, {host, port, path});
}
function lParseServe(a, sh){
  const opt = (k, d) => { const i = a.indexOf(k); return i >= 0 ? a[i + 1] : d; };
  const map = a.slice(3).filter((v, i, arr) => !v.startsWith('-') && !/^--/.test(arr[i - 1] || ''))[0];
  return {map, host: opt('--host', '127.0.0.1'), port: +opt('--port', 8000)};
}
function cpServe(a, x, opt){
  const sh = x.sh, h = sh.h, mac = h.style === 'mac';
  const {map, host, port} = lParseServe(a, sh);
  if (!map) { x.err('usage: carpath serve [-h] [--host HOST] [--port PORT] map\ncarpath serve: error: the following arguments are required: map\n'); return 2; }
  if (!sh.node(sh.abs(map))) { x.err('找不到地图文件：' + map + '\n'); return 2; }
  const py = mac ? '/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/lib/python3.9' : '/usr/lib/python3.12';
  const tb = (msg) => { x.err('Traceback (most recent call last):\n  …（中间几层省略）\n  File "' + py + '/socketserver.py", line 466, in server_bind\n    self.socket.bind(self.server_address)\n' + msg + '\n'); return 1; };
  const okHost = ['127.0.0.1', '0.0.0.0', 'localhost', '::'].includes(host) || host === h.ip;
  if (!okHost) return tb('OSError: [Errno ' + (mac ? '49] Can\'t assign requested address' : '99] Cannot assign requested address'));
  if (!mac && port < 1024 && !sh.root_) return tb('PermissionError: [Errno 13] Permission denied');
  const addr = host === 'localhost' ? '127.0.0.1' : host;
  if (lListeners(h).some(l => l.port === port && (l.addr === addr || l.addr === '0.0.0.0' || addr === '0.0.0.0'))) return tb('OSError: [Errno ' + (mac ? '48' : '98') + '] Address already in use');
  const p = lProc(sh, {cmd: 'python3 -m carpath serve ' + map + (host !== '127.0.0.1' ? ' --host ' + host : '') + (port !== 8000 ? ' --port ' + port : ''), listen: {addr, port, proc: 'python3', app: 'carpath'}, label: '服务器'});
  x.out('serving on http://' + host + ':' + port + '  (Ctrl-C 停止)\n');
  const bg = sh.bgJob;
  if (bg) { p.kind = 'job'; p.job = bg; bg.proc = p; bg.keep = true; p.nohup = !!x.nohup; p.file = x.errFile || null; p.tty = !p.file; return 0; }
  if (sh.tmuxIn) { p.kind = 'tmux'; p.tmux = sh.tmuxIn; const s = h.tmux[sh.tmuxIn]; if (s) s.procs.push(p); }
  else p.kind = 'fg';
  lBlock(sh, p, out => { out('bye\n'); });
  return 0;
}

/* ---------- python3 / pip / venv ---------- */
const PYPKG = {
  requests: ['2.32.5', ['urllib3==2.6.3', 'idna==3.20', 'charset-normalizer==3.5.3', 'certifi==2026.11.20']],
  pytest: ['8.4.2', ['exceptiongroup==1.3.2', 'iniconfig==2.1.0', 'packaging==26.3', 'pluggy==1.6.0', 'pygments==2.21.0', 'tomli==2.5.0', 'typing-extensions==4.16.0']],
  flask: ['3.1.2', ['blinker==1.9.0', 'click==8.1.8', 'itsdangerous==2.2.0', 'jinja2==3.1.6', 'markupsafe==3.0.3', 'werkzeug==3.1.4']]
};
function venvOf(sh){ return sh.env.VIRTUAL_ENV || null; }
function pyVersion(sh){ return sh.h.style === 'mac' ? '3.9.6' : '3.12.3'; }
function pipInstall(sh, x, names, where){
  const pk = where.pkgs = where.pkgs || {};
  const want = [];
  const DEPV = {}; Object.values(PYPKG).forEach(v => v[1].forEach(d => DEPV[d.split('==')[0]] = d.split('==')[1]));
  names.forEach(n => { const k = n.toLowerCase().split(/[=<>]/)[0]; if (!PYPKG[k] && DEPV[k]) { want.push('#' + k); return; } if (!PYPKG[k]) { x.err('ERROR: Could not find a version that satisfies the requirement ' + n + ' (from versions: none)\nERROR: No matching distribution found for ' + n + '\n（模拟器只收了 requests、pytest、flask 三个包）\n'); want.push(null); return; } want.push(k); });
  if (want.includes(null)) return 1;
  const all = [];
  want.filter(k => k[0] === '#').forEach(k => { k = k.slice(1); if (!pk[k]) { x.out('Collecting ' + k + '==' + DEPV[k] + '\n  Downloading ' + k + '-' + DEPV[k] + '-py3-none-any.whl\n'); all.push(k + '==' + DEPV[k]); } });
  want.splice(0, want.length, ...want.filter(k => k[0] !== '#'));
  want.forEach(k => { x.out('Collecting ' + k + '\n  Downloading ' + k + '-' + PYPKG[k][0] + '-py3-none-any.whl\n'); PYPKG[k][1].forEach(d => { const nm = d.split('==')[0]; if (!pk[nm] && !all.some(e => e.split('==')[0] === nm)) { x.out('Collecting ' + nm + '\n  Downloading ' + nm + '-' + d.split('==')[1] + '-py3-none-any.whl\n'); all.push(d); } }); if (!pk[k]) all.push(k + '==' + PYPKG[k][0]); });
  const fresh = all.filter((d, i) => !pk[d.split('==')[0]] && all.findIndex(e => e.split('==')[0] === d.split('==')[0]) === i);
  if (!fresh.length) { want.forEach(k => x.out('Requirement already satisfied: ' + k + ' in ' + (where.site || './.venv/lib/python3.9/site-packages') + ' (' + pk[k] + ')\n')); return 0; }
  x.out('Installing collected packages: ' + fresh.map(d => d.split('==')[0]).join(', ') + '\nSuccessfully installed ' + fresh.slice().sort().map(d => d.replace('==', '-')).join(' ') + '\n');
  fresh.forEach(d => pk[d.split('==')[0]] = d.split('==')[1]);
  if (pk.pytest && where.c && where.c.bin && !where.c.bin.c.pytest) where.c.bin.c.pytest = fnode('', {mode: 'rwxr-xr-x', owner: sh.root_ ? 'root' : sh.user});
  if (sh.h.style === 'mac' && !where.uv) x.err('WARNING: You are using pip version 21.2.4; however, version 26.0.1 is available.\nYou should consider upgrading via the \'' + (where.py || '/Library/Developer/CommandLineTools/usr/bin/python3') + ' -m pip install --upgrade pip\' command.\n');
  return 0;
}
function venvNode(sh){ const v = venvOf(sh); return v ? sh.node(v) : null; }
function makeVenv(sh, dir, x, uv){
  const p = sh.abs(dir), d = sh.node(P.dir(p));
  if (!d) { x.err('Error: [Errno 2] No such file or directory: \'' + p + '\'\n'); return 1; }
  const o = sh.root_ ? 'root' : sh.user, ex = {owner: o, mode: 'rwxr-xr-x'};
  const py = pyVersion(sh), pyMinor = py.split('.').slice(0, 2).join('.');
  d.c[P.base(p)] = Object.assign(dnode({
    bin: dnode({activate: fnode('# This file must be used with "source bin/activate"\nVIRTUAL_ENV="' + p + '"\n', {owner: o}), python: fnode('', ex), python3: fnode('', ex), pip: fnode('', ex), pip3: fnode('', ex)}, {owner: o}),
    include: dnode({}, {owner: o}), lib: dnode({['python' + pyMinor]: dnode({'site-packages': dnode({}, {owner: o})}, {owner: o})}, {owner: o}),
    'pyvenv.cfg': fnode((sh.h.style === 'mac' ? 'home = /Library/Developer/CommandLineTools/usr/bin\n' : 'home = /usr/bin\n') + 'include-system-site-packages = false\nversion = ' + py + '\n', {owner: o})
  }, {owner: o}), {pkgs: {}, site: p + '/lib/python' + pyMinor + '/site-packages', py: p + '/bin/python3', uv: !!uv});
  sh.w.emit('fs', {sh, path: p, op: 'create'});
  return 0;
}
const _py08 = SH.cmds.python3;
SH.cmds.python3 = function(a, x){
  const sh = x.sh, mac = sh.h.style === 'mac', ve = venvNode(sh);
  if (a[0] === '--version' || a[0] === '-V') { x.out('Python ' + pyVersion(sh) + '\n'); return 0; }
  if (a[0] === '-m' && a[1] === 'venv') {
    const dir = a.filter(v => !v.startsWith('-'))[1];
    if (!dir) { x.err('usage: venv [-h] [--system-site-packages] [--symlinks | --copies] [--clear]\n            [--upgrade] [--without-pip] [--prompt PROMPT] [--upgrade-deps]\n            ENV_DIR [ENV_DIR ...]\nvenv: error: the following arguments are required: ENV_DIR\n'); return 2; }
    if (!mac && !sh.h.pkgs.has('python3-venv')) { x.out('The virtual environment was not created successfully because ensurepip is not\navailable.  On Debian/Ubuntu systems, you need to install the python3-venv\npackage using the following command.\n\n    apt install python3.12-venv\n\nYou may need to use sudo with that command.  After installing the python3-venv\npackage, recreate your virtual environment.\n\nFailing command: ' + sh.abs(dir) + '/bin/python3\n\n'); return 1; }
    return makeVenv(sh, dir, x);
  }
  if (a[0] === '-m' && a[1] === 'pip') return SH.cmds.pip(a.slice(2), x, true);
  if (a[0] === '-m' && a[1] === 'pytest') {
    if (!ve || !(ve.pkgs || {}).pytest) { x.err((ve ? ve.py : mac ? '/Library/Developer/CommandLineTools/usr/bin/python3' : '/usr/bin/python3') + ': No module named pytest\n'); return 1; }
    const t = sh.node(sh.abs('tests/test_plan.py')); const n = t ? (t.s.match(/def test_/g) || []).length : 0;
    x.out('============================= test session starts ==============================\nplatform ' + (mac ? 'darwin' : 'linux') + ' -- Python ' + pyVersion(sh) + ', pytest-8.4.2, pluggy-1.6.0\nrootdir: ' + sh.cwd + '\ncollected ' + n + ' items\n\n' + (n ? ('tests/test_plan.py ' + '.'.repeat(n)).padEnd(73) + '[100%]\n\n' : '') + ('============================== ' + n + ' passed in 0.01s ').padEnd(80, '=') + '\n');
    return n ? 0 : 5;
  }
  if (a[0] === '-m' && a[1] === 'carpath') {
    const has = p => sh.node(sh.abs(p));
    const v4 = has('carpath/drive.py'), v3 = has('carpath/web.py');
    const choices = v4 ? 'plan,drive,serve' : v3 ? 'plan,serve' : 'plan';
    if (a[2] === '-h' || a[2] === '--help') { const r = v4 ? CP_RUN.help4 : v3 ? CP_RUN.help3 : null; if (r) { x.out(mac ? r.out : r.out.replace('optional arguments:', 'options:')); return 0; } }
    if (a[2] === 'serve' && v3) return cpServe(a, x);
    if (a[2] === 'drive' && v4) { if (!has(a[3] || '')) { x.err('找不到地图文件：' + (a[3] || '') + '\n'); return 2; } x.out(CP_RUN.drive.out); return 0; }
    if (a[2] && a[2] !== 'plan' && has('carpath/plan.py')) { x.err('usage: carpath [-h] {' + choices + '} ...\ncarpath: error: argument cmd: invalid choice: \'' + a[2] + '\' (choose from ' + choices.split(',').map(c => '\'' + c + '\'').join(', ') + ')\n'); return 2; }
  }
  if (a[0] === '-m' && a[1] === 'unittest') {
    const has = p => sh.node(sh.abs(p));
    if (has('carpath/drive.py') && has('tests/test_plan.py')) { x.err(CP_RUN.test4.err); return 0; }
    if (has('carpath/web.py') && has('tests/test_plan.py')) { x.err(CP_RUN.test3.err); return 0; }
  }
  return _py08(a, x);
};
SH.cmds.python = function(a, x){
  const sh = x.sh;
  if (!venvNode(sh) && sh.lookup('python') && sh.lookup('python').kind === 'sys') {}
  if (!venvNode(sh)) { if (sh.h.style === 'mac') { x.err('zsh: command not found: python\n'); return 127; } x.err('Command \'python\' not found, did you mean:\n  command \'python3\' from deb python3\n  command \'python\' from deb python-is-python3\n'); return 127; }
  return SH.cmds.python3(a, x);
};
SH.cmds.pip = SH.cmds.pip3 = function(a, x, viaPy){
  const sh = x.sh, mac = sh.h.style === 'mac', ve = venvNode(sh);
  if (!ve && !mac && !sh.h.pkgs.has('python3-pip')) {
    if (viaPy) { x.err('/usr/bin/python3: No module named pip\n'); return 1; }
    x.err('Command \'pip\' not found, but can be installed with:\n\nsudo apt install python3-pip\n'); return 127;
  }
  const sub = a[0];
  if (sub === '--version' || sub === '-V') { x.out(ve ? 'pip 21.2.4 from ' + ve.site + '/pip (python 3.9)\n' : mac ? 'pip 21.2.4 from /Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/lib/python3.9/site-packages/pip (python 3.9)\n' : 'pip 24.0 from /usr/lib/python3/dist-packages/pip (python 3.12)\n'); return 0; }
  if (sub === 'freeze' || sub === 'list') {
    const pk = ve ? ve.pkgs || {} : (sh.w.userSite || {});
    const ks = Object.keys(pk).sort();
    if (sub === 'list') { x.out('Package            Version\n------------------ ----------\n'); ks.forEach(k => x.out(k.padEnd(19) + pk[k] + '\n')); }
    else ks.forEach(k => x.out(k + '==' + pk[k] + '\n'));
    return 0;
  }
  if (sub === 'install') {
    let names = a.slice(1).filter(v => !v.startsWith('-'));
    const ri = a.indexOf('-r');
    if (ri >= 0) { const f = sh.node(sh.abs(a[ri + 1] || '')); if (!f) { x.err('ERROR: Could not open requirements file: [Errno 2] No such file or directory: \'' + (a[ri + 1] || '') + '\'\n'); return 1; } names = f.s.split('\n').map(l => l.trim()).filter(l => l && !l.startsWith('#')); }
    if (!names.length) { x.err('ERROR: You must give at least one requirement to install (see "pip help install")\n'); return 1; }
    if (!ve && !mac && !a.includes('--break-system-packages')) {
      x.err('error: externally-managed-environment\n\n× This environment is externally managed\n╰─> To install Python packages system-wide, try apt install\n    python3-xyz, where xyz is the package you are trying to\n    install.\n\n    If you wish to install a non-Debian-packaged Python package,\n    create a virtual environment using python3 -m venv path/to/venv.\n    Then use path/to/venv/bin/python and path/to/venv/bin/pip. Make\n    sure you have python3-full installed.\n\n    …\n\nnote: If you believe this is a mistake, please contact your Python installation or OS distribution provider. You can override this, at the risk of breaking your Python installation or OS, by passing --break-system-packages.\nhint: See PEP 668 for the detailed specification.\n');
      return 1;
    }
    if (!ve && mac) { x.out('Defaulting to user installation because normal site-packages is not writeable\n'); return pipInstall(sh, x, names, sh.w.userSiteObj = sh.w.userSiteObj || {site: sh.home + '/Library/Python/3.9/lib/python/site-packages'}); }
    return pipInstall(sh, x, names, ve);
  }
  if (sub === 'uninstall') { const pk = ve ? ve.pkgs : {}; a.slice(1).filter(v => !v.startsWith('-')).forEach(n => { if (pk[n]) { x.out('Found existing installation: ' + n + ' ' + pk[n] + '\nUninstalling ' + n + '-' + pk[n] + ':\n  Successfully uninstalled ' + n + '-' + pk[n] + '\n'); delete pk[n]; } else x.err('WARNING: Skipping ' + n + ' as it is not installed.\n'); }); return 0; }
  x.err('（模拟器的 pip 认识 install、install -r、freeze、list、uninstall、--version）\n'); return 1;
};
/* source .venv/bin/activate 和 deactivate */
const _source0 = SH.cmds.source;
SH.cmds.source = SH.cmds['.'] = function(a, x){
  const sh = x.sh, p = sh.abs(a[0] || ''), n = sh.node(p);
  if (n && /\/bin\/activate$/.test(p) && /VIRTUAL_ENV=/.test(n.s)) {
    const root = P.dir(P.dir(p));
    if (sh.env.VIRTUAL_ENV) SH.cmds.deactivate([], x);
    sh.oldPath = sh.env.PATH; sh.env.PATH = root + '/bin:' + sh.env.PATH; sh.env.VIRTUAL_ENV = root;
    sh.w.emit('env', {sh}); return 0;
  }
  return _source0(a, x);
};
SH.builtin.add('.');
SH.cmds.deactivate = function(a, x){
  const sh = x.sh;
  if (!sh.env.VIRTUAL_ENV) { x.err((sh.h.style === 'mac' ? 'zsh: command not found: ' : '') + 'deactivate' + (sh.h.style === 'mac' ? '' : ': command not found') + '\n'); return 127; }
  sh.env.PATH = sh.oldPath || sh.env.PATH.split(':').slice(1).join(':'); delete sh.env.VIRTUAL_ENV; sh.w.emit('env', {sh}); return 0;
};
/* uv：用 Rust 写的 Python 包管理工具 */
SH.cmds.uv = function(a, x){
  const sh = x.sh, sub = a[0];
  if (sub === '--version' || sub === '-V') { x.out('uv 0.13.13 (f213d1e48 2026-12-04 aarch64-apple-darwin)\n'); return 0; }
  if (sub === 'init') {
    const name = a[1] || P.base(sh.cwd), dir = a[1] ? sh.abs(a[1]) : sh.cwd;
    if (a[1] && sh.node(dir)) { x.err('error: Project is already initialized in `' + dir + '` (`pyproject.toml` file exists)\n'); return 2; }
    if (!a[1] && sh.node(dir + '/pyproject.toml')) { x.err('error: Project is already initialized in `' + dir + '` (`pyproject.toml` file exists)\n'); return 2; }
    const o = sh.user, d = a[1] ? (sh.node(P.dir(dir)).c[P.base(dir)] = dnode({}, {owner: o})) : sh.node(dir);
    Object.assign(d.c, {'.gitignore': fnode('# Python-generated files\n__pycache__/\n*.py[oc]\nbuild/\ndist/\nwheels/\n*.egg-info\n\n# Virtual environments\n.venv\n', {owner: o}), '.python-version': fnode('3.9\n', {owner: o}), 'README.md': fnode('', {owner: o}), 'main.py': fnode('def main():\n    print("Hello from ' + name + '!")\n\n\nif __name__ == "__main__":\n    main()\n', {owner: o}), 'pyproject.toml': fnode('[project]\nname = "' + name + '"\nversion = "0.1.0"\ndescription = "Add your description here"\nreadme = "README.md"\nrequires-python = ">=3.9"\ndependencies = []\n', {owner: o})});
    x.err('Initialized project `' + name + '`' + (a[1] ? ' at `' + dir + '`' : '') + '\n'); sh.w.emit('fs', {sh, path: dir, op: 'create'}); return 0;
  }
  const proj = sh.node(sh.cwd + '/pyproject.toml');
  const ensureVenv = () => { if (!sh.node(sh.cwd + '/.venv')) { x.err('Using CPython 3.9.6 interpreter at: /Library/Developer/CommandLineTools/usr/bin/python3\nCreating virtual environment at: .venv\n'); makeVenv(sh, '.venv', x, true); } return sh.node(sh.cwd + '/.venv'); };
  if (sub === 'venv') { if (sh.node(sh.cwd + '/.venv')) { x.err('Using CPython 3.9.6 interpreter at: /Library/Developer/CommandLineTools/usr/bin/python3\nCreating virtual environment at: .venv\nwarning: A virtual environment already exists at `.venv`. In the future, uv will require `--clear` to replace it\n'); } else ensureVenv(); x.err('Activate with: source .venv/bin/activate\n'); return 0; }
  if (sub === 'add') {
    if (!proj) { x.err('error: No `project` table found in: `' + sh.cwd + '/pyproject.toml`（先 uv init）\n'); return 2; }
    const v = ensureVenv(), names = a.slice(1).filter(s => !s.startsWith('-'));
    const bad = names.find(n => !PYPKG[n.toLowerCase()]); if (bad) { x.err('  × No solution found when resolving dependencies:\n  ╰─▶ Because ' + bad + ' was not found in the package registry and your project depends on ' + bad + ', we can conclude that your project\'s requirements are unsatisfiable.\n（模拟器只收了 requests、pytest、flask）\n'); return 1; }
    const fresh = []; names.forEach(n => { n = n.toLowerCase(); [n + '==' + PYPKG[n][0]].concat(PYPKG[n][1]).forEach(d => { const k = d.split('==')[0]; if (!v.pkgs[k]) fresh.push(d); }); });
    x.err('Resolved ' + (Object.keys(v.pkgs).length + fresh.length + 1) + ' packages in 445ms\n'); if (fresh.length) x.err('Prepared ' + fresh.length + ' packages in 312ms\nInstalled ' + fresh.length + ' packages in 6ms\n' + fresh.sort().map(d => ' + ' + d).join('\n') + '\n');
    fresh.forEach(d => v.pkgs[d.split('==')[0]] = d.split('==')[1]);
    proj.s = proj.s.replace(/dependencies = \[([^\]]*)\]/, (m, inner) => { const cur = inner.split(',').map(s => s.trim()).filter(Boolean); names.forEach(n => cur.push('"' + n.toLowerCase() + '>=' + PYPKG[n.toLowerCase()][0] + '"')); return 'dependencies = [\n    ' + cur.join(',\n    ') + ',\n]'; });
    const lock = sh.node(sh.cwd); lock.c['uv.lock'] = fnode('version = 1\nrequires-python = ">=3.9"\n\n' + Object.keys(v.pkgs).sort().map(k => '[[package]]\nname = "' + k + '"\nversion = "' + v.pkgs[k] + '"\n').join('\n'), {owner: sh.user});
    sh.w.emit('fs', {sh, path: sh.cwd, op: 'write'}); return 0;
  }
  if (sub === 'pip' && a[1] === 'install') { const v = venvNode(sh) || sh.node(sh.cwd + '/.venv'); if (!v) { x.err('error: No virtual environment found; run `uv venv` to create an environment, or pass `--system` to install into a non-virtual environment\n'); return 2; } const names = a.slice(2).filter(s => !s.startsWith('-')); const fresh = []; names.forEach(n => { n = n.toLowerCase(); if (!PYPKG[n]) return; [n + '==' + PYPKG[n][0]].concat(PYPKG[n][1]).forEach(d => { if (!v.pkgs[d.split('==')[0]]) fresh.push(d); }); }); x.err('Resolved ' + (fresh.length || names.length) + ' packages in 290ms\n' + (fresh.length ? 'Prepared ' + fresh.length + ' packages in 180ms\nInstalled ' + fresh.length + ' packages in 8ms\n' + fresh.sort().map(d => ' + ' + d).join('\n') + '\n' : 'Audited ' + names.length + ' package in 2ms\n')); fresh.forEach(d => v.pkgs[d.split('==')[0]] = d.split('==')[1]); return 0; }
  if (sub === 'sync') { if (!proj) { x.err('error: No `project` table found（先 uv init）\n'); return 2; } const v = ensureVenv(); const lock = sh.node(sh.cwd + '/uv.lock'); let n = 0; if (lock) lock.s.replace(/name = "([^"]+)"\nversion = "([^"]+)"/g, (m, k, ver) => { if (!v.pkgs[k]) { v.pkgs[k] = ver; n++; } }); x.err('Resolved ' + (Object.keys(v.pkgs).length + 1) + ' packages in 3ms\n' + (n ? 'Installed ' + n + ' packages in 7ms\n' : 'Audited ' + Object.keys(v.pkgs).length + ' packages in 1ms\n')); return 0; }
  if (sub === 'run') {
    const v = ensureVenv(); const was = sh.env.VIRTUAL_ENV; sh.env.VIRTUAL_ENV = sh.cwd + '/.venv';
    const cmd = a.slice(1); let r;
    if (cmd[0] === 'pytest') r = SH.cmds.python3(['-m', 'pytest'], x);
    else if (/^python3?$/.test(cmd[0])) r = SH.cmds.python3(cmd.slice(1), x);
    else if (/\.py$/.test(cmd[0] || '')) { const f = sh.node(sh.abs(cmd[0])); if (f && /Hello from/.test(f.s)) { x.out(f.s.match(/print\("([^"]+)"\)/)[1] + '\n'); r = 0; } else r = SH.cmds.python3(cmd, x); }
    else { x.err('error: Failed to spawn: `' + (cmd[0] || '') + '`\n  Caused by: No such file or directory (os error 2)\n'); r = 2; }
    if (was) sh.env.VIRTUAL_ENV = was; else delete sh.env.VIRTUAL_ENV; return r;
  }
  x.err('（模拟器的 uv 认识 init、add、venv、pip install、sync、run、--version）\n'); return 2;
};

/* ---------- curl 和 tar（重写，认识第三、四版的压缩包和本机、远程的网页服务） ---------- */
const CP_SIZE = {'carpath-v1.tar.gz': 2086, 'carpath-v2.tar.gz': 2755, 'carpath-v3.tar.gz': 4778, 'carpath-v4.tar.gz': 5912};
CP_TARS['carpath-v3.tar.gz'] = CP_V3; CP_TARS['carpath-v4.tar.gz'] = CP_V4;
const _curl08 = SH.cmds.curl;
SH.cmds.curl = function(a, x){
  const sh = x.sh, url = a.find(v => /^https?:/.test(v));
  if (!url) return _curl08(a, x);
  const name = url.split('/').pop();
  const fl = a.filter(v => /^-[a-zA-Z]+$/.test(v)).join('');
  if (url.startsWith(CP_URL) && CP_TARS[name]) {
    if (/O/.test(fl)) {
      const r = sh.writeFile(name, '\u001f\u008b（压缩包）', false, (s) => x.err(s)); if (r) return 23;
      const z = CP_SIZE[name];
      if (!/s/.test(fl)) x.err('  % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current\n                                 Dload  Upload   Total   Spent    Left  Speed\n100  ' + z + '  100  ' + z + '    0     0  ' + (z * 3) + '      0 --:--:-- --:--:-- --:--:--  ' + (z * 3) + '\n');
      return 0;
    }
    return _curl08(a, x);
  }
  const m = url.match(/^https?:\/\/([^/:]+)/);
  const isLocalish = m && (/^(127\.0\.0\.1|localhost)$/.test(m[1]) || lHostOf(sh.w, m[1]));
  if (!isLocalish) return _curl08(a, x);
  const method = /I/.test(fl) ? 'HEAD' : 'GET';
  const r = lHttp(sh, url, method);
  const hp = r.host + ' port ' + r.port;
  if (r.err === 'refused') { x.err('curl: (7) Failed to connect to ' + hp + ' after 0 ms: Couldn\'t connect to server\n'); return 7; }
  if (r.err === 'timeout') { x.err('（模拟器：真 curl 会在这里卡一两分钟）\ncurl: (28) Failed to connect to ' + hp + ' after 75003 ms: Couldn\'t connect to server\n'); return 28; }
  if (r.err === 'reset') { x.err('curl: (56) Recv failure: Connection reset by peer\n'); return 56; }
  if (r.err === 'ssh') { x.err('curl: (1) Received HTTP/0.9 when not allowed\n'); return 1; }
  if (r.err === 'empty' || r.err) { x.err('curl: (52) Empty reply from server\n'); return 52; }
  const head = 'HTTP/1.0 ' + r.code + ' ' + ({200: 'OK', 404: 'Not Found', 400: 'Bad Request', 501: r.reason || 'Unsupported method'}[r.code]) + '\nServer: BaseHTTP/0.6 Python/' + (r.l && r.l.docker ? '3.12.8' : (lHostOf(sh.w, r.host) || sh.h).style === 'mac' ? '3.9.6' : '3.12.3') + '\nDate: ' + new Date(lnow(sh.w)).toUTCString() + '\n' + (r.code === 501 ? 'Connection: close\n' : '') + 'Content-Type: ' + r.ctype + '\nContent-Length: ' + (r.code === 501 ? 497 : new Blob([r.body]).size) + '\n\n';
  if (/[iI]/.test(fl)) x.out(head);
  if (method === 'GET') {
    const oi = a.indexOf('-o');
    if (oi >= 0) { sh.writeFile(a[oi + 1], r.body, false, s => x.err(s)); return 0; }
    x.out(r.body);
  }
  if (/f/.test(fl) && r.code >= 400) { x.err('curl: (22) The requested URL returned error: ' + r.code + '\n'); return 22; }
  return 0;
};
SH.cmds.tar = function(a, x){
  const sh = x.sh, mac = sh.h.style === 'mac', f = a.find(v => /\.tar\.gz$|\.tgz$/.test(v));
  const ex = []; a.forEach((v, i) => { if (v === '--exclude') ex.push(a[i + 1]); else if (v.startsWith('--exclude=')) ex.push(v.slice(10)); });
  const fl = a.find(v => /^-?[xtczvf]+$/.test(v)) || '';
  const Ci = a.indexOf('-C'), dest = Ci >= 0 ? sh.abs(a[Ci + 1]) : sh.cwd;
  if (!f) { x.err(mac ? 'tar: Must specify one of -c, -r, -t, -u, -x\n' : 'tar: You must specify one of the \'-Acdtrux\', \'--delete\' or \'--test-label\' options\n'); return 1; }
  const n = sh.node(sh.abs(f)); if (!n) { x.err(mac ? 'tar: Error opening archive: Failed to open \'' + f + '\'\n' : 'tar: ' + f + ': Cannot open: No such file or directory\ntar: Error is not recoverable: exiting now\n'); return mac ? 1 : 2; }
  const files = CP_TARS[P.base(f)]; if (!files) { x.err('（模拟器只认书里的 carpath 压缩包）\n'); return 1; }
  const list = Object.keys(files).map(r => 'carpath/' + r).filter(r => !ex.includes(r));
  if (fl.includes('t')) { list.forEach(r => x.out(r + '\n')); return 0; }
  if (!fl.includes('x')) { x.err('tar: Must specify one of -c, -r, -t, -u, -x\n'); return 1; }
  const dn = sh.node(dest); if (!dn) { x.err('tar: could not chdir to \'' + a[Ci + 1] + '\'\n'); return 2; }
  if (!sh.node(dest + '/carpath') && !sh.canWrite(dn)) { x.err(mac ? 'tar: carpath: Can\'t create \'carpath\'\ntar: Error exit delayed from previous errors.\n' : 'tar: carpath: Cannot mkdir: Permission denied\ntar: Exiting with failure status due to previous errors\n'); return 2; }
  const root = dest + '/carpath'; if (!sh.node(root)) dn.c.carpath = dnode({}, {owner: sh.root_ ? 'root' : sh.user});
  cpPut(sh, root, files, Object.keys(files).filter(r => ex.includes('carpath/' + r)));
  if (sh.root_) { const set = m => { m.owner = 'root'; if (m.t === 'd') Object.values(m.c).forEach(set); }; set(sh.node(root)); }
  if (fl.includes('v')) list.forEach(r => (mac ? x.err : x.out)((mac ? 'x ' : '') + r + '\n'));
  sh.w.emit('fs', {sh, path: root, op: 'create'});
  return 0;
};

/* ---------- 后台：& 和 nohup ---------- */
const _run0 = Shell.prototype._run;
Shell.prototype._run = function(line, out){
  const m = line.match(/^(.*[^&])&\s*$/);
  if (m && !/&&\s*$/.test(line) && this.h) {
    const n = (this.jobs.filter(j => !j.dead).length) + 1, pid = (this.h.nextPid = (this.h.nextPid || 1200) + 11);
    const job = {n, pid, cmd: m[1].trim()};
    this.jobs = this.jobs.filter(j => !j.dead);
    this.jobs.push(job);
    out('[' + n + '] ' + pid + '\n');
    this.bgJob = job;
    _run0.call(this, m[1], (s, c) => this.w.emit('tlog', {sh: this, text: s, cls: c}));
    this.bgJob = null;
    if (!job.keep) job.dead = true;
    if (job.proc) job.proc.pid = pid;
    this.status = 0; return;
  }
  return _run0.call(this, line, out);
};
/* 让重定向的目标告诉命令（服务器要知道日志往哪写） */
const _pipe0 = Shell.prototype.pipeline;
Shell.prototype.pipeline = function(toks, out){
  const last = []; let seen = false;
  for (let i = toks.length - 1; i >= 0; i--) { if (toks[i].op === '|') break; last.unshift(toks[i]); }
  const red = {}; last.forEach((t, i) => { if (t.op === '>' || t.op === '>>' || t.op === '&>') red.out = last[i + 1] && last[i + 1].w; if (t.op === '2>' || t.op === '2>>') red.err = last[i + 1] && last[i + 1].w; if (t.op === '2>&1' || t.op === '&>') red.merge = true; });
  this._redir = {outFile: red.out ? this.abs(red.out) : null, errFile: red.err ? this.abs(red.err) : (red.merge && red.out ? this.abs(red.out) : null)};
  const r = _pipe0.call(this, toks, out); this._redir = null; return r;
};
const _exec0 = Shell.prototype.exec;
Shell.prototype.exec = function(args, ctx){ if (this._redir && !ctx.outFile) { ctx.outFile = this._redir.outFile; ctx.errFile = this._redir.errFile; } return _exec0.call(this, args, ctx); };
SH.cmds.nohup = function(a, x){
  const sh = x.sh;
  if (!a.length) { x.err('usage: nohup [--] utility [arguments]\n'); return 127; }
  let file = x.outFile;
  if (!file) { file = sh.abs('nohup.out'); if (!sh.node(file)) sh.writeFile('nohup.out', '', false, () => {}); x.err((sh.h.style === 'mac' ? 'appending output to nohup.out' : 'nohup: ignoring input and appending output to \'nohup.out\'') + '\n'); }
  const ctx = Object.assign({}, x, {nohup: true, outFile: file, errFile: x.errFile || file, out: s => { const n = sh.node(file); if (n) n.s += s; }, err: s => { const n = sh.node(file); if (n) n.s += s; }});
  return sh.exec(a, ctx);
};
/* jobs / kill / ps：Linux 上看得见服务器进程 */
SH.cmds.jobs = function(a, x){ const sh = x.sh; sh.jobs = sh.jobs.filter(j => !j.dead && (!j.proc || j.proc.alive)); sh.jobs.forEach((j, i) => x.out('[' + j.n + ']  ' + (i === sh.jobs.length - 1 ? '+' : '-') + ' running    ' + j.cmd + '\n')); return 0; };
const _kill0 = SH.cmds.kill;
SH.cmds.kill = function(a, x){
  const sh = x.sh, h = sh.h;
  const sig = a.find(v => /^-/.test(v)), t = a.filter(v => !/^-/.test(v))[0];
  if (!t) return _kill0(a, x);
  const nine = /^-(9|KILL|SIGKILL)$/.test(sig || '');
  if (t.startsWith('%')) { const j = sh.jobs.find(j => j.n === +t.slice(1) && !j.dead); if (!j) { x.err((h.style === 'mac' ? 'kill: ' : '-bash: kill: ') + t + ': no such job\n'); return 1; } j.dead = true; if (j.proc) j.proc.alive = false; sh.w.emit('tlog', {sh, text: '[' + j.n + ']  + ' + (nine ? 'killed' : 'terminated') + '  ' + j.cmd}); return 0; }
  const pid = +t;
  const p = (h.procs || []).find(p => p.pid === pid && p.alive);
  const u = Object.values(h.units || {}).find(u => u.pid === pid && u.active === 'active');
  if (!p && !u) { if (h.style === 'mac') return _kill0(a, x); x.err('-bash: kill: (' + pid + ') - No such process\n'); return 1; }
  const owner = p ? p.user : (u.user || 'root');
  if (!sh.root_ && owner !== sh.user) { x.err((h.style === 'mac' ? 'kill: kill ' + pid + ' failed: operation not permitted' : '-bash: kill: (' + pid + ') - Operation not permitted') + '\n'); return 1; }
  if (p) { p.alive = false; if (p.job) { p.job.dead = true; } return 0; }
  unitExit(h, u, nine ? 'kill9' : 'term');
  return 0;
};
const _ps0 = SH.cmds.ps;
SH.cmds.ps = function(a, x){
  const sh = x.sh, h = sh.h;
  if (h.style === 'mac') { const extra = (h.procs || []).filter(p => p.alive); if (!extra.length) return _ps0(a, x); x.out('  PID TTY           TIME CMD\n'); [[901, 'ttys000', '-zsh']].concat(extra.map(p => [p.pid, 'ttys000', p.cmd])).forEach(r => x.out(String(r[0]).padStart(5) + ' ' + r[1].padEnd(9) + '    0:00.' + pad(r[0] % 97, 2) + ' ' + r[2] + '\n')); return 0; }
  const rows = [['root', 1, '/sbin/init'], ['root', h.units.ssh && h.units.ssh.active === 'active' ? h.units.ssh.pid : 0, 'sshd: /usr/sbin/sshd -D [listener] 0 of 10-100 startups'], ['root', 655, '/usr/sbin/cron -f -P']];
  Object.values(h.units).forEach(u => { if (!u.builtin && u.active === 'active') rows.push([u.user || 'root', u.pid, u.exec]); });
  if (h.docker && h.units.docker && h.units.docker.active === 'active') { rows.push(['root', h.units.docker.pid, '/usr/bin/dockerd -H fd:// --containerd=/run/containerd/containerd.sock']); h.docker.ps.filter(c => c.up).forEach(c => rows.push(['root', c.pid, c.cmdline])); }
  (h.procs || []).filter(p => p.alive).forEach(p => rows.push([p.user, p.pid, p.cmd]));
  rows.push([sh.root_ ? 'root' : sh.user, 1890, '-bash']);
  const all = a.some(v => /a|e/.test(v));
  if (!all) { x.out('    PID TTY          TIME CMD\n   1890 pts/0    00:00:00 bash\n'); (h.procs || []).filter(p => p.alive && p.sh === sh).forEach(p => x.out(String(p.pid).padStart(7) + ' pts/0    00:00:00 python3\n')); x.out('   1999 pts/0    00:00:00 ps\n'); return 0; }
  x.out('USER         PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND\n');
  rows.filter(r => r[1]).forEach(r => x.out(r[0].padEnd(8).slice(0, 8) + String(r[1]).padStart(8) + '  0.0  0.' + (r[1] % 9) + '  ' + String(20000 + r[1] * 3).padStart(5) + ' ' + String(9000 + r[1]).padStart(5) + ' ?        Ss   07:28   0:00 ' + r[2] + '\n'));
  return 0;
};

/* ---------- systemd ---------- */
function parseUnit(s){ const o = {}; (s || '').split('\n').forEach(l => { const m = l.trim().match(/^([A-Za-z]+)\s*=\s*(.*)$/); if (m && !(m[1] in o)) o[m[1]] = m[2].trim(); }); return o; }
function unitName(n){ return n.replace(/\.service$/, ''); }
function getUnit(h, n){
  n = unitName(n);
  const sh = loginShell(h.w, h.key, 'root');
  const path = '/etc/systemd/system/' + n + '.service', f = sh.node(path);
  let u = h.units[n];
  if (!u && !f) return null;
  if (!u) { u = h.units[n] = {name: n, path, active: 'inactive', enabled: false, snap: f.s, restarts: 0}; }
  if (!u.builtin) { u.path = path; u.file = f ? f.s : null; if (u.snap === undefined || u.snap === null) u.snap = u.file; }
  return u;
}
function unitChanged(u){ return !u.builtin && u.file !== null && u.file !== u.snap; }
function unitStart(h, u){
  if (u.builtin) { if (u.active !== 'active') { u.active = 'active'; u.pid = (h.nextPid += 13); u.since = lnow(h.w); jlog(h, u.name, 'systemd[1]', 'Started ' + u.name + '.service - ' + u.desc + '.'); } return; }
  if (u.active === 'active') return;
  const c = parseUnit(u.snap), sh = loginShell(h.w, h.key, 'root');
  u.desc = c.Description || u.name + '.service'; u.user = c.User || 'root'; u.exec = c.ExecStart || '';
  const say = msg => jlog(h, u.name, 'systemd[1]', msg);
  const attempt = () => {
    u.pid = (h.nextPid += 13); u.since = lnow(h.w); u.listen = null;
    const fail = (code, steps) => { steps.forEach(s => jlog(h, u.name, s[0] === 's' ? 'systemd[1]' : 'python3[' + u.pid + ']', s.slice(1))); u.exitCode = code; return false; };
    if (!c.ExecStart) { u.badFile = true; return fail('', ['s' + u.name + '.service: Service has no ExecStart=, ExecStop=, or SuccessAction=. Refusing.']); }
    if (!h.groups[u.user]) return fail('217/USER', ['s' + u.name + '.service: Failed to determine user credentials: No such process', 's' + u.name + '.service: Failed at step USER spawning ' + c.ExecStart.split(' ')[0] + ': No such process']);
    const wd = c.WorkingDirectory || '/';
    if (!sh.node(wd)) return fail('200/CHDIR', ['s' + u.name + '.service: Changing to the requested working directory failed: No such file or directory', 's' + u.name + '.service: Failed at step CHDIR spawning ' + c.ExecStart.split(' ')[0] + ': No such file or directory']);
    say('Started ' + u.name + '.service - ' + u.desc + '.');
    const argv = c.ExecStart.split(/\s+/);
    if (!/python3$/.test(argv[0]) || argv[1] !== '-m' || argv[2] !== 'carpath' || argv[3] !== 'serve') { u.listen = null; return true; }
    if (!sh.node(wd + '/carpath/web.py')) return fail('1/FAILURE', ['p' + argv[0] + ': No module named carpath']);
    const s = lParseServe(argv.slice(1), sh);
    if (!s.map || !sh.node(wd + '/' + s.map)) return fail('2/INVALIDARGUMENT', ['p找不到地图文件：' + (s.map || '')]);
    const addr = s.host === 'localhost' ? '127.0.0.1' : s.host;
    if (lListeners(h).some(l => l.port === s.port && l.unit !== u.name && (l.addr === addr || l.addr === '0.0.0.0' || addr === '0.0.0.0'))) return fail('1/FAILURE', ['pTraceback (most recent call last):', 'p  …', 'pOSError: [Errno 98] Address already in use']);
    if (s.port < 1024 && u.user !== 'root') return fail('1/FAILURE', ['pTraceback (most recent call last):', 'p  …', 'pPermissionError: [Errno 13] Permission denied']);
    u.listen = {addr, port: s.port, proc: 'python3', app: 'carpath'};
    jlog(h, u.name, 'python3[' + u.pid + ']', 'serving on http://' + s.host + ':' + s.port + '  (Ctrl-C 停止)');
    return true;
  };
  u.restarts = 0;
  if (attempt()) { u.active = 'active'; return; }
  const restart = /^(on-failure|always)$/.test(c.Restart || '') && !u.badFile;
  const failSay = () => { if (u.exitCode) { say(u.name + '.service: Main process exited, code=exited, status=' + u.exitCode); say(u.name + '.service: Failed with result \'exit-code\'.'); } };
  failSay();
  if (restart) {
    for (let k = 1; k <= 4; k++) { say(u.name + '.service: Scheduled restart job, restart counter is at ' + k + '.'); u.restarts = k; if (attempt()) { u.active = 'active'; return; } failSay(); }
    say(u.name + '.service: Scheduled restart job, restart counter is at 5.'); say(u.name + '.service: Start request repeated too quickly.'); say(u.name + '.service: Failed with result \'exit-code\'.'); say('Failed to start ' + u.name + '.service - ' + u.desc + '.');
  }
  u.active = 'failed'; u.listen = null;
}
function unitStop(h, u, quiet){
  if (u.active !== 'active') { u.active = u.active === 'failed' ? 'failed' : 'inactive'; return; }
  const desc = u.desc || u.name;
  if (!quiet) jlog(h, u.name, 'systemd[1]', 'Stopping ' + u.name + '.service - ' + desc + '...');
  u.active = 'inactive'; u.listen = null; u.since = lnow(h.w);
  jlog(h, u.name, 'systemd[1]', u.name + '.service: Deactivated successfully.');
  jlog(h, u.name, 'systemd[1]', 'Stopped ' + u.name + '.service - ' + desc + '.');
}
/* 主进程被杀：-9 算失败，会按 Restart= 重启；SIGTERM 算正常退出 */
function unitExit(h, u, how){
  const c = parseUnit(u.snap);
  if (how === 'term') { jlog(h, u.name, 'systemd[1]', u.name + '.service: Deactivated successfully.'); u.active = 'inactive'; u.listen = null; u.since = lnow(h.w); return; }
  jlog(h, u.name, 'systemd[1]', u.name + '.service: Main process exited, code=killed, status=9/KILL');
  jlog(h, u.name, 'systemd[1]', u.name + '.service: Failed with result \'signal\'.');
  u.active = 'failed'; u.listen = null; u.since = lnow(h.w); u.exitCode = '9/KILL'; u.killed = true;
  if (/^(on-failure|always)$/.test(c.Restart || '')) { jlog(h, u.name, 'systemd[1]', u.name + '.service: Scheduled restart job, restart counter is at 1.'); const save = u.snap; u.active = 'inactive'; unitStart(h, u); u.snap = save; u.restarts = 1; }
}
function unitStatus(h, u, x, nLines){
  const dot = u.active === 'active' ? '●' : u.active === 'failed' ? '×' : '○';
  const vendor = u.builtin ? '/usr/lib/systemd/system/' + u.name + '.service' : u.path;
  const ago = s => { const d = Math.max(1, Math.round((lnow(h.w) - s) / 1000)); return d < 60 ? d + 's ago' : Math.floor(d / 60) + 'min ' + (d % 60) + 's ago'; };
  x.out(dot + ' ' + u.name + '.service - ' + (u.desc || parseUnit(u.snap).Description || u.name) + '\n', u.active === 'active' ? 'ex' : u.active === 'failed' ? 'er' : '');
  x.out('     Loaded: loaded (' + vendor + '; ' + (u.enabled ? 'enabled' : 'disabled') + '; preset: enabled)\n');
  if (u.active === 'active') {
    x.out('     Active: ', ''); x.out('active (running)', 'ex'); x.out(' since ' + ltime(h.w, 's').replace(/\d\d:\d\d:\d\d/, new Date(u.since).toISOString().slice(11, 19)) + '; ' + ago(u.since) + '\n');
    x.out('   Main PID: ' + u.pid + ' (' + (u.builtin ? (u.name === 'ssh' ? 'sshd' : u.name) : (u.exec || '').split(/\s+/)[0].split('/').pop()) + ')\n      Tasks: 1 (limit: 4558)\n     Memory: 12.4M (peak: 12.6M)\n        CPU: 98ms\n     CGroup: /system.slice/' + u.name + '.service\n             └─' + u.pid + ' ' + (u.exec || '/usr/sbin/' + u.name) + '\n');
  } else if (u.active === 'failed') {
    x.out('     Active: ', ''); x.out('failed', 'er'); x.out(' (Result: ' + (u.killed ? 'signal' : 'exit-code') + ') since ' + ltime(h.w, 's') + '; ' + ago(u.since) + '\n');
    if (u.exitCode) x.out('    Process: ' + u.pid + ' ExecStart=' + (u.exec || '') + ' (code=' + (u.killed ? 'killed, signal=KILL' : 'exited, status=' + u.exitCode) + ')\n   Main PID: ' + u.pid + ' (code=' + (u.killed ? 'killed, signal=KILL' : 'exited, status=' + u.exitCode) + ')\n');
  } else x.out('     Active: inactive (dead)\n');
  if (unitChanged(u)) x.out('\nWarning: The unit file, source configuration file or drop-ins of ' + u.name + '.service changed on disk. Run \'systemctl daemon-reload\' to reload units.\n', 'yl');
  const js = h.journal.filter(j => j.unit === u.name).slice(-(nLines || 10));
  if (js.length) { x.out('\n'); js.forEach(j => x.out(jfmt(h, j) + '\n')); }
}
function jfmt(h, j){ const d = new Date(j.t), M = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '); return M[d.getUTCMonth()] + ' ' + pad(d.getUTCDate(), 2) + ' ' + d.toISOString().slice(11, 19) + ' ' + h.name + ' ' + j.ident + ': ' + j.msg; }
lOnly('systemctl', (a, x) => {
  const sh = x.sh, h = sh.h, args = a.filter(v => !v.startsWith('-')), sub = args[0] || 'list-units';
  const now = a.includes('--now');
  const needRoot = ['start', 'stop', 'restart', 'reload', 'enable', 'disable', 'daemon-reload'];
  if (needRoot.includes(sub) && !sh.root_) { x.err('==== AUTHENTICATING FOR org.freedesktop.systemd1.manage-units ====\nAuthentication is required to ' + sub + ' \'' + (args[1] || '') + '\'.\n（模拟器：真终端这里会要你输入密码。习惯上直接写 sudo systemctl ' + a.join(' ') + '）\n==== AUTHENTICATION FAILED ====\nFailed to ' + sub + ' ' + (args[1] || '') + ': Access denied\n'); return 1; }
  if (sub === 'daemon-reload') { Object.values(h.units).forEach(u => { if (!u.builtin) { const f = sh.node(u.path); u.snap = f ? f.s : null; u.file = u.snap; } }); return 0; }
  if (sub === 'list-units') {
    x.out('  UNIT                       LOAD   ACTIVE SUB     DESCRIPTION\n');
    const us = Object.values(h.units).filter(u => (u.active === 'active' || a.includes('--all') || u.active === 'failed'));
    us.forEach(u => x.out((u.active === 'failed' ? '● ' : '  ') + (u.name + '.service').padEnd(27) + 'loaded ' + (u.active === 'active' ? 'active running ' : u.active === 'failed' ? 'failed failed  ' : 'inactive dead  ') + (u.desc || parseUnit(u.snap).Description || '') + '\n'));
    x.out('\nLegend: LOAD   → Reflects whether the unit definition was properly loaded.\n        ACTIVE → The high-level unit activation state, i.e. generalization of SUB.\n        SUB    → The low-level unit activation state, values depend on unit type.\n\n' + us.length + ' loaded units listed.\n'); return 0;
  }
  if (!args[1]) { x.err('Too few arguments.\n'); return 1; }
  let code = 0;
  args.slice(1).forEach(n => {
    const u = getUnit(h, n);
    if (!u) { if (sub === 'status') x.err('Unit ' + unitName(n) + '.service could not be found.\n'); else if (sub === 'is-active') x.out('inactive\n'); else x.err('Failed to ' + sub + ' ' + unitName(n) + '.service: Unit ' + unitName(n) + '.service not found.\n'); code = sub === 'status' ? 4 : sub === 'is-active' ? 3 : 5; return; }
    const warn = () => { if (unitChanged(u)) x.err('Warning: The unit file, source configuration file or drop-ins of ' + u.name + '.service changed on disk. Run \'systemctl daemon-reload\' to reload units.\n'); };
    const wants = '/etc/systemd/system/multi-user.target.wants/' + u.name + '.service';
    const wantsBy = /multi-user\.target/.test(parseUnit(u.snap || u.file || '').WantedBy || (u.builtin ? 'multi-user.target' : ''));
    if (sub === 'status') { unitStatus(h, u, x, a.includes('-n') ? +a[a.indexOf('-n') + 1] : 10); code = u.active === 'active' ? 0 : 3; }
    else if (sub === 'is-active') { x.out((u.active === 'active' ? 'active' : u.active) + '\n'); code = u.active === 'active' ? 0 : 3; }
    else if (sub === 'is-enabled') { x.out((u.enabled ? 'enabled' : 'disabled') + '\n'); code = u.enabled ? 0 : 1; }
    else if (sub === 'cat') { x.out('# ' + (u.builtin ? '/usr/lib/systemd/system/' + u.name + '.service' : u.path) + '\n' + (u.snap || u.file || '')); }
    else if (sub === 'start') { warn(); if (u.badFile && parseUnit(u.snap).ExecStart) u.badFile = false; if (u.active === 'failed') u.active = 'inactive'; unitStart(h, u); if (u.badFile) { x.err('Failed to start ' + u.name + '.service: Unit ' + u.name + '.service has a bad unit file setting.\nSee system logs and \'systemctl status ' + u.name + '.service\' for details.\n'); code = 1; } }
    else if (sub === 'stop') { warn(); unitStop(h, u); }
    else if (sub === 'restart' || sub === 'reload') {
      warn();
      if (u.name === 'ssh') { const e = sshdEff(h); if (e.bad.length) { u.active = 'failed'; jlog(h, 'ssh', 'sshd[' + (h.nextPid += 3) + ']', e.bad[0]); jlog(h, 'ssh', 'systemd[1]', 'ssh.service: Control process exited, code=exited, status=255/EXCEPTION'); jlog(h, 'ssh', 'systemd[1]', 'Failed to start ssh.service - OpenBSD Secure Shell server.'); x.err('Job for ssh.service failed because the control process exited with error code.\nSee "systemctl status ssh.service" and "journalctl -xeu ssh.service" for details.\n'); code = 1; return; } u.active = 'inactive'; unitStart(h, u); return; }
      unitStop(h, u, true); if (u.active === 'failed') u.active = 'inactive'; unitStart(h, u);
    }
    else if (sub === 'enable' || sub === 'disable') {
      warn();
      if (sub === 'enable') {
        if (!wantsBy) { x.err('The unit files have no installation config (WantedBy=, RequiredBy=, UpheldBy=,\nAlso=, or Alias= settings in the [Install] section, and DefaultInstance= for\ntemplate units). This means they are not meant to be enabled or disabled using systemctl.\n'); }
        else if (!u.enabled) { u.enabled = true; if (!u.builtin) { const d = sh.node('/etc/systemd/system/multi-user.target.wants'); if (d) d.c[u.name + '.service'] = fnode('→ ' + u.path, {owner: 'root'}); } x.err('Created symlink ' + wants + ' → ' + (u.builtin ? '/usr/lib/systemd/system/' : '/etc/systemd/system/') + u.name + '.service.\n'); }
        if (now) { if (u.active === 'failed') u.active = 'inactive'; unitStart(h, u); }
      } else {
        if (u.enabled) { u.enabled = false; const d = sh.node('/etc/systemd/system/multi-user.target.wants'); if (d) delete d.c[u.name + '.service']; x.err('Removed "' + wants + '".\n'); }
        if (now) unitStop(h, u);
      }
    }
    else { x.err('Unknown command verb \'' + sub + '\'.\n'); code = 1; }
  });
  sh.w.emit('svc', {h});
  return code;
});
lOnly('journalctl', (a, x) => {
  const sh = x.sh, h = sh.h;
  const ui = a.findIndex(v => v === '-u' || /^-[a-z]*u$/.test(v)), unit = ui >= 0 ? unitName(a[ui + 1] || '') : null;
  const ni = a.indexOf('-n'), n = ni >= 0 ? +a[ni + 1] : (a.some(v => /^-[a-z]*e/.test(v)) ? 30 : null);
  let js = h.journal.filter(j => !unit || j.unit === unit);
  if (n) js = js.slice(-n);
  if (!js.length) { x.out('-- No entries --\n'); }
  else js.forEach(j => x.out(jfmt(h, j) + '\n', /Failed|failed|error|Error|refused|Invalid/.test(j.msg) ? 'er' : ''));
  if (a.includes('-f')) {
    const p = lProc(sh, {cmd: 'journalctl ' + a.join(' '), label: 'journalctl -f'}); p.kind = 'fg';
    const from = h.journal.length;
    let seen = from;
    const off = setInterval(() => { if (!p.alive) { clearInterval(off); return; } while (seen < h.journal.length) { const j = h.journal[seen++]; if (!unit || j.unit === unit) sh.w.emit('tlog', {sh, text: jfmt(h, j)}); } }, 300);
    lBlock(sh, p, () => clearInterval(off));
  }
  return 0;
});
/* ---------- 端口：ss ---------- */
lOnly('ss', (a, x) => {
  const sh = x.sh, h = sh.h, fl = a.join('');
  if (!/l/.test(fl)) { x.out('Netid State  Recv-Q Send-Q Local Address:Port Peer Address:Port\n（模拟器：常用的是 ss -tlnp，只列正在“听”的端口）\n'); return 0; }
  x.out('State  Recv-Q Send-Q Local Address:Port  Peer Address:Port Process\n');
  lListeners(h).forEach(l => x.out('LISTEN 0      ' + (l.proc === 'python3' ? '5   ' : '4096') + '   ' + (l.addr + ':' + l.port).padStart(18) + '  ' + (l.addr.startsWith('[') ? '[::]:*' : '0.0.0.0:*').padEnd(17) + (/p/.test(fl) ? (sh.root_ ? 'users:(("' + l.proc + '",pid=' + (l.pid || 1) + ',fd=3))' : '') : '') + '\n'));
  return 0;
});
/* ---------- sshd -t ---------- */
lOnly('sshd', (a, x) => {
  const sh = x.sh; if (!sh.root_) { x.err('sshd: no hostkeys available -- exiting.\n'); return 1; }
  const e = sshdEff(sh.h);
  if (a.includes('-t')) { if (e.bad.length) { e.bad.forEach(b => x.err(b + '\n')); x.err('/etc/ssh/sshd_config: terminating, 1 bad configuration options\n'); return 255; } return 0; }
  if (a.includes('-T')) { x.out('port ' + e.port + '\npermitrootlogin ' + e.permitrootlogin + '\npubkeyauthentication ' + (e.pubkey ? 'yes' : 'no') + '\npasswordauthentication ' + (e.password ? 'yes' : 'no') + '\nkbdinteractiveauthentication no\nusepam yes\nx11forwarding yes\n'); return 0; }
  x.err('（模拟器的 sshd 只认 sshd -t 检查配置、sshd -T 印出最终生效的配置）\n'); return 1;
});
/* ---------- 防火墙：ufw ---------- */
lOnly('ufw', (a, x) => {
  const sh = x.sh, h = sh.h, U = h.ufw, sub = a[0];
  if (!sh.root_) { x.err('ERROR: You need to be root to run this script\n'); return 1; }
  const parse = t => { if (/^openssh$/i.test(t)) return {app: 'OpenSSH', label: 'OpenSSH'}; const m = (t || '').match(/^(\d+)(?:\/(tcp|udp))?$/); return m ? {port: +m[1], proto: m[2] || '', label: m[1] + (m[2] ? '/' + m[2] : '')} : null; };
  if (sub === 'status') {
    if (!U.on) { x.out('Status: inactive\n'); return 0; }
    x.out('Status: active\n' + (a[1] === 'verbose' ? 'Logging: on (low)\nDefault: deny (incoming), allow (outgoing), disabled (routed)\nNew profiles: skip\n' : '') + '\nTo                         Action      From\n--                         ------      ----\n');
    const rows = U.rules.map((r, i) => [r.label, r.act, 'Anywhere']).concat(U.rules.map(r => [r.label + ' (v6)', r.act, 'Anywhere (v6)']));
    rows.forEach((r, i) => x.out((a[1] === 'numbered' ? '[' + String(i + 1).padStart(2) + '] ' : '') + r[0].padEnd(27) + r[1].padEnd(12) + r[2] + '\n'));
    return 0;
  }
  if (sub === 'allow' || sub === 'deny' || sub === 'limit') {
    const r = parse(a[1]); if (!r) { x.err('ERROR: Could not find a profile matching \'' + (a[1] || '') + '\'\n'); return 1; }
    const act = sub === 'allow' ? 'ALLOW' : sub === 'deny' ? 'DENY' : 'LIMIT';
    const old = U.rules.find(q => q.label === r.label);
    if (old && old.act === act) { x.out('Skipping adding existing rule\nSkipping adding existing rule (v6)\n'); return 0; }
    if (old) U.rules.splice(U.rules.indexOf(old), 1);
    U.rules.push(Object.assign(r, {act: act === 'LIMIT' ? 'ALLOW' : act, label: r.label, limit: act === 'LIMIT'})); if (act === 'LIMIT') U.rules[U.rules.length - 1].act = 'LIMIT';
    x.out((old ? 'Rule updated' : 'Rules updated') + '\n' + (old ? 'Rule updated' : 'Rules updated') + ' (v6)\n'); sh.w.emit('fw', {h}); return 0;
  }
  if (sub === 'delete') { const r = parse(a[2] || a[1]); const k = U.rules.findIndex(q => r && q.label === r.label); if (k < 0) { x.err('Could not delete non-existent rule\nCould not delete non-existent rule (v6)\n'); return 1; } U.rules.splice(k, 1); x.out('Rule deleted\nRule deleted (v6)\n'); sh.w.emit('fw', {h}); return 0; }
  if (sub === 'default') { x.out('Default incoming policy changed to \'' + (a[1] || 'deny') + '\'\n(be sure to update your rules accordingly)\n'); return 0; }
  if (sub === 'disable') { U.on = false; x.out('Firewall stopped and disabled on system startup\n'); sh.w.emit('fw', {h}); return 0; }
  if (sub === 'enable') {
    if (U.on) { x.out('Firewall is active and enabled on system startup\n'); return 0; }
    const go = out => { U.on = true; out('Firewall is active and enabled on system startup\n'); sh.w.emit('fw', {h}); };
    if (!x.tty) { go(x.out); return 0; }
    sh.ask('Command may disrupt existing ssh connections. Proceed with operation (y|n)? ', (s, c) => x.out(s, c), (ans, out) => { if (/^y/i.test(ans.trim())) go(out); else out('Aborted\n'); });
    return 0;
  }
  x.err('（模拟器的 ufw 认识 status、allow、deny、limit、delete、default、enable、disable）\n'); return 1;
});

/* ---------- 软件包：apt ---------- */
const APT = {
  'python3-venv': ['3.12.3-0ubuntu2', ['python3.12-venv', 'python3-pip-whl', 'python3-setuptools-whl']],
  'python3-pip': ['24.0+dfsg-1ubuntu1.1', ['python3-wheel', 'python3-setuptools']],
  'docker.io': ['26.1.3-0ubuntu1~24.04.1', ['bridge-utils', 'containerd', 'dns-root-data', 'dnsmasq-base', 'pigz', 'runc', 'ubuntu-fan']],
  htop: ['3.3.0-4build1', []], tmux: ['3.4-1ubuntu0.1', []], tree: ['2.1.1-2ubuntu3', []], 'fail2ban': ['1.0.2-3ubuntu0.1', ['python3-pyinotify', 'whois']], nginx: ['1.24.0-2ubuntu7.1', ['nginx-common']], 'unattended-upgrades': ['2.9.1+nmu4ubuntu1', []], 'openssh-server': ['1:9.6p1-3ubuntu13.5', []], git: ['1:2.43.0-1ubuntu7.1', []], curl: ['8.5.0-2ubuntu10.4', []]
};
function aptInstalled(h, pk){
  h.pkgs.add(pk);
  if (pk === 'docker.io') { h.docker = h.docker || {images: {}, ps: [], n: 0}; h.groups.docker = h.groups.docker || []; h.units.docker = {name: 'docker', builtin: true, desc: 'Docker Application Container Engine', active: 'active', enabled: true, pid: (h.nextPid += 13), since: lnow(h.w)}; }
  if (pk === 'nginx') h.units.nginx = {name: 'nginx', builtin: true, desc: 'A high performance web server and a reverse proxy server', active: 'active', enabled: true, pid: (h.nextPid += 13), since: lnow(h.w)};
  if (pk === 'fail2ban') h.units.fail2ban = {name: 'fail2ban', builtin: true, desc: 'Fail2Ban Service', active: 'active', enabled: true, pid: (h.nextPid += 13), since: lnow(h.w)};
}
SH.cmds['apt-get'] = (a, x) => SH.cmds.apt(a, x);
lOnly('apt', (a, x) => {
  const sh = x.sh, h = sh.h, sub = a[0], yes = a.includes('-y') || a.includes('--yes');
  const pk = a.slice(1).filter(v => !v.startsWith('-'));
  const lockErr = () => { x.err('E: Could not open lock file /var/lib/dpkg/lock-frontend - open (13: Permission denied)\nE: Unable to acquire the dpkg frontend lock (/var/lib/dpkg/lock-frontend), are you root?\n'); return 100; };
  const pre = 'Reading package lists... Done\nBuilding dependency tree... Done\nReading state information... Done\n';
  if (sub === 'update') {
    if (!sh.root_) { x.err('Reading package lists... Done\nE: Could not open lock file /var/lib/apt/lists/lock - open (13: Permission denied)\nE: Unable to lock directory /var/lib/apt/lists/\n'); return 100; }
    x.out('Hit:1 http://ports.ubuntu.com/ubuntu-ports noble InRelease\nGet:2 http://ports.ubuntu.com/ubuntu-ports noble-updates InRelease [126 kB]\nGet:3 http://ports.ubuntu.com/ubuntu-ports noble-backports InRelease [126 kB]\nGet:4 http://ports.ubuntu.com/ubuntu-ports noble-security InRelease [126 kB]\nFetched 378 kB in 2s (189 kB/s)\n' + pre + (h.upgradable ? h.upgradable + ' packages can be upgraded. Run \'apt list --upgradable\' to see them.\n' : 'All packages are up to date.\n'));
    h.aptUpdated = true; return 0;
  }
  if (sub === 'list') { if (a.includes('--upgradable')) { x.out('Listing... Done\n'); ['openssh-server/noble-updates 1:9.6p1-3ubuntu13.8 arm64 [upgradable from: 1:9.6p1-3ubuntu13.5]', 'libssl3t64/noble-updates 3.0.13-0ubuntu3.6 arm64 [upgradable from: 3.0.13-0ubuntu3.4]', 'linux-image-generic/noble-updates 6.8.0-51.52 arm64 [upgradable from: 6.8.0-49.49]'].slice(0, Math.min(3, h.upgradable)).forEach(l => x.out(l + '\n')); if (h.upgradable > 3) x.out('…（还有 ' + (h.upgradable - 3) + ' 个）\n'); return 0; } x.out('Listing... Done\n'); [...h.pkgs].sort().forEach(p => x.out(p + '/noble,now ' + ((APT[p] || ['1.0'])[0]) + ' arm64 [installed]\n')); return 0; }
  if (sub === 'search' || sub === 'show') { x.out('Sorting... Done\nFull Text Search... Done\n'); Object.keys(APT).filter(k => k.includes(pk[0] || '')).forEach(k => x.out(k + '/noble ' + APT[k][0] + ' arm64\n\n')); return 0; }
  if (sub === 'upgrade' || sub === 'full-upgrade') {
    if (!sh.root_) return lockErr();
    if (!h.upgradable) { x.out(pre + 'Calculating upgrade... Done\n0 upgraded, 0 newly installed, 0 to remove and 0 not upgraded.\n'); return 0; }
    const go = out => { out('Get:1 http://ports.ubuntu.com/ubuntu-ports noble-updates/main arm64 openssh-server arm64 1:9.6p1-3ubuntu13.8 [510 kB]\n…\nSetting up openssh-server (1:9.6p1-3ubuntu13.8) ...\n…\nProcessing triggers for man-db (2.12.0-4build2) ...\n'); const n = h.upgradable; h.upgradable = 0; if (n >= 10) out('\nPending kernel upgrade!\nRunning kernel version:\n  6.8.0-49-generic\nDiagnostics:\n  The currently running kernel version is not the expected kernel version 6.8.0-51-generic.\n\nRestarting the system to load the new kernel will not be handled automatically, so you should consider rebooting.\n'); h.needReboot = n >= 10; };
    x.out(pre + 'Calculating upgrade... Done\nThe following packages will be upgraded:\n  libssl3t64 linux-image-generic openssh-server …\n' + h.upgradable + ' upgraded, 0 newly installed, 0 to remove and 0 not upgraded.\nNeed to get 98.4 MB of archives.\nAfter this operation, 312 MB of additional disk space will be used.\n');
    if (yes) { go(x.out); return 0; }
    sh.ask('Do you want to continue? [Y/n] ', (s, c) => x.out(s, c), (ans, out) => { if (ans.trim() && !/^y/i.test(ans.trim())) { out('Abort.\n'); return; } go(out); });
    return 0;
  }
  if (sub === 'install' || sub === 'remove' || sub === 'purge') {
    if (!pk.length) { x.out(pre + '0 upgraded, 0 newly installed, 0 to remove and ' + h.upgradable + ' not upgraded.\n'); return 0; }
    if (!sh.root_) return lockErr();
    const bad = pk.find(p => !APT[p] && !/^python3\.12-venv$/.test(p)); if (bad) { x.err(pre + 'E: Unable to locate package ' + bad + '\n'); return 100; }
    const names = pk.map(p => p === 'python3.12-venv' ? 'python3-venv' : p);
    if (sub !== 'install') { const have = names.filter(p => h.pkgs.has(p)); if (!have.length) { x.out(pre + 'Package \'' + names[0] + '\' is not installed, so not removed\n0 upgraded, 0 newly installed, 0 to remove and ' + h.upgradable + ' not upgraded.\n'); return 0; } have.forEach(p => { h.pkgs.delete(p); if (p === 'docker.io') { delete h.units.docker; h.docker = null; } }); x.out(pre + 'The following packages will be REMOVED:\n  ' + have.join(' ') + '\n0 upgraded, 0 newly installed, ' + have.length + ' to remove and ' + h.upgradable + ' not upgraded.\nRemoving ' + have[0] + ' ...\n'); return 0; }
    const fresh = names.filter(p => !h.pkgs.has(p));
    names.filter(p => h.pkgs.has(p)).forEach(p => x.out((fresh.length ? '' : pre) + p + ' is already the newest version (' + APT[p][0] + ').\n'));
    if (!fresh.length) { x.out('0 upgraded, 0 newly installed, 0 to remove and ' + h.upgradable + ' not upgraded.\n'); return 0; }
    const deps = [].concat(...fresh.map(p => APT[p][1])).filter(d => !h.pkgs.has(d));
    const all = fresh.concat(deps).sort();
    const go = out => { all.forEach(p => out('Setting up ' + p + ' (' + ((APT[p] || ['1.0'])[0]) + ') ...\n')); if (fresh.includes('docker.io')) out('Created symlink /etc/systemd/system/multi-user.target.wants/docker.service → /usr/lib/systemd/system/docker.service.\nCreated symlink /etc/systemd/system/sockets.target.wants/docker.socket → /usr/lib/systemd/system/docker.socket.\n'); out('Processing triggers for man-db (2.12.0-4build2) ...\n'); fresh.forEach(p => aptInstalled(h, p)); deps.forEach(d => h.pkgs.add(d)); sh.w.emit('apt', {h, pk: fresh}); };
    x.out(pre + (deps.length ? 'The following additional packages will be installed:\n  ' + deps.join(' ') + '\n' : '') + 'The following NEW packages will be installed:\n  ' + all.join(' ') + '\n0 upgraded, ' + all.length + ' newly installed, 0 to remove and ' + h.upgradable + ' not upgraded.\nNeed to get ' + (fresh.includes('docker.io') ? '78.6 MB' : (0.3 + all.length * .7).toFixed(1) + ' MB') + ' of archives.\nAfter this operation, ' + (fresh.includes('docker.io') ? '290 MB' : (1 + all.length * 2.1).toFixed(1) + ' MB') + ' of additional disk space will be used.\n');
    if (yes) { go(x.out); return 0; }
    sh.ask('Do you want to continue? [Y/n] ', (s, c) => x.out(s, c), (ans, out) => { if (ans.trim() && !/^y/i.test(ans.trim())) { out('Abort.\n'); return; } go(out); });
    return 0;
  }
  x.err('（模拟器的 apt 认识 update、upgrade、install、remove、list、search）\n'); return 1;
});
/* 没装的命令：Ubuntu 会告诉你装哪个包 */
function lNeed(sh, x, cmd, pkg){ if (sh.h.pkgs.has(pkg)) return false; x.err('Command \'' + cmd + '\' not found, but can be installed with:\n\nsudo apt install ' + pkg + '\n'); return true; }
lOnly('htop', (a, x) => { if (lNeed(x.sh, x, 'htop', 'htop')) return 127; x.out('（htop 在真终端里占满屏幕：上面是每个 CPU 和内存的条，下面是进程列表，按 q 退出）\n', 'dm'); return 0; });

/* ---------- 重启 ---------- */
function bootHost(h){
  h.boots++; h.bootTick = h.w.ticks || 0;
  (h.procs || []).forEach(p => p.alive = false); h.procs = [];
  h.tmux = {};
  jlog(h, '', 'kernel', '-- Boot ' + lhex(32) + ' --');
  Object.values(h.units).forEach(u => { u.active = 'inactive'; u.listen = null; u.restarts = 0; if (!u.builtin) { const f = loginShell(h.w, h.key, 'root').node(u.path); u.snap = f ? f.s : null; u.file = u.snap; } });
  Object.values(h.units).forEach(u => { if (u.enabled) unitStart(h, u); });
  if (h.docker) h.docker.ps.forEach(c => { c.up = c.up && /^(always|unless-stopped)$/.test(c.restart || '') && h.units.docker && h.units.docker.active === 'active'; if (c.up) c.pid = (h.nextPid += 7); else c.exited = c.exited || lnow(h.w); });
  h.needReboot = false;
  h.w.emit('boot', {h});
}
SH.cmds.reboot = SH.cmds.shutdown = function(a, x){
  const sh = x.sh, h = sh.h;
  if (h.style === 'mac') { x.err('（模拟器不让你重启 Mac）\n'); return 1; }
  if (!sh.root_) { x.err('Call to Reboot failed: Access denied\n'); return 1; }
  if (h.key === 'vm' && h.lima) { x.out('（Lima 虚拟机重启：模拟器里直接重启好了）\n', 'dm'); bootHost(h); return 0; }
  bootHost(h);
  x.out('\nBroadcast message from root@' + h.name + ' on pts/1 (' + ltime(h.w) + '):\n\nThe system will reboot now!\n\n');
  x.out('Connection to ' + (sh.connName || h.ip) + ' closed by remote host.\n\u0004');
  return 0;
};

/* ---------- tmux（终端里的简化版；分屏的样子看第十七章的装置） ---------- */
function tmuxSrv(sh){ const h = sh.h; if (!h.tmux) h.tmux = {}; return h.tmux; }
SH.cmds.tmux = function(a, x){
  const sh = x.sh, h = sh.h, mac = h.style === 'mac';
  if (!mac && lNeed(sh, x, 'tmux', 'tmux')) return 127;
  const T = tmuxSrv(sh), sub = a[0] || 'new';
  const uid = sh.root_ ? 0 : 1000;
  const name = (() => { const i = a.indexOf('-s'), j = a.indexOf('-t'); return i >= 0 ? a[i + 1] : j >= 0 ? a[j + 1] : null; })();
  if (sh.tmuxIn && /^(new|new-session|attach|a|attach-session)$/.test(sub)) { x.err('sessions should be nested with care, unset $TMUX to force\n'); return 1; }
  if (sub === 'ls' || sub === 'list-sessions') {
    const ks = Object.keys(T); if (!ks.length) { x.err('no server running on /tmp/tmux-' + uid + '/default\n'); return 1; }
    ks.forEach(k => x.out(k + ': ' + T[k].wins + ' windows (created ' + T[k].created + ')' + (T[k].attached ? ' (attached)' : '') + '\n')); return 0;
  }
  if (sub === 'new' || sub === 'new-session') {
    const n = name || String(Object.keys(T).length);
    if (T[n]) { x.err('duplicate session: ' + n + '\n'); return 1; }
    T[n] = {name: n, wins: 1, created: ltime(sh.w), procs: [], attached: sh};
    if (a.includes('-d')) { T[n].attached = null; return 0; }
    sh.tmuxIn = n; x.out('（进入了 tmux 会话 ' + n + '：真终端里屏幕会清空，最下面多一条绿色的状态栏 [' + n + '] 0:bash*。在这里跑的程序，断网也不会死。离开但不关掉：按 Ctrl-b 再按 d）\n', 'dm');
    return 0;
  }
  if (sub === 'attach' || sub === 'a' || sub === 'attach-session') {
    const ks = Object.keys(T); if (!ks.length) { x.err('no sessions\n'); return 1; }
    const n = name || ks[ks.length - 1];
    if (!T[n]) { x.err('can\'t find session: ' + n + '\n'); return 1; }
    const s = T[n]; s.attached = sh; sh.tmuxIn = n;
    x.out('（回到了 tmux 会话 ' + n + '）\n', 'dm');
    const p = s.procs.find(p => p.alive);
    if (p) { x.out(p.logs.slice(-12).join('\n') + (p.logs.length ? '\n' : '')); p.sh = sh; lBlock(sh, p, out => { out('bye\n'); }); }
    return 0;
  }
  if (sub === 'detach' || sub === 'detach-client') { if (!sh.tmuxIn) { x.err('no current client\n'); return 1; } const s = T[sh.tmuxIn]; x.out('[detached (from session ' + sh.tmuxIn + ')]\n'); if (s) s.attached = null; sh.tmuxIn = null; return 0; }
  if (sub === 'kill-session') { const n = name || sh.tmuxIn; if (!T[n]) { x.err('can\'t find session: ' + n + '\n'); return 1; } T[n].procs.forEach(p => p.alive = false); delete T[n]; if (sh.tmuxIn === n) { sh.tmuxIn = null; x.out('[exited]\n'); } return 0; }
  x.err('（模拟器的 tmux 认识 new -s 名字、ls、attach -t 名字、detach、kill-session -t 名字）\n'); return 1;
};
const _exit0 = SH.cmds.exit;
SH.cmds.exit = function(a, x){ const sh = x.sh; if (sh.tmuxIn) { const T = sh.h.tmux || {}; const s = T[sh.tmuxIn]; if (s) { s.procs.forEach(p => p.alive = false); delete T[sh.tmuxIn]; } sh.tmuxIn = null; x.out('[exited]\n'); return 0; } return _exit0(a, x); };
const _shRun = Shell.prototype.run;
Shell.prototype.run = function(line, out){
  if (!this.pending && /^\s*(\^B ?d|C-b d)\s*$/.test(line)) { if (this.tmuxIn) { const s = (this.h.tmux || {})[this.tmuxIn]; out('[detached (from session ' + this.tmuxIn + ')]\n'); if (s) s.attached = null; this.tmuxIn = null; } else out('（不在 tmux 里：Ctrl-b d 只在 tmux 会话里有用）\n', 'dm'); return; }
  return _shRun.call(this, line, out);
};
/* 断开连接时，tmux 会话里的程序不受影响；如果正连着某个会话，只是断开（detach） */
const _lLogout0 = lLogout;
lLogout = function(nsh, drop){ if (nsh.tmuxIn) { const s = (nsh.h.tmux || {})[nsh.tmuxIn]; if (s) s.attached = null; nsh.tmuxIn = null; } return _lLogout0(nsh, drop); };

/* ---------- 容器：docker ---------- */
const DK_NAMES = ['eager_turing', 'brave_hopper', 'quirky_lovelace', 'sleepy_ritchie', 'jolly_babbage', 'calm_knuth'];
function dkAgo(w, t){ const s = Math.max(1, Math.round((lnow(w) - t) / 1000)); return s < 60 ? s + ' seconds ago' : Math.round(s / 60) + ' minutes ago'; }
function dkParseFile(s){ const o = {from: null, workdir: '/', copy: false, cmd: null, expose: null, run: []}; (s || '').split('\n').forEach(l => { const m = l.trim().match(/^(\w+)\s+(.*)$/); if (!m || l.trim().startsWith('#')) return; const k = m[1].toUpperCase(), v = m[2].trim(); if (k === 'FROM') o.from = v; else if (k === 'WORKDIR') o.workdir = v; else if (k === 'COPY') o.copy = v; else if (k === 'CMD') { try { o.cmd = JSON.parse(v); } catch (e) { o.cmd = v.split(/\s+/); o.shellForm = true; } } else if (k === 'EXPOSE') o.expose = v; else if (k === 'RUN') o.run.push(v); }); return o; }
function dkCan(sh, x){
  const h = sh.h;
  if (h.style === 'mac') { x.err('zsh: command not found: docker\n（Mac 上要装 Docker Desktop 或 OrbStack 才有 docker 命令。模拟器里请先 ssh 到 lab，在那台 Linux 上装）\n'); return false; }
  if (lNeed(sh, x, 'docker', 'docker.io')) return false;
  if (!sh.root_ && !(sh.groups && sh.groups.has('docker'))) { x.err('permission denied while trying to connect to the Docker daemon socket at unix:///var/run/docker.sock: Get "http://%2Fvar%2Frun%2Fdocker.sock/v1.45/containers/json": dial unix /var/run/docker.sock: connect: permission denied\n'); return false; }
  return true;
}
SH.cmds.docker = function(a, x){
  const sh = x.sh, h = sh.h;
  if (a[0] === '--version' || a[0] === '-v') { if (h.style === 'mac' || !h.pkgs.has('docker.io')) return dkCan(sh, x) ? 0 : 127; x.out('Docker version 26.1.3, build 26.1.3-0ubuntu1~24.04.1\n'); return 0; }
  if (!dkCan(sh, x)) return h.pkgs.has('docker.io') ? 1 : 127;
  const D = h.docker, sub = a[0], w = sh.w;
  const find = k => D.ps.find(c => c.name === k || c.id.startsWith(k));
  if (sub === 'images' || sub === 'image' && a[1] === 'ls') {
    x.out('REPOSITORY   TAG         IMAGE ID       CREATED          SIZE\n');
    Object.values(D.images).forEach(i => x.out(i.repo.padEnd(13) + i.tag.padEnd(12) + i.id.slice(0, 12) + '   ' + (i.t ? dkAgo(w, i.t) : '2 weeks ago').padEnd(17) + i.size + '\n'));
    return 0;
  }
  if (sub === 'build') {
    const ti = a.indexOf('-t'), tag = ti >= 0 ? a[ti + 1] : null, ctx = a.filter((v, i) => !v.startsWith('-') && a[i - 1] !== '-t')[1] || '.';
    const dir = sh.abs(ctx), df = sh.node(dir + '/Dockerfile');
    if (!df) { x.err('[+] Building 0.0s (1/1) FINISHED\n => [internal] load build definition from Dockerfile                        0.0s\n => => transferring dockerfile: 2B                                           0.0s\nERROR: failed to solve: failed to read dockerfile: open Dockerfile: no such file or directory\n'); return 1; }
    const f = dkParseFile(df.s);
    if (!f.from) { x.err('ERROR: failed to solve: dockerfile parse error on line 1: unknown instruction: ' + (df.s.trim().split(/\s/)[0] || '') + '\n'); return 1; }
    if (!/^python:3\.\d+(-slim)?$|^ubuntu(:\d+\.\d+)?$/.test(f.from)) { x.err('ERROR: failed to solve: ' + f.from + ': failed to resolve source metadata for docker.io/library/' + f.from + ': docker.io/library/' + f.from + ': not found\n（模拟器只认 python:3.12-slim 这类和 ubuntu:24.04）\n'); return 1; }
    const ign = sh.node(dir + '/.dockerignore'), ignored = ign ? ign.s.split('\n').map(s => s.trim()).filter(Boolean) : [];
    const files = {}; const walk = (n, rel) => Object.keys(n.c).forEach(k => { const r = rel ? rel + '/' + k : k; if (ignored.some(p => r === p.replace(/\/$/, '') || r.startsWith(p.replace(/\/$/, '') + '/') || globRe(p).test(k))) return; const c = n.c[k]; if (c.t === 'd') walk(c, r); else files[r] = c.s; }); walk(sh.node(dir), '');
    const pulled = !!D.images[f.from];
    const steps = [' => [internal] load build definition from Dockerfile                        0.0s', ' => [internal] load metadata for docker.io/library/' + f.from + '                 ' + (pulled ? '0.1s' : '1.8s'), ' => [internal] load .dockerignore                                           0.0s', ' => [internal] load build context                                           0.1s', ' => => transferring context: ' + Math.round(Object.values(files).join('').length / 100) / 10 + 'kB                                      0.0s', ' => ' + (pulled ? 'CACHED ' : '') + '[1/' + (2 + (f.copy ? 1 : 0) + f.run.length) + '] FROM docker.io/library/' + f.from + '                  ' + (pulled ? '0.0s' : '6.2s')];
    let k = 2; steps.push(' => [' + k++ + '/' + (2 + (f.copy ? 1 : 0) + f.run.length) + '] WORKDIR ' + f.workdir + '                                                   0.1s');
    if (f.copy) steps.push(' => [' + k++ + '/' + (2 + (f.copy ? 1 : 0) + f.run.length) + '] COPY ' + f.copy + '                                                     0.0s');
    f.run.forEach(r => steps.push(' => [' + k++ + '/' + (2 + (f.copy ? 1 : 0) + f.run.length) + '] RUN ' + r.slice(0, 40) + '   1.4s'));
    steps.push(' => exporting to image                                                      0.1s', ' => => writing image sha256:' + lhex(64).slice(0, 40) + '…   0.0s', ' => => naming to docker.io/library/' + (tag || '<none>') + (tag && !tag.includes(':') ? ':latest' : '') + '                            0.0s');
    x.out('[+] Building ' + (pulled ? '1.1' : '9.4') + 's (' + (steps.length - 3) + '/' + (steps.length - 3) + ') FINISHED\n' + steps.join('\n') + '\n');
    if (!pulled) D.images[f.from] = {repo: f.from.split(':')[0], tag: f.from.split(':')[1] || 'latest', id: lhex(64), size: f.from.startsWith('python') ? '125MB' : '101MB', t: null, files: {}, cmd: ['python3'], base: true};
    if (tag) { const [repo, tg] = tag.split(':'); D.images[repo + ':' + (tg || 'latest')] = {repo, tag: tg || 'latest', id: lhex(64), size: f.from.startsWith('python') ? '131MB' : '107MB', t: lnow(w), files, cmd: f.cmd, workdir: f.workdir, from: f.from, shellForm: f.shellForm}; }
    w.emit('docker', {h}); return 0;
  }
  if (sub === 'pull') { const im = a[1] || ''; if (!/^python:3\.\d+(-slim)?$|^ubuntu(:\d+\.\d+)?$/.test(im)) { x.err('Error response from daemon: pull access denied for ' + im + ', repository does not exist or may require \'docker login\'\n（模拟器只认 python:3.12-slim 和 ubuntu:24.04）\n'); return 1; } x.out((im.includes(':') ? im.split(':')[1] : 'latest') + ': Pulling from library/' + im.split(':')[0] + '\n' + lhex(12) + ': Pull complete\nDigest: sha256:' + lhex(64) + '\nStatus: Downloaded newer image for ' + im + '\ndocker.io/library/' + im + '\n'); D.images[im] = {repo: im.split(':')[0], tag: im.split(':')[1] || 'latest', id: lhex(64), size: im.startsWith('python') ? '125MB' : '101MB', files: {}, cmd: im.startsWith('ubuntu') ? ['/bin/bash'] : ['python3'], base: true}; return 0; }
  if (sub === 'run') {
    let i = 1; const o = {d: false, rm: false, it: false, name: null, p: null, restart: null};
    while (i < a.length && a[i].startsWith('-')) { const v = a[i]; if (v === '-d' || v === '--detach') o.d = true; else if (v === '--rm') o.rm = true; else if (/^-[it]+$/.test(v)) o.it = true; else if (v === '--name') o.name = a[++i]; else if (v === '-p' || v === '--publish') o.p = a[++i]; else if (v === '--restart') o.restart = a[++i]; else if (/^-[dit]+$/.test(v)) { o.d = v.includes('d'); o.it = /i|t/.test(v); } i++; }
    const imName = a[i]; if (!imName) { x.err('"docker run" requires at least 1 argument.\n'); return 1; }
    const key = imName.includes(':') ? imName : imName + ':latest';
    let im = D.images[key];
    if (!im) { if (/^python:3\.\d+(-slim)?$|^ubuntu(:\d+\.\d+)?$/.test(imName)) { x.err('Unable to find image \'' + key + '\' locally\n'); SH.cmds.docker(['pull', imName], x); im = D.images[imName]; } else { x.err('Unable to find image \'' + key + '\' locally\ndocker: Error response from daemon: pull access denied for ' + imName.split(':')[0] + ', repository does not exist or may require \'docker login\': denied: requested access to the resource is denied.\nSee \'docker run --help\'.\n'); return 125; } }
    if (o.name && D.ps.some(c => c.name === o.name)) { const c = D.ps.find(c => c.name === o.name); x.err('docker: Error response from daemon: Conflict. The container name "/' + o.name + '" is already in use by container "' + c.id + '". You have to remove (or rename) that container to be able to reuse that name.\nSee \'docker run --help\'.\n'); return 125; }
    let pub = null;
    if (o.p) { const m = o.p.split(':'); const hp = +m[m.length - 2], cp = +m[m.length - 1], addr = m.length > 2 ? m[0] : '0.0.0.0'; if (lListeners(h).some(l => l.port === hp)) { x.err('docker: Error response from daemon: driver failed programming external connectivity on endpoint ' + (o.name || 'x') + ' (' + lhex(64) + '): Bind for ' + addr + ':' + hp + ' failed: port is already allocated.\n'); return 125; } pub = {addr, hp, cp}; }
    const cmd = a.slice(i + 1).length ? a.slice(i + 1) : (im.cmd || []);
    const c = {id: lhex(64), name: o.name || DK_NAMES[D.n++ % DK_NAMES.length], image: imName, cmd, cmdline: cmd.join(' '), created: lnow(w), up: true, pub, logs: [], restart: o.restart, pid: (h.nextPid += 7)};
    const isServe = cmd[0] === 'python3' && cmd[1] === '-m' && cmd[2] === 'carpath' && cmd[3] === 'serve';
    if (isServe) {
      if (!im.files['carpath/web.py']) { c.up = false; c.code = 1; c.logs.push('/usr/local/bin/python3: No module named carpath'); }
      else { const s = lParseServe(cmd.slice(1), sh); c.app = 'carpath'; c.bindIn = s.host === 'localhost' ? '127.0.0.1' : s.host; c.inPort = s.port; c.logs.push('serving on http://' + s.host + ':' + s.port + '  (Ctrl-C 停止)'); if (pub && pub.cp !== s.port) c.app = null; }
    } else if (/^(bash|\/bin\/bash|sh)$/.test(cmd[0])) {
      if (!o.it) { c.up = false; c.code = 0; }
      else {
        const ck = 'ctr' + c.id.slice(0, 6), ch = linuxHost(w, ck, {name: c.id.slice(0, 12), user: 'root', upgradable: 0});
        ch.units = {}; ch.pkgs = new Set(); ch.container = true;
        const nsh = loginShell(w, ck, 'root'); nsh.connName = 'container';
        nsh.onLogout = () => { c.up = false; c.code = 0; c.exited = lnow(w); delete w.hosts[ck]; if (o.rm) D.ps.splice(D.ps.indexOf(c), 1); };
        D.ps.push(c); sh._push = nsh; return 0;
      }
    } else if (cmd[0] === 'python3' && cmd.length === 1) { c.up = false; c.code = 0; }
    else { c.up = false; c.code = 127; c.logs.push('docker: Error response from daemon: failed to create task for container: exec: "' + cmd[0] + '": executable file not found in $PATH'); }
    if (!o.rm || c.up) D.ps.push(c);
    if (!c.up) { c.exited = lnow(w); if (c.logs.length) c.logs.forEach(l => x.err(l + '\n')); if (o.d) x.out(c.id + '\n'); return c.code || 0; }
    if (o.d) { x.out(c.id + '\n'); w.emit('docker', {h}); return 0; }
    // 前台跑：日志直接印出来，Ctrl-C 停掉
    x.out(c.logs.join('\n') + '\n');
    const p = lProc(sh, {cmd: 'docker run ' + imName, label: '容器'}); p.kind = 'fg';
    const n0 = c.logs.length; let seen = n0;
    const iv = setInterval(() => { if (!p.alive) { clearInterval(iv); return; } while (seen < c.logs.length) sh.w.emit('tlog', {sh, text: c.logs[seen++]}); }, 250);
    lBlock(sh, p, out => { clearInterval(iv); out('bye\n'); c.up = false; c.code = 0; c.exited = lnow(w); if (o.rm) D.ps.splice(D.ps.indexOf(c), 1); w.emit('docker', {h}); });
    w.emit('docker', {h}); return 0;
  }
  if (sub === 'ps') {
    const all = a.includes('-a') || a.includes('--all');
    x.out('CONTAINER ID   IMAGE     COMMAND                  CREATED          STATUS                     PORTS                                       NAMES\n');
    D.ps.filter(c => all || c.up).forEach(c => { const cmdS = ('"' + c.cmdline.slice(0, 20) + (c.cmdline.length > 20 ? '…' : '') + '"').padEnd(25); x.out(c.id.slice(0, 12) + '   ' + c.image.padEnd(10) + cmdS + dkAgo(w, c.created).padEnd(17) + (c.up ? 'Up ' + dkAgo(w, c.created).replace(' ago', '') : 'Exited (' + (c.code || 0) + ') ' + dkAgo(w, c.exited || c.created)).padEnd(27) + (c.up && c.pub ? (c.pub.addr + ':' + c.pub.hp + '->' + c.pub.cp + '/tcp' + (c.pub.addr === '0.0.0.0' ? ', :::' + c.pub.hp + '->' + c.pub.cp + '/tcp' : '')).padEnd(44) : ''.padEnd(44)) + c.name + '\n'); });
    return 0;
  }
  if (sub === 'logs') { const c = find(a.filter(v => !v.startsWith('-'))[1] || ''); if (!c) { x.err('Error response from daemon: No such container: ' + (a[1] || '') + '\n'); return 1; } x.out(c.logs.join('\n') + (c.logs.length ? '\n' : '')); return 0; }
  if (sub === 'stop' || sub === 'start' || sub === 'restart') { const k = a[1] || '', c = find(k); if (!c) { x.err('Error response from daemon: No such container: ' + k + '\n'); return 1; } if (sub === 'stop') { if (c.up && c.app) c.logs.push(''); c.up = false; c.code = 137; c.exited = lnow(w); } else { c.up = true; c.created = c.created; c.pid = (h.nextPid += 7); } x.out(k + '\n'); w.emit('docker', {h}); return 0; }
  if (sub === 'rm') { const f = a.includes('-f'), k = a.filter(v => !v.startsWith('-'))[1] || '', c = find(k); if (!c) { x.err('Error response from daemon: No such container: ' + k + '\n'); return 1; } if (c.up && !f) { x.err('Error response from daemon: cannot remove container "/' + c.name + '": container is running: stop the container before removing or force remove\n'); return 1; } D.ps.splice(D.ps.indexOf(c), 1); x.out(k + '\n'); w.emit('docker', {h}); return 0; }
  if (sub === 'rmi') { const k = a[1] || '', key = k.includes(':') ? k : k + ':latest'; if (!D.images[key]) { x.err('Error response from daemon: No such image: ' + key + '\n'); return 1; } if (D.ps.some(c => c.image === k || c.image === key)) { x.err('Error response from daemon: conflict: unable to remove repository reference "' + k + '" (must force) - container ' + D.ps.find(c => c.image === k || c.image === key).id.slice(0, 12) + ' is using its referenced image ' + D.images[key].id.slice(0, 12) + '\n'); return 1; } x.out('Untagged: ' + key + '\nDeleted: sha256:' + D.images[key].id + '\n'); delete D.images[key]; return 0; }
  x.err('（模拟器的 docker 认识 build、images、run、ps、logs、stop、start、rm、rmi、pull、--version）\n'); return 1;
};

/* ---------- 一个小浏览器：显示 carpath 的网页 ---------- */
function cpGridSvg(){
  const rows = CP_RUN.astar.out.split('\n').filter(l => /^[S.#*G@ ]+$/.test(l) && l.length > 20).map(l => l.split(' '));
  const k = 16;
  let s = '<svg viewBox="0 0 ' + (rows[0].length * k) + ' ' + (rows.length * k) + '" role="img" aria-label="carpath 网页上的地图和路">';
  rows.forEach((r, i) => r.forEach((c, j) => { s += '<rect x="' + (j * k) + '" y="' + (i * k) + '" width="' + (k - 1) + '" height="' + (k - 1) + '" fill="' + (c === '#' ? '#5b544a' : '#f3ebda') + '"/>'; if (c === '*' || c === 'S' || c === 'G') s += '<rect x="' + (j * k + k / 3) + '" y="' + (i * k + k / 3) + '" width="' + (k / 3) + '" height="' + (k / 3) + '" fill="' + (c === '*' ? '#e0a24f' : '#9b2f4e') + '"/>'; }));
  return s + '</svg>';
}
function miniBrowser(box, getSh, url0){
  box.innerHTML = '<div class="mbr"><div class="mbar"><i></i><i></i><i></i><input type="text" aria-label="网址" value="' + esc(url0 || 'http://127.0.0.1:8000/') + '"><button class="btn">打开</button></div><div class="mbody"></div></div>';
  const inp = $('input', box), body = $('.mbody', box);
  const go = () => {
    let u = inp.value.trim(); if (!/^https?:\/\//.test(u)) u = 'http://' + u;
    const r = lHttp(getSh(), u, 'GET');
    if (r.err === 'url') body.innerHTML = '<p class="mx">网址写错了。</p>';
    else if (r.err) body.innerHTML = '<div class="mx"><b>无法连接服务器</b><p>' + ({refused: '那台机器上没有程序在“听” ' + r.port + ' 号端口（Connection refused）。', timeout: '等了很久没有回应：机器关着、地址不对，或者被防火墙挡住了（timed out）。', nohost: '找不到 ' + esc(r.host) + ' 这台机器。', reset: '连上了，但对方马上挂断（Connection reset）。容器里的程序可能只听着容器自己的 127.0.0.1。'}[r.err] || '对方没有回网页。') + '</p></div>';
    else if (r.page) body.innerHTML = '<div class="mpage"><h5>小车找路</h5><p><select disabled><option>astar</option></select> 路长 28 格，看过 84 格</p>' + cpGridSvg() + '</div>';
    else body.innerHTML = '<pre class="mraw">' + esc(r.body) + '</pre>';
  };
  $('button', box).addEventListener('click', go);
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  return {go, set: u => { inp.value = u; go(); }};
}

/* pgrep：按名字找进程编号（-f 匹配整条命令行） */
SH.cmds.pgrep = function(a, x){
  const sh = x.sh, h = sh.h, full = a.includes('-f'), pat = a.filter(v => !v.startsWith('-'))[0];
  if (!pat) { x.err('pgrep: no matching criteria specified\n'); return 2; }
  const rows = [];
  Object.values(h.units || {}).forEach(u => { if (u.active === 'active' && u.pid) rows.push([u.pid, u.builtin ? (u.name === 'ssh' ? 'sshd' : u.name) : (u.exec || ''), u.builtin ? u.name : (u.exec || '')]); });
  (h.procs || []).filter(p => p.alive).forEach(p => rows.push([p.pid, p.cmd, p.cmd]));
  let re; try { re = new RegExp(pat); } catch (e) { re = {test: s => s.includes(pat)}; }
  const hit = rows.filter(r => re.test(full ? r[1] : (r[1].split(/\s+/)[0] || '').split('/').pop()));
  hit.forEach(r => x.out(r[0] + '\n'));
  return hit.length ? 0 : 1;
};
LBINS['/usr/bin'] += ' pgrep'; if (!/ pgrep/.test(BINS['/usr/bin'])) BINS['/usr/bin'] += ' pgrep';
/* 命令替换 $(…)：交互输入时先把里面那条命令跑掉，换成它的输出（不支持嵌套，单引号里的不动） */
const _shRun2 = Shell.prototype.run;
Shell.prototype.run = function(line, out){
  if (!this.pending && /\$\(/.test(line)) {
    let q = false, res = '', i = 0;
    while (i < line.length) {
      const ch = line[i];
      if (ch === "'") { q = !q; res += ch; i++; continue; }
      if (!q && ch === '$' && line[i + 1] === '(') {
        const j = line.indexOf(')', i + 2); if (j < 0) { res += line.slice(i); break; }
        let got = ''; this._run(line.slice(i + 2, j), t => { got += t; });
        res += got.replace(/\n+$/, '').replace(/\n/g, ' '); i = j + 1; continue;
      }
      res += ch; i++;
    }
    line = res;
  }
  return _shRun2.call(this, line, out);
};

/* pytest 直接当命令用：只有装了它的虚拟环境里才有 */
SH.cmds.pytest = function(a, x){
  const v = venvNode(x.sh);
  if (!v || !v.pkgs || !v.pkgs.pytest) { x.err(x.sh.h.style === 'mac' ? 'zsh: command not found: pytest\n' : 'pytest: command not found\n'); return 127; }
  return SH.cmds.python3(['-m', 'pytest'].concat(a), x);
};
