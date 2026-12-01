# 第 28 步新写的代码
# ---------- 第 28 步 · 外壳 ----------
# 程序也是文件：/bin 下面放着汇编好的程序（开头一个魔数 XE）。exec（23 号）把一个进程的内存整个换成新程序；
# dup2（31 号）把一个文件描述符复制到指定的号码上；ps（33 号）让内核打印进程表。
# 外壳本身也是一个用小芯汇编写的用户程序：读一行、拆成几个词、fork 一个孩子去 exec；
# 遇到 | 就接一根管道、fork 两个孩子；最后一个词是 & 就不等孩子。
MAGIC_EXE = 0x5845                              # 'X' 'E'
ARG_AT = 0xBF80                                 # exec 把参数字串放在这里，栈从这里往下长


def kwritew(path, words):
    ino = create(path, T_FILE)
    fs_trunc(ino)
    fs_write(ino, 0, words)


def install_prog(name, src):
    prog = asm(src)
    lo, words = image(prog)
    kop(kwritew, '/bin/' + name, [MAGIC_EXE, prog['start'], lo, len(words)] + words)


def mm_from_image(start, lo, words):
    """照着程序映像建一张页表（请求分页：一页也不放进内存）"""
    mm = new_mm()
    pages = {}
    for i, w in enumerate(words):
        a = lo + i
        pages.setdefault(a >> 8, [0] * PAGE)[a & 0xFF] = w
    for vpn, ws in pages.items():
        p = pte_new(0)
        p['v'], p['home'] = 0, ('img', ws)
        mm['pt'][vpn] = p
    for vpn in list(range(max(pages) + 1, max(pages) + 9)) + list(range((STACK_TOP >> 8) - STACK_PAGES, STACK_TOP >> 8)):
        if vpn not in mm['pt']:
            p = pte_new(0)
            p['v'], p['home'] = 0, ('zero',)
            mm['pt'][vpn] = p
    return mm


@syscall(23, 'exec')
def sys_exec(t):
    path = read_str(CPU['r'][1])
    arg = read_str(CPU['r'][2]) if CPU['r'][2] else None
    if not path.startswith('/'):
        path = '/bin/' + path
    ino = namei(path)
    words = fs_read(ino, 0, fs_size(ino)) if ino and fs_type(ino) == T_FILE else []
    if len(words) < 4 or words[0] != MAGIC_EXE:
        CPU['r'][1] = MASK                      # 没有这个程序：exec 失败，回到原来的程序
        return
    start, lo, n = words[1], words[2], words[3]
    old = t['mm']
    t['mm'] = mm_from_image(start, lo, words[4:4 + n])
    free_mm(old)                                # 旧的内存全部扔掉
    t['name'] = path.split('/')[-1]
    CPU['pc'], CPU['r'], CPU['f'] = start, [0] * 8, (0, 0, 0, 0)
    CPU['r'][6] = ARG_AT
    if arg is not None:
        for i, ch in enumerate(arg + '\0'):
            uwrite(ARG_AT + i, ord(ch))
        CPU['r'][1] = ARG_AT


@syscall(31, 'dup2')
def sys_dup2(t):
    old, new = CPU['r'][1], CPU['r'][2]
    f = fds(t)
    if old not in f:
        CPU['r'][1] = MASK
        return
    if old != new:
        if new in f:
            close_fd(t, new)
        install(t, new, f[old])
    CPU['r'][1] = new


@syscall(33, 'ps')
def sys_ps(t):
    OUT.append('  进程 名字     状态\n')
    for p in PROCS.values():
        st = p['state']
        if st == 'done':
            if p.get('reaped'):
                continue
            st = '僵尸（等父进程收）'
        OUT.append(f'  {p["pid"]:>4} {p["name"]:<8} {st}\n')


LIB = '''
; ---- 小工具：wrstr 把 r1 指着的字串写到 1 号；wrnl 写一个换行 ----
wrstr:  MOV r2, r1
        LLI r3, 0
ws1:    ADD r4, r2, r3
        LW r5, 0(r4)
        CMP r5, r0
        BEQ ws2
        ADDI r3, r3, 1
        B ws1
ws2:    LLI r1, 1
        SYS 18
        RET
wrnl:   LLI r1, 1
        SET r2, nlch
        LLI r3, 1
        SYS 18
        RET
nlch:   .word 10
'''

