/* ---------- 第十八章：systemd ---------- */
dev('#unitFig', fig => {
  const L = [
    ['[Unit]', '第一段 <b>[Unit]</b>：这个单元是什么、和别的单元什么关系。方括号里是段名，大小写要一字不差。'],
    ['Description=carpath web', '一句说明，会出现在 <code>systemctl status</code> 的第一行和日志里。随便写，写清楚就好。'],
    ['After=network.target', '开机时，等网络准备好再启动我。不写也多半能起来，但网页服务等网络起来更稳。注意 After 只管顺序，不管“必须有”。'],
    ['', ''],
    ['[Service]', '第二段 <b>[Service]</b>：怎样运行这个程序。'],
    ['User=carpath', '以 <code>carpath</code> 这个用户的身份运行。这个用户必须先用 useradd 建好，否则启动失败，日志里是 <code>status=217/USER</code>。不写就是 root，不推荐。'],
    ['WorkingDirectory=/opt/carpath', '先 cd 到这个目录再运行。<code>python3 -m carpath</code> 要在代码所在的目录里才找得到模块，地图 <code>grid.txt</code> 也是相对这个目录找的。目录不存在：<code>status=200/CHDIR</code>。'],
    ['ExecStart=/usr/bin/python3 -m carpath serve grid.txt --host 127.0.0.1 --port 8000', '真正要跑的命令。程序要写<b>完整路径</b>（<code>/usr/bin/python3</code>，用 <code>which python3</code> 查），因为 systemd 不读你的 <code>.bashrc</code>、不知道你的 PATH。<code>--host 127.0.0.1</code>：只接待本机。这个程序必须<b>在前台一直跑</b>，不能自己转到后台，systemd 靠盯着这个进程判断服务是不是活着。'],
    ['Restart=on-failure', '程序异常退出（崩溃、被 kill -9）时自动重启。正常退出（比如 <code>systemctl stop</code>）不重启。如果反复崩溃，systemd 重启几次后会放弃：<code>Start request repeated too quickly</code>。'],
    ['', ''],
    ['[Install]', '第三段 <b>[Install]</b>：只在 <code>systemctl enable</code> 时用到，决定“开机时谁把我带起来”。'],
    ['WantedBy=multi-user.target', '<code>multi-user.target</code> 大致相当于“正常开机、网络和登录都就绪了”这个阶段。enable 时 systemd 在 <code>multi-user.target.wants/</code> 里放一个指向本文件的链接，开机走到这一步就会启动它。没有这一段，enable 会报 <code>The unit files have no installation config</code>。']
  ];
  const box = $('.ufile', fig), say = $('.usay', fig);
  box.innerHTML = L.map((l, i) => '<div data-i="' + i + '">' + (l[0] ? esc(l[0]) : '&nbsp;') + '</div>').join('');
  box.addEventListener('click', e => { const d = e.target.closest('div[data-i]'); if (!d || !L[+d.dataset.i][1]) return; $$('div', box).forEach(x => x.classList.toggle('ok', x === d)); say.innerHTML = L[+d.dataset.i][1]; });
  say.textContent = '点上面任意一行。';
});

dev('#deployFig', fig => {
  const {w, mac, lab} = p3World({key: true, labProj: true});
  const U = () => lab.units.carpath;
  const T = term($('.tbox', fig), {world: w, shell: mac,
    ex: [['ssh lab', 'ssh lab'], ['useradd', 'sudo useradd --system --no-create-home --shell /usr/sbin/nologin carpath'], ['lab-pass', 'lab-pass'], ['rsync 到 /opt', 'sudo rsync -a --exclude .git ~/carpath/ /opt/carpath/'], ['cp 单元文件', 'sudo cp /opt/carpath/deploy/carpath.service /etc/systemd/system/'], ['daemon-reload', 'sudo systemctl daemon-reload'], ['enable --now', 'sudo systemctl enable --now carpath'], ['status', 'systemctl status carpath'], ['curl', 'curl http://127.0.0.1:8000/health'], ['ps aux | grep carpath', 'ps aux | grep carpath'], ['kill -9', 'sudo kill -9 $(pgrep -f "carpath serve")'], ['journalctl -u carpath -n 20', 'journalctl -u carpath -n 20'], ['reboot', 'sudo reboot'], ['exit', 'exit'], ['ssh -N -L 8000:127.0.0.1:8000 lab', 'ssh -N -L 8000:127.0.0.1:8000 lab'], ['Ctrl-C', '^C']],
    tasks: [
      {t: '<code>ssh lab</code>，建专用用户 <code>carpath</code>（sudo 密码 <code>lab-pass</code>）', ok: () => !!lab.groups.carpath},
      {t: '代码放到 <code>/opt/carpath</code>，单元文件拷进 <code>/etc/systemd/system/</code>', ok: () => { const r = loginShell(w, 'lab', 'root'); return !!r.node('/opt/carpath/carpath/web.py') && !!r.node('/etc/systemd/system/carpath.service'); }},
      {t: '<code>daemon-reload</code>，<code>enable --now</code>，<code>systemctl status carpath</code> 看到绿色的 active (running)', ok: (s, l, o) => /status/.test(l) && /active \(running\)/.test(o) && U() && U().enabled},
      {t: '在 lab 上 <code>curl http://127.0.0.1:8000/health</code> 得到 ok', ok: (s, l, o) => s.h.key === 'lab' && /curl/.test(l) && /^ok/m.test(o)},
      {t: '用 <code>sudo kill -9</code> 杀掉它，再 <code>systemctl status</code>：它被 systemd 拉起来了（PID 变了），日志里有 <code>Scheduled restart job</code>', ok: (s, l, o) => /status|journalctl/.test(l) && /Scheduled restart job/.test(o) && U() && U().active === 'active'},
      {t: '<code>sudo reboot</code>，再连上去 <code>systemctl status carpath</code>：开机自己起来了', ok: (s, l, o) => lab.boots > 1 && /status/.test(l) && /active \(running\)/.test(o)},
      {t: '回到 Mac，<code>ssh -N -L 8000:127.0.0.1:8000 lab</code> 挖隧道，在下面的浏览器里打开 <code>http://127.0.0.1:8000</code>', ok: () => false}
    ]});
  const B = miniBrowser($('.tmbr', fig), () => mac, 'http://127.0.0.1:8000/');
  // 最后一个任务：浏览器打开成功
  const btn = $('.tmbr button', fig);
  btn.addEventListener('click', () => { const r = lHttp(mac, 'http://127.0.0.1:8000/', 'GET'); if (!r.err && (mac.w.hosts.mac.tunnels || []).length) { const li = $$('.tasks li, li', fig).filter(x => /挖隧道/.test(x.textContent))[0]; if (li) li.classList.add('ok'); } });
});
