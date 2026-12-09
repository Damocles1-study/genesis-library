/* ---------- 第十九章：云服务器 ---------- */
dev('#billFig', fig => {
  const A = [['stop', '关机'], ['release', '释放（删除）实例'], ['disk', '另外删掉留下的云盘'], ['ip', '释放固定公网 IP'], ['snap', '删掉快照'], ['renew', '关掉自动续费']];
  const st = {};
  const pick = $('.bpick', fig);
  pick.innerHTML = A.map(a => '<button class="btn" data-k="' + a[0] + '">' + a[1] + '</button>').join('');
  const draw = () => {
    $$('button', pick).forEach(b => b.classList.toggle('on', !!st[b.dataset.k]));
    const gone = st.release;
    const rows = [
      ['CPU 和内存', !(st.stop || gone), '按量付费的实例关机后，多数服务商不再收这部分（有的要在关机时选“停机不收费”）。'],
      ['系统盘', !gone, '关机不影响硬盘，照收。释放实例时系统盘一般随实例一起删。'],
      ['另外挂的数据盘', !(st.disk), '释放实例时，另外挂的云盘常常<b>不会</b>跟着删，要自己去“云盘”页面删。'],
      ['固定公网 IP', !(st.ip), '单独申请的固定 IP（弹性 IP 之类）不绑在机器上时，很多家照样收费，甚至更贵。'],
      ['快照', !(st.snap), '快照按占用的空间收费，实例删了它还在。'],
      ['下个月的续费', !(st.renew) && !gone, '包年包月的套餐，到期会自动续费扣款。释放了实例或关掉自动续费才不会。']
    ];
    $('.bt', fig).innerHTML = '<tr><th>账单上的一行</th><th>还收吗</th><th>为什么</th></tr>' + rows.map(r => '<tr><td>' + r[0] + '</td><td style="color:' + (r[1] ? '#b4442f' : 'var(--ter)') + ';font-weight:700">' + (r[1] ? '还在收' : '不收了') + '</td><td>' + r[2] + '</td></tr>').join('');
    const left = rows.filter(r => r[1]).length;
    $('.bsay', fig).innerHTML = left === 0 ? '干净了。真的去做时，最后到“费用中心”看一眼第二天的账单。' : '还有 ' + left + ' 行在收钱。“关机”只是让它睡着，不是让它离开。';
  };
  pick.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; st[b.dataset.k] = !st[b.dataset.k]; draw(); });
  draw();
});

