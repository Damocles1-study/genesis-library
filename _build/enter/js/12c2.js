/* ---------- 第二章 动 ---------- */
dev('#globFig', fig => {
  const FILES = ['My Resume.pdf', 'invoice-2026.pdf', 'notes.txt', 'todo.txt', 'report-final.docx', 'report-final-v2.docx', 'report.pdf', 'IMG_0001.jpg', 'IMG_0002.jpg', 'IMG_0009.jpg', 'IMG_0010.jpg', 'IMG_0011.jpg', 'IMG_0012.jpg', 'photo.zip', 'sales.csv', 'server.log', 'server.log.1', '.zshrc'];
  const EX = ['*.pdf', 'report*', '*report*', 'IMG_000?.jpg', 'IMG_001[0-2].jpg', '*.jpeg', '*', '.*', '*.log*', '????.txt'];
  const inp = $('.gin', fig), box = $('.gfiles', fig), say = $('.gsay', fig);
  $('.gex', fig).innerHTML = EX.map(e => '<button class="btn">' + esc(e) + '</button>').join('');
  $('.gex', fig).addEventListener('click', e => { const b = e.target.closest('button'); if (b) { inp.value = b.textContent; draw(); } });
  function draw(){
    const pat = inp.value.trim();
    let re = null; try { re = pat ? globRe(pat) : null; } catch (e) { re = null; }
    let n = 0;
    box.innerHTML = FILES.map(f => {
      // 和 zsh 一样：* 不匹配以点开头的隐藏文件，除非模式自己以点开头
      const hit = re && re.test(f) && (!f.startsWith('.') || pat.startsWith('.'));
      if (hit) n++;
      return '<span class="mono" style="font-size:13px;padding:3px 8px;border-radius:5px;border:1.5px solid ' + (hit ? 'var(--main)' : 'var(--rule)') + ';background:' + (hit ? 'color-mix(in srgb,var(--main) 15%,var(--card))' : 'var(--paper)') + ';color:' + (hit ? 'var(--ink)' : 'var(--ink-3)') + '">' + esc(f) + '</span>';
    }).join('');
    say.innerHTML = !pat ? '' : n ? '命中 <b>' + n + '</b> 个。shell 会把 <code>' + esc(pat) + '</code> 换成这 ' + n + ' 个名字，再交给命令。' + (pat === '*' ? '注意：<code>*</code> 不包括 <code>.zshrc</code> 这种隐藏文件。' : '') : '一个也没命中。zsh 会报 <code>no matches found: ' + esc(pat) + '</code>，不执行这条命令。';
  }
  inp.addEventListener('input', draw); draw();
});

dev('#t2Fig', fig => {
  const world = makeWorld();
  const sh = new Shell(world);
  const dl = sh.node(sh.home + '/Downloads');
  // 给“下载”多塞几个文件
  ['invoice-2026.pdf', 'ticket.pdf', 'Screenshot 1.png', 'Screenshot 2.png', 'old.log', 'setup.dmg'].forEach(k => dl.c[k] = fnode(/\.pdf$/.test(k) ? '%PDF-1.7' : /\.png$/.test(k) ? 'ÿPNG' : 'x'));
  sh.cwd = sh.home + '/Downloads';
  const t = term($('.tbox', fig), {world, shell: sh, cls: 'short',
    ex: [['ls', 'ls'], ['echo *.pdf', 'echo *.pdf'], ['mkdir pdf', 'mkdir pdf'], ['mv *.pdf pdf/', 'mv *.pdf pdf/'], ['ls pdf', 'ls pdf'], ['rm -i *.log', 'rm -i *.log'], ['trash setup.dmg', 'trash setup.dmg']],
    tasks: [
      {t: '用 <code>echo *.pdf</code> 先看看有哪些 PDF', ok: (s, l) => /^\s*echo\s+\*\.pdf\s*$/.test(l)},
      {t: '建一个叫 <code>pdf</code> 的文件夹', ok: s => !!s.node(s.home + '/Downloads/pdf')},
      {t: '一条命令把所有 PDF 搬进去', ok: s => { const p = s.node(s.home + '/Downloads/pdf'); return p && Object.keys(p.c).filter(k => /\.pdf$/.test(k)).length >= 3; }},
      {t: '把 <code>sales.csv</code> 复制一份叫 <code>sales-backup.csv</code>', ok: s => !!s.node(s.home + '/Downloads/sales-backup.csv') && !!s.node(s.home + '/Downloads/sales.csv')},
      {t: '把两张截图（名字里有空格！）改名成 <code>shot1.png</code>、<code>shot2.png</code>', ok: s => !!s.node(s.home + '/Downloads/shot1.png') && !!s.node(s.home + '/Downloads/shot2.png')},
      {t: '用 <code>rm -i</code> 删掉 <code>old.log</code>（回答 y）', ok: s => !s.node(s.home + '/Downloads/old.log')},
      {t: '用 <code>trash</code> 把 <code>setup.dmg</code> 扔进废纸篓', ok: s => !s.node(s.home + '/Downloads/setup.dmg') && !!s.node(s.home + '/.Trash/setup.dmg')}
    ]});
  finderView($('.fbox', fig), world, {shell: t.sh, start: sh.home + '/Downloads', follow: true});
});
