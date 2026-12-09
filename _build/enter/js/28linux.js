/* ===================== 第三部：Linux 机器和 ssh =====================
   linuxHost(w, key, o)     往世界里加一台 Linux（照 Ubuntu 24.04 的样子）
   loginShell(w, key, user) 以某个用户登录那台机器，得到一个 Shell
   labWorld(o)              第三部常用的世界：Mac + 虚拟机 lab（192.168.64.5）
   reach(sh, host, port)    从 sh 所在的机器连 host:port，看连不连得上
   这一份管：机器、文件复制、ssh、ssh-keygen、ssh-copy-id、scp、rsync、limactl/lima、
   hostname ip free df uptime id groups useradd adduser usermod passwd chown reboot。
   服务、防火墙、apt、Python、容器、tmux 在 29srv.js。
   远程机器上的输出是照 Ubuntu 24.04 写的示意；版本号、时间、编号以你看到的为准。 */
const LBINS = {
  '/usr/local/sbin': '', '/usr/local/bin': '',
  '/usr/sbin': 'ufw useradd adduser usermod reboot sshd chown',
  '/usr/bin': 'ls cat cp mv rm mkdir rmdir pwd echo chmod ps kill sleep date bash sh printf tee sudo grep find head tail wc sort uniq sed xargs less more man which touch whoami hostname uname env tr cut git ssh scp rsync ssh-keygen ssh-copy-id python3 pip pip3 vim nano curl tar clear du file tree top history diff apt apt-get systemctl journalctl ss ip free df uptime id groups passwd tmux docker nohup',
  '/sbin': '', '/bin': ''
};
BINS['/usr/bin'] += ' rsync ssh-keygen ssh-copy-id pip3 nohup';
const L_T0 = Date.UTC(2026, 11, 9, 7, 40, 0);
const OS_REL = 'PRETTY_NAME="Ubuntu 24.04.1 LTS"\nNAME="Ubuntu"\nVERSION_ID="24.04"\nVERSION="24.04.1 LTS (Noble Numbat)"\nVERSION_CODENAME=noble\nID=ubuntu\nID_LIKE=debian\nHOME_URL="https://www.ubuntu.com/"\n';
const SSHD_MAIN = '# This is the sshd server system-wide configuration file.  See\n# sshd_config(5) for more information.\n\nInclude /etc/ssh/sshd_config.d/*.conf\n\n#Port 22\n#PermitRootLogin prohibit-password\n#PubkeyAuthentication yes\n\n# To disable tunneled clear text passwords, change to "no" here!\n#PasswordAuthentication yes\n#PermitEmptyPasswords no\n\nKbdInteractiveAuthentication no\n\nUsePAM yes\n\nX11Forwarding yes\nPrintMotd no\n';
function lrand(n, abc){ abc = abc || 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'; let s = ''; for (let i = 0; i < n; i++) s += abc[Math.floor(Math.random() * abc.length)]; return s; }
const lhex = n => lrand(n, '0123456789abcdef');
function lnow(w){ return L_T0 + (w.ticks || 0) * 1000; }
function ltime(w, fmt){
  const d = new Date(lnow(w)), M = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '), W = 'Sun Mon Tue Wed Thu Fri Sat'.split(' ');
  const hh = pad(d.getUTCHours(), 2) + ':' + pad(d.getUTCMinutes(), 2) + ':' + pad(d.getUTCSeconds(), 2);
  if (fmt === 'j') return M[d.getUTCMonth()] + ' ' + pad(d.getUTCDate(), 2) + ' ' + hh;
  if (fmt === 's') return W[d.getUTCDay()] + ' ' + d.getUTCFullYear() + '-' + pad(d.getUTCMonth() + 1, 2) + '-' + pad(d.getUTCDate(), 2) + ' ' + hh + ' UTC';
  return W[d.getUTCDay()] + ' ' + M[d.getUTCMonth()] + ' ' + String(d.getUTCDate()).padStart(2) + ' ' + hh + ' ' + d.getUTCFullYear();
}
function jlog(h, unit, ident, msg){ (h.journal = h.journal || []).push({t: lnow(h.w), unit, ident, msg}); }

function linuxTree(o){
  const u = o.user, home = o.home;
  const ro = {owner: 'root'};
  const homes = {};
  if (u !== 'root') homes[P.base(home)] = dnode({'.bashrc': fnode('# ~/.bashrc\nalias ll=\'ls -alF\'\n', {owner: u}), '.profile': fnode('# ~/.profile\n', {owner: u}), '.ssh': dnode({authorized_keys: fnode(o.keys || '', {owner: u, mode: 'rw-------'})}, {owner: u, mode: 'rwx------'})}, {owner: u, mode: 'rwxr-x---'});
  const rootHome = dnode(u === 'root' ? {'.bashrc': fnode('# ~/.bashrc\n', ro), '.ssh': dnode({authorized_keys: fnode(o.keys || '', {owner: 'root', mode: 'rw-------'})}, {owner: 'root', mode: 'rwx------'})} : {}, {owner: 'root', mode: 'rwx------'});
  return dnode({
    bin: dnode({}, ro), boot: dnode({}, ro), dev: dnode({null: fnode('', {owner: 'root', mode: 'rw-rw-rw-'})}, ro),
    etc: dnode({
      hostname: fnode(o.name + '\n', ro), hosts: fnode('127.0.0.1 localhost\n127.0.1.1 ' + o.name + '\n', ro), 'os-release': fnode(OS_REL, ro),
      passwd: fnode('root:x:0:0:root:/root:/bin/bash\n' + (u !== 'root' ? u + ':x:1000:1000:' + u + ':' + home + ':/bin/bash\n' : ''), ro),
      ssh: dnode({sshd_config: fnode(SSHD_MAIN, ro), 'sshd_config.d': dnode(o.cloud ? {'60-cloudimg-settings.conf': fnode('PasswordAuthentication no\n', ro)} : {}, ro)}, ro),
      systemd: dnode({system: dnode({'multi-user.target.wants': dnode({}, ro)}, ro)}, ro),
      apt: dnode({'sources.list.d': dnode({'ubuntu.sources': fnode('Types: deb\nURIs: http://ports.ubuntu.com/ubuntu-ports/\nSuites: noble noble-updates noble-backports\nComponents: main restricted universe multiverse\n', ro)}, ro)}, ro)
    }, ro),
    home: dnode(homes, ro), opt: dnode({}, ro), root: rootHome, srv: dnode({}, ro),
    tmp: dnode({}, {owner: 'root', mode: 'rwxrwxrwt'}),
    usr: dnode({bin: dnode({}, ro), sbin: dnode({}, ro), local: dnode({bin: dnode({}, ro)}, ro), lib: dnode({systemd: dnode({system: dnode({'ssh.service': fnode('[Unit]\nDescription=OpenBSD Secure Shell server\n', ro)}, ro)}, ro)}, ro)}, ro),
    var: dnode({log: dnode({}, ro), lib: dnode({}, ro)}, ro)
  }, ro);
}
/* 加一台 Linux。o: {name, ip, user, home, pw, keys, cloud, dns, sg, lima} */
function linuxHost(w, key, o){
  o = Object.assign({user: 'you'}, o || {});
  o.home = o.home || (o.user === 'root' ? '/root' : '/home/' + o.user);
  const h = {w, key, name: o.name || key, ip: o.ip || null, dns: o.dns || [], root: linuxTree(o), user: o.user, home: o.home, style: 'linux', os: 'Linux', bins: LBINS,
    hk: 'AAAAC3NzaC1lZDI1NTE5AAAAI' + lrand(43), fp: 'SHA256:' + lrand(43), pw: Object.assign({}, o.pw || {}),
    groups: {root: ['root']}, units: {}, journal: [], ufw: {on: false, rules: []}, pkgs: new Set(['openssh-server', 'python3', 'curl', 'git', 'tmux', 'rsync', 'vim', 'nano', 'unattended-upgrades', 'ca-certificates']),
    procs: [], tmux: {}, docker: null, up: true, boots: 1, sg: o.sg || null, lima: !!o.lima, nextPid: 1200, upgradable: o.upgradable === undefined ? 12 : o.upgradable};
  if (o.user !== 'root') h.groups[o.user] = [o.user, 'adm', 'sudo', 'users'];
  ['ssh', 'cron', 'unattended-upgrades'].forEach(n => h.units[n] = {name: n, builtin: true, desc: {ssh: 'OpenBSD Secure Shell server', cron: 'Regular background program processing daemon', 'unattended-upgrades': 'Unattended Upgrades Shutdown'}[n], active: 'active', enabled: true, pid: h.nextPid += 7, since: lnow(w)});
  w.hosts[key] = h;
  if (!w._lticks) { w._lticks = true; w.on(k => { if (k === 'ran') w.ticks = (w.ticks || 0) + 3; }); }
  return h;
}
function loginShell(w, key, user){
  const h = w.hosts[key], sh = new Shell(w, key);
  user = user || h.user;
  if (user !== h.user) { sh.user = user; sh.home = user === 'root' ? '/root' : '/home/' + user; sh.cwd = sh.node(sh.home) ? sh.home : '/'; sh.env.HOME = sh.home; sh.env.USER = user; }
  if (user === 'root') { sh.root_ = true; sh.user = 'root'; }
  if (h.style !== 'mac') { sh.alias.ll = 'ls -alF'; sh.env.SHELL = '/bin/bash'; }
  sh.groups = new Set(h.groups[user] || []);
  sh.alive = true;
  return sh;
}
function labWorld(o){
  o = o || {};
  const w = o.world || makeWorld();
  w.hosts.mac.tunnels = [];
  linuxHost(w, 'lab', Object.assign({name: 'lab', ip: '192.168.64.5', user: 'you', pw: {you: 'lab-pass'}}, o.lab || {}));
  return w;
}
/* 在 sh 上新建一把钥匙（不问问题，给装置预先准备用） */
function lMakeKey(sh, path, comment, pass){
  const pub = 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI' + lrand(43) + ' ' + (comment || sh.user + '@' + sh.h.name + (sh.h.style === 'mac' ? '.local' : ''));
  const dir = P.dir(path);
  if (!sh.node(dir)) lMkdirs(sh, dir, 'rwx------');
  const d = sh.node(dir), o = sh.root_ ? 'root' : sh.user;
  d.c[P.base(path)] = Object.assign(fnode('-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAAA' + lrand(40) + '\n' + lrand(70) + '\n-----END OPENSSH PRIVATE KEY-----\n', {owner: o, mode: 'rw-------'}), {pub, fp: 'SHA256:' + lrand(43), pass: pass || ''});
  d.c[P.base(path) + '.pub'] = fnode(pub + '\n', {owner: o});
  return pub;
}
function lMkdirs(sh, path, mode){
  let n = sh.root, cur = '';
  path.split('/').filter(Boolean).forEach(x => { cur += '/' + x; if (!n.c[x]) n.c[x] = dnode({}, {owner: sh.root_ ? 'root' : sh.user, mode: mode || 'rwxr-xr-x'}); n = n.c[x]; });
  return n;
}
function lAuthorize(h, user, pub){
  const home = user === 'root' ? '/root' : '/home/' + user;
  const sh = loginShell(h.w, h.key, 'root');
  const sd = lMkdirs(sh, home + '/.ssh', 'rwx------'); sd.owner = user;
  if (!sd.c.authorized_keys) sd.c.authorized_keys = fnode('', {owner: user, mode: 'rw-------'});
  sd.c.authorized_keys.s += pub.trim() + '\n';
}

/* ---------- 连得上吗 ---------- */
function lHostOf(w, name){ return Object.values(w.hosts).find(x => x.ip === name || (x.dns || []).includes(name)); }
function ufwAllows(h, port){
  return h.ufw.rules.some(r => r.act === 'ALLOW' && (r.port === port || (r.app === 'OpenSSH' && port === sshdEff(h).port)));
}
function lListeners(h){
  const L = [];
  if (h.style !== 'mac' && h.units && h.units.ssh && h.units.ssh.active === 'active') { const p = sshdEff(h).port; L.push({addr: '0.0.0.0', port: p, proc: 'sshd', pid: h.units.ssh.pid, ssh: true}, {addr: '[::]', port: p, proc: 'sshd', pid: h.units.ssh.pid, ssh: true}); }
  Object.values(h.units || {}).forEach(u => { if (u.listen && u.active === 'active') L.push(Object.assign({unit: u.name, pid: u.pid}, u.listen)); });
  (h.procs || []).forEach(p => { if (p.listen && p.alive) L.push(Object.assign({pid: p.pid, procObj: p}, p.listen)); });
  if (h.docker) h.docker.ps.forEach(c => { if (c.up && c.pub) L.push({addr: c.pub.addr, port: c.pub.hp, proc: 'docker-proxy', docker: c, app: c.app, bindIn: c.bindIn, logTo: c}); });
  return L;
}
function reach(fromSh, host, port){
  const w = fromSh.w;
  const h = (host === 'localhost' || host === '127.0.0.1') ? fromSh.h : lHostOf(w, host);
  if (!h) return {err: 'nohost'};
  const local = h === fromSh.h;
  if (local && h.tunnels) { const t = h.tunnels.find(t => t.lport === port && t.sh.alive); if (t) return Object.assign(reach(t.sh, t.rhost, t.rport), {tunnel: t}); }
  if (!h.up) return {err: 'timeout'};
  const ls = lListeners(h).filter(l => l.port === port && (local || (l.addr !== '127.0.0.1' && l.addr !== '[::1]')));
  if (!local) {
    if (h.sg && !h.sg.includes(port)) return {err: 'timeout'};
    if (h.ufw && h.ufw.on && !ls.some(l => l.docker) && !ufwAllows(h, port)) return {err: 'timeout'};
  }
  if (!ls.length) return {err: 'refused'};
  return {h, l: ls[0]};
}

/* ---------- sshd 的设置：Include 先读，第一个出现的值算数 ---------- */
const SSHD_KEYS = ['port', 'permitrootlogin', 'pubkeyauthentication', 'passwordauthentication', 'permitemptypasswords', 'kbdinteractiveauthentication', 'usepam', 'x11forwarding', 'printmotd', 'include', 'acceptenv', 'subsystem', 'maxauthtries', 'allowusers', 'clientaliveinterval', 'logingracetime'];
function sshdEff(h){
  const sh = {node: p => { let n = h.root; for (const x of p.split('/').filter(Boolean)) { if (!n || n.t !== 'd') return null; n = n.c[x]; } return n; }};
  const eff = {}, bad = [];
  const read = (path) => {
    const n = sh.node(path); if (!n || n.t !== 'f') return;
    n.s.split('\n').forEach((l, i) => {
      const t = l.trim(); if (!t || t.startsWith('#')) return;
      const m = t.match(/^(\S+)\s+(.+)$/); if (!m) { bad.push(path + ': line ' + (i + 1) + ': Bad configuration option: ' + t); return; }
      const k = m[1].toLowerCase(), v = m[2].trim();
      if (!SSHD_KEYS.includes(k)) { bad.push(path + ': line ' + (i + 1) + ': Bad configuration option: ' + m[1]); return; }
      if (k === 'include') { const d = sh.node('/etc/ssh/sshd_config.d'); if (d) Object.keys(d.c).filter(f => /\.conf$/.test(f)).sort().forEach(f => read('/etc/ssh/sshd_config.d/' + f)); return; }
      if (['pubkeyauthentication', 'passwordauthentication', 'permitemptypasswords', 'kbdinteractiveauthentication', 'usepam', 'x11forwarding', 'printmotd'].includes(k) && !/^(yes|no)$/i.test(v)) { bad.push(path + ' line ' + (i + 1) + ': unsupported option "' + v + '".'); return; }
      if (k === 'permitrootlogin' && !/^(yes|no|prohibit-password|without-password|forced-commands-only)$/i.test(v)) { bad.push(path + ' line ' + (i + 1) + ': unsupported option "' + v + '".'); return; }
      if (!(k in eff)) eff[k] = v.toLowerCase();
    });
  };
  read('/etc/ssh/sshd_config');
  return {port: +(eff.port || 22), permitrootlogin: eff.permitrootlogin || 'prohibit-password', pubkey: (eff.pubkeyauthentication || 'yes') === 'yes', password: (eff.passwordauthentication || 'yes') === 'yes', bad, raw: eff};
}

/* ---------- ~/.ssh/config ---------- */
function sshResolve(sh, alias){
  const n = sh.node(sh.home + '/.ssh/config'), o = {};
  if (n && n.t === 'f') {
    let pats = ['*'];
    n.s.split('\n').forEach(l => {
      const t = l.trim(); if (!t || t.startsWith('#')) return;
      const m = t.match(/^(\S+)\s*=?\s*(.+)$/); if (!m) return;
      const k = m[1].toLowerCase(), v = m[2].trim().replace(/^"|"$/g, '');
      if (k === 'host') { pats = v.split(/\s+/); return; }
      if (pats.some(p => globRe(p).test(alias)) && !(k in o)) o[k] = v;
    });
  }
  return o;
}
function lTilde(sh, p){ return p && p.startsWith('~') ? sh.home + p.slice(1) : p; }

/* ---------- 连上去：主机钥匙 → 认证。cb(err | null, {H, user, emit, shOut}) ---------- */
function sshConnect(sh, spec, emit, done){
  const w = sh.w, mac = sh.h.style === 'mac';
  const cfg = sshResolve(sh, spec.host);
  const hn = cfg.hostname || spec.host, user = spec.user || cfg.user || (sh.root_ ? 'root' : sh.user), port = spec.port || +(cfg.port || 22);
  const r = reach(sh, hn, port);
  const fail = (msg, code) => { emit.err(msg); done(code || 255); };
  if (r.err === 'nohost') return fail('ssh: Could not resolve hostname ' + spec.host + ': ' + (mac ? 'nodename nor servname provided, or not known' : 'Name or service not known') + '\n');
  if (r.err === 'timeout') return fail('ssh: connect to host ' + hn + ' port ' + port + ': ' + (mac ? 'Operation timed out' : 'Connection timed out') + '\n');
  if (r.err === 'refused') return fail('ssh: connect to host ' + hn + ' port ' + port + ': Connection refused\n');
  if (!r.l.ssh) return fail('kex_exchange_identification: Connection closed by remote host\nConnection closed by ' + hn + ' port ' + port + '\n');
  const H = r.h, hkName = port === 22 ? hn : '[' + hn + ']:' + port;
  const khPath = sh.home + '/.ssh/known_hosts';
  const kh = () => { if (!sh.node(sh.home + '/.ssh')) lMkdirs(sh, sh.home + '/.ssh', 'rwx------'); let n = sh.node(khPath); if (!n) { sh.node(sh.home + '/.ssh').c.known_hosts = n = fnode('', {owner: sh.user}); } return n; };
  const lines = kh().s.split('\n').filter(Boolean);
  const idx = lines.findIndex(l => l.split(' ')[0].split(',').includes(hkName));
  const auth = () => sshAuth(sh, H, {hn, user, port, ident: spec.ident || (cfg.identityfile ? lTilde(sh, cfg.identityfile) : null), noKey: spec.noKey, onlyPassword: spec.onlyPassword}, emit, done);
  if (idx >= 0) {
    if (lines[idx].split(' ')[2] === H.hk) return auth();
    emit.err('@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\n@    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!     @\n@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\nIT IS POSSIBLE THAT SOMEONE IS DOING SOMETHING NASTY!\nSomeone could be eavesdropping on you right now (man-in-the-middle attack)!\nIt is also possible that a host key has just been changed.\nThe fingerprint for the ED25519 key sent by the remote host is\n' + H.fp + '.\nPlease contact your system administrator.\nAdd correct host key in ' + khPath + ' to get rid of this message.\nOffending ED25519 key in ' + khPath + ':' + (idx + 1) + '\nHost key for ' + hkName + ' has changed and you have requested strict checking.\nHost key verification failed.\n');
    return done(255);
  }
  const add = () => { kh().s += hkName + ' ssh-ed25519 ' + H.hk + '\n'; };
  if (spec.acceptNew || /^(no|accept-new)$/i.test(spec.strict || '')) { add(); emit.err('Warning: Permanently added \'' + hkName + '\' (ED25519) to the list of known hosts.\n'); return auth(); }
  emit.out('The authenticity of host \'' + hkName + ' (' + (port === 22 ? hn : '[' + hn + ']:' + port) + ')\' can\'t be established.\nED25519 key fingerprint is: ' + H.fp + '\nThis key is not known by any other names.\n');
  const ask = q => sh.ask(q, emit.raw, (ans, out) => {
    emit.raw = out;
    ans = ans.trim();
    if (ans === 'yes' || ans === H.fp) { add(); out('Warning: Permanently added \'' + hkName + '\' (ED25519) to the list of known hosts.\n'); auth(); }
    else if (ans === 'no') { out('Host key verification failed.\n', 'er'); done(255); }
    else ask('Please type \'yes\', \'no\' or the fingerprint: ');
  });
  ask('Are you sure you want to continue connecting (yes/no/[fingerprint])? ');
}
function sshAuth(sh, H, o, emit, done){
  const w = sh.w, eff = sshdEff(H), user = o.user, mac = sh.h.style === 'mac';
  const exists = !!H.groups[user];
  const rootNo = user === 'root' && eff.permitrootlogin === 'no';
  const rootKeyOnly = user === 'root' && /prohibit|without/.test(eff.permitrootlogin);
  const methods = 'publickey' + (eff.password ? ',password' : '');
  const from = sh.h.ip ? sh.h.ip : (sh.h.style === 'mac' ? (H.ip && H.ip.startsWith('192.168.64.') ? '192.168.64.1' : '198.51.100.7') : '127.0.0.1');
  const srcPort = 50000 + Math.floor(Math.random() * 15000);
  const okLogin = (how, fp) => { jlog(H, 'ssh', 'sshd[' + (H.nextPid += 3) + ']', 'Accepted ' + how + ' for ' + user + ' from ' + from + ' port ' + srcPort + ' ssh2' + (fp ? ': ED25519 ' + fp : '')); done(null, {H, user, hn: o.hn}); };
  // 钥匙
  const home = user === 'root' ? '/root' : '/home/' + user;
  const akNode = (() => { let n = H.root; for (const x of (home + '/.ssh/authorized_keys').split('/').filter(Boolean)) { if (!n || n.t !== 'd') return null; n = n.c[x]; } return n; })();
  const sshDir = (() => { let n = H.root; for (const x of (home + '/.ssh').split('/').filter(Boolean)) { if (!n || n.t !== 'd') return null; n = n.c[x]; } return n; })();
  const strictBad = (akNode && /w/.test(akNode.mode.slice(3))) || (sshDir && /w/.test(sshDir.mode.slice(3)));
  const ak = akNode && !strictBad ? akNode.s.split('\n').map(l => l.trim().split(/\s+/)[1]).filter(Boolean) : [];
  if (akNode && strictBad) jlog(H, 'ssh', 'sshd[' + H.nextPid + ']', 'Authentication refused: bad ownership or modes for ' + (/w/.test(sshDir.mode.slice(3)) ? 'directory ' + home + '/.ssh' : 'file ' + home + '/.ssh/authorized_keys'));
  let ids = [];
  if (!o.noKey) {
    if (o.ident) ids.push({p: lTilde(sh, o.ident), given: true});
    ['id_ed25519', 'id_ecdsa', 'id_rsa'].forEach(k => ids.push({p: sh.home + '/.ssh/' + k}));
  }
  const tryKeys = i => {
    if (i >= ids.length) return tryPass();
    const id = ids[i], n = sh.node(id.p);
    if (!n || n.t !== 'f') { if (id.given) emit.err('Warning: Identity file ' + o.ident + ' not accessible: No such file or directory.\n'); return tryKeys(i + 1); }
    if (n.mode.slice(3) !== '------') {
      const oct = n.mode.split('').reduce((s, c, k) => s + (c !== '-' ? [4, 2, 1][k % 3] * Math.pow(8, 2 - Math.floor(k / 3)) : 0), 0).toString(8).padStart(4, '0');
      emit.err('@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\n@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @\n@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\nPermissions ' + oct + ' for \'' + P.short(id.p, sh.home).replace(/^~/, sh.home) + '\' are too open.\nIt is required that your private key files are NOT accessible by others.\nThis private key will be ignored.\nLoad key "' + id.p + '": bad permissions\n');
      return tryKeys(i + 1);
    }
    const body = (n.pub || (sh.node(id.p + '.pub') || {}).s || '').trim().split(/\s+/)[1];
    if (!(exists && eff.pubkey && !rootNo && body && ak.includes(body))) return tryKeys(i + 1);
    if (n.pass && !(w.agent && w.agent.has(id.p))) {
      let tries = 0;
      const ask = () => sh.ask('Enter passphrase for key \'' + id.p + '\': ', emit.raw, (ans, out) => { emit.raw = out; if (ans === n.pass) okLogin('publickey', n.fp); else if (++tries < 3) ask(); else tryKeys(i + 1); }, true);
      return ask();
    }
    okLogin('publickey', n.fp);
  };
  const tryPass = () => {
    if (!eff.password || rootNo || rootKeyOnly || o.onlyKey) {
      if (!exists) jlog(H, 'ssh', 'sshd[' + H.nextPid + ']', 'Invalid user ' + user + ' from ' + from + ' port ' + srcPort);
      jlog(H, 'ssh', 'sshd[' + H.nextPid + ']', 'Connection closed by authenticating user ' + user + ' ' + from + ' port ' + srcPort + ' [preauth]');
      emit.err(user + '@' + o.hn + ': Permission denied (' + methods + ').\n'); return done(255);
    }
    let tries = 0;
    const ask = () => sh.ask(user + '@' + o.hn + '\'s password: ', emit.raw, (ans, out) => {
      emit.raw = out;
      if (exists && H.pw[user] && ans === H.pw[user]) return okLogin('password');
      jlog(H, 'ssh', 'sshd[' + H.nextPid + ']', 'Failed password for ' + (exists ? '' : 'invalid user ') + user + ' from ' + from + ' port ' + srcPort + ' ssh2');
      if (++tries < 3) { out('Permission denied, please try again.\n', 'er'); ask(); }
      else { out(user + '@' + o.hn + ': Permission denied (' + methods + ').\n', 'er'); done(255); }
    }, true);
    ask();
  };
  tryKeys(0);
}
function emitter(x){ const e = {raw: (s, c) => x.out(s, c)}; e.out = s => e.raw(s); e.err = s => e.raw(s, 'er'); return e; }
/* 断开时：前台程序和没防护的后台程序跟着死 */
function lLogout(nsh, drop){
  nsh.alive = false;
  (nsh.h.procs || []).forEach(p => {
    if (!p.alive || p.sh !== nsh || p.kind === 'tmux' || p.nohup) return;
    if (p.kind === 'fg' || drop || p.tty) { p.alive = false; if (p.job) p.job.dead = true; }
  });
}
function lMotd(H, user){
  return 'Welcome to Ubuntu 24.04.1 LTS (GNU/Linux 6.8.0-49-generic aarch64)\n\n * Documentation:  https://help.ubuntu.com\n * Management:     https://landscape.canonical.com\n * Support:        https://ubuntu.com/pro\n' + (H.upgradable ? '\n' + H.upgradable + ' updates can be applied immediately.\nTo see these additional updates run: apt list --upgradable\n' : '') + '\nLast login: ' + ltime(H.w) + ' from ' + (H.ip && H.ip.startsWith('192.168.64.') ? '192.168.64.1' : '198.51.100.7') + '\n';
}
function parseDest(s){ const m = s.match(/^(?:([^@]+)@)?(.+)$/); return {user: m[1] || null, host: m[2]}; }

const _ssh0 = SH.cmds.ssh;
SH.cmds.ssh = function(a, x){
  const sh = x.sh;
  const spec = {}; let i = 0, rest = [], L = null, N = false;
  while (i < a.length) {
    const v = a[i];
    if (v === '-i') spec.ident = a[++i];
    else if (v === '-p') spec.port = +a[++i];
    else if (v === '-L') L = a[++i];
    else if (v === '-o') { const kv = (a[++i] || '').split('='); const k = kv[0].toLowerCase(); if (k === 'stricthostkeychecking') spec.strict = kv[1]; if (k === 'pubkeyauthentication' && /no/i.test(kv[1])) spec.noKey = true; if (k === 'passwordauthentication' && /no/i.test(kv[1])) spec.onlyKey = true; }
    else if (/^-[TvqtAN]+$/.test(v)) { if (v.includes('N')) N = true; }
    else if (v === '-V') { x.err('OpenSSH_10.5p1, LibreSSL 3.3.6\n'); return 0; }
    else if (v.startsWith('-')) { x.err('（模拟器的 ssh 认识 -i -p -L -N -o -T -V）\n'); return 255; }
    else { Object.assign(spec, parseDest(v)); rest = a.slice(i + 1); break; }
    i++;
  }
  if (!spec.host) { x.err('usage: ssh [-46AaCfGgKkMNnqsTtVvXxYy] [-B bind_interface] [-b bind_address]\n           [-c cipher_spec] [-D [bind_address:]port] [-E log_file]\n           [-e escape_char] [-F configfile] [-I pkcs11] [-i identity_file]\n           [-J destination] [-L address] [-l login_name] [-m mac_spec]\n           [-O ctl_cmd] [-o option] [-P tag] [-p port] [-R address]\n           [-S ctl_path] [-W host:port] [-w local_tun[:remote_tun]]\n           destination [command [argument ...]]\n'); return 255; }
  if (/github\.com$/.test(spec.host) && _ssh0) return _ssh0(a, x);
  if (spec.onlyKey) spec.onlyPassword = false;
  const e = emitter(x);
  sshConnect(sh, spec, e, (err, r) => {
    if (err) { sh.status = err; return; }
    const nsh = loginShell(sh.w, r.H.key, r.user);
    nsh.connName = r.hn;
    if (rest.length) {
      nsh._run(rest.join(' '), (s, c) => e.raw(s, c));
      nsh.alive = false; lLogout(nsh, false); sh.status = nsh.status; return;
    }
    if (L) {
      const m = L.split(':'); const lport = +m[0], rhost = m.length > 2 ? m[1] : 'localhost', rport = +m[m.length - 1];
      (sh.h.tunnels = sh.h.tunnels || []).push({lport, rhost, rport, sh: nsh});
    }
    if (N) {
      sh.onInt = out => { nsh.alive = false; };
      const hold = () => { sh.pending = {fn: (line, out) => { out('（ssh -N 在前台挂着隧道，终端被它占着。按 Ctrl-C 关掉隧道）\n', 'dm'); hold(); }}; };
      hold(); return;
    }
    e.out(lMotd(r.H, r.user));
    nsh.onLogout = drop => { (sh.h.tunnels || []).forEach(t => { if (t.sh === nsh) t.dead = true; }); lLogout(nsh, drop); };
    sh._push = nsh;
  });
  return 0;
};

/* ---------- ssh-keygen ---------- */
function randomArt(){
  const syms = ' .o+=*BOX@%&#/^', g = Array.from({length: 9}, () => Array(17).fill(0));
  let r = 4, c = 8;
  for (let k = 0; k < 64; k++) { r = Math.max(0, Math.min(8, r + (Math.random() < .5 ? -1 : 1))); c = Math.max(0, Math.min(16, c + (Math.random() < .5 ? -1 : 1))); g[r][c] = Math.min(14, g[r][c] + 1); }
  const out = g.map((row, i) => '|' + row.map((v, j) => i === 4 && j === 8 ? 'S' : syms[v]).join('') + '|');
  out[r] = out[r].slice(0, c + 1) + 'E' + out[r].slice(c + 2);
  return '+--[ED25519 256]--+\n' + out.join('\n') + '\n+----[SHA256]-----+\n';
}
SH.cmds['ssh-keygen'] = function(a, x){
  const sh = x.sh, e = emitter(x);
  const opt = k => { const i = a.indexOf(k); return i >= 0 ? a[i + 1] : undefined; };
  const kh = sh.home + '/.ssh/known_hosts';
  if (a.includes('-R')) {
    const host = opt('-R'), n = sh.node(kh); if (!n) { x.err('do_known_hosts: hostkeys_foreach failed for ' + kh + ': No such file or directory\n'); return 255; }
    const ls = n.s.split('\n').filter(Boolean), k = ls.findIndex(l => l.split(' ')[0].split(',').includes(host));
    if (k < 0) return 0;
    x.out('# Host ' + host + ' found: line ' + (k + 1) + '\n' + kh + ' updated.\nOriginal contents retained as ' + kh + '.old\n');
    sh.node(sh.home + '/.ssh').c['known_hosts.old'] = fnode(n.s, {owner: sh.user}); ls.splice(k, 1); n.s = ls.join('\n') + (ls.length ? '\n' : ''); return 0;
  }
  if (a.includes('-l')) {
    const f = lTilde(sh, opt('-f')), n = f && sh.node(sh.abs(f)); if (!n) { x.err(f + ': No such file or directory\n'); return 255; }
    const priv = sh.node(sh.abs(f).replace(/\.pub$/, '')), m = n.s.trim().split(/\s+/);
    x.out('256 ' + ((priv && priv.fp) || 'SHA256:' + lrand(43)) + ' ' + (m[2] || 'no comment') + ' (ED25519)\n'); return 0;
  }
  const t = opt('-t') || 'ed25519';
  if (!/^(ed25519|rsa|ecdsa)$/.test(t)) { x.err('unknown key type ' + t + '\n'); return 255; }
  const comment = opt('-C') || (sh.root_ ? 'root' : sh.user) + '@' + sh.h.name + (sh.h.style === 'mac' ? '.local' : '');
  const def = sh.home + '/.ssh/id_' + t;
  e.out('Generating public/private ' + t + ' key pair.\n');
  const finish = (path, pass) => {
    const sshd = sh.home + '/.ssh';
    if (!sh.node(sshd) && P.dir(path) === sshd) { lMkdirs(sh, sshd, 'rwx------'); e.out('Created directory \'' + sshd + '\'.\n'); }
    if (!sh.node(P.dir(path))) { e.err('Saving key "' + path + '" failed: No such file or directory\n'); return; }
    lMakeKey(sh, path, comment, pass);
    const k = sh.node(path);
    e.out('Your identification has been saved in ' + path + '\nYour public key has been saved in ' + path + '.pub\nThe key fingerprint is:\n' + k.fp + ' ' + comment + '\nThe key\'s randomart image is:\n' + randomArt());
    sh.w.emit('fs', {sh, path, op: 'create'});
  };
  const askPass = path => {
    if (opt('-N') !== undefined) return finish(path, opt('-N'));
    sh.ask('Enter passphrase for "' + path + '" (empty for no passphrase): ', e.raw, (p1, out) => { e.raw = out;
      sh.ask('Enter same passphrase again: ', out, (p2, out2) => { e.raw = out2; if (p1 !== p2) { out2('Passphrases do not match.  Try again.\n', 'er'); return askPass(path); } finish(path, p1); }, true); }, true);
  };
  const checkExist = path => {
    if (sh.node(path)) { e.out(path + ' already exists.\n'); sh.ask('Overwrite (y/n)? ', e.raw, (ans, out) => { e.raw = out; if (/^y/i.test(ans.trim())) askPass(path); }); return; }
    askPass(path);
  };
  const f = opt('-f');
  if (f) checkExist(sh.abs(lTilde(sh, f)));
  else sh.ask('Enter file in which to save the key (' + def + '): ', e.raw, (ans, out) => { e.raw = out; checkExist(ans.trim() ? sh.abs(lTilde(sh, ans.trim())) : def); });
  return 0;
};
SH.cmds['ssh-add'] = function(a, x){
  const sh = x.sh, f = lTilde(sh, a.filter(v => !v.startsWith('-'))[0] || '~/.ssh/id_ed25519'), p = sh.abs(f), n = sh.node(p);
  if (a.includes('-l')) { const ks = [...(sh.w.agent || [])]; if (!ks.length) { x.out('The agent has no identities.\n'); return 1; } ks.forEach(k => { const m = sh.node(k); x.out('256 ' + m.fp + ' ' + m.pub.split(' ')[2] + ' (ED25519)\n'); }); return 0; }
  if (!n) { x.err(p + ': No such file or directory\n'); return 1; }
  const add = () => { (sh.w.agent = sh.w.agent || new Set()).add(p); x.out('Identity added: ' + p + ' (' + n.pub.split(' ')[2] + ')\n'); };
  if (!n.pass) { add(); return 0; }
  sh.ask('Enter passphrase for ' + p + ': ', (s, c) => x.out(s, c), (ans, out) => { if (ans === n.pass) { (sh.w.agent = sh.w.agent || new Set()).add(p); out('Identity added: ' + p + ' (' + n.pub.split(' ')[2] + ')\n'); } else out('Bad passphrase, try again for ' + p + ': \n', 'er'); }, true);
  return 0;
};
SH.cmds['ssh-copy-id'] = function(a, x){
  const sh = x.sh, e = emitter(x);
  const i = a.indexOf('-i'), pubPath = i >= 0 ? sh.abs(lTilde(sh, a[i + 1])) : null;
  const dest = a.filter((v, k) => !v.startsWith('-') && a[k - 1] !== '-i' && a[k - 1] !== '-p')[0];
  if (!dest) { x.err('Usage: /usr/bin/ssh-copy-id [-h|-?|-f|-n|-s|-x] [-i [identity_file]] [-p port] [-F alternative ssh_config file] [-t target_path] [[-o <ssh -o options>] ...] [user@]hostname\n'); return 1; }
  let pp = pubPath ? (pubPath.endsWith('.pub') ? pubPath : pubPath + '.pub') : ['id_ed25519', 'id_ecdsa', 'id_rsa'].map(k => sh.home + '/.ssh/' + k + '.pub').find(p => sh.node(p));
  const pn = pp && sh.node(pp);
  if (!pn) { x.err('/usr/bin/ssh-copy-id: ERROR: failed to open ID file \'' + (pp || sh.home + '/.ssh/id_ed25519.pub') + '\': No such file or directory\n'); return 1; }
  e.err('/usr/bin/ssh-copy-id: INFO: Source of key(s) to be installed: "' + pp + '"\n');
  const spec = Object.assign(parseDest(dest), {port: a.includes('-p') ? +a[a.indexOf('-p') + 1] : undefined});
  // 先看这把钥匙是不是已经能用了
  const cfg = sshResolve(sh, spec.host), hn = cfg.hostname || spec.host, user = spec.user || cfg.user || sh.user;
  const H = lHostOf(sh.w, hn);
  const body = pn.s.trim().split(/\s+/)[1];
  const already = H && (() => { const home = user === 'root' ? '/root' : '/home/' + user; let n = H.root; for (const k of (home + '/.ssh/authorized_keys').split('/').filter(Boolean)) { if (!n || n.t !== 'd') return false; n = n.c[k]; } return n && n.s.includes(body); })();
  e.err('/usr/bin/ssh-copy-id: INFO: attempting to log in with the new key(s), to filter out any that are already installed\n');
  if (already) { e.err('\n/usr/bin/ssh-copy-id: WARNING: All keys were skipped because they already exist on the remote system.\n\t\t(if you think this is a mistake, you may want to use -f option)\n\n'); return 0; }
  e.err('/usr/bin/ssh-copy-id: INFO: 1 key(s) remain to be installed -- if you are prompted now it is to install the new keys\n');
  spec.noKey = true;
  sshConnect(sh, spec, e, (err, r) => {
    if (err) { sh.status = 1; return; }
    lAuthorize(r.H, r.user, pn.s);
    e.out('\nNumber of key(s) added:        1\n\nNow try logging into the machine, with: "ssh \'' + dest + '\'"\nand check to make sure that only the key(s) you wanted were added.\n\n');
    sh.w.emit('fs', {sh, path: '', op: 'remote'});
  });
  return 0;
};

/* ---------- 复制：scp 和 rsync ---------- */
function lClone(n, owner){ return n.t === 'd' ? dnode(Object.fromEntries(Object.entries(n.c).map(([k, v]) => [k, lClone(v, owner)])), {mode: n.mode, owner, mt: n.mt}) : Object.assign(fnode(n.s, {mode: n.mode, owner, mt: n.mt}), n.pub ? {pub: n.pub, fp: n.fp, pass: n.pass} : {}); }
function lSize(n){ return n.t === 'd' ? Object.values(n.c).reduce((s, v) => s + lSize(v), 0) : new Blob([n.s]).size; }
function lSpec(s){ const m = s.match(/^([^/:]+):(.*)$/); return m ? Object.assign(parseDest(m[1]), {path: m[2]}) : {path: s}; }
/* 拿到某一边的 shell：本机直接用，远程先连上 */
function lSide(sh, sp, e, cb){
  if (!sp.host) return cb(sh);
  sshConnect(sh, {user: sp.user, host: sp.host}, e, (err, r) => { if (err) return cb(null); const t = loginShell(sh.w, r.H.key, r.user); t.alive = false; cb(t); });
}
SH.cmds.scp = function(a, x){
  const sh = x.sh, e = emitter(x), rec = a.some(v => /^-[a-zA-Z]*r/.test(v));
  const args = a.filter(v => !v.startsWith('-'));
  if (args.length < 2) { x.err('usage: scp [-346ABCOpqRrsTv] [-c cipher] [-D sftp_server_path] [-F ssh_config]\n           [-i identity_file] [-J destination] [-l limit] [-o ssh_option]\n           [-P port] [-S program] [-X sftp_option] source ... target\n'); return 1; }
  const S = lSpec(args[0]), D = lSpec(args[1]);
  lSide(sh, S, e, ss => { if (!ss) return; lSide(sh, D, e, ds => { if (!ds) return;
    const sp = ss.abs(lTilde(ss, S.path || '.')), sn = ss.node(sp);
    if (!sn) { e.err('scp: ' + (S.host ? '' : 'stat local ') + '"' + S.path + '": No such file or directory\n'); sh.status = 1; return; }
    if (sn.t === 'd' && !rec) { e.err('scp: omitting directory "' + S.path + '"\n'); sh.status = 1; return; }
    let dp = ds.abs(lTilde(ds, D.path || '.')); const dn = ds.node(dp);
    if (dn && dn.t === 'd') dp = P.join(dp, P.base(sp));
    const dd = ds.node(P.dir(dp));
    if (!dd || dd.t !== 'd') { e.err('scp: dest open "' + D.path + '": No such file or directory\nscp: failed to upload file ' + S.path + ' to ' + D.path + '\n'); sh.status = 1; return; }
    if (!ds.canWrite(dd)) { e.err('scp: dest open "' + dp + '": Permission denied\nscp: failed to upload file ' + S.path + ' to ' + D.path + '\n'); sh.status = 1; return; }
    dd.c[P.base(dp)] = lClone(sn, ds.root_ ? 'root' : ds.user);
    const files = []; const walk = (n, name) => { if (n.t === 'd') Object.keys(n.c).forEach(k => walk(n.c[k], k)); else files.push([name, new Blob([n.s]).size]); }; walk(sn, P.base(sp));
    files.forEach(f => e.out(f[0].padEnd(42) + '100%  ' + String(f[1]).padStart(4) + '    ' + (40 + f[1] % 90).toFixed(1) + 'KB/s   00:00\n'));
    sh.w.emit('fs', {sh, path: dp, op: 'remote'});
  }); });
  return 0;
};
SH.cmds.rsync = function(a, x){
  const sh = x.sh, e = emitter(x), mac = sh.h.style === 'mac';
  const fl = a.filter(v => /^-[a-zA-Z]+$/.test(v)).join(''), dry = fl.includes('n') || a.includes('--dry-run'), del = a.includes('--delete'), verbose = fl.includes('v');
  const ex = []; a.forEach((v, i) => { if (v === '--exclude') ex.push(a[i + 1]); else if (v.startsWith('--exclude=')) ex.push(v.slice(10).replace(/^'|'$/g, '')); });
  const args = a.filter((v, i) => !v.startsWith('-') && a[i - 1] !== '--exclude');
  if (args.length < 2) { x.err(mac ? 'usage: rsync [-46BCDEHIJKLMNOPRSTUVWXabcdghiklmnopqrstuvxyz] [--option]\n             source ... [user@host:]destination\n' : 'rsync error: syntax or usage error (code 1) at main.c(1797) [client=3.2.7]\n'); return 1; }
  if (!fl.includes('a') && !fl.includes('r')) e.out(mac ? '' : 'skipping directory ' + args[0] + '\n');
  const S = lSpec(args[0]), D = lSpec(args[1]);
  const skip = rel => ex.some(p => { const b = p.replace(/\/$/, ''); return rel.split('/').some(seg => globRe(b).test(seg)) || rel === b || rel.startsWith(b + '/'); });
  lSide(sh, S, e, ss => { if (!ss) return; lSide(sh, D, e, ds => { if (!ds) return;
    const sp = ss.abs(lTilde(ss, S.path || '.')), sn = ss.node(sp);
    if (!sn) { e.err(mac ? 'rsync: ' + S.path + ': No such file or directory\n' : 'rsync: [sender] change_dir "' + sp + '" failed: No such file or directory (2)\n'); sh.status = 23; return; }
    const contents = /\/$/.test(S.path) && sn.t === 'd';
    let dp = ds.abs(lTilde(ds, D.path || '.'));
    if (!contents && sn.t === 'd') dp = P.join(dp, P.base(sp));
    const owner = ds.root_ ? 'root' : ds.user;
    const list = [], dels = []; let total = 0, sent = 0;
    const ensureDir = p => { const d = ds.node(P.dir(p)); if (!d) return false; if (!ds.canWrite(d) && !ds.node(p)) return false; return true; };
    if (!ensureDir(dp)) { e.err('rsync: mkdir "' + dp + '" failed: ' + (ds.node(P.dir(dp)) ? 'Permission denied (13)' : 'No such file or directory (2)') + '\n'); sh.status = 11; return; }
    const sync = (s, d, rel) => {
      if (s.t === 'd') {
        let dn = ds.node(d);
        if (!dn) { if (!dry) { ds.node(P.dir(d)).c[P.base(d)] = dn = dnode({}, {owner, mode: s.mode}); } if (rel) list.push(rel + '/'); }
        Object.keys(s.c).sort().forEach(k => { const r = rel ? rel + '/' + k : k; if (!skip(r)) sync(s.c[k], P.join(d, k), r); });
        if (del && dn && dn.c) Object.keys(dn.c).sort().forEach(k => { const r = rel ? rel + '/' + k : k; if (!s.c[k] && !skip(r)) { dels.push(r + (dn.c[k].t === 'd' ? '/' : '')); if (!dry) delete dn.c[k]; } });
        if (!rel && !list.includes('./') && contents) list.unshift('./');
      } else {
        const z = new Blob([s.s]).size; total += z;
        const old = ds.node(d);
        if (!old || old.s !== s.s) { list.push(rel || P.base(d)); sent += z; if (!dry) { const dd = ds.node(P.dir(d)); if (dd) dd.c[P.base(d)] = fnode(s.s, {owner, mode: s.mode}); } }
      }
    };
    sync(sn, dp, '');
    const files = list.length;
    if (mac) { if (verbose) { e.out('Transfer starting: ' + files + ' files\n'); dels.forEach(d => e.out('deleting ' + d + '\n')); list.forEach(l => e.out(l + '\n')); e.out('sent ' + (sent + 1100) + ' bytes  received ' + (60 + files * 15) + ' bytes  ' + (5000000 + sent * 7) + ' bytes/sec\ntotal size is ' + total + '  speedup is ' + (total / (sent + 1200 + files * 15)).toFixed(2) + (dry ? ' (DRY RUN)' : '') + '\n'); } }
    else if (verbose) { e.out('sending incremental file list\n'); dels.forEach(d => e.out('deleting ' + d + '\n')); list.forEach(l => e.out(l + '\n')); e.out('\nsent ' + (sent + 1100).toLocaleString('en') + ' bytes  received ' + (60 + files * 15) + ' bytes  ' + ((sent + 1200) * 2).toLocaleString('en') + '.00 bytes/sec\ntotal size is ' + total.toLocaleString('en') + '  speedup is ' + (total / (sent + 1200)).toFixed(2) + (dry ? ' (DRY RUN)' : '') + '\n'); }
    sh.w.emit('fs', {sh, path: dp, op: 'remote'});
  }); });
  return 0;
};

/* ---------- Lima：在 Mac 上开一台 Linux（只在模拟器里假装下载和启动） ---------- */
const _brew0 = SH.cmds.brew;
SH.cmds.brew = function(a, x){
  if (a[0] === 'install' && /^(lima|--cask)$/.test(a[1] || '')) {
    const pk = a[1] === '--cask' ? a[2] : a[1];
    if (pk === 'lima') { x.out('==> Fetching downloads for: lima\n==> Pouring lima--2.3.1.arm64.bottle.tar.gz\n🍺  /opt/homebrew/Cellar/lima/2.3.1: 120 files, 98MB\n'); const bin = x.sh.node('/opt/homebrew/bin'); ['limactl', 'lima'].forEach(c => bin.c[c] = fnode('', {mode: 'rwxr-xr-x'})); return 0; }
    if (/^(orbstack|utm)$/.test(pk)) { x.out('==> Downloading ' + pk + '\n==> Installing Cask ' + pk + '\n==> Moving App \'' + (pk === 'utm' ? 'UTM' : 'OrbStack') + '.app\' to \'/Applications/' + (pk === 'utm' ? 'UTM' : 'OrbStack') + '.app\'\n🍺  ' + pk + ' was successfully installed!\n'); x.sh.node('/Applications').c[(pk === 'utm' ? 'UTM' : 'OrbStack') + '.app'] = dnode({}); return 0; }
  }
  if (a[0] === 'install' && a[1] === 'uv') { const r = _brew0(a, x); return r; }
  return _brew0(a, x);
};
function limaVM(w){
  if (!w.hosts.vm) { const h = linuxHost(w, 'vm', {name: 'lima-default', user: w.user, home: '/home/' + w.user + '.linux', lima: true, upgradable: 0}); h.up = false; }
  return w.hosts.vm;
}
SH.cmds.limactl = function(a, x){
  const sh = x.sh, w = sh.w, sub = a[0];
  const vm = w.hosts.vm;
  if (!sub || sub === '--help') { x.out('Lima: Linux virtual machines\n\nUsage:\n  limactl [command]\n\nBasic Commands:\n  create   Create an instance of Lima\n  start    Start an instance of Lima\n  stop     Stop an instance\n  shell    Execute shell in Lima\n  list     List instances of Lima\n  delete   Delete an instance of Lima\n'); return 0; }
  if (sub === 'start') {
    const h = limaVM(w);
    if (h.up) { x.out('INFO[0000] The instance "default" is already running. Run `lima` to open the shell.\n'); return 0; }
    const first = !h.started;
    x.out((first ? '? Creating an instance "default" Proceed with the current configuration\n（模拟器：真 Lima 会让你用方向键选一项，选第一项“Proceed”回车）\n' : '') +
      (first ? 'INFO[0002] Attempting to download the image               arch=aarch64 digest= location="https://cloud-images.ubuntu.com/releases/noble/release/ubuntu-24.04-server-cloudimg-arm64.img"\n' : '') +
      'INFO[0003] Starting the instance "default" with VM driver "vz"\nINFO[0004] [hostagent] Waiting for the essential requirement 1 of 2: "ssh"\nINFO[0024] [hostagent] The essential requirement 1 of 2 is satisfied\nINFO[0024] [hostagent] Waiting for the essential requirement 2 of 2: "user session is ready for ssh"\nINFO[0025] [hostagent] The essential requirement 2 of 2 is satisfied\nINFO[0041] READY. Run `lima` to open the shell.\n');
    h.up = true; h.started = true; w.emit('lima', {up: true}); return 0;
  }
  if (sub === 'list' || sub === 'ls') {
    x.out('NAME       STATUS     SSH                VMTYPE    ARCH       CPUS    MEMORY    DISK      DIR\n');
    if (vm && vm.started) x.out('default    ' + (vm.up ? 'Running' : 'Stopped').padEnd(11) + (vm.up ? '127.0.0.1:60022' : '127.0.0.1:0').padEnd(19) + 'vz        aarch64    4       4GiB      100GiB    ~/.lima/default\n');
    else x.err('WARN[0000] No instance found. Run `limactl create` to create an instance.\n');
    return 0;
  }
  if (sub === 'stop') { if (!vm || !vm.up) { x.err('FATA[0000] expected status "Running", got "Stopped"\n'); return 1; } x.out('INFO[0000] Sending SIGINT to hostagent process\nINFO[0000] Waiting for the host agent and the driver processes to shut down\nINFO[0003] [hostagent] Shutting down the host agent\n'); vm.up = false; w.emit('lima', {up: false}); return 0; }
  if (sub === 'delete' || sub === 'rm') { if (vm && vm.up) { x.err('FATA[0000] failed to delete instance "default": expected status "Stopped", got "Running"（先 limactl stop）\n'); return 1; } if (!vm) { x.err('WARN[0000] Ignoring non-existent instance "default"\n'); return 0; } delete w.hosts.vm; x.out('INFO[0000] The instance "default" was deleted\n'); w.emit('lima', {up: false, gone: true}); return 0; }
  if (sub === 'shell') return SH.cmds.lima(a.slice(2), x);
  x.err('（模拟器的 limactl 认识 start、list、shell、stop、delete）\n'); return 1;
};
SH.cmds.lima = function(a, x){
  const sh = x.sh, vm = sh.w.hosts.vm;
  if (!vm || !vm.started) { x.err('FATA[0000] instance "default" does not exist, run `limactl create --name=default template:default` to create a new instance\n'); return 1; }
  if (!vm.up) { x.err('FATA[0000] instance "default" is stopped, run `limactl start default` to start the instance\n'); return 1; }
  const nsh = loginShell(sh.w, 'vm');
  if (a.length) { nsh._run(a.join(' '), (s, c) => x.out(s, c)); return nsh.status; }
  nsh.connName = 'lima-default'; nsh.onLogout = d => lLogout(nsh, d);
  nsh.limaShell = true;
  sh._push = nsh; return 0;
};

/* ---------- Linux 上的小命令 ---------- */
function lOnly(name, fn){ SH.cmds[name] = function(a, x){ if (x.sh.h.style === 'mac') { x.err('zsh: command not found: ' + name + '\n'); return 127; } return fn(a, x); }; }
const _hostname0 = SH.cmds.hostname;
SH.cmds.hostname = (a, x) => { if (x.sh.h.style !== 'mac' && a[0] === '-I') { x.out((x.sh.h.ip || '192.168.5.15') + ' \n'); return 0; } return _hostname0(a, x); };
lOnly('ip', (a, x) => {
  const h = x.sh.h, ip = h.ip || '192.168.5.15';
  if (!/^(a|addr|address|-4|-br)/.test(a.join(' '))) { x.err('（模拟器的 ip 只认 ip a、ip -4 addr）\n'); return 1; }
  x.out('1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN group default qlen 1000\n    inet 127.0.0.1/8 scope host lo\n2: enp0s1: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP group default qlen 1000\n    inet ' + ip + '/24 metric 100 brd ' + ip.replace(/\.\d+$/, '.255') + ' scope global dynamic enp0s1\n');
  return 0;
});
lOnly('free', (a, x) => { const h = a.includes('-h'); x.out('               total        used        free      shared  buff/cache   available\nMem:     ' + (h ? '      3.8Gi       412Mi       2.9Gi       1.1Mi       721Mi       3.4Gi' : '     4010624      421888     3040232        1136      738304     3588736') + '\nSwap:    ' + (h ? '         0B          0B          0B' : '           0           0           0') + '\n'); return 0; });
lOnly('df', (a, x) => { x.out('Filesystem      Size  Used Avail Use% Mounted on\n/dev/vda1        19G  3.1G   15G  18% /\n'); return 0; });
lOnly('uptime', (a, x) => { const h = x.sh.h, m = Math.max(1, Math.round(((h.w.ticks || 0) - (h.bootTick || 0)) / 60)); x.out(' ' + ltime(h.w).slice(11, 19) + ' up ' + m + ' min,  1 user,  load average: 0.00, 0.02, 0.01\n'); return 0; });
const GID = {root: 0, adm: 4, sudo: 27, users: 100, docker: 988, carpath: 999};
lOnly('id', (a, x) => { const sh = x.sh, h = sh.h, u = a[0] || (sh.root_ ? 'root' : sh.user); const g = h.groups[u]; if (!g) { x.err('id: ‘' + u + '’: no such user\n'); return 1; } const uid = u === 'root' ? 0 : u === 'carpath' ? 999 : 1000 + Object.keys(h.groups).filter(k => k !== 'root' && k !== 'carpath').indexOf(u); x.out('uid=' + uid + '(' + u + ') gid=' + uid + '(' + u + ') groups=' + g.map(n => (GID[n] !== undefined ? GID[n] : uid) + '(' + n + ')').join(',') + '\n'); return 0; });
lOnly('groups', (a, x) => { const sh = x.sh, u = a[0] || (sh.root_ ? 'root' : sh.user); const g = a[0] ? sh.h.groups[u] : [...(sh.groups || [])]; if (!g) { x.err('groups: ‘' + u + '’: no such user\n'); return 1; } x.out((a[0] ? u + ' : ' : '') + g.join(' ') + '\n'); return 0; });
function lAddUser(sh, u, o){
  const h = sh.h; h.groups[u] = [u].concat(o.groups || []);
  const pw = sh.node('/etc/passwd'); if (pw) pw.s += u + ':x:' + (o.system ? 999 : 1001) + ':' + (o.system ? 999 : 1001) + '::' + (o.home || '/home/' + u) + ':' + (o.shell || '/bin/bash') + '\n';
  if (o.createHome) { const hm = sh.node('/home'); hm.c[u] = dnode({'.bashrc': fnode('# ~/.bashrc\n', {owner: u}), '.profile': fnode('# ~/.profile\n', {owner: u})}, {owner: u, mode: 'rwxr-x---'}); }
}
lOnly('useradd', (a, x) => {
  const sh = x.sh; if (!sh.root_) { x.err('useradd: Permission denied.\nuseradd: cannot lock /etc/passwd; try again later.\n'); return 1; }
  const u = a.filter((v, i) => !v.startsWith('-') && !/^(-s|--shell|-d|--home-dir|-G|--groups)$/.test(a[i - 1] || ''))[0];
  if (!u) { x.err('Usage: useradd [options] LOGIN\n'); return 2; }
  if (sh.h.groups[u]) { x.err('useradd: user \'' + u + '\' already exists\n'); return 9; }
  lAddUser(sh, u, {system: a.includes('--system') || a.includes('-r'), createHome: a.includes('-m') || a.includes('--create-home'), shell: a.includes('--shell') ? a[a.indexOf('--shell') + 1] : a.includes('-s') ? a[a.indexOf('-s') + 1] : null});
  return 0;
});
lOnly('adduser', (a, x) => {
  const sh = x.sh, u = a.filter(v => !v.startsWith('-'))[0];
  if (!sh.root_) { x.err('fatal: Only root may add a user or group to the system.\n'); return 1; }
  if (!u) { x.err('fatal: Only one or two names allowed.\n'); return 1; }
  if (a.length === 2 && sh.h.groups[a[0]]) { const g = a[1]; sh.h.groups[a[0]].push(g); x.out('info: Adding user `' + a[0] + '\' to group `' + g + '\' ...\n'); return 0; }
  if (sh.h.groups[u]) { x.err('fatal: The user `' + u + '\' already exists.\n'); return 1; }
  if (a.includes('--system')) { lAddUser(sh, u, {system: true}); x.out('info: Selecting UID from range 100 to 999 ...\n\ninfo: Adding system user `' + u + '\' (UID 999) ...\n'); return 0; }
  x.out('info: Adding user `' + u + '\' ...\ninfo: Selecting UID/GID from range 1000 to 59999 ...\ninfo: Adding new group `' + u + '\' (1001) ...\ninfo: Adding new user `' + u + '\' (1001) with group `' + u + ' (1001)\' ...\ninfo: Creating home directory `/home/' + u + '\' ...\ninfo: Copying files from `/etc/skel\' ...\n');
  lAddUser(sh, u, {createHome: true, groups: ['users']});
  const ask1 = () => sh.ask('New password: ', (s, c) => x.out(s, c), (p1, out) => sh.ask('Retype new password: ', out, (p2, out2) => {
    if (p1 !== p2 || !p1) { out2('Sorry, passwords do not match.\npasswd: Authentication token manipulation error\npasswd: password unchanged\nTry again? [y/N] y\n', 'er'); return ask1(); }
    sh.h.pw[u] = p1; out2('passwd: password updated successfully\nChanging the user information for ' + u + '\nEnter the new value, or press ENTER for the default\n\tFull Name []: \n\tRoom Number []: \n\tWork Phone []: \n\tHome Phone []: \n\tOther []: \n');
    sh.ask('Is the information correct? [Y/n] ', out2, (ans, out3) => { out3('info: Adding new user `' + u + '\' to supplemental / extra groups `users\' ...\ninfo: Adding user `' + u + '\' to group `users\' ...\n'); sh.w.emit('user', {sh, u}); });
  }, true), true);
  ask1();
  return 0;
});
lOnly('usermod', (a, x) => {
  const sh = x.sh; if (!sh.root_) { x.err('usermod: Permission denied.\nusermod: cannot lock /etc/passwd; try again later.\n'); return 1; }
  const gi = a.findIndex(v => /^-a?G$|^-aG$/.test(v)), u = a[a.length - 1];
  if (gi < 0 || !a.some(v => /a/.test(v) && v.startsWith('-'))) { x.err('（模拟器的 usermod 只认 usermod -aG 组名 用户名。注意别漏了 -a，只写 -G 会把用户从别的组里踢出去）\n'); return 2; }
  if (!sh.h.groups[u]) { x.err('usermod: user \'' + u + '\' does not exist\n'); return 6; }
  a[gi + 1].split(',').forEach(g => { if (!sh.h.groups[u].includes(g)) sh.h.groups[u].push(g); });
  return 0;
});
lOnly('passwd', (a, x) => {
  const sh = x.sh, u = a.filter(v => !v.startsWith('-'))[0] || sh.user;
  if (u !== sh.user && !sh.root_) { x.err('passwd: You may not view or modify password information for ' + u + '.\n'); return 1; }
  if (a.includes('-l')) { delete sh.h.pw[u]; x.out('passwd: password changed.\n'); return 0; }
  const go = () => sh.ask('New password: ', (s, c) => x.out(s, c), (p1, out) => sh.ask('Retype new password: ', out, (p2, out2) => { if (p1 !== p2) { out2('Sorry, passwords do not match.\npasswd: Authentication token manipulation error\npasswd: password unchanged\n', 'er'); return; } sh.h.pw[u] = p1; out2('passwd: password updated successfully\n'); }, true), true);
  go(); return 0;
});
lOnly('chown', (a, x) => {
  const sh = x.sh, R = a.includes('-R'); const args = a.filter(v => !v.startsWith('-'));
  if (args.length < 2) { x.err('chown: missing operand\n'); return 1; }
  if (!sh.root_) { x.err('chown: changing ownership of \'' + args[1] + '\': Operation not permitted\n'); return 1; }
  const u = args[0].split(':')[0]; if (!sh.h.groups[u]) { x.err('chown: invalid user: ‘' + args[0] + '’\n'); return 1; }
  let code = 0;
  args.slice(1).forEach(t => { const n = sh.node(sh.abs(t)); if (!n) { x.err('chown: cannot access \'' + t + '\': No such file or directory\n'); code = 1; return; } const set = m => { m.owner = u; if (R && m.t === 'd') Object.values(m.c).forEach(set); }; set(n); });
  return code;
});
/* sudo：Linux 上问 [sudo] password for you:，十五分钟里不再问 */
const _sudo0 = SH.cmds.sudo;
SH.cmds.sudo = function(a, x){
  const sh = x.sh;
  if (sh.h.style === 'mac') return _sudo0(a, x);
  if (!a.length) { x.err('usage: sudo -h | -K | -k | -V\n'); return 1; }
  const run = (out) => { const was = sh.root_; sh.root_ = true; const r = sh.exec(a, out ? {sh, stdin: x.stdin, tty: true, out: (s, c) => out(s, c), err: s => out(s, 'er')} : x); sh.root_ = was; return r; };
  if (sh.root_) return sh.exec(a, x);
  if (sh.h.lima || sh.h.nopass) return run();   // Lima、多数云镜像 的默认用户用 sudo 不用密码
  if (!(sh.groups || new Set()).has('sudo')) { x.err('[sudo] password for ' + sh.user + ': \n' + sh.user + ' is not in the sudoers file.\n'); return 1; }
  if (!x.tty || (sh.sudoAt && (sh.w.ticks || 0) - sh.sudoAt < 900)) return run();
  let tries = 0;
  const ask = () => sh.ask('[sudo] password for ' + sh.user + ': ', (s, c) => x.out(s, c), (ans, out) => {
    if (sh.h.pw[sh.user] === undefined || ans === sh.h.pw[sh.user]) { sh.sudoAt = sh.w.ticks || 0; sh.status = run(out); return; }
    if (++tries < 3) { out('Sorry, try again.\n', 'er'); ask(); } else { out('sudo: 3 incorrect password attempts\n', 'er'); sh.status = 1; }
  }, true);
  ask();
  return 0;
};