dev('#hardenFig', fig => {
  const w = makeWorld(); gitWorld(w); w.hosts.mac.tunnels = [];
  const srv = linuxHost(w, 'srv', {name: 'carpath-1', ip: '203.0.113.10', user: 'ubuntu', sg: [22, 80, 443], upgradable: 31});
  srv.nopass = true;
  const mac = new Shell(w);
  // 服务商生成的密钥对：私钥下载到“下载”文件夹，权限是浏览器给的 644
  const pub = lMakeKey(mac, mac.home + '/Downloads/carpath-key.pem', 'carpath-key');
  mac.node(mac.home + '/Downloads/carpath-key.pem').mode = 'rw-r--r--';
  delete mac.node(mac.home + '/Downloads').c['carpath-key.pem.pub'];
  lAuthorize(srv, 'ubuntu', pub);
  // 开机几分钟，已经有人来敲门
  const ips = ['198.51.100.23', '192.0.2.77', '198.51.100.140', '192.0.2.9'];
  ['admin', 'test', 'root', 'oracle', 'ubuntu', 'git', 'admin', 'user'].forEach((u, i) => {
    srv.w.ticks = i; const ip = ips[i % ips.length], port = 40000 + i * 977, pid = 1800 + i * 7;
    if (u === 'root' || u === 'ubuntu') { jlog(srv, 'ssh', 'sshd[' + pid + ']', 'Failed password for ' + u + ' from ' + ip + ' port ' + port + ' ssh2'); jlog(srv, 'ssh', 'sshd[' + pid + ']', 'Connection closed by authenticating user ' + u + ' ' + ip + ' port ' + port + ' [preauth]'); }
    else { jlog(srv, 'ssh', 'sshd[' + pid + ']', 'Invalid user ' + u + ' from ' + ip + ' port ' + port); jlog(srv, 'ssh', 'sshd[' + pid + ']', 'Connection closed by invalid user ' + u + ' ' + ip + ' port ' + port + ' [preauth]'); }
  });
  srv.w.ticks = 20;
  const stBox = $('.srvst', fig);
  const status = () => {
    const e = sshdEff(srv);
    const sshOpen = !srv.ufw.on || ufwAllows(srv, 22);
    const items = [
      ['可升级的包', srv.upgradable ? srv.upgradable + ' 个' : '0（已更新）', !srv.upgradable],
      ['密码登录', e.password ? '允许' : '关掉了', !e.password],
      ['root 直接登录', e.permitrootlogin === 'no' ? '关掉了' : e.permitrootlogin === 'prohibit-password' ? '只许钥匙' : '允许', e.permitrootlogin === 'no'],
      ['防火墙 ufw', srv.ufw.on ? '开着' : '没开', srv.ufw.on],
      ['ssh 还能从外面连进来', sshOpen ? '能' : '不能（锁在门外了）', sshOpen]
    ];
    stBox.innerHTML = items.map(i => '<div><b>' + i[0] + '</b><span class="' + (i[2] ? 'y' : 'n') + '">' + i[1] + '</span></div>').join('');
  };
  w.on(() => status());
  status();
  const isSrv = s => s.h.key === 'srv';
  term($('.tbox', fig), {world: w, shell: mac,
    ex: [['ssh -i ~/Downloads/carpath-key.pem ubuntu@203.0.113.10', 'ssh -i ~/Downloads/carpath-key.pem ubuntu@203.0.113.10'], ['yes', 'yes'], ['Ctrl-C', '^C'], ['mv 到 ~/.ssh', 'mv ~/Downloads/carpath-key.pem ~/.ssh/'], ['chmod 600', 'chmod 600 ~/.ssh/carpath-key.pem'], ['ssh -i ~/.ssh/carpath-key.pem ubuntu@203.0.113.10', 'ssh -i ~/.ssh/carpath-key.pem ubuntu@203.0.113.10'], ['journalctl -u ssh -n 12 --no-pager', 'journalctl -u ssh -n 12 --no-pager'], ['apt update && upgrade', 'sudo apt update && sudo apt upgrade -y'], ['写 99-harden.conf', "printf 'PasswordAuthentication no\\nPermitRootLogin no\\n' | sudo tee /etc/ssh/sshd_config.d/99-harden.conf"], ['sshd -t', 'sudo sshd -t'], ['restart ssh', 'sudo systemctl restart ssh'], ['sshd -T | grep', "sudo sshd -T | grep -i -E 'passwordauth|permitroot'"], ['ufw allow OpenSSH', 'sudo ufw allow OpenSSH'], ['ufw enable', 'sudo ufw enable'], ['y', 'y'], ['ufw status', 'sudo ufw status'], ['exit', 'exit'], ['不用钥匙试试', 'ssh -o PubkeyAuthentication=no ubuntu@203.0.113.10']],
    tasks: [
      {t: '直接用下载的钥匙登录：被拒绝，因为文件权限太松（UNPROTECTED PRIVATE KEY FILE）', ok: (s, l, o) => /UNPROTECTED/.test(o)},
      {t: '把钥匙挪进 <code>~/.ssh</code>、<code>chmod 600</code>，再用 <code>ssh -i</code> 登录成功', ok: s => isSrv(s)},
      {t: '<code>journalctl -u ssh</code>：看看刚开机这几分钟谁来敲过门', ok: (s, l, o) => isSrv(s) && /Invalid user/.test(o)},
      {t: '<code>sudo apt update &amp;&amp; sudo apt upgrade -y</code>', ok: () => srv.upgradable === 0},
      {t: '写好 <code>99-harden.conf</code>，<code>sshd -t</code> 通过后重启 ssh，用 <code>sshd -T</code> 确认生效', ok: (s, l, o) => /sshd -T/.test(l) && /passwordauthentication no/.test(o) && /permitrootlogin no/.test(o)},
      {t: '先 <code>ufw allow OpenSSH</code>，再 <code>ufw enable</code>', ok: () => srv.ufw.on && ufwAllows(srv, 22)},
      {t: '<code>exit</code>，在 Mac 上不用钥匙试一次：<code>Permission denied (publickey)</code>', ok: (s, l, o) => !isSrv(s) && /PubkeyAuthentication=no/.test(l) && /Permission denied \(publickey\)/.test(o)}
    ]});
  // 网页控制台：root 的 shell，不经过网络
  let opened = false;
  $('[data-x=console]', fig).addEventListener('click', () => {
    const cb = $('.cbox', fig); cb.hidden = !cb.hidden;
    if (opened) return; opened = true;
    const r = loginShell(w, 'srv', 'root');
    term($('.cterm', fig), {world: w, shell: r, cls: 'short', title: '网页控制台 · carpath-1', welcome: 'Ubuntu 24.04.1 LTS carpath-1 tty1\n\ncarpath-1 login: root（控制台登录）\n',
      ex: [['ufw status', 'ufw status'], ['ufw allow OpenSSH', 'ufw allow OpenSSH'], ['sshd -t', 'sshd -t'], ['ls /etc/ssh/sshd_config.d', 'ls /etc/ssh/sshd_config.d'], ['systemctl restart ssh', 'systemctl restart ssh']]});
  });
});
