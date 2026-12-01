#!/usr/bin/env python3
"""把“主线 · 第 N 步”框插进《调度》各章（放在“这一章的新词”前面）。可以反复运行：旧框会被换掉。
用法：python3 _build/sched/main/boxes.py
框的页脚（看代码、下载、做好了、进度条）由 js/05main.js 生成。"""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)

# 步号: (标题, 这一步给内核加了什么, 正文, 第二层)
S = {
0: ('搬来小芯', '小芯的汇编器和指令集模拟器',
    '新建 <code>kern.py</code>。第 0 步的代码很长：它是《芯》第 15、16 步的精简版（汇编器，和一条一条跑的模拟器），第一层直接下载，不用打。运行它，小芯在“裸机”上跑两个程序：一个算 1 加到 10，一个打一行字。看清两件事：程序自己往设备地址 FFF0 写字；跑完执行 HALT，整台机器就停了。这本书要在它上面盖一个内核。',
    '在 Mac 上用 Lima 开一台 Linux（本章第二层），装好 gcc 和 strace；建一个 git 仓库，每做完一步提交一次。读懂 <code>step()</code> 里“出错时 PC 不动、寄存器不改”那一段：第 19 步请求调页能“把这条指令重做一遍”，靠的就是它。'),
1: ('开机', 'ROM 里的引导程序、引导块、内核入口 kmain',
    '磁盘第 0 块写上魔数 XK 和 init 放在哪儿；ROM 里一小段小芯汇编从磁盘读引导块、检查魔数、把 init 一块一块搬进内存，最后 <code>SYS 255</code> 跳进内核。<code>kmain()</code> 打印内存地图。再把魔数擦掉开一次机：屏幕上只剩一个问号。',
    '在 Lima 里运行 <code>dmesg | head -30</code>，对照 kmain 的日志认一认：内存、CPU、设备各在哪一行。给 ROM 加一个“内存自检”：往用户区每 256 个字写一个数再读回来，读错了就打印 <code>M</code> 停机。'),
2: ('系统调用', 'SYS 指令、系统调用表、用户态',
    '用户程序住在 1000 以上，在用户态跑：碰内核和设备的地址就“段错误”，用 HALT 就被杀。要打印，就 <code>SYS 3</code>（puts）。内核用一张表把号码对上函数；每进出内核一次花 5 拍，最后像 <code>time</code> 命令那样报告用户态和内核态各用了多久。',
    '在 Lima 里用 C 直接调 <code>syscall(SYS_write, 1, "hi\\n", 3)</code>，再用 <code>strace</code> 看 <code>printf</code> 最后变成了哪个系统调用；给四个坏程序写单元测试：每个都该被杀，而且原因要对。'),
3: ('进程', '进程控制块、进程表、基址和界限',
    '<code>new_task</code> 给每个程序一张 PCB 和一块 4096 字的分区；程序里的地址都从 0 算，硬件加上基址。三个进程一个接一个跑完（批处理），想偷看别人内存的那个被杀；打印 <code>ps</code> 和每个进程的状态变化。',
    '在 Lima 里写 C 程序打印 <code>getpid()</code>，读 <code>/proc/self/status</code> 认一认真实的 PCB 里有哪些字段；给 <code>xlate</code> 写边界测试：地址 limit − 1 能读，limit 报错。'),
4: ('上下文切换', '保存和恢复寄存器、就绪队列、yield',
    '<code>save</code> 把 CPU 的寄存器抄进 PCB，<code>load</code> 抄回来。两个有礼貌的进程每打一个字就 <code>SYS 6</code> 让一次，屏幕上是 ABABAB；可是一个不让人的进程排在前面，后面的人要等六千多拍。',
    '在 Lima 里用 C 写两个进程，用两根管道把一个字节传来传去十万次，算出一次切换大约几微秒（第二层的“在 Mac 上试”）；用 <code>perf stat -e context-switches</code> 或 <code>/proc/&lt;pid&gt;/status</code> 里的 ctxt_switches 对照。'),
5: ('时钟中断', '定时器、时间片、抢占',
    '定时器每 10 拍响一次；内核数着当前进程用了多少，满 50 拍就请它下去排队。不让人的进程也得让了。再试四种时间片：太小，一成多的时间花在换人上；太大，又变回先来先服务。',
    '用公式“切换占比 = s ÷ (q + s)”算一算四种时间片，和输出对照（输出里还算了时钟中断的开销，所以略大）；在 Lima 里读 <code>/proc/sys/kernel/sched_rr_timeslice_ms</code>。'),
6: ('调度算法', '七种调度算法和四种指标',
    '进程有到达时间，还会睡觉（假装等磁盘）。一个按时间排的事件堆管“到达”和“睡醒”。同一组五个作业，换七种算法各跑一遍，打印平均响应、等待、周转、带权周转和切换次数；短作业优先用 τ = ½ × 实际 + ½ × 预测，猜下一段要多久。',
    '把 FCFS 和 SJF 的结果按 408 的表格手算一遍；写测试：不管哪种算法，所有进程的 CPU 时间加起来都一样；周转 = 等待 + 运行 + 睡觉 + 内核替它花的时间。'),
7: ('线程', 'SYS 8 建线程、SYS 9 等线程',
    '一个进程里的几个线程共用同一个 <code>mm</code>（同一块内存），各有各的寄存器和栈。三个线程各加 40 个数，写进共用的内存；主线程 join 三次再加起来，正好 7260。',
    '在 Lima 里用 pthread 做同样的事，再用 fork 做一遍，比较建 1000 个线程和 1000 个进程各要多久；用 <code>ps -eLf</code> 看一个进程里的线程。'),
8: ('公平调度', '虚拟运行时间和 nice',
    '每个进程有一个 vruntime：跑一拍，就加 1024 ÷ 权重；总挑最小的跑。nice 5 的进程权重 336，前 6000 拍分到 14%，和算出来的一样。常常睡觉的打字进程，在公平调度下醒来只等四十多拍，比时间片轮转快好几倍。',
    '在 Lima 里开三个死循环，其中一个用 <code>nice -n 5</code> 启动，用 <code>top</code> 看它们各占多少 CPU；读 <code>/proc/&lt;pid&gt;/sched</code> 里的 <code>se.vruntime</code>，看它怎样涨。'),
9: ('竞态', '共享的一页、两个进程一起加一、彼得森算法',
    '内核留出物理地址 0E00 那一页，每个进程的 D000—D0FF 都翻译到它。两个进程各加 200 次，换五种时间片，结果 204 到 313 不等，没有一次是 400。换成彼得森算法（用 D001、D002 两个“我想进”和 D003 的“你先请”），每次都是 400，可是忙等让两个进程多花了好几倍的时间。',
    '在 Lima 里用 C 写同样的竞态，用 <code>-fsanitize=thread</code> 抓出来；再用 C 写彼得森算法，不加内存屏障在多核上跑一亿次，看有没有出错，再加 <code>atomic_thread_fence</code> 对比。'),
10: ('锁', 'XCHG 自旋锁、内核的睡眠锁（11、12 号）',
    '自旋锁用一条 <code>XCHG</code> 把 1 换进锁，换回 0 才算拿到；睡眠锁拿不到就让内核把自己排进这把锁的队列睡下，解锁时内核直接把锁交给队头。两种结果都是 200，自旋锁多转了一万七千多拍。进程死时还拿着锁，内核替它放开。',
    '在 Lima 里用 <code>__atomic_exchange_n</code> 写自旋锁，和 <code>pthread_mutex</code> 比快慢（多核、钉在一个核两种情况）；用 <code>strace -c</code> 数 futex 调用；读汇编找原子指令。'),
11: ('信号量', '记录型信号量：一个数加一个队列（13—15 号）',
    '<code>sys_P</code> 把数减一，减成负的就排队睡下；<code>sys_V</code> 加一，加完还不大于 0 就叫醒队头。初值 1 当锁，两个进程各加 200 次，正好 400；初值 0 排先后：乙先跑也要等甲 V，打印出信号量每一步的值和队列。',
    '在 Lima 里用 POSIX 的 <code>sem_init</code>、<code>sem_wait</code>、<code>sem_post</code> 写“甲烧水、乙泡茶”和一个前驱图；给主线写测试：任意交错下 V 的次数减 P 的次数等于值的变化。'),
12: ('生产者和消费者', '4 格缓冲区和 mutex、empty、full',
    '缓冲区放在共享页里，生产者放 12 件、消费者慢慢取，一件不少；把生产者的两个 P 换个顺序，缓冲区一满两人就都睡着了，信号量停在 mutex = −1、empty = −1、full = 3：死锁。',
    '在 Lima 里用 pthread 和信号量写多个生产者、多个消费者，验证取出来的东西不重不漏；再用一把互斥锁加两个条件变量重写一遍（下一章）。'),
13: ('管道', '文件描述符表、内核里的有界缓冲区、系统调用重做（17—20 号）',
    '每个进程有一张描述符表，0、1 是屏幕。管道只有 8 格：满了写的人睡，空了读的人睡，醒来以后把 PC 往回拨一格，这次系统调用重做一遍；写的人关掉以后，读的人读到 0。一句话分 4 次写、6 次读，原样到达。',
    '在 Lima 里用 <code>pipe</code> 和 <code>fork</code> 写同样的程序，故意忘了在子进程里关写端，看它为什么永远等不到“结束”；用 <code>mkfifo</code> 做一根有名管道。'),
14: ('死锁检测', '等待图找环、终止一个进程；银行家算法和检测算法',
    '五个哲学家都先拿左边的叉子，卡死以后内核顺着“我在等谁”找到 哲0 → 哲1 → … → 哲4 → 哲0 的环，终止哲 4，其余四人吃完；改成按编号拿就不会死锁。再用 <code>safe</code>、<code>request</code>、<code>detect</code> 三个函数算一道银行家题和一道检测题。',
    '用 C 写银行家算法，读一个描述 Max、Allocation、Available 的文本文件；在 Lima 里造一个两把锁的死锁，用 <code>gdb -p</code> 打印所有线程的调用栈。'),
}
KID_SKIP = set()


