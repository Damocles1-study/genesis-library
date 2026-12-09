/* ---------- 第三部 部末：毕业考 ---------- */
dev('#exam3Fig', fig => {
  const {w, mac, lab} = p3World({key: true, deployed: true});
  const r = loginShell(w, 'lab', 'root');
  // 1. 朋友手滑改错了单元文件里的目录，又没 enable
  const uf = r.node('/etc/systemd/system/carpath.service');
  uf.s = uf.s.replace('WorkingDirectory=/opt/carpath', 'WorkingDirectory=/opt/carpth');
  const u = getUnit(lab, 'carpath');
  unitStop(lab, u, true); u.snap = uf.s; u.file = uf.s; u.active = 'inactive'; w.ticks += 40; unitStart(lab, u);
  u.enabled = false; delete r.node('/etc/systemd/system/multi-user.target.wants').c['carpath.service'];
  // 2. 一个调试用的容器，把 8080 对全世界开着
  aptInstalled(lab, 'docker.io'); lab.groups.you.push('docker');
  r.node('/home/you/carpath').c.Dockerfile = fnode('FROM python:3.12-slim\nWORKDIR /app\nCOPY . .\nEXPOSE 8000\nCMD ["python3", "-m", "carpath", "serve", "grid.txt", "--host", "0.0.0.0", "--port", "8000"]\n', {owner: 'you'});
  quiet(r, 'cd /home/you/carpath');
  quiet(r, 'docker build -t carpath .');
  quiet(r, 'docker run -d --name debug --restart unless-stopped -p 8080:8000 carpath');
  r.cwd = '/root';
  lab.upgradable = 0;
  const dk0 = () => lab.docker.ps.some(c => c.up && c.pub && c.pub.addr === '0.0.0.0');
  term($('.tbox', fig), {world: w, shell: mac, cls: 'short',
    title: 'you — -zsh — 80×24',
    welcome: '（毕业考：没有提示按钮。先 ssh lab，再看看 systemctl status carpath、journalctl -u carpath、docker ps、sudo ufw status）',
    tasks: [
      {t: 'carpath 服务挂了：从日志里找出原因，改好单元文件，让 <code>systemctl is-active carpath</code> 印出 active', ok: () => u.active === 'active' && /\/opt\/carpath\s*$/m.test(r.node('/etc/systemd/system/carpath.service').s)},
      {t: '让它重启机器以后也会自己起来', ok: () => u.enabled},
      {t: '在 lab 上 <code>curl http://127.0.0.1:8000/health</code> 得到 ok', ok: (s, l, o) => s.h.key === 'lab' && /curl/.test(l) && /8000/.test(l) && /^ok/m.test(o)},
      {t: '有个调试用的容器把一个端口对全世界开着：找出来，停掉它（或者改成只对 lab 自己开放）', ok: () => !dk0()},
      {t: '关掉密码登录（留着这个已经登进去的窗口），检查过设置再重启 ssh', ok: () => sshdEff(lab).password === false && lab.units.ssh && lab.units.ssh.active === 'active'},
      {t: '打开防火墙，只放行 ssh；最后回到 Mac，<code>ssh lab</code> 还能用钥匙登进去', ok: (s, l, o) => lab.ufw.on && ufwAllows(lab, 22) && s.h.key === 'lab' && /ssh/.test(l) && /Welcome to Ubuntu/.test(o)}
    ]});
});
