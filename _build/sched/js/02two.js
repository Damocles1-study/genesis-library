/* ---------- 第二部封面：该用哪一样 ---------- */
dev('#toolFig', fig => {
  const box = $('[data-q]', fig), say = $('.say', fig);
  const Q = [
    ['两个线程要改同一个数', '用<b>锁</b>（互斥锁）：一次只许一个人进临界区。临界区很短、又在多核上，用<b>自旋锁</b>；可能要等很久，用<b>睡眠锁</b>。', ['c9', 'c10']],
    ['一件事做完，另一件才能开始', '用初值为 0 的<b>信号量</b>：前面的人做完 V，后面的人一开始先 P。', ['c11']],
    ['一边生产、一边消费，中间有个仓库', '<b>生产者—消费者</b>：三个信号量 mutex、empty、full，注意两个 P 的顺序。', ['c12']],
    ['很多人读、偶尔有人写', '<b>读者—写者</b>：读者之间可以同时，写者要独占；要想好读者优先还是写者优先。', ['c12']],
    ['等某个条件成立（比如“队列不空了”）', '<b>管程</b>和<b>条件变量</b>：在锁里面 wait，条件变了别人 signal。醒来以后要再检查一遍条件。', ['c13']],
    ['两个进程要传一串数据', '<b>管道</b>或<b>消息队列</b>：内核替你排队，满了写的人睡，空了读的人睡。数据量大用<b>共享内存</b>加同步。', ['c13']],
    ['大家都卡住了，谁也不动', '可能是<b>死锁</b>：检查四个必要条件；按固定顺序拿锁可以预防；银行家算法可以避免；内核也能检测出来再解除。', ['c14']]
  ];
  box.innerHTML = Q.map((q, i) => '<button class="btn" data-i="' + i + '">' + q[0] + '</button>').join('');
  box.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    $$('button', box).forEach(x => x.classList.toggle('on', x === b));
    const q = Q[+b.dataset.i];
    say.innerHTML = q[1] + ' 去读：' + q[2].map(id => { const c = chapList.find(x => x.id === id); return '<a href="' + href(id) + '">第' + id.slice(1) + '章 ' + c.t + '</a>'; }).join('、') + '。';
  });
  say.innerHTML = '点上面一种情况。';
});
