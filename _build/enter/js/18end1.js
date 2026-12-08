/* ---------- 第一部 部末：毕业考 ---------- */
dev('#examFig .tbox', el => {
  const world = makeWorld(), sh = new Shell(world);
  sh.node(sh.home + '/Documents').c['.note-from-friend.txt'] = fnode('谢谢你帮忙！\n暗号：回车键\n');
  sh.node(sh.home).c['fix.sh'] = fnode('#!/bin/zsh\necho 修好了：服务器已经重新读了地图\n', {mode: 'rw-r--r--'});
  term(el, {world, shell: sh,
    title: '朋友的 MacBook — zsh',
    welcome: '（毕业考：没有提示按钮。help 能看到模拟器认识的命令）',
    tasks: [
      {t: '日志 <code>~/Downloads/server.log</code> 里一共有几条 ERROR？', ok: (s, l, o) => /ERROR/.test(l) && o.trim() === '3'},
      {t: '最后一条 ERROR 说的是什么？只印出这一行', ok: (s, l, o) => /ERROR/.test(l) && o.trim().split('\n').length === 1 && /grid3\.txt/.test(o)},
      {t: '把所有 ERROR 行存进桌面上的 <code>errors.txt</code>', ok: s => { const n = s.node(s.home + '/Desktop/errors.txt'); return n && (n.s.match(/ERROR/g) || []).length === 3; }},
      {t: '把 <code>~/Pictures/trip</code> 里的照片全部改成 <code>trip-0001.jpg</code> 这样的名字', ok: s => { const t = s.node(s.home + '/Pictures/trip'); return t && Object.keys(t.c).filter(k => /^trip-\d{4}\.jpg$/.test(k)).length === 12; }},
      {t: '让家目录里的 <code>fix.sh</code> 能运行，然后运行它', ok: (s, l, o) => /修好了/.test(o)},
      {t: '朋友在“文稿”里藏了一个文件，里面有一句暗号。把它读出来', ok: (s, l, o) => /回车键/.test(o)}
    ]});
});
