/* ---------- 第二十九章：主线三十步 ---------- */
dev('#tripFig', fig => {
  const S = ['认识你的工作台', '认路', '给项目安个家', '把地图和第一版代码拿下来', '让小车第一次找路', '认识一个项目', '让找路变成一个短命令', '做一个真正的 carpath 命令',
    '写一张待办清单', '第一次存档', '改一行，读一段 diff', '弄坏它，再救回来', '在分支上加 A*', '放到 GitHub', '让 GitHub 替你跑测试',
    '网页版，和一台叫 lab 的 Linux', '把 carpath 送上 lab', '在 lab 上把网页开着', '上线', '把 lab 的门关好', '给测试一个自己的环境', '装箱',
    '量一量，问一问', '给它一块可以折腾的地方', '先要一份计划', '写给 AI 的一页纸', '先写测试，再写 drive', '加一个对拍', '拉取请求、CI、合并', '第四版上线'];
  const P = [[0, '第一部 · 壳'], [8, '第二部 · 史'], [15, '第三部 · 远'], [22, '第四部 · 智']];
  const draw = () => {
    let h = '', n = 0;
    S.forEach((t, i) => {
      const p = P.find(x => x[0] === i); if (p) h += '<div class="p">' + p[1] + '</div>';
      const on = !!G.d.flag['m' + i]; if (on) n++;
      h += '<a class="' + (on ? 'on' : '') + '" href="' + href('c' + i) + '"><span class="n">第 ' + i + ' 步 · 第' + (i ? i : '零') + '章' + (on ? ' ✓' : '') + '</span>' + t + '</a>';
    });
    $('.trip', fig).innerHTML = h;
    kv($('.kv', fig), [['做完', n + ' / 30'], ['还剩', 30 - n]]);
  };
  draw();
  document.addEventListener('click', e => { if (e.target.closest('.main')) setTimeout(draw, 0); });
});