PROGS = {
    'hello': '''
start:  SET r1, msg
        CALL wrstr
        CALL wrnl
        LLI r1, 0
        SYS 0
msg:    .str "你好！我是从磁盘上的 /bin/hello 来的。"
''',
    'echo': '''
; echo 参数：把参数写出来（只认一个参数）
start:  CMP r1, r0
        BEQ e2
        CALL wrstr
e2:     CALL wrnl
        LLI r1, 0
        SYS 0
''',
    'cat': '''
; cat 文件：把文件写到 1 号；没有参数就读 0 号（可以接在管道后面）
start:  LLI r4, 0
        CMP r1, r0
        BEQ c1
        LLI r2, 1
        SYS 16
        MOV r4, r1
        LLI r2, 1
        ADD r2, r4, r2
        CMP r2, r0
        BEQ bad               ; open 返回 FFFF（−1）：没有这个文件
c1:     MOV r1, r4
        SET r2, buf
        LLI r3, 32
        SYS 17
        CMP r1, r0
        BEQ done
        MOV r3, r1
        LLI r1, 1
        SET r2, buf
        SYS 18
        B c1
bad:    SET r1, nof
        CALL wrstr
        CALL wrnl
done:   LLI r1, 0
        SYS 0
nof:    .str "没有这个文件"
buf:    .space 32
''',
    'upper': '''
; upper：从 0 号读，把小写字母变大写，写到 1 号
start:
u1:     LLI r1, 0
        SET r2, buf
        LLI r3, 32
        SYS 17
        CMP r1, r0
        BEQ done
        MOV r4, r1
        SET r5, buf
        MOV r3, r4
u2:     LW r1, 0(r5)
        LLI r2, 'a'
        CMP r1, r2
        BLT u3
        LLI r2, 'z'
        CMP r2, r1
        BLT u3
        ADDI r1, r1, -32
        SW r1, 0(r5)
u3:     ADDI r5, r5, 1
        ADDI r3, r3, -1
        BNE u2
        LLI r1, 1
        SET r2, buf
        MOV r3, r4
        SYS 18
        B u1
done:   LLI r1, 0
        SYS 0
buf:    .space 32
''',
    'ls': '''
; ls 目录：列出目录里的名字（没有参数就是根目录 /）
start:  CMP r1, r0
        BNE l1
        SET r1, root
l1:     SET r2, buf
        LLI r3, 120
        SYS 30
        MOV r3, r1
        LLI r1, 1
        SET r2, buf
        SYS 18
        LLI r1, 0
        SYS 0
root:   .str "/"
buf:    .space 120
''',
    'count': '''
; count：数 1、2、3，每数一个睡 600 拍（适合放到后台）
start:  LLI r4, 1
k1:     MOV r1, r4
        SYS 2
        SET r1, 600
        SYS 7
        ADDI r4, r4, 1
        LLI r2, 4
        CMP r4, r2
        BNE k1
        LLI r1, 0
        SYS 0
''',
    'ps': '''
start:  SYS 33
        LLI r1, 0
        SYS 0
''',
    'sh': '''
; 小芯的外壳
prompt: SET r1, ps1
        CALL wrstr
        LLI r1, 0
        SET r2, line
        LLI r3, 60
        SYS 17                ; read(0, line, 60)：等你打完一行
        CMP r1, r0
        BEQ bye               ; 读到 0（Ctrl-D）：退出
        SET r2, line
        ADD r2, r2, r1
        SW r0, -1(r2)         ; 把行尾的换行改成 0
        CALL split
        SET r2, ntok
        LW r3, 0(r2)
        CMP r3, r0
        BEQ prompt            ; 空行
        SET r1, bg            ; 最后一个词是 & 吗
        SW r0, 0(r1)
        SET r2, tok
        ADD r2, r2, r3
        LW r1, -1(r2)
        LW r4, 0(r1)
        LLI r5, '&'
        CMP r4, r5
        BNE nobg
        LLI r4, 1
        SET r5, bg
        SW r4, 0(r5)
        ADDI r3, r3, -1       ; & 不算一个词
        SET r5, ntok
        SW r3, 0(r5)
nobg:   LLI r4, 1             ; 从第 1 个词往后找 |
fp:     CMP r4, r3
        BGE nopipe
        SET r2, tok
        ADD r2, r2, r4
        LW r1, 0(r2)
        LW r5, 0(r1)
        LLI r2, '|'
        CMP r5, r2
        BEQ gotp
        ADDI r4, r4, 1
        B fp
gotp:   SET r2, pipeat
        SW r4, 0(r2)
        B dopipe
nopipe: SYS 22                ; fork
        CMP r1, r0
        BNE parent
        LLI r4, 0             ; 孩子：exec 第 0 个词
        SET r2, ntok
        LW r5, 0(r2)
        CALL runcmd
parent: MOV r4, r1
        SET r2, cpid
        SW r4, 0(r2)          ; 记下孩子的编号（wrstr 会用掉 r4）
        SET r2, bg
        LW r3, 0(r2)
        CMP r3, r0
        BNE nowait
        MOV r1, r4
        SYS 24                ; wait(这个孩子)
        B prompt
nowait: SET r1, bgmsg
        CALL wrstr
        SET r2, cpid
        LW r1, 0(r2)
        SYS 2
        CALL wrnl
        B prompt
dopipe: SET r1, fdp
        SYS 20                ; pipe(fdp)：fdp[0] 读端，fdp[1] 写端
        SYS 22                ; 第一个孩子：左边的命令，1 号接到写端
        CMP r1, r0
        BNE p2
        SET r2, fdp
        LW r1, 1(r2)
        LLI r2, 1
        SYS 31                ; dup2(写端, 1)
        CALL closep
        LLI r4, 0
        SET r2, pipeat
        LW r5, 0(r2)
        CALL runcmd
p2:     SYS 22                ; 第二个孩子：右边的命令，0 号接到读端
        CMP r1, r0
        BNE p3
        SET r2, fdp
        LW r1, 0(r2)
        LLI r2, 0
        SYS 31                ; dup2(读端, 0)
        CALL closep
        SET r2, pipeat
        LW r4, 0(r2)
        ADDI r4, r4, 1
        SET r2, ntok
        LW r5, 0(r2)
        CALL runcmd
p3:     CALL closep           ; 外壳自己也要关掉两头，不然读的那个孩子永远等不到“结束”
        LLI r1, 0
        SYS 24
        LLI r1, 0
        SYS 24
        B prompt
bye:    LLI r1, 0
        SYS 0
; split：把 line 按空格拆成词，tok[] 记每个词从哪儿开始，ntok 记几个
split:  SET r1, line
        LLI r3, 0
        LLI r4, 0
sp1:    LW r5, 0(r1)
        CMP r5, r0
        BEQ sp9
        LLI r2, 32
        CMP r5, r2
        BNE sp2
        SW r0, 0(r1)
        LLI r4, 0
        B sp3
sp2:    CMP r4, r0
        BNE sp3
        SET r2, tok
        ADD r2, r2, r3
        SW r1, 0(r2)
        ADDI r3, r3, 1
        LLI r4, 1
sp3:    ADDI r1, r1, 1
        B sp1
sp9:    SET r2, ntok
        SW r3, 0(r2)
        RET
; runcmd：exec 第 r4 个词（r5 是这条命令的词数上限），最多带一个参数；exec 失败就说一声退出
runcmd: SET r2, tok
        ADD r2, r2, r4
        LW r1, 0(r2)
        ADDI r3, r4, 1
        CMP r3, r5
        BGE noarg
        LW r2, 1(r2)
        B doexec
noarg:  LLI r2, 0
doexec: SYS 23                ; exec(命令, 参数)：成功就不会回来
        SET r1, nocmd
        CALL wrstr
        CALL wrnl
        LLI r1, 127
        SYS 0
closep: SET r2, fdp
        LW r1, 0(r2)
        SYS 19
        SET r2, fdp
        LW r1, 1(r2)
        SYS 19
        RET
ps1:    .str "$ "
nocmd:  .str "找不到这个命令"
bgmsg:  .str "放到后台了，进程号 "
line:   .space 64
tok:    .space 8
ntok:   .word 0
bg:     .word 0
pipeat: .word 0
fdp:    .space 2
cpid:   .word 0
''',
}


