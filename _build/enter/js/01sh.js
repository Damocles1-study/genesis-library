/* ===================== 虚构的文件系统和 zsh =====================
   makeWorld()      建一个“世界”：几台机器（mac、以后还有 lab），每台一棵文件树
   new Shell(world, host)   一个 shell：run(line, out) 执行一行
   term(box, opt)   在页面上画一个能输入的终端
   SH.cmds[name] = function(args, ctx) → 退出码    以后的章可以往里加命令（git、ssh、tmux……）
   只是教学用的模拟：常用参数都认，冷门参数会说“模拟器不认识”。 */
const SH = {cmds: {}, man: {}, builtin: new Set(['cd', 'pwd', 'echo', 'export', 'unset', 'alias', 'unalias', 'history', 'which', 'type', 'exit', 'clear', 'source', 'jobs', 'fg', 'bg', 'kill', 'true', 'false', 'help', 'exec'])};
const FDATE = ['Dec  1 09:12', 'Dec  3 21:40', 'Dec  5 14:03', 'Dec  6 08:55', 'Dec  7 23:18', 'Dec  8 10:31'];
function fnode(s, o){ o = o || {}; return {t: 'f', s: s || '', mode: o.mode || 'rw-r--r--', owner: o.owner || null, mt: o.mt || FDATE[(s || '').length % 6]}; }
function dnode(c, o){ o = o || {}; return {t: 'd', c: c || {}, mode: o.mode || 'rwxr-xr-x', owner: o.owner || null, mt: o.mt || FDATE[2]}; }
const BINS = {
  '/bin': 'ls cat cp mv rm mkdir rmdir pwd echo chmod ps kill sleep date zsh bash sh',
  '/usr/bin': 'printf tee trash sudo sw_vers tty cal grep find head tail wc sort uniq sed xargs less more man which touch open whoami hostname uname env tr cut git ssh scp python3 vim nano curl tar say clear du file tree top history diff',
  '/usr/sbin': 'chown',
  '/opt/homebrew/bin': 'brew'
};
function macTree(user){
  const csv = 'date,fruit,qty\n2026-12-01,apple,3\n2026-12-01,pear,1\n2026-12-02,apple,2\n2026-12-02,banana,6\n2026-12-03,apple,4\n2026-12-03,pear,2\n2026-12-04,banana,1\n2026-12-04,apple,5\n';
  const log = ['09:00:01 INFO  server started on port 8000', '09:00:05 INFO  GET / 200', '09:01:12 INFO  GET /map 200', '09:02:40 WARN  slow request: /plan took 1.8s', '09:03:02 ERROR map file not found: grid2.txt', '09:03:30 INFO  GET / 200', '09:05:11 ERROR plan failed: no path from (0,0) to (9,9)', '09:06:00 INFO  GET /map 200', '09:07:45 WARN  disk 85% full', '09:08:10 INFO  GET / 200', '09:09:59 ERROR map file not found: grid3.txt', '09:10:00 INFO  shutting down'].join('\n') + '\n';
  const pics = {}; for (let i = 1; i <= 12; i++) pics['IMG_' + pad(i, 4) + '.jpg'] = fnode('\u00ffJPEG' + i, {mt: FDATE[i % 6]});
  return dnode({
    Applications: dnode({'Safari.app': dnode({}), 'Terminal.app': dnode({}), 'Visual Studio Code.app': dnode({})}, {owner: 'root'}),
    System: dnode({Library: dnode({}, {owner: 'root', mode: 'r-xr-xr-x'})}, {owner: 'root', mode: 'r-xr-xr-x'}),
    bin: dnode({}, {owner: 'root'}), usr: dnode({bin: dnode({}, {owner: 'root'}), sbin: dnode({}, {owner: 'root'}), local: dnode({bin: dnode({}, {owner: 'root'})}, {owner: 'root'})}, {owner: 'root'}),
    opt: dnode({homebrew: dnode({bin: dnode({})})}, {owner: 'root'}),
    etc: dnode({hosts: fnode('127.0.0.1\tlocalhost\n255.255.255.255\tbroadcasthost\n::1             localhost\n', {owner: 'root'}), shells: fnode('/bin/bash\n/bin/csh\n/bin/dash\n/bin/ksh\n/bin/sh\n/bin/tcsh\n/bin/zsh\n', {owner: 'root'})}, {owner: 'root'}),
    tmp: dnode({}, {mode: 'rwxrwxrwt', owner: 'root'}),
    Volumes: dnode({'Macintosh HD': dnode({}, {owner: 'root'})}, {owner: 'root'}),
    Users: dnode({[user]: dnode({
      Desktop: dnode({'截屏 2026-12-08.png': fnode('\u00ffPNG')}),
      Documents: dnode({'notes.txt': fnode('买牛奶\n给终端换个主题\n学会 cd 和 ls\n'), 'todo.txt': fnode('- 读完第一部\n- 把照片改名\n- 学 git\n'), 'report-final.docx': fnode('PK\u0003\u0004 [Content_Types].xml \u0000\u0000\u0007 word/document.xml'), 'report-final-v2.docx': fnode('PK\u0003\u0004 \u0000\u0000 word/document.xml (v2)')}),
      Downloads: dnode({'My Resume.pdf': fnode('%PDF-1.7 \u0000\u0001'), 'sales.csv': fnode(csv), 'server.log': fnode(log), 'photo.zip': fnode('PK\u0003\u0004 photos')}),
      Pictures: dnode({trip: dnode(pics)}),
      Music: dnode({}), Movies: dnode({}), Public: dnode({}),
      Library: dnode({Preferences: dnode({}), 'Application Support': dnode({})}),
      projects: dnode({}),
      '.zshrc': fnode('# 每次打开终端，zsh 会先读这个文件\nexport EDITOR=nano\nalias ll="ls -la"\n'),
      '.zsh_history': fnode(''),
      '.Trash': dnode({}, {mode: 'rwx------'}),
      '.ssh': dnode({'known_hosts': fnode(''), config: fnode('')}, {mode: 'rwx------'})
    }, {owner: user})}, {owner: 'root'})
  }, {owner: 'root'});
}
function makeWorld(opt){
  opt = opt || {};
  const user = opt.user || 'you';
  const w = {hosts: {}, user, events: []};
  w.hosts.mac = {name: opt.hostname || 'MacBook-Air', root: macTree(user), user, home: '/Users/' + user, style: 'mac', os: 'Darwin'};
  w.on = fn => w.events.push(fn);
  w.emit = (k, d) => w.events.forEach(f => { try { f(k, d); } catch (e) { console.error(e); } });
  return w;
}
const P = {
  norm(cwd, p, home){
    if (p === '~' || p.startsWith('~/')) p = home + p.slice(1);
    const parts = (p.startsWith('/') ? [] : cwd.split('/').filter(Boolean));
    p.split('/').forEach(x => { if (!x || x === '.') return; if (x === '..') parts.pop(); else parts.push(x); });
    return '/' + parts.join('/');
  },
  base: p => p === '/' ? '/' : p.split('/').filter(Boolean).pop(),
  dir: p => { const a = p.split('/').filter(Boolean); a.pop(); return '/' + a.join('/'); },
  join: (a, b) => (a === '/' ? '' : a) + '/' + b,
  short(p, home){ return p === home ? '~' : p.startsWith(home + '/') ? '~' + p.slice(home.length) : p; }
};
function globRe(pat){ return new RegExp('^' + pat.replace(/[.+^${}()|\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.').replace(/\[!/g, '[^') + '$'); }

class Shell {
  constructor(world, host){
    this.w = world; this.hostKey = host || 'mac'; this.h = world.hosts[this.hostKey];
    this.user = this.h.user; this.root = this.h.root; this.home = this.h.home; this.cwd = this.home;
    this.env = {HOME: this.home, USER: this.user, SHELL: this.h.style === 'mac' ? '/bin/zsh' : '/bin/bash', PATH: this.h.style === 'mac' ? '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin' : '/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin', LANG: 'zh_CN.UTF-8', TERM: 'xterm-256color'};
    this.alias = {}; this.vars = {}; this.hist = []; this.status = 0; this.root_ = false; this.jobs = []; this.pending = null;
    if (this.h.style === 'mac') this.alias.ll = 'ls -la';
  }
  get prompt(){
    const d = P.short(this.cwd, this.home), b = d === '~' || d === '/' ? d : P.base(this.cwd);
    const ve = this.env.VIRTUAL_ENV ? '(' + P.base(this.env.VIRTUAL_ENV) + ') ' : '';
    if (ve) { const o = this.env.VIRTUAL_ENV; delete this.env.VIRTUAL_ENV; const r = this.prompt; this.env.VIRTUAL_ENV = o; return {html: '<span class="pr">' + esc(ve) + '</span>' + r.html, text: ve + r.text}; }
    if (this.h.style === 'mac') return {html: '<span class="pr">' + esc(this.user) + '@' + esc(this.h.name) + ' ' + esc(b) + ' %</span> ', text: this.user + '@' + this.h.name + ' ' + b + ' % '};
    const u = this.root_ ? 'root' : this.user, s = this.root_ ? '#' : '$';
    return {html: '<span class="pr"><span class="h">' + esc(u) + '@' + esc(this.h.name) + '</span>:<span style="color:var(--term-dir)">' + esc(d) + '</span>' + s + '</span> ', text: u + '@' + this.h.name + ':' + d + s + ' '};
  }
  abs(p){ return P.norm(this.cwd, p, this.home); }
  node(path){ let n = this.root; for (const x of path.split('/').filter(Boolean)) { if (!n || n.t !== 'd') return null; n = n.c[x]; } return n || null; }
  canWrite(n){ if (this.root_) return true; return !n.owner || n.owner === this.user ? n.mode[1] === 'w' : n.mode[7] === 'w'; }
  canRead(n){ if (this.root_) return true; return !n.owner || n.owner === this.user ? n.mode[0] === 'r' : n.mode[6] === 'r'; }
  /* 找命令：内建 → 别名在 run 里展开 → 带斜杠的路径 → 沿 PATH 一个个文件夹找 */
  lookup(name){
    if (SH.builtin.has(name)) return {kind: 'builtin'};
    if (name.includes('/')) { const p = this.abs(name), n = this.node(p); return n && n.t === 'f' ? {kind: 'file', path: p, node: n} : null; }
    for (const d of (this.env.PATH || '').split(':')) {
      if (!d) continue;
      const n = this.node(d);
      if (n && n.t === 'd' && n.c[name] && n.c[name].t === 'f' && n.c[name].mode[2] === 'x') return {kind: 'file', path: P.join(d, name), node: n.c[name]};
      const host = this.h.style === 'mac' ? BINS : (this.h.bins || BINS);
      if (host[d] && (' ' + host[d] + ' ').includes(' ' + name + ' ') && SH.cmds[name]) return {kind: 'sys', path: P.join(d, name)};
    }
    return null;
  }
  /* ---- 词法：引号、反斜杠、$变量、~、通配符 ---- */
  lex(line){
    const toks = []; let i = 0, cur = null;
    const push = () => { if (cur) { toks.push(cur); cur = null; } };
    const word = () => { if (!cur) cur = {w: '', glob: false, q: false}; return cur; };
    const varAt = j => {
      const r = line.slice(j).match(/^\$\{([A-Za-z_][A-Za-z0-9_]*)(#|%)([^}]*)\}/);
      if (r) { const v = this.env[r[1]] !== undefined ? this.env[r[1]] : (this.vars[r[1]] || ''), re = globRe(r[3]).source.slice(1, -1); const m2 = r[2] === '#' ? v.match(new RegExp('^' + re.replace(/\.\*/g, '.*?'))) : v.match(new RegExp('(' + re + ')$')); return {len: r[0].length, v: m2 ? (r[2] === '#' ? v.slice(m2[0].length) : v.slice(0, v.length - m2[1].length)) : v}; }
      let m = line.slice(j).match(/^\$\{([A-Za-z_][A-Za-z0-9_]*)\}|^\$([A-Za-z_][A-Za-z0-9_]*|\?)/); if (!m) return null; const k = m[1] || m[2]; return {len: m[0].length, v: k === '?' ? String(this.status) : (this.env[k] !== undefined ? this.env[k] : (this.vars[k] || ''))}; };
    while (i < line.length) {
      const c = line[i];
      if (c === ' ' || c === '\t') { push(); i++; continue; }
      if (c === '#' && !cur) break;
      const op = line.slice(i).match(/^(2>&1|&>|2>>|2>|>>|>|<|\|\||\||&&|;|&)/);
      if (op) { push(); toks.push({op: op[1]}); i += op[1].length; continue; }
      if (c === "'") { const j = line.indexOf("'", i + 1); if (j < 0) throw new Error('unmatched'); const w = word(); w.w += line.slice(i + 1, j); w.q = true; i = j + 1; continue; }
      if (c === '"') { const w = word(); w.q = true; i++; while (i < line.length && line[i] !== '"') { if (line[i] === '\\' && /["\\$`]/.test(line[i + 1] || '')) { w.w += line[i + 1]; i += 2; continue; } if (line[i] === '$') { const v = varAt(i); if (v) { w.w += v.v; i += v.len; continue; } } w.w += line[i++]; } if (i >= line.length) throw new Error('unmatched'); i++; continue; }
      if (c === '\\') { const w = word(); w.w += line[i + 1] || ''; w.q = true; i += 2; continue; }
      if (c === '$') { const v = varAt(i); if (v) { word().w += v.v; i += v.len; continue; } }
      if (c === '~' && !cur && (i + 1 >= line.length || /[\/\s]/.test(line[i + 1]))) { word().w += this.home; i++; continue; }
      const w = word(); if (c === '*' || c === '?') w.glob = true; w.w += c; i++;
    }
    push();
    return toks;
  }
  glob(pat){
    const k = pat.lastIndexOf('/'), dirPart = k < 0 ? '' : pat.slice(0, k + 1), fp = k < 0 ? pat : pat.slice(k + 1);
    if (/[*?]/.test(dirPart)) return null;
    const dn = this.node(this.abs(dirPart || '.')); if (!dn || dn.t !== 'd') return null;
    const re = globRe(fp);
    const hits = Object.keys(dn.c).filter(n => re.test(n) && (fp.startsWith('.') || !n.startsWith('.'))).sort();
    return hits.length ? hits.map(n => dirPart + n) : null;
  }
  /* ---- 执行一行。out(text, cls) 往屏幕写 ---- */
  run(line, out){
    const self = this;
    if (this.pending) { const p = this.pending; this.pending = null; this.pendingSecret = false; p.fn(line, out); return; }
    if (!line.trim()) return;
    this.hist.push(line);
    this._run(line, out);
    this.w.emit('ran', {sh: this, line});
  }
  /* 真正干活的部分；for 循环会反复调它 */
  _run(line, out){
    // for 变量 in 列表; do 命令; done   （只认写在一行里的简单形式）
    const fm = line.match(/^\s*for\s+([A-Za-z_]\w*)\s+in\s+(.*?)\s*;\s*do\s+(.*?)\s*;?\s*done\s*$/);
    if (fm) {
      let items = [];
      try { this.lex(fm[2]).forEach(t => { if (t.op) return; if (t.glob) { const g = this.glob(t.w); if (!g) throw new Error('nomatch:' + t.w); items.push(...g); } else items.push(t.w); }); }
      catch (e) { out(String(e.message).startsWith('nomatch:') ? 'zsh: no matches found: ' + e.message.slice(8) + '\n' : 'zsh: parse error\n', 'er'); this.status = 1; return; }
      for (const it of items) { this.env[fm[1]] = it; this._run(fm[3], out); if (this.pending) break; }
      return;
    }
    if (/^\s*(for|while|if)\b/.test(line)) { out('zsh: 模拟器只认写在一行里的 for 循环：for f in *.jpg; do echo "$f"; done\n', 'er'); this.status = 1; return; }
    let toks;
    try { toks = this.lex(line); } catch (e) { out('zsh: 引号没有配对。模拟器里请把引号写完整（真终端会出现 quote> 等你接着输入）\n', 'er'); return; }
    // 按 ; && || 切成几段
    const seq = []; let cur = [], conn = ';';
    toks.forEach(t => { if (t.op === ';' || t.op === '&&' || t.op === '||' || t.op === '&') { seq.push({conn, toks: cur, bg: t.op === '&'}); conn = t.op === '&' ? ';' : t.op; cur = []; } else cur.push(t); });
    if (cur.length) seq.push({conn, toks: cur});
    for (const s of seq) {
      if (s.conn === '&&' && this.status !== 0) continue;
      if (s.conn === '||' && this.status === 0) continue;
      if (!s.toks.length) continue;
      if (s.bg) { const n = this.jobs.length + 1, pid = 40000 + Math.floor(Math.random() * 9000); this.jobs.push({n, pid, cmd: s.toks.map(t => t.w || t.op).join(' ')}); out('[' + n + '] ' + pid + '\n'); this.status = 0; continue; }
      this.status = this.pipeline(s.toks, out);
      if (this.pending) break;
    }
  }
  pipeline(toks, out){
    const cmds = []; let cur = [];
    toks.forEach(t => { if (t.op === '|') { cmds.push(cur); cur = []; } else cur.push(t); });
    cmds.push(cur);
    let stdin = null, code = 0;
    for (let k = 0; k < cmds.length; k++) {
      const last = k === cmds.length - 1;
      // 拆出重定向
      const words = [], redir = []; const ts = cmds[k];
      for (let i = 0; i < ts.length; i++) {
        const t = ts[i];
        if (t.op && t.op !== '2>&1') { const f = ts[i + 1]; if (!f || f.op) { out('zsh: parse error near `' + t.op + "'\n", 'er'); return 1; } redir.push({op: t.op, f: f.w}); i++; }
        else if (t.op === '2>&1') redir.push({op: '2>&1'});
        else words.push(t);
      }
      // 通配符展开
      let args = [];
      for (const t of words) {
        if (t.glob) { const g = this.glob(t.w); if (!g) { out('zsh: no matches found: ' + t.w + '\n', 'er'); return 1; } args.push(...g); }
        else args.push(t.w);
      }
      // 别名
      if (args.length && this.alias[args[0]]) { const a = this.lex(this.alias[args[0]]).filter(t => !t.op).map(t => t.w); args = a.concat(args.slice(1)); }
      let buf = '', ebuf = '';
      const toFile = redir.find(r => r.op === '>' || r.op === '>>' || r.op === '&>'), errFile = redir.find(r => r.op === '2>' || r.op === '2>>'), merge = redir.some(r => r.op === '2>&1') || redir.some(r => r.op === '&>');
      const inFile = redir.find(r => r.op === '<');
      if (inFile) { const n = this.abs(inFile.f) === '/dev/null' ? fnode('') : this.node(this.abs(inFile.f)); if (!n) { out('zsh: no such file or directory: ' + inFile.f + '\n', 'er'); return 1; } stdin = n.s; }
      const capture = !last || !!toFile;
      const ctx = {sh: this, stdin, tty: !capture, cwd: this.cwd,
        out: (s, c) => { if (capture) buf += s; else out(s, c); },
        err: s => { if (errFile) ebuf += s; else if (merge && capture) buf += s; else out(s, 'er'); }};
      code = this.exec(args, ctx);
      if (errFile && ebuf) this.writeFile(errFile.f, ebuf, errFile.op === '2>>', out);
      if (toFile) { if (this.writeFile(toFile.f, buf, toFile.op === '>>', out) !== 0) return 1; stdin = ''; }
      else stdin = buf;
    }
    return code;
  }
  writeFile(f, s, append, out){
    const p = this.abs(f);
    if (p === '/dev/null') return 0;   // 黑洞：写进去的东西直接消失
    const n = this.node(p);
    if (n && n.t === 'd') { out('zsh: is a directory: ' + f + '\n', 'er'); return 1; }
    const d = this.node(P.dir(p));
    if (!d || d.t !== 'd') { out('zsh: no such file or directory: ' + f + '\n', 'er'); return 1; }
    if (n ? !this.canWrite(n) : !this.canWrite(d)) { out('zsh: permission denied: ' + f + '\n', 'er'); return 1; }
    if (n) { n.s = append ? n.s + s : s; n.mt = FDATE[5]; }
    else d.c[P.base(p)] = fnode(s, {owner: this.root_ ? 'root' : this.user, mt: FDATE[5]});
    this.w.emit('fs', {sh: this, path: p, op: n ? 'write' : 'create'});
    return 0;
  }
  /* 跑一个 shell 脚本：一行一行执行（只认简单的命令）。$1 $2 是参数 */
  runScript(n, args, ctx){
    const lines = n.s.split('\n').filter(l => l.trim() && !l.trim().startsWith('#'));
    const sub = Object.create(this); sub.env = Object.assign({}, this.env); sub.vars = {}; sub.alias = {}; sub.hist = []; sub.pending = null;
    let code = 0;
    for (const l of lines) { sub._run(l.replace(/"\$@"|\$@/g, () => args.slice(1).map(v => "'" + v.replace(/'/g, "'\\''") + "'").join(' ')).replace(/\$(\d)/g, '${$1}').replace(/\$\{(\d)\}/g, (m, d) => args[+d] || ''), (s, c) => c === 'er' ? ctx.err(s) : ctx.out(s, c)); code = sub.status; }
    return code;
  }
  exec(args, ctx){
    if (!args.length) return 0;
    // 变量赋值：名字=值（等号两边不能有空格）
    const asg = /^([A-Za-z_][A-Za-z0-9_]*)=([\s\S]*)$/;
    if (asg.test(args[0])) {
      let k = 0; const pairs = [];
      while (k < args.length && asg.test(args[k])) { const m = args[k].match(asg); pairs.push([m[1], m[2]]); k++; }
      if (k === args.length) { pairs.forEach(([n, v]) => { if (this.env[n] !== undefined) this.env[n] = v; else this.vars[n] = v; }); if (pairs.some(p => p[0] === 'PATH')) this.w.emit('env', {sh: this}); return 0; }
      // 名字=值 命令：只对这一条命令生效
      const save = Object.assign({}, this.env); pairs.forEach(([n, v]) => this.env[n] = v);
      const r = this.exec(args.slice(k), ctx); this.env = save; return r;
    }
    const name = args[0];
    const hit = this.lookup(name);
    if (!hit) { ctx.err((this.h.style === 'mac' ? 'zsh: command not found: ' : name + ': command not found') + (this.h.style === 'mac' ? name : '') + '\n'); return 127; }
    if (hit.kind === 'file') {
      const n = hit.node;
      if (n.mode[2] !== 'x' && !(n.owner && n.owner !== this.user && n.mode[8] === 'x')) { ctx.err('zsh: permission denied: ' + name + '\n'); return 126; }
      if (SH.cmds[P.base(hit.path)] && !n.s) return SH.cmds[P.base(hit.path)](args.slice(1), ctx);
      return this.runScript(n, args, ctx);
    }
    const fn = SH.cmds[name];
    if (!fn) { ctx.err('（模拟器里还没有这个命令：' + name + '）\n'); return 1; }
    try { return fn(args.slice(1), ctx) || 0; } catch (e) { console.error(e); ctx.err('（模拟器出了点问题：' + e.message + '）\n'); return 1; }
  }
  ask(question, out, fn, secret){ out(question); this.pending = {fn}; this.pendingSecret = !!secret; }
  complete(line){
    const m = line.match(/(\S*)$/), w = m[1], first = !line.slice(0, line.length - w.length).trim();
    if (first && !w.includes('/')) {
      const names = new Set([...SH.builtin, ...Object.keys(this.alias)]);
      (this.env.PATH || '').split(':').forEach(d => { (BINS[d] || '').split(' ').forEach(x => x && SH.cmds[x] && names.add(x)); const n = this.node(d); if (n && n.t === 'd') Object.keys(n.c).forEach(x => names.add(x)); });
      return [...names].filter(x => x.startsWith(w)).sort().map(x => ({full: x, add: x.slice(w.length) + ' ', show: x}));
    }
    const raw = w.replace(/\\ /g, ' '), k = raw.lastIndexOf('/'), dp = k < 0 ? '' : raw.slice(0, k + 1), fp = k < 0 ? raw : raw.slice(k + 1);
    const dn = this.node(this.abs(dp || '.').replace(/^~/, this.home)); if (!dn || dn.t !== 'd') return [];
    return Object.keys(dn.c).filter(x => x.startsWith(fp) && (fp.startsWith('.') || !x.startsWith('.'))).sort().map(x => { const isd = dn.c[x].t === 'd'; const rest = x.slice(fp.length).replace(/ /g, '\\ '); return {full: x, add: rest + (isd ? '/' : ' '), show: x + (isd ? '/' : '')}; });
  }
}
/* ---------- 参数小工具 ---------- */
function flags(args, known){
  const f = {}, rest = []; let stop = false;
  for (const a of args) {
    if (!stop && a === '--') { stop = true; continue; }
    if (!stop && /^-[A-Za-z0-9]+$/.test(a) && a !== '-') { for (const ch of a.slice(1)) f[ch] = true; }
    else if (!stop && a.startsWith('--')) f[a] = true;
    else rest.push(a);
  }
  return {f, rest};
}
const lsCls = n => n.t === 'd' ? 'di' : n.mode[2] === 'x' ? 'ex' : '';
function lsLong(sh, name, n){
  const size = n.t === 'd' ? 64 + Object.keys(n.c).length * 32 : new Blob([n.s]).size;
  return (n.t === 'd' ? 'd' : '-') + n.mode + '  ' + String(n.t === 'd' ? 2 + Object.values(n.c).filter(x => x.t === 'd').length : 1).padStart(3) + ' ' + (n.owner || sh.user).padEnd(5) + ' ' + (n.owner === 'root' ? (sh.h.style === 'mac' ? 'wheel' : 'root ') : (sh.h.style === 'mac' ? 'staff' : sh.user.padEnd(5))) + ' ' + String(size).padStart(6) + ' ' + n.mt + ' ';
}
/* ---------- 命令 ---------- */
const C = SH.cmds;
C.pwd = (a, x) => { x.out(x.sh.cwd + '\n'); return 0; };
C.cd = (a, x) => {
  const sh = x.sh; let t = a[0];
  if (a.length > 1) { x.err('cd: too many arguments\n'); return 1; }
  if (t === undefined || t === '~') t = sh.home;
  if (t === '-') t = sh.oldpwd || sh.cwd;
  const p = sh.abs(t), n = sh.node(p);
  if (!n) { x.err('cd: no such file or directory: ' + a[0] + '\n'); return 1; }
  if (n.t !== 'd') { x.err('cd: not a directory: ' + a[0] + '\n'); return 1; }
  if (!sh.canRead(n) && n.mode[2] !== 'x') { x.err('cd: permission denied: ' + a[0] + '\n'); return 1; }
  sh.oldpwd = sh.cwd; sh.cwd = p; sh.env.PWD = p; sh.w.emit('cd', {sh, path: p}); return 0;
};
C.ls = (a, x) => {
  const sh = x.sh, {f, rest} = flags(a);
  const targets = rest.length ? rest : ['.'];
  let code = 0; const files = [], dirs = [];
  targets.forEach(t => { const n = sh.node(sh.abs(t)); if (!n) { x.err('ls: ' + t + ': No such file or directory\n'); code = 1; } else if (n.t === 'd' && !f.d) dirs.push([t, n]); else files.push([t, n]); });
  const show = (list) => {
    if (f.l) { list.forEach(([nm, n]) => { x.out(lsLong(sh, nm, n)); x.out(nm + (f.F && n.t === 'd' ? '/' : '') + '\n', lsCls(n)); }); }
    else if (x.tty && !f['1']) { list.forEach(([nm, n], i) => { x.out(nm + (f.F && n.t === 'd' ? '/' : ''), lsCls(n)); x.out(i < list.length - 1 ? '    ' : '\n'); }); }
    else list.forEach(([nm, n]) => x.out(nm + '\n'));
  };
  if (files.length) show(files);
  dirs.forEach(([t, n], k) => {
    if (dirs.length + files.length > 1) x.out((k || files.length ? '\n' : '') + t + ':\n');
    if (!sh.canRead(n)) { x.err('ls: ' + t + ': Permission denied\n'); code = 1; return; }
    let names = Object.keys(n.c).filter(nm => f.a || f.A || !nm.startsWith('.')).sort((p, q) => p < q ? -1 : p > q ? 1 : 0);
    let list = names.map(nm => [nm, n.c[nm]]);
    if (f.t) list.sort((p, q) => FDATE.indexOf(q[1].mt) - FDATE.indexOf(p[1].mt));
    if (f.r) list.reverse();
    if (f.a) list = [['.', n], ['..', n]].concat(list);
    if (f.l) x.out('total ' + list.length * 8 + '\n');
    if (list.length) show(list);
  });
  return code;
};
C.mkdir = (a, x) => {
  const sh = x.sh, {f, rest} = flags(a); let code = 0;
  if (!rest.length) { x.err('usage: mkdir [-pv] [-m mode] directory_name ...\n'); return 64; }
  rest.forEach(t => {
    const p = sh.abs(t), parts = p.split('/').filter(Boolean); let n = sh.root, path = '';
    for (let i = 0; i < parts.length; i++) {
      path += '/' + parts[i]; const last = i === parts.length - 1;
      if (!n.c[parts[i]]) {
        if (!last && !f.p) { x.err('mkdir: ' + t + ': No such file or directory\n'); code = 1; return; }
        if (!sh.canWrite(n)) { x.err('mkdir: ' + t + ': Permission denied\n'); code = 1; return; }
        n.c[parts[i]] = dnode({}, {owner: sh.root_ ? 'root' : sh.user, mt: FDATE[5]}); sh.w.emit('fs', {sh, path, op: 'mkdir'});
        if (f.v) x.out('mkdir: created directory \'' + path + '\'\n');
      } else if (last && !f.p) { x.err('mkdir: ' + t + ': File exists\n'); code = 1; return; }
      n = n.c[parts[i]];
      if (n.t !== 'd') { x.err('mkdir: ' + t + ': Not a directory\n'); code = 1; return; }
    }
  });
  return code;
};
C.touch = (a, x) => { const sh = x.sh; let code = 0; if (!a.length) { x.err('usage: touch [-A [-][[hh]mm]SS] [-acfhm] [-r file] [-t [[CC]YY]MMDDhhmm[.SS]] file ...\n'); return 1; } flags(a).rest.forEach(t => { const n = sh.node(sh.abs(t)); if (n) n.mt = FDATE[5]; else code |= sh.writeFile(t, '', false, (s) => x.err(s.replace('zsh: ', 'touch: '))); }); return code; };
C.cat = (a, x) => {
  const sh = x.sh, {f, rest} = flags(a); let code = 0;
  if (!rest.length) { if (x.stdin !== null) x.out(x.stdin); return 0; }
  rest.forEach(t => {
    const n = sh.node(sh.abs(t));
    if (!n) { x.err('cat: ' + t + ': No such file or directory\n'); code = 1; return; }
    if (n.t === 'd') { x.err('cat: ' + t + ': Is a directory\n'); code = 1; return; }
    if (!sh.canRead(n)) { x.err('cat: ' + t + ': Permission denied\n'); code = 1; return; }
    let s = n.s;
    if (f.n) s = s.replace(/\n$/, '').split('\n').map((l, i) => String(i + 1).padStart(6) + '\t' + l).join('\n') + '\n';
    x.out(s);
  });
  return code;
};
C.printf = (a, x) => { if (!a.length) { x.err('usage: printf format [arguments ...]\n'); return 1; } const unesc = t => t.replace(/\\n/g, '\n').replace(/\\t/g, '\t').replace(/\\\\/g, '\\'); let fmt = unesc(a[0]), args = a.slice(1), outS = ''; const one = () => { let used = 0; const r = fmt.replace(/%([sd%])/g, (m, k) => { if (k === '%') return '%'; const v = args[used++]; return v === undefined ? (k === 'd' ? '0' : '') : v; }); outS += r; args = args.slice(used); return used; }; if (!/%[sd]/.test(fmt)) outS = fmt.replace(/%%/g, '%'); else { do { if (!one()) break; } while (args.length); } x.out(outS); return 0; };
C.echo = (a, x) => { let n = false; if (a[0] === '-n') { n = true; a = a.slice(1); } x.out(a.join(' ') + (n ? '' : '\n')); return 0; };
function readIn(sh, x, files, cmd){ if (!files.length) return {s: x.stdin || ''}; const n = sh.node(sh.abs(files[0])); if (!n) { x.err(cmd + ': ' + files[0] + ': No such file or directory\n'); return null; } if (n.t === 'd') { x.err(cmd + ': ' + files[0] + ': Is a directory\n'); return null; } return {s: n.s}; }
function numOpt(a, def){ let n = def; const rest = []; for (let i = 0; i < a.length; i++) { if (a[i] === '-n') { n = +a[++i]; } else if (/^-\d+$/.test(a[i])) n = +a[i].slice(1); else if (/^-n\d+$/.test(a[i])) n = +a[i].slice(2); else rest.push(a[i]); } return {n, rest}; }
const linesOf = s => { const l = s.split('\n'); if (l[l.length - 1] === '') l.pop(); return l; };
C.head = (a, x) => { const {n, rest} = numOpt(a, 10), r = readIn(x.sh, x, rest, 'head'); if (!r) return 1; const l = linesOf(r.s).slice(0, n); if (l.length) x.out(l.join('\n') + '\n'); return 0; };
C.tail = (a, x) => { const fF = a.includes('-f'); a = a.filter(v => v !== '-f'); const plus = a.some(v => /^\+\d+$/.test(v)) ; const {n, rest} = numOpt(a.map(v => /^\+\d+$/.test(v) ? v.slice(1) : v), 10), r = readIn(x.sh, x, rest, 'tail'); if (!r) return 1; const l = linesOf(r.s); const s = plus ? l.slice(n - 1) : l.slice(Math.max(0, l.length - n)); if (s.length) x.out(s.join('\n') + '\n'); if (fF) x.out('（真终端里 tail -f 会一直等着新的行，按 Ctrl-C 才停；模拟器就到这里）\n', 'dm'); return 0; };
C.wc = (a, x) => {
  const sh = x.sh, {f, rest} = flags(a);
  const one = (s, name) => { const L = (s.match(/\n/g) || []).length, W = (s.match(/\S+/g) || []).length, B = new Blob([s]).size; const cols = (f.l || f.w || f.c) ? [f.l && L, f.w && W, f.c && B].filter(v => v !== false && v !== undefined) : [L, W, B]; x.out(cols.map(v => String(v).padStart(8)).join('') + (name ? ' ' + name : '') + '\n'); return [L, W, B]; };
  if (!rest.length) { one(x.stdin || ''); return 0; }
  let code = 0;
  rest.forEach(t => { const n = sh.node(sh.abs(t)); if (!n || n.t !== 'f') { x.err('wc: ' + t + ': open: No such file or directory\n'); code = 1; } else one(n.s, t); });
  return code;
};
C.grep = (a, x) => {
  const sh = x.sh; const fl = {}; const rest = [];
  for (let i = 0; i < a.length; i++) { const v = a[i]; if (/^-[a-zA-Z]+$/.test(v)) { for (const ch of v.slice(1)) fl[ch] = true; } else if (v === '--color' || v.startsWith('--color=')) {} else rest.push(v); }
  if (!rest.length) { x.err('usage: grep [-abcdDEFGHhIiJLlMmnOopqRSsUVvwXxZz] [-A num] [-B num] [-C[num]]\n\t[-e pattern] [-f file] [--binary-files=value] [--color=when]\n\t[--context[=num]] [--directories=action] [--label] [--line-buffered]\n\t[--null] [pattern] [file ...]\n'); return 2; }
  if (!fl.E && !fl.F) rest[0] = rest[0].replace(/\\\|/g, '|').replace(/\\([()])/g, '$1');
  let re; try { re = new RegExp(fl.w ? '\\b(?:' + rest[0] + ')\\b' : fl.F ? rest[0].replace(/[.*+?^${}()|[\]\\]/g, '\\$&') : rest[0], fl.i ? 'i' : ''); } catch (e) { x.err('grep: 正则写错了：' + rest[0] + '\n'); return 2; }
  const reG = new RegExp(re.source, 'g' + (fl.i ? 'i' : ''));
  const files = rest.slice(1); let found = false;
  const scan = (s, name, many) => {
    let cnt = 0;
    linesOf(s).forEach((l, i) => {
      const hit = re.test(l) !== !!fl.v;
      if (!hit) return; cnt++; found = true;
      if (fl.c || fl.l || fl.q) return;
      if (fl.o && !fl.v) { (l.match(reG) || []).forEach(m => x.out((many ? name + ':' : '') + (fl.n ? (i + 1) + ':' : '') + m + '\n')); return; }
      if (many) x.out(name + ':', 'mg');
      if (fl.n) x.out((i + 1) + ':', 'yl');
      if (x.tty && !fl.v) { let k = 0; l.replace(reG, (m, off) => { x.out(l.slice(k, off)); x.out(m, 'er'); k = off + m.length; return m; }); x.out(l.slice(k) + '\n'); }
      else x.out(l + '\n');
    });
    if (fl.c && !fl.q) x.out((many ? name + ':' : '') + cnt + '\n');
    if (fl.l && cnt) x.out(name + '\n', 'mg');
  };
  if (!files.length) { scan(x.stdin || '', '', false); return found ? 0 : 1; }
  const walk = (p, name) => { const n = sh.node(p); if (!n) { x.err('grep: ' + name + ': No such file or directory\n'); return; } if (n.t === 'd') { if (!(fl.r || fl.R)) { x.err('grep: ' + name + ': Is a directory\n'); return; } Object.keys(n.c).sort().forEach(k => walk(P.join(p, k), (name === '.' ? '' : name.replace(/\/$/, '') + '/') + k)); } else if (!/[\u0000-\u0008\u00ff]/.test(n.s)) scan(n.s, name, files.length > 1 || fl.r || fl.R); };
  files.forEach(t => walk(sh.abs(t), t));
  return found ? 0 : 1;
};
C.sort = (a, x) => { const sh = x.sh; let t = null, k = 0; const b = []; for (let i = 0; i < a.length; i++) { if (a[i] === '-t') t = a[++i]; else if (/^-t./.test(a[i])) t = a[i].slice(2); else if (a[i] === '-k') k = parseInt(a[++i]); else if (/^-k\d/.test(a[i])) k = parseInt(a[i].slice(2)); else b.push(a[i]); } const {f, rest} = flags(b); const r = readIn(sh, x, rest, 'sort'); if (!r) return 2; let l = linesOf(r.s); const key = v => { if (!k) return v; const p = t ? v.split(t) : v.trim().split(/\s+/); return p.slice(k - 1).join(t || ' '); }; l.sort(f.n ? (p, q) => (parseFloat(key(p)) || 0) - (parseFloat(key(q)) || 0) : (p, q) => key(p) < key(q) ? -1 : key(p) > key(q) ? 1 : 0); if (f.r) l.reverse(); if (f.u) l = l.filter((v, i) => i === 0 || v !== l[i - 1]); if (l.length) x.out(l.join('\n') + '\n'); return 0; };
C.uniq = (a, x) => { const sh = x.sh, {f, rest} = flags(a); const r = readIn(sh, x, rest, 'uniq'); if (!r) return 1; const l = linesOf(r.s), o = []; l.forEach(v => { if (o.length && o[o.length - 1][0] === v) o[o.length - 1][1]++; else o.push([v, 1]); }); o.forEach(([v, c]) => x.out(f.c ? String(c).padStart(4) + ' ' + v + '\n' : v + '\n')); return 0; };
C.cut = (a, x) => { let d = '\t', fl = null, cl = null; const rest = []; for (let i = 0; i < a.length; i++) { if (a[i] === '-d') d = a[++i]; else if (a[i].startsWith('-d')) d = a[i].slice(2); else if (a[i] === '-f') fl = a[++i]; else if (a[i].startsWith('-f')) fl = a[i].slice(2); else if (a[i] === '-c') cl = a[++i]; else if (a[i].startsWith('-c')) cl = a[i].slice(2); else rest.push(a[i]); } if (!fl && !cl) { x.err('usage: cut -b list [-n] [file ...]\n       cut -c list [file ...]\n       cut -f list [-s] [-w | -d delim] [file ...]\n'); return 1; } const r = readIn(x.sh, x, rest, 'cut'); if (!r) return 1; const pick = (spec, n) => { const ks = []; spec.split(',').forEach(t => { const m = t.match(/^(\d*)-(\d*)$/); if (m) { const lo = m[1] ? +m[1] : 1, hi = m[2] ? +m[2] : n; for (let k = lo; k <= hi; k++) ks.push(k); } else ks.push(+t); }); return ks; }; linesOf(r.s).forEach(l => { if (cl) { const ch = [...l]; x.out(pick(cl, ch.length).map(k => ch[k - 1] || '').join('') + '\n'); } else { const p = l.split(d); if (p.length === 1) { x.out(l + '\n'); return; } x.out(pick(fl, p.length).filter(k => k <= p.length).map(k => p[k - 1]).join(d) + '\n'); } }); return 0; };
C.tr = (a, x) => { const ex = s => s.replace(/\\n/g, '\n').replace(/\\t/g, '\t').replace(/(\w)-(\w)/g, (m, p, q) => { let o = ''; for (let c = p.charCodeAt(0); c <= q.charCodeAt(0); c++) o += String.fromCharCode(c); return o; }); if (a[0] === '-d') { const set = ex(a[1] || ''); x.out((x.stdin || '').split('').filter(c => !set.includes(c)).join('')); return 0; } const A = ex(a[0] || ''), B = ex(a[1] || ''); x.out((x.stdin || '').split('').map(c => { const k = A.indexOf(c); return k < 0 ? c : B[Math.min(k, B.length - 1)]; }).join('')); return 0; };
C.cp = (a, x) => {
  const sh = x.sh, {f, rest} = flags(a);
  if (rest.length < 2) { x.err('usage: cp [-R [-H | -L | -P]] [-fi | -n] [-aclpSsvXx] source_file target_file\n       cp [-R [-H | -L | -P]] [-fi | -n] [-aclpSsvXx] source_file ... target_directory\n'); return 64; }
  const dst = rest.pop(), dp = sh.abs(dst), dn = sh.node(dp); let code = 0;
  if (rest.length > 1 && (!dn || dn.t !== 'd')) { x.err('cp: ' + dst + ' is not a directory\n'); return 1; }
  const clone = n => n.t === 'd' ? dnode(Object.fromEntries(Object.entries(n.c).map(([k, v]) => [k, clone(v)])), {mode: n.mode, owner: (sh.root_ ? 'root' : sh.user), mt: FDATE[5]}) : fnode(n.s, {mode: n.mode, owner: (sh.root_ ? 'root' : sh.user), mt: FDATE[5]});
  rest.forEach(s => {
    const sp = sh.abs(s), sn = sh.node(sp);
    if (!sn) { x.err('cp: ' + s + ': No such file or directory\n'); code = 1; return; }
    if (sn.t === 'd' && !(f.r || f.R)) { x.err('cp: ' + s + ' is a directory (not copied).\n'); code = 1; return; }
    const tp = dn && dn.t === 'd' ? P.join(dp, P.base(sp)) : dp, tdir = sh.node(P.dir(tp));
    if (!tdir) { x.err('cp: ' + dst + ': No such file or directory\n'); code = 1; return; }
    if (!sh.canWrite(tdir)) { x.err('cp: ' + dst + ': Permission denied\n'); code = 1; return; }
    if (tdir.c[P.base(tp)] && f.i) { x.out('overwrite ' + dst + '? (y/n [n]) 模拟器替你答了 n：没覆盖\n', 'yl'); return; }
    tdir.c[P.base(tp)] = clone(sn); sh.w.emit('fs', {sh, path: tp, op: 'create'});
    if (f.v) x.out(s + ' -> ' + tp + '\n');
  });
  return code;
};
C.mv = (a, x) => {
  const sh = x.sh, {f, rest} = flags(a);
  if (rest.length < 2) { x.err('usage: mv [-f | -i | -n] [-hv] source target\n       mv [-f | -i | -n] [-v] source ... directory\n'); return 64; }
  const dst = rest.pop(), dp = sh.abs(dst), dn = sh.node(dp); let code = 0;
  if (rest.length > 1 && (!dn || dn.t !== 'd')) { x.err('mv: ' + dst + ' is not a directory\n'); return 1; }
  rest.forEach(s => {
    const sp = sh.abs(s), sn = sh.node(sp), sd = sh.node(P.dir(sp));
    if (!sn) { x.err('mv: rename ' + s + ' to ' + dst + ': No such file or directory\n'); code = 1; return; }
    const tp = dn && dn.t === 'd' ? P.join(dp, P.base(sp)) : dp, tdir = sh.node(P.dir(tp));
    if (!tdir) { x.err('mv: rename ' + s + ' to ' + dst + ': No such file or directory\n'); code = 1; return; }
    if (!sh.canWrite(sd) || !sh.canWrite(tdir)) { x.err('mv: rename ' + s + ' to ' + dst + ': Permission denied\n'); code = 1; return; }
    if (tp === sp) return;
    if (tdir.c[P.base(tp)] && f.i) { x.out('overwrite ' + dst + '? (y/n [n]) 模拟器替你答了 n：没覆盖\n', 'yl'); return; }
    delete sd.c[P.base(sp)]; tdir.c[P.base(tp)] = sn; sh.w.emit('fs', {sh, path: tp, from: sp, op: 'move'});
    if (f.v) x.out(s + ' -> ' + tp + '\n');
  });
  return code;
};
C.rm = (a, x) => {
  const sh = x.sh, {f, rest} = flags(a);
  if (!rest.length) { x.err('usage: rm [-f | -i] [-dIPRrvWx] file ...\n       unlink [--] file\n'); return 64; }
  const targets = rest.map(t => ({t, p: sh.abs(t)}));
  if (targets.some(o => o.p === '/' || o.p === sh.home) && (f.r || f.R)) { x.err('（模拟器拦下了：这条命令会删掉整个' + (targets.some(o => o.p === '/') ? '硬盘' : '家目录') + '。真终端不会拦你。）\n'); return 1; }
  const doit = () => {
    let code = 0;
    targets.forEach(({t, p}) => {
      const n = sh.node(p), d = sh.node(P.dir(p));
      if (!n) { if (!f.f) { x.err('rm: ' + t + ': No such file or directory\n'); code = 1; } return; }
      if (n.t === 'd' && !(f.r || f.R || f.d)) { x.err('rm: ' + t + ': is a directory\n'); code = 1; return; }
      if (n.t === 'd' && f.d && !(f.r || f.R) && Object.keys(n.c).length) { x.err('rm: ' + t + ': Directory not empty\n'); code = 1; return; }
      if (!sh.canWrite(d)) { x.err('rm: ' + t + ': Permission denied\n'); code = 1; return; }
      delete d.c[P.base(p)]; sh.w.emit('fs', {sh, path: p, op: 'rm'});
      if (f.v) x.out(t + '\n');
    });
    return code;
  };
  if (f.i && x.tty) {
    const q = targets.slice(); const self = sh;
    const next = (out) => { if (!q.length) return; const o = q.shift(); if (!sh.node(o.p)) { out('rm: ' + o.t + ': No such file or directory\n', 'er'); next(out); return; } self.ask('remove ' + o.t + '? ', out, (ans, out2) => { if (/^y/i.test(ans.trim())) { const d = sh.node(P.dir(o.p)); delete d.c[P.base(o.p)]; sh.w.emit('fs', {sh, path: o.p, op: 'rm'}); } next(out2); }); };
    next((s, c) => c === 'er' ? x.err(s) : x.out(s, c));
    return 0;
  }
  return doit();
};
C.tee = (a, x) => { const app = a.includes('-a'); const fs = a.filter(v => v !== '-a'); const s = x.stdin || ''; fs.forEach(f => x.sh.writeFile(f, s, app, (m, c) => x.err(m.replace('zsh: ', 'tee: ')))); x.out(s); return 0; };
C.trash = (a, x) => { const sh = x.sh, tr = sh.node(sh.home + '/.Trash'); let code = 0; a.filter(v => !v.startsWith('-')).forEach(t => { const p = sh.abs(t), n = sh.node(p); if (!n) { x.err('trash: ' + t + ': No such file or directory\n'); code = 1; return; } let nm = P.base(p); while (tr.c[nm]) nm = nm.replace(/(\.[^.]*)?$/, ' 副本$1'); delete sh.node(P.dir(p)).c[P.base(p)]; tr.c[nm] = n; sh.w.emit('fs', {sh, path: p, op: 'rm'}); }); return code; };
C.rmdir = (a, x) => { const sh = x.sh; let code = 0; a.forEach(t => { const p = sh.abs(t), n = sh.node(p); if (!n) { x.err('rmdir: ' + t + ': No such file or directory\n'); code = 1; } else if (n.t !== 'd') { x.err('rmdir: ' + t + ': Not a directory\n'); code = 1; } else if (Object.keys(n.c).length) { x.err('rmdir: ' + t + ': Directory not empty\n'); code = 1; } else { delete sh.node(P.dir(p)).c[P.base(p)]; sh.w.emit('fs', {sh, path: p, op: 'rm'}); } }); return code; };
C.find = (a, x) => {
  const sh = x.sh; let start = '.', i = 0; const tests = [];
  if (a[0] && !a[0].startsWith('-')) { start = a[0]; i = 1; }
  for (; i < a.length; i++) {
    if (a[i] === '-name' || a[i] === '-iname') { const re = globRe(a[++i] || ''), ci = a[i - 1] === '-iname'; tests.push((nm) => ci ? new RegExp(re.source, 'i').test(nm) : re.test(nm)); }
    else if (a[i] === '-type') { const t = a[++i]; tests.push((nm, n) => (t === 'd') === (n.t === 'd')); }
    else if (a[i] === '-maxdepth') { const m = +a[++i]; tests.max = m; }
    else if (a[i] === '-delete') { x.err('（模拟器不执行 find -delete：它会一口气删掉所有找到的东西，先不加 -delete 看一遍清单）\n'); return 1; }
    else { x.err('find: ' + a[i] + ': unknown primary or operator（模拟器只认 -name、-iname、-type、-maxdepth）\n'); return 1; }
  }
  const sp = sh.abs(start), sn = sh.node(sp);
  if (!sn) { x.err('find: ' + start + ': No such file or directory\n'); return 1; }
  const walk = (n, shown, depth) => {
    if (tests.every(t => t(P.base(shown) || shown, n))) x.out(shown + '\n');
    if (n.t === 'd' && (tests.max === undefined || depth < tests.max)) Object.keys(n.c).sort().forEach(k => walk(n.c[k], shown.replace(/\/$/, '') + '/' + k, depth + 1));
  };
  walk(sn, start, 0);
  return 0;
};
C.xargs = (a, x) => { const items = (x.stdin || '').split('\n').filter(Boolean); if (!a.length) { x.out(items.join(' ') + '\n'); return 0; } let I = null; if (a[0] === '-I') { I = a[1]; a = a.slice(2); } if (I) { let code = 0; items.forEach(it => { code |= x.sh.exec(a.map(w => w.split(I).join(it)), x); }); return code; } return x.sh.exec(a.concat(items), x); };
C.sed = (a, x) => {
  const sh = x.sh; let inplace = false; const rest = [];
  for (let i = 0; i < a.length; i++) { if (a[i] === '-i') { inplace = true; if (a[i + 1] === '' || a[i + 1] === "''") i++; } else if (a[i] === '-E' || a[i] === '-e') {} else rest.push(a[i]); }
  const m = (rest[0] || '').match(/^s(.)(.*?)\1(.*?)\1(g?)$/);
  if (!m) { x.err('（模拟器里的 sed 只认替换：sed \'s/旧/新/g\' 文件）\n'); return 1; }
  let re; try { re = new RegExp(m[2], m[4] ? 'g' : ''); } catch (e) { x.err('sed: 正则写错了\n'); return 1; }
  const rep = m[3].replace(/\\(\d)/g, '$$$1').replace(/&/g, '$$&');
  const doLine = s => linesOf(s).map(l => l.replace(re, rep)).join('\n') + (s ? '\n' : '');
  if (rest.length < 2) { x.out(doLine(x.stdin || '')); return 0; }
  let code = 0;
  rest.slice(1).forEach(t => { const n = sh.node(sh.abs(t)); if (!n || n.t !== 'f') { x.err('sed: ' + t + ': No such file or directory\n'); code = 1; return; } const s = doLine(n.s); if (inplace) { n.s = s; sh.w.emit('fs', {sh, path: sh.abs(t), op: 'write'}); } else x.out(s); });
  return code;
};
C.less = C.more = (a, x) => { const r = C.cat(a, x); if (x.tty) x.out('（真终端里 less 会占满屏幕一页一页翻：空格下一页，b 上一页，/ 搜索，q 退出。模拟器直接全印出来了）\n', 'dm'); return r; };
C.exec = (a, x) => a.length ? x.sh.exec(a, x) : 0;
C.which = (a, x) => { let code = 0; a.forEach(n => { if (x.sh.alias[n]) x.out(n + ': aliased to ' + x.sh.alias[n] + '\n'); else if (SH.builtin.has(n)) x.out(n + ': shell built-in command\n'); else { const h = x.sh.lookup(n); if (h) x.out(h.path + '\n'); else { x.out(n + ' not found\n'); code = 1; } } }); return code; };
C.type = (a, x) => { a.forEach(n => { if (x.sh.alias[n]) x.out(n + ' is an alias for ' + x.sh.alias[n] + '\n'); else if (SH.builtin.has(n)) x.out(n + ' is a shell builtin\n'); else { const h = x.sh.lookup(n); x.out(h ? n + ' is ' + h.path + '\n' : n + ' not found\n'); } }); return 0; };
C.export = (a, x) => { if (!a.length) { Object.keys(x.sh.env).sort().forEach(k => x.out(k + '=' + x.sh.env[k] + '\n')); return 0; } a.forEach(s => { const k = s.indexOf('='); if (k > 0) { x.sh.env[s.slice(0, k)] = s.slice(k + 1); delete x.sh.vars[s.slice(0, k)]; } else if (x.sh.vars[s] !== undefined) { x.sh.env[s] = x.sh.vars[s]; delete x.sh.vars[s]; } }); x.sh.w.emit('env', {sh: x.sh}); return 0; };
C.unset = (a, x) => { a.forEach(k => { delete x.sh.env[k]; delete x.sh.vars[k]; }); x.sh.w.emit('env', {sh: x.sh}); return 0; };
C.env = (a, x) => { Object.keys(x.sh.env).sort().forEach(k => x.out(k + '=' + x.sh.env[k] + '\n')); return 0; };
C.alias = (a, x) => { if (!a.length) { Object.keys(x.sh.alias).forEach(k => x.out(k + '=\'' + x.sh.alias[k] + '\'\n')); return 0; } a.forEach(s => { const k = s.indexOf('='); if (k > 0) x.sh.alias[s.slice(0, k)] = s.slice(k + 1); else if (x.sh.alias[s]) x.out(s + '=\'' + x.sh.alias[s] + '\'\n'); }); return 0; };
C.unalias = (a, x) => { a.forEach(k => delete x.sh.alias[k]); return 0; };
C.history = (a, x) => { const h = x.sh.hist; h.slice(Math.max(0, h.length - 16)).forEach((l, i) => x.out(String(h.length - Math.min(16, h.length) + i + 1).padStart(5) + '  ' + l + '\n')); return 0; };
C.whoami = (a, x) => { x.out((x.sh.root_ ? 'root' : x.sh.user) + '\n'); return 0; };
C.hostname = (a, x) => { x.out(x.sh.h.name + (x.sh.h.style === 'mac' ? '.local' : '') + '\n'); return 0; };
C.date = (a, x) => { const d = new Date(); x.out(d.toString().replace(/ GMT.*$/, '') + '\n'); return 0; };
C.uname = (a, x) => { const mac = x.sh.h.style === 'mac'; if (a.includes('-a')) x.out(mac ? 'Darwin ' + x.sh.h.name + '.local 25.2.0 Darwin Kernel Version 25.2.0: arm64\n' : 'Linux ' + x.sh.h.name + ' 6.8.0-49-generic #49-Ubuntu SMP aarch64 GNU/Linux\n'); else if (a.includes('-m')) x.out((mac ? 'arm64' : 'aarch64') + '\n'); else x.out((mac ? 'Darwin' : 'Linux') + '\n'); return 0; };
C.clear = (a, x) => { x.out('\u000c'); return 0; };
C.sw_vers = (a, x) => { x.out('ProductName:\t\tmacOS\nProductVersion:\t\t15.6\nBuildVersion:\t\t24G84\n'); return 0; };
C.tty = (a, x) => { x.out('/dev/ttys000\n'); return 0; };
C.cal = (a, x) => { const d = new Date(), y = d.getFullYear(), m = d.getMonth(); const first = new Date(y, m, 1).getDay(), days = new Date(y, m + 1, 0).getDate(); let s = ('      ' + (m + 1) + '月 ' + y).padEnd(20) + '\n日 一 二 三 四 五 六\n' + '   '.repeat(first); for (let i = 1; i <= days; i++) { s += String(i).padStart(2) + ((first + i) % 7 ? ' ' : '\n'); } x.out(s.replace(/ $/, '') + '\n'); return 0; };
C.true = () => 0; C.false = () => 1;
C.sleep = (a, x) => { x.out('（模拟器不真的等 ' + (a[0] || 0) + ' 秒）\n', 'dm'); return 0; };
C.exit = (a, x) => { x.out('\u0004'); return 0; };
C.source = (a, x) => { const n = x.sh.node(x.sh.abs(a[0] || '')); if (!n) { x.err('source: no such file or directory: ' + (a[0] || '') + '\n'); return 1; } n.s.split('\n').forEach(l => { if (l.trim() && !l.trim().startsWith('#')) x.sh.run(l, (s, c) => c === 'er' ? x.err(s) : x.out(s, c)); }); x.sh.hist.splice(-n.s.split('\n').filter(l => l.trim() && !l.trim().startsWith('#')).length); return 0; };
C.open = (a, x) => { const t = a.filter(v => !v.startsWith('-'))[0] || '.'; if (a.includes('-a')) { x.sh.w.emit('open', {sh: x.sh, app: a[a.indexOf('-a') + 1], path: a[a.indexOf('-a') + 2]}); return 0; } if (/^https?:/.test(t)) { x.sh.w.emit('open', {sh: x.sh, url: t}); x.out('（在浏览器里打开了 ' + t + '）\n', 'dm'); return 0; } const p = x.sh.abs(t), n = x.sh.node(p); if (!n) { x.err('The file ' + p + ' does not exist.\n'); return 1; } x.sh.w.emit('open', {sh: x.sh, path: p}); if (!x.sh.w.events.length || x.tty) x.out(n.t === 'd' ? '（访达打开了这个文件夹：' + P.short(p, x.sh.home) + '）\n' : '（用默认的应用打开了 ' + P.base(p) + '）\n', 'dm'); return 0; };
C.say = (a, x) => { const t = a.join(' '); try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); speechSynthesis.speak(u); } catch (e) {} x.out('（Mac 把这句话念了出来）\n', 'dm'); return 0; };
C.chmod = (a, x) => {
  const sh = x.sh, {f, rest} = flags(a.filter(v => !/^[ugoa]*[+-=][rwx]+$/.test(v) || false)); const modeArg = a.find(v => /^[0-7]{3}$/.test(v) || /^[ugoa]*[+-=][rwx]+$/.test(v));
  const files = a.filter(v => v !== modeArg && !v.startsWith('-'));
  if (!modeArg || !files.length) { x.err('usage:\tchmod [-fhv] [-R [-H | -L | -P]] [-a | +a | =a  [i][# [ n]]] mode|entry file ...\n'); return 1; }
  let code = 0;
  files.forEach(t => {
    const n = sh.node(sh.abs(t)); if (!n) { x.err('chmod: ' + t + ': No such file or directory\n'); code = 1; return; }
    if (n.owner && n.owner !== sh.user && !sh.root_) { x.err('chmod: Unable to change file mode on ' + t + ': Operation not permitted\n'); code = 1; return; }
    if (/^[0-7]{3}$/.test(modeArg)) n.mode = modeArg.split('').map(d => { d = +d; return (d & 4 ? 'r' : '-') + (d & 2 ? 'w' : '-') + (d & 1 ? 'x' : '-'); }).join('');
    else { const m = modeArg.match(/^([ugoa]*)([+-=])([rwx]+)$/), who = m[1] || 'a', arr = n.mode.split(''); const idx = {u: 0, g: 3, o: 6}; (who.includes('a') ? 'ugo' : who).split('').forEach(w => { m[3].split('').forEach(p => { const k = idx[w] + 'rwx'.indexOf(p); arr[k] = m[2] === '-' ? '-' : p; }); }); n.mode = arr.join(''); }
    sh.w.emit('fs', {sh, path: sh.abs(t), op: 'chmod'});
  });
  return code;
};
C.sudo = (a, x) => {
  const sh = x.sh;
  if (!a.length) { x.err('usage: sudo -h | -K | -k | -V\n'); return 1; }
  if (!x.tty) { const was = sh.root_; sh.root_ = true; const r = sh.exec(a, x); sh.root_ = was; return r; }
  sh.ask('Password:', (s, c) => x.out(s, c), (ans, out) => {
    out('（模拟器：你输入的密码不会显示，连星号都没有，这是正常的。真 Mac 上这里要输入你的开机密码）\n', 'dm');
    const was = sh.root_; sh.root_ = true;
    const r = sh.exec(a, {sh, stdin: null, tty: true, out: (s, c) => out(s, c), err: s => out(s, 'er')});
    sh.root_ = was; sh.status = r;
  }, true);
  return 0;
};
C.ps = (a, x) => {
  const rows = (x.sh.procs || [[1, '??', '/sbin/launchd'], [412, '??', '/System/Library/CoreServices/Finder.app'], [588, '??', '/Applications/Safari.app/Contents/MacOS/Safari'], [901, 'ttys000', '-zsh'], [1290, 'ttys001', 'python3 -m http.server 8000']]);
  x.out('  PID TTY           TIME CMD\n');
  rows.filter(r => a.length || /tty/.test(r[1])).forEach(r => x.out(String(r[0]).padStart(5) + ' ' + r[1].padEnd(9) + '    0:00.' + pad(r[0] % 97, 2) + ' ' + r[2] + '\n'));
  return 0;
};
C.kill = (a, x) => { const pid = +a.filter(v => !v.startsWith('-'))[0]; const ps = x.sh.procs; if (!pid) { x.err('kill: usage: kill [-s sigspec | -n signum | -sigspec] pid | jobspec ...\n'); return 1; } if (ps) { const k = ps.findIndex(r => r[0] === pid); if (k < 0) { x.err('kill: kill ' + pid + ' failed: no such process\n'); return 1; } ps.splice(k, 1); x.sh.w.emit('kill', {sh: x.sh, pid}); } return 0; };
C.jobs = (a, x) => { x.sh.jobs.forEach(j => x.out('[' + j.n + ']  + running    ' + j.cmd + '\n')); return 0; };
C.top = (a, x) => { x.out('（top 在真终端里会占满屏幕、每秒刷新一次，按 q 退出。模拟器只印一张快照：）\n', 'dm'); return C.ps(['-e'], x); };
C.du = (a, x) => { const sh = x.sh; const t = a.filter(v => !v.startsWith('-'))[0] || '.'; const n = sh.node(sh.abs(t)); if (!n) { x.err('du: ' + t + ': No such file or directory\n'); return 1; } const sz = m => m.t === 'd' ? Object.values(m.c).reduce((s, v) => s + sz(v), 4) : Math.max(4, Math.ceil(new Blob([m.s]).size / 1024) * 4); x.out((a.includes('-h') ? (sz(n) / 2 | 0) + 'K' : String(sz(n))) + '\t' + t + '\n'); return 0; };
C.file = (a, x) => { a.forEach(t => { const n = x.sh.node(x.sh.abs(t)); if (!n) { x.out(t + ': cannot open `' + t + "' (No such file or directory)\n"); return; } let k = n.t === 'd' ? 'directory' : /^%PDF/.test(n.s) ? 'PDF document, version 1.7' : /^PK/.test(n.s) ? 'Zip archive data' : /JPEG/.test(n.s) ? 'JPEG image data' : /PNG/.test(n.s) ? 'PNG image data' : n.s.startsWith('#!') ? 'a ' + n.s.slice(2).split('\n')[0] + ' script text executable, ASCII text' : !n.s ? 'empty' : /[^\x00-\x7f]/.test(n.s) ? 'Unicode text, UTF-8 text' : 'ASCII text'; x.out(t + ': ' + k + '\n'); }); return 0; };
C.tree = (a, x) => { const sh = x.sh, t = a.filter(v => !v.startsWith('-'))[0] || '.'; const n = sh.node(sh.abs(t)); if (!n) { x.err(t + ' [error opening dir]\n'); return 1; } let nd = 0, nf = 0; x.out(t + '\n', 'di'); const walk = (m, pre) => { const ks = Object.keys(m.c).filter(k => a.includes('-a') || !k.startsWith('.')).sort(); ks.forEach((k, i) => { const last = i === ks.length - 1, c = m.c[k]; x.out(pre + (last ? '└── ' : '├── ')); x.out(k + '\n', lsCls(c)); if (c.t === 'd') { nd++; walk(c, pre + (last ? '    ' : '│   ')); } else nf++; }); }; walk(n, ''); x.out('\n' + nd + ' directories, ' + nf + ' files\n'); return 0; };
C.help = (a, x) => { x.out('这是一个教学用的模拟终端。认识的命令：\n', 'dm'); x.out(Object.keys(SH.cmds).sort().join('  ') + '\n'); x.out('按 Tab 补全，↑↓ 翻历史，Ctrl-L 清屏。所有改动只在这个网页里，刷新就还原。\n', 'dm'); return 0; };
C.man = (a, x) => { const p = SH.man[a[0]]; if (!a.length) { x.err('What manual page do you want?\nFor example, try \'man man\'.\n'); return 1; } if (!p) { x.err('No manual entry for ' + a[0] + '（模拟器只收了几页）\n'); return 1; } x.out(p + '\n'); if (x.tty) x.out('（真终端里 man 用 less 翻页：空格下一页，/ 搜索，q 退出）\n', 'dm'); return 0; };
C.zsh = C.bash = C.sh = (a, x) => { if (a[0] && a[0] !== '-c') { const n = x.sh.node(x.sh.abs(a[0])); if (!n || n.t !== 'f') { x.err('zsh: can\'t open input file: ' + a[0] + '\n'); return 127; } return x.sh.runScript(n, a, x); } if (a[0] === '-c' && a[1] !== undefined) { const sub = Object.create(x.sh); sub.env = Object.assign({}, x.sh.env); sub.vars = {}; sub.alias = {}; sub.hist = []; sub.pending = null; sub._run(a[1], (s, c) => c === 'er' ? x.err(s) : x.out(s, c)); return sub.status; } x.out('（模拟器里不开新的 shell。真终端里会进入一层新的 shell，用 exit 回来）\n', 'dm'); return 0; };
C.python3 = (a, x) => { x.out('（这个模拟器不会跑 Python。请在真终端里试：python3 文件名.py）\n', 'dm'); return 0; };
C.brew = (a, x) => {
  const sh = x.sh, sub = a[0], pk = a[1];
  const known = {python: 'Homebrew 的 Python（命令叫 python3）', tree: '一个把文件夹画成树的小工具', tmux: '终端复用器（第十七章）', git: '更新版本的 git', gh: 'GitHub 的命令行工具（第十三章）', wget: '下载文件', ripgrep: '很快的 grep，命令叫 rg', fd: '很快的 find', jq: '处理 JSON', tldr: '命令的简明例子', node: 'JavaScript 运行环境', uv: 'Python 的包管理工具（第二十章）', htop: '好看一点的 top'};
  sh.brewed = sh.brewed || {};
  if (sub === 'install') { if (!pk) { x.err('Error: Invalid usage: This command requires at least 1 formula or cask argument.\n'); return 1; } if (!known[pk]) { x.err('Error: No available formula with the name "' + pk + '".（模拟器只收了几个：' + Object.keys(known).join(' ') + '）\n'); return 1; } x.out('==> Fetching downloads for: ' + pk + '\n==> Pouring ' + pk + '--x.y.z.arm64_sequoia.bottle.tar.gz\n🍺  /opt/homebrew/Cellar/' + pk + '/x.y.z: 9 files, 1.2MB\n'); sh.brewed[pk] = 1; const bin = sh.node('/opt/homebrew/bin'); const cmd = pk === 'ripgrep' ? 'rg' : pk === 'python' ? 'python3' : pk; if (bin) bin.c[cmd] = fnode('', {mode: 'rwxr-xr-x'}); return 0; }
  if (sub === 'list') { x.out(Object.keys(sh.brewed).join('\n') + (Object.keys(sh.brewed).length ? '\n' : '')); return 0; }
  if (sub === 'search') { Object.keys(known).filter(k => k.includes(pk || '')).forEach(k => x.out(k + '\n')); return 0; }
  if (sub === 'info') { x.out(pk + ': ' + (known[pk] || '（模拟器里没有）') + '\n'); return 0; }
  if (sub === 'update' || sub === 'upgrade') { x.out('==> Updated Homebrew from x.y.z to x.y.z+1.\n（模拟器）\n'); return 0; }
  if (sub === 'uninstall') { delete sh.brewed[pk]; x.out('Uninstalling /opt/homebrew/Cellar/' + pk + '... \n'); return 0; }
  x.out('Example usage:\n  brew search TEXT|/REGEX/\n  brew info [FORMULA|CASK...]\n  brew install FORMULA|CASK...\n  brew update\n  brew upgrade [FORMULA|CASK...]\n  brew uninstall FORMULA|CASK...\n  brew list [FORMULA|CASK...]\n'); return 0;
};
C.rg = (a, x) => C.grep(['-rn'].concat(a.length === 1 ? [a[0], '.'] : a), x);
SH.man.ls = 'LS(1)                    General Commands Manual                   LS(1)\n\nNAME\n     ls – list directory contents\n\nSYNOPSIS\n     ls [-@ABCFGHILOPRSTUWabcdefghiklmnopqrstuvwxy1%,] [--color=when]\n        [-D format] [file ...]\n\nDESCRIPTION\n     For each operand that names a file of a type other than directory, ls\n     displays its name as well as any requested, associated information.\n\n     -a      Include directory entries whose names begin with a dot (‘.’).\n     -l      (The lowercase letter “ell”.) List files in the long format.\n     -t      Sort by descending time modified (most recently modified first).\n     -r      Reverse the order of the sort.\n     -h      When used with the -l option, use unit suffixes: Byte, Kilobyte...';
SH.man.cd = 'cd 是 zsh 的内建命令，没有单独的 man 页。在 zsh 里可以 man zshbuiltins 看所有内建命令。\n\ncd [ dir ]   换到 dir；不写 dir 就回家目录；cd - 回到上一个目录。';
SH.man.rm = 'RM(1)                    General Commands Manual                   RM(1)\n\nNAME\n     rm, unlink – remove directory entries\n\nSYNOPSIS\n     rm [-f | -i] [-dIRrvWx] file ...\n\nDESCRIPTION\n     -f      Attempt to remove the files without prompting for confirmation...\n     -i      Request confirmation before attempting to remove each file...\n     -R      Attempt to remove the file hierarchy rooted in each file argument.\n     -r      Equivalent to -R.\n     -v      Be verbose when deleting files, showing them as they are removed.';
SH.man.grep = 'GREP(1)                  General Commands Manual                 GREP(1)\n\nNAME\n     grep, egrep, fgrep, rgrep – file pattern searcher\n\nDESCRIPTION\n     -i, --ignore-case   Perform case insensitive matching.\n     -n, --line-number   Each output line is preceded by its relative line number.\n     -r, --recursive     Recursively search subdirectories listed.\n     -v, --invert-match  Selected lines are those not matching any of the patterns.\n     -c, --count         Only a count of selected lines is written to standard output.\n     -l                  Only the names of files containing selected lines are written.';

/* ---------- 画一个终端 ----------
   opt: {world, host, title, ex:[[按钮字, 命令]], tasks:[{t, ok(sh, line, outText)}], cls:'tall', welcome, onRun(sh, line, outText), cwd} */
function term(box, opt){
  opt = opt || {};
  const world = opt.world || makeWorld();
  let sh = opt.shell || new Shell(world, opt.host || 'mac');
  if (opt.cwd) sh.cwd = opt.cwd;
  const stack = [];
  const api = {get sh(){ return sh; }, world, run: c => submit(c), focus: () => inp && inp.focus(), editor: null};
  box.innerHTML = '<div class="win dark"><div class="wbar"><i></i><i></i><i></i><span></span></div><div class="term ' + (opt.cls || '') + '" tabindex="-1"></div>' + (opt.ex ? '<div class="termbar"></div>' : '') + '</div>' + (opt.tasks ? '<ul class="tasks"></ul>' : '');
  const scr = $('.term', box), title = $('.wbar span', box), bar = $('.termbar', box), tl = $('.tasks', box);
  const setTitle = () => { title.textContent = opt.title || (sh.user + ' — ' + (sh.h.style === 'mac' ? '-zsh' : 'ssh ' + sh.h.name) + ' — 80×24'); };
  setTitle();
  let line = null, inp = null, hpos = -1, outBuf = '';
  const print = (s, c) => {
    outBuf += s;
    if (s.includes('\u000c')) { scr.innerHTML = ''; newLine(); s = s.replace(/\u000c/g, ''); if (!s) return; }
    if (s.includes('\u0004')) { s = s.replace(/\u0004/g, ''); if (stack.length) { const back = stack.pop(); out2('Connection to ' + (sh.connName || sh.h.name) + ' closed.\n', 'dm'); if (sh.onLogout) sh.onLogout(false); sh = back; setTitle(); world.emit('host', {sh}); } else out2('[进程已完成]（模拟器：真终端的这个窗口就不能再输入了。这里给你接着用）\n', 'dm'); return; }
    out2(s, c);
  };
  const out2 = (s, c) => {
    const parts = s.split('\n');
    parts.forEach((p, i) => {
      if (i > 0) newLine();
      if (p) { const sp = document.createElement('span'); if (c) sp.className = c; sp.textContent = p; line.appendChild(sp); }
    });
  };
  const newLine = () => { line = document.createElement('div'); line.className = 'ln'; scr.appendChild(line); };
  const showPrompt = () => {
    if (!line || line.textContent || line.querySelector('span')) newLine();
    const pr = sh.pending ? '' : sh.prompt.html;
    line.classList.add('inl');
    line.innerHTML = '<span class="pp">' + pr + '</span>';
    if (sh.pending) { const last = scr.children[scr.children.length - 2]; if (last && last.textContent) { line.remove(); line = last; line.classList.add('inl'); } }
    inp = document.createElement('input'); inp.type = sh.pending && (sh.pendingSecret || /password|passphrase/i.test(line.textContent)) ? 'password' : 'text';
    inp.setAttribute('autocomplete', 'off'); inp.setAttribute('autocapitalize', 'off'); inp.setAttribute('spellcheck', 'false'); inp.setAttribute('aria-label', '在这里输入命令');
    line.appendChild(inp);
    scr.scrollTop = scr.scrollHeight;
  };
  const submit = (cmd, typed) => {
    if (/^\s*\^C\s*$/.test(cmd) && (sh.onInt || sh.pending)) { interrupt(); return; }
    if (inp) { const wasPending = !!sh.pending; const span = document.createElement('span'); span.textContent = wasPending && /password|passphrase/i.test(line.textContent) ? '' : cmd; inp.replaceWith(span); line.classList.remove('inl'); inp = null; }
    outBuf = '';
    const wasPending = !!sh.pending;
    newLine();
    const before = sh;
    // ssh 之类的命令可以换 shell：返回 {push: 新 shell}
    sh._push = null;
    sh.run(cmd, print);
    if (sh._push) { stack.push(sh); const nsh = sh._push; sh._push = null; sh = nsh; setTitle(); world.emit('host', {sh}); }
    if (line && !line.textContent && !line.querySelector('span')) { line.remove(); line = scr.lastElementChild; }
    if (sh._edit && typeof openEditor === 'function') {
      const ed = sh._edit; sh._edit = null; outBuf = '';
      api.editor = openEditor($('.win', box), ed, text => { api.editor = null; newLine(); ed.done(text, print); if (line && !line.textContent && !line.querySelector('span')) { line.remove(); line = scr.lastElementChild; } world.emit('edited', {sh, path: ed.path, text, ed}); if (opt.onRun) opt.onRun(sh, cmd, outBuf); checkTasks(cmd, outBuf, before); showPrompt(); inp.focus({preventScroll: true}); });
      return;
    }
    if (opt.onRun) opt.onRun(sh, cmd, outBuf);
    checkTasks(cmd, outBuf, before);
    hpos = -1;
    showPrompt();
  };
  const checkTasks = (cmd, o, s) => {
    if (!opt.tasks) return;
    opt.tasks.forEach((t, i) => { if (!t.done && t.ok(sh, cmd, o, s)) { t.done = true; $$('li', tl)[i].classList.add('ok'); } });
  };
  // Ctrl-C：打断前台的程序（sh.onInt 是前台程序留下的“收尾”函数，比如服务器印 bye）
  const interrupt = () => {
    if (!inp) return;
    const v = inp.value; const sp = document.createElement('span'); sp.textContent = v + '^C'; inp.replaceWith(sp); line.classList.remove('inl'); inp = null; sh.pending = null; sh.pendingSecret = false;
    const f = sh.onInt; sh.onInt = null;
    if (f) { newLine(); outBuf = ''; f(print); if (line && !line.textContent && !line.querySelector('span')) { line.remove(); line = scr.lastElementChild; } checkTasks('^C', outBuf, sh); }
    showPrompt();
  };
  api.interrupt = () => { interrupt(); };
  // 网断了：不经过 exit，直接回到上一台机器
  api.drop = msg => {
    if (!stack.length) return false;
    if (inp) { const sp = document.createElement('span'); sp.textContent = inp.value; inp.replaceWith(sp); line.classList.remove('inl'); inp = null; }
    newLine(); out2(msg || 'client_loop: send disconnect: Broken pipe', 'er');
    if (sh.onLogout) sh.onLogout(true);
    sh.pending = null; sh.onInt = null; sh = stack.pop(); setTitle(); world.emit('host', {sh}); showPrompt(); return true;
  };
  // 后台、前台程序晚一点才印出来的字（比如服务器每收到一个请求记一行），插在输入行前面
  world.on((k, d) => {
    if (k !== 'tlog' || d.sh !== sh || !line) return;
    const parts = d.text.replace(/\n$/, '').split('\n');
    parts.forEach(p => { const el = document.createElement('div'); el.className = 'ln'; const sp = document.createElement('span'); if (d.cls) sp.className = d.cls; sp.textContent = p; el.appendChild(sp); line.before(el); });
    scr.scrollTop = scr.scrollHeight;
  });
  if (tl) tl.innerHTML = opt.tasks.map(t => '<li>' + t.t + '</li>').join('');
  scr.addEventListener('click', () => { if (inp && !getSelection().toString()) inp.focus({preventScroll: true}); });
  scr.addEventListener('keydown', e => {
    if (!inp || e.target !== inp) return;
    if (e.key === 'Enter') { e.preventDefault(); submit(inp.value); }
    else if (e.key === 'ArrowUp' || e.key === 'ArrowDown') { e.preventDefault(); const h = sh.hist; if (!h.length) return; if (e.key === 'ArrowUp') hpos = hpos < 0 ? h.length - 1 : Math.max(0, hpos - 1); else hpos = hpos < 0 ? -1 : hpos + 1; if (hpos >= h.length) hpos = -1; inp.value = hpos < 0 ? '' : h[hpos]; }
    else if (e.key === 'Tab') {
      e.preventDefault(); if (sh.pending) return;
      const c = sh.complete(inp.value); if (!c.length) return;
      if (c.length === 1) { inp.value += c[0].add; return; }
      let pre = c[0].add.replace(/[ \/]$/, '');
      c.forEach(o => { while (pre && !o.add.startsWith(pre)) pre = pre.slice(0, -1); });
      if (pre) { inp.value += pre; return; }
      const v = inp.value, sp = document.createElement('span'); sp.textContent = v; inp.replaceWith(sp); line.classList.remove('inl'); inp = null;
      newLine(); out2(c.map(o => o.show).join('   '), 'dm'); showPrompt(); inp.value = v; inp.focus();
    }
    else if (e.key === 'l' && e.ctrlKey) { e.preventDefault(); const v = inp.value; scr.innerHTML = ''; line = null; showPrompt(); inp.value = v; inp.focus(); }
    else if (e.key === 'c' && e.ctrlKey) { e.preventDefault(); interrupt(); inp.focus(); }
  });
  if (opt.welcome) { newLine(); out2(opt.welcome, 'dm'); }
  else { newLine(); out2('Last login: Mon Dec  8 10:31:07 on ttys000', 'dm'); }
  showPrompt();
  if (bar) { bar.innerHTML = opt.ex.map((e, i) => '<button data-i="' + i + '" title="把这条命令填进去">' + esc(e[0]) + '</button>').join(''); bar.addEventListener('click', ev => { const b = ev.target.closest('button'); if (!b || !inp) return; const c = opt.ex[+b.dataset.i][1]; if (c === '^C') { interrupt(); return; } inp.value = c; inp.focus({preventScroll: true}); }); }
  return api;
}