def box(n):
    t, part, body, l2 = S[n]
    k1 = '自己打：点下面的“这一步的新代码”，照着加进 kern.py（加在最后那两行的上面），运行，和“应该看到”对一对。打错了找不出来，就下载“到这一步的完整文件”。'
    if n == 0:
        k1 = '这一步的代码很长，直接下载“到这一步的完整文件”，改名叫 kern.py，运行，和“应该看到”对一对。以后每一步都往这个文件里加一段。'
    elif n in (6, 8, 12, 14):
        k1 = '这一步的代码长：先下载“到这一步的完整文件”运行，看懂输出，再对着“这一步的新代码”读新加的那一段。想挑战就自己打。'
    if n in KID_SKIP:
        k1 = '这一章第一层可以先跳过；这一步也可以直接下载完整文件运行，看看输出就好。'
    return ('  <div class="main" data-step="%d">\n'
            '    <div class="mh"><b>主线 · 第 %d 步</b><span>%s</span></div>\n'
            '    <div class="mb">\n'
            '      <p class="part-of">这一步给内核加上：<i>%s</i></p>\n'
            '      <p>%s</p>\n'
            '      <div class="who1"><b>第一层</b>%s</div>\n'
            '      <div class="who2"><b>第二层</b>%s</div>\n'
            '    </div>\n'
            '  </div>\n') % (n, n, t, part, body, k1, l2)


def fname(n):
    if n <= 8:
        return 'a%02d.html' % (n + 1)
    if n <= 14:
        return 'b%02d.html' % (n - 8)
    if n <= 21:
        return 'c%02d.html' % (n - 14)
    return 'd%02d.html' % (n - 21)


done = 0
for n in S:
    p = os.path.join(BASE, fname(n))
    if not os.path.exists(p):
        continue
    s = open(p, encoding='utf-8').read()
    s = re.sub(r'  <div class="main" data-step="\d+">.*?\n  </div>\n(?=  <div class="words">)', '', s, flags=re.S)
    assert ('id="c%d"' % n) in s, (n, p)
    k = s.index('  <div class="words">')
    s = s[:k] + box(n) + s[k:]
    open(p, 'w', encoding='utf-8').write(s)
    done += 1
print('ok', done, '个框')
