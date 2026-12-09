/* ---------- 第三部：造一个走到某一步的世界 ---------- */
/* o: {key: Mac 的钥匙已放进 lab, labProj: lab 的 ~/carpath 有第三版, deployed: 已部署成服务, hardened: 已关密码登录、开防火墙, cwd} */
function p3World(o){
  o = o || {};
  const w = makeWorld(); gitWorld(w);
  labWorld({world: w});
  const mac = new Shell(w), home = mac.home, lab = w.hosts.lab;
  mac.node(home).c.projects = dnode({carpath: dnode({}, {owner: 'you'})}, {owner: 'you'});
  cpPut(mac, home + '/projects/carpath', o.v4 ? CP_V4 : CP_V3);
  if (o.key) {
    const pub = lMakeKey(mac, home + '/.ssh/id_ed25519', 'you@MacBook-Air.local');
    lAuthorize(lab, 'you', pub);
    const sd = mac.node(home + '/.ssh'); if (!sd.c.config) sd.c.config = fnode(''); if (!sd.c.known_hosts) sd.c.known_hosts = fnode('');
    mac.node(home + '/.ssh/config').s = 'Host lab\n    HostName 192.168.64.5\n    User you\n';
    mac.node(home + '/.ssh/known_hosts').s += '192.168.64.5 ssh-ed25519 ' + lab.hk + '\n';
  }
  if (o.labProj || o.deployed) { const ls = loginShell(w, 'lab'); ls.node('/home/you').c.carpath = dnode({}, {owner: 'you'}); cpPut(ls, '/home/you/carpath', o.v4 ? CP_V4 : CP_V3); }
  if (o.deployed) {
    const r = loginShell(w, 'lab', 'root');
    r.node('/opt').c.carpath = lClone(r.node('/home/you/carpath'), 'root');
    lAddUser(r, 'carpath', {system: true, shell: '/usr/sbin/nologin', home: '/nonexistent'});
    r.node('/etc/systemd/system').c['carpath.service'] = fnode(CP_V3['deploy/carpath.service'], {owner: 'root'});
    const u = getUnit(lab, 'carpath'); u.enabled = true;
    r.node('/etc/systemd/system/multi-user.target.wants').c['carpath.service'] = fnode('→ /etc/systemd/system/carpath.service', {owner: 'root'});
    w.ticks = 30; unitStart(lab, u);
  }
  if (o.hardened) {
    const r = loginShell(w, 'lab', 'root');
    r.node('/etc/ssh/sshd_config.d').c['99-harden.conf'] = fnode('PasswordAuthentication no\nPermitRootLogin no\n', {owner: 'root'});
    lab.ufw = {on: true, rules: [{app: 'OpenSSH', label: 'OpenSSH', act: 'ALLOW'}]};
    lab.upgradable = 0;
  }
  mac.cwd = o.cwd || home;
  return {w, mac, lab};
}
/* 给装置用：在某个 shell 上悄悄跑一行，返回输出 */
function quiet(sh, line){ let s = ''; sh._run(line, t => { s += t; }); return s; }

/* ---------- 第三部封面：一个请求要过几道门 ---------- */
dev('#gateFig', fig => {
  const G = [
    ['机器开着吗？', '关着的机器不会回答任何人。', [['on', '开着'], ['off', '关机了']]],
    ['地址写对了吗？', '网址里的 IP 地址是不是那台机器的。', [['ok', '203.0.113.10（对）'], ['bad', '203.0.113.11（错一位）']]],
    ['云服务商的“安全组”放行 8000 吗？', '云服务器外面还有一道云服务商的防火墙（第十九章）。', [['yes', '放行了'], ['no', '没放行']]],
    ['机器上的防火墙 ufw', '机器自己的防火墙（第十八、十九章）。', [['off', '没开'], ['yes', '开着，放行了 8000'], ['no', '开着，没放行 8000']]],
    ['有程序在听 8000 号端口吗？', '端口像一栋楼的门牌号，要有程序守着那扇门（第十八章）。', [['yes', '有，carpath 在跑'], ['no', '没有，服务停了']]],
    ['程序听的是哪个地址？', '0.0.0.0 表示“哪个网卡来的都接”，127.0.0.1 表示“只接本机自己”（第十八章）。', [['all', '0.0.0.0'], ['lo', '127.0.0.1']]]
  ];
  const st = G.map(g => g[2][0][0]);
  const box = $('.gates', fig), out = $('.gout', fig), say = $('.gsay', fig);
  box.innerHTML = G.map((g, i) => '<div class="g" data-i="' + i + '"><span class="n">' + (i + 1) + '</span><div>' + g[0] + '<small>' + g[1] + '</small></div><select aria-label="' + g[0] + '">' + g[2].map(o => '<option value="' + o[0] + '">' + o[1] + '</option>').join('') + '</select></div>').join('');
  const draw = () => {
    let stop = -1, kind = 'ok';
    const rule = [st[0] === 'off' ? 'timeout' : null, st[1] === 'bad' ? 'timeout' : null, st[2] === 'no' ? 'timeout' : null, st[3] === 'no' ? 'timeout' : null, st[4] === 'no' ? 'refused' : null, st[5] === 'lo' ? 'refused' : null];
    for (let i = 0; i < rule.length; i++) if (rule[i]) { stop = i; kind = rule[i]; break; }
    $$('.g', box).forEach((d, i) => { d.className = 'g ' + (stop < 0 || i < stop ? 'pass' : i === stop ? 'stop' : 'skip'); });
    const url = 'http://' + (st[1] === 'bad' ? '203.0.113.11' : '203.0.113.10') + ':8000/health';
    let o = '<span class="ok">you@MacBook-Air ~ %</span> curl ' + url + '\n';
    if (stop < 0) o += 'ok';
    else if (kind === 'timeout') o += '<span class="er">（等了一分多钟……）\ncurl: (28) Failed to connect to ' + url.split('/')[2].replace(':', ' port ') + ' after 75003 ms: Couldn\'t connect to server</span>';
    else o += '<span class="er">curl: (7) Failed to connect to ' + url.split('/')[2].replace(':', ' port ') + ' after 41 ms: Couldn\'t connect to server</span>';
    // 在服务器上自己访问自己
    const inside = st[0] === 'off' ? null : st[4] === 'no' ? 'refused' : 'ok';
    o += '\n\n<span class="ok">you@carpath-1:~$</span> curl http://127.0.0.1:8000/health\n' + (inside === null ? '<span class="er">（机器关着，登不上去）</span>' : inside === 'ok' ? 'ok' : '<span class="er">curl: (7) Failed to connect to 127.0.0.1 port 8000 after 0 ms: Couldn\'t connect to server</span>');
    out.innerHTML = o;
    say.innerHTML = stop < 0 ? '六道门都开着：从你的 Mac 能拿到回答。' : kind === 'timeout' ? '卡在第 ' + (stop + 1) + ' 道门。<b>timed out（超时）</b>的意思是：发出去的请求石沉大海，没有任何回音。机器关着、地址错了、被防火墙悄悄扔掉，看起来都一样。' : '卡在第 ' + (stop + 1) + ' 道门。<b>refused（拒绝）</b>的意思是：机器在、门也通，但那个端口后面没有人守着（或者守门的只接待本机），对方立刻回了一句“没有这个服务”。refused 比超时近了一大步。';
  };
  box.addEventListener('change', e => { const s = e.target.closest('select'); if (!s) return; st[+s.closest('.g').dataset.i] = s.value; draw(); });
  draw();
});
