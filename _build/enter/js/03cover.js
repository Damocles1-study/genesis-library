/* ---------- 封面：一台假的 Mac ---------- */
dev('#deskFig .desk', el => {
  macDesk(el, {tasks: [
    {t: '用聚焦搜索（右上角放大镜）找到“终端”并打开', ok: s => s.termOpen},
    {t: '在终端里输入 <code>ls</code> 回车，看看家目录里有什么', ok: (s) => /^\s*ls(\s|$)/.test(s.last || '')},
    {t: '输入 <code>open Downloads</code>，看访达跳到“下载”', ok: (s, sh, fv) => /Downloads$/.test(fv.cur)},
    {t: '输入 <code>mkdir Downloads/pdf</code>，看访达里冒出一个新文件夹', ok: (s, sh) => sh && !!sh.node(sh.home + '/Downloads/pdf')}
  ]});
});
