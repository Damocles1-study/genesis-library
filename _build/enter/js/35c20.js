/* ---------- 第二十章：Python 环境 ---------- */
dev('#pyPathFig', fig => {
  const st = {brew: false, venv: false};
  const pick = $('.ppick', fig);
  pick.innerHTML = '<button class="btn" data-k="brew">用 Homebrew 装过 Python</button><button class="btn" data-k="venv">source .venv/bin/activate</button>';
  const draw = () => {
    $$('button', pick).forEach(b => b.classList.toggle('on', st[b.dataset.k]));
    const P0 = [];
    if (st.venv) P0.push(['/Users/you/projects/carpath/.venv/bin', 'python3 → 3.9.6（虚拟环境）', 've']);
    P0.push(['/opt/homebrew/bin', st.brew ? 'python3 → 3.1x（Homebrew，较新）' : '（没有 python3）', '']);
    P0.push(['/usr/local/bin', '', ''], ['/usr/bin', 'python3 → 3.9.6（命令行开发工具）', ''], ['/bin', '', '']);
    const hit = P0.findIndex(p => /python3 →/.test(p[1]));
    $('.pathv', fig).innerHTML = P0.map((p, i) => '<div class="' + (i === hit ? 'hit ' : '') + p[2] + '"><span>' + p[0] + '</span><span>' + (p[1] || '') + (i === hit ? '  ← 用这个' : '') + '</span></div>').join('');
    const where = st.venv ? '<code>.venv/lib/python3.9/site-packages</code>：只属于 carpath 这个项目' : st.brew ? 'Homebrew 的那个 Python 自己的目录（新版的 Homebrew Python 也加了 PEP 668 的锁，会报 externally-managed-environment，提示你用虚拟环境）' : '你家目录下的“用户目录” <code>~/Library/Python/3.9/</code>：所有项目共用';
    $('.psay', fig).innerHTML = '敲 <code>python3</code> 得到第 ' + (hit + 1) + ' 个目录里的那一个。这时 <code>pip install</code> 会装进 ' + where + '。' + (st.venv ? '提示符前面多了 <code>(.venv)</code>。' : '');
  };
  pick.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; st[b.dataset.k] = !st[b.dataset.k]; draw(); });
  draw();
});

dev('#venvFig', fig => {
  const {w, mac, lab} = p3World({key: true, labProj: true, cwd: '/Users/you/projects/carpath'});
  term($('.tbox', fig), {world: w, shell: mac,
    ex: [['python3 -m venv .venv', 'python3 -m venv .venv'], ['source .venv/bin/activate', 'source .venv/bin/activate'], ['which python3', 'which python3'], ['pip install pytest', 'pip install pytest'], ['pytest', 'pytest'], ['pip freeze > requirements-dev.txt', 'pip freeze > requirements-dev.txt'], ['deactivate', 'deactivate'], ['rsync 到 lab', 'rsync -av --exclude .git --exclude .venv ./ lab:carpath/'], ['ssh lab', 'ssh lab'], ['cd carpath', 'cd carpath'], ['sudo apt install python3-pip', 'sudo apt install python3-pip'], ['pip install requests', 'pip install requests'], ['sudo apt install python3-venv', 'sudo apt install python3-venv'], ['lab-pass', 'lab-pass'], ['pip install -r requirements-dev.txt', 'pip install -r requirements-dev.txt']],
    tasks: [
      {t: '在 Mac 上建 <code>.venv</code> 并 <code>source</code> 进去：提示符前面出现 <code>(.venv)</code>', ok: s => s.h.style === 'mac' && !!s.env.VIRTUAL_ENV},
      {t: '<code>pip install pytest</code>，<code>pytest</code>：4 passed', ok: (s, l, o) => /pytest/.test(l) && /4 passed/.test(o)},
      {t: '<code>pip freeze &gt; requirements-dev.txt</code>，<code>deactivate</code>', ok: s => s.h.style === 'mac' && !s.env.VIRTUAL_ENV && !!s.node('/Users/you/projects/carpath/requirements-dev.txt')},
      {t: '把清单 rsync 到 lab，上去装好 <code>python3-pip</code>，试 <code>pip install requests</code>：被系统拒绝', ok: (s, l, o) => s.h.key === 'lab' && /externally-managed/.test(o)},
      {t: '在 lab 上建虚拟环境（缺什么就 apt 装什么），照清单装好，跑通 <code>pytest</code>', ok: (s, l, o) => s.h.key === 'lab' && /pytest/.test(l) && /4 passed/.test(o)}
    ]});
});