def p_run(path):
    """一个只会 exec 的小程序：相当于 init 启动外壳"""
    return f'''
start:  SET r1, path
        LLI r2, 0
        SYS 23
        SYS 0
path:   .str "{path}"
'''


def setup_fs():
    reset()
    mkfs()
    mkdev()
    for d in ('/home', '/spool', '/bin'):
        kop(create, d, T_DIR)
    kop(create, '/dev/lp', T_DEV, 3)
    for name, src in PROGS.items():
        install_prog(name, src + LIB)
    kop(kwrite, '/home/日记', '今天写了一个内核。\n')


def type_lines(lines, start=500, gap=6000):
    for i, ln in enumerate(lines):
        type_keys(ln, start + i * gap, 30)


def demo():
    setup_fs()
    K['policy'] = 'CFS'
    spawn('init', p_run('/bin/sh'))
    type_lines(['ls\n', 'ls /bin\n', 'cat /home/日记\n', 'echo hello | upper\n', 'hello\n', 'count &\n', 'ps\n', 'nope\n', '\x04'])
    run(200000)
    print(console())
    print(f'（一共 {CLK["now"]} 拍；exec {K["calls"].get("exec", 0)} 次，fork {K["calls"].get("fork", 0)} 次，缺页 {K["faults"]} 次）')
