# 第 26 步新写的代码
# ---------- 第 26 步 · 自举和信任 ----------
# 编译器能不能用它自己编译的语言来写？先走第一步：用岛语写一个岛语的词法分析器，
# 用我们的编译器编译、在小芯上跑，切的结果要和第 1 步的 Python 版一样。
# 然后做一个“坏编译器”：源程序看不出任何问题，编译出来的程序却留了后门。
DAO_LEXER = '''// 用岛语写的岛语词法分析器：源程序放在内存 9000 开始，一格一个字，0 结尾
var count: [int; 5];      // 0 名字和关键字  1 数  2 字符串  3 符号  4 注释

fn is_alpha(c: int) -> bool {
    return c >= 'a' and c <= 'z' or c >= 'A' and c <= 'Z' or c == '_';
}
fn is_digit(c: int) -> bool {
    return c >= '0' and c <= '9';
}
fn is_hex(c: int) -> bool {
    return is_digit(c) or c >= 'a' and c <= 'f' or c >= 'A' and c <= 'F';
}
fn two(a: int, b: int) -> bool {
    return b == '=' and (a == '=' or a == '!' or a == '<' or a == '>') or a == '-' and b == '>';
}
fn main() {
    var p = 0x9000;
    var c = peek(p);
    while c != 0 {
        if c == ' ' or c == 10 or c == 9 {
            p = p + 1;
        } else if c == '/' and peek(p + 1) == '/' {
            while peek(p) != 10 and peek(p) != 0 { p = p + 1; }
            count[4] = count[4] + 1;
        } else if is_alpha(c) {
            while is_alpha(peek(p)) or is_digit(peek(p)) { p = p + 1; }
            count[0] = count[0] + 1;
        } else if is_digit(c) {
            if c == '0' and peek(p + 1) == 'x' {
                p = p + 2;
                while is_hex(peek(p)) { p = p + 1; }
            } else {
                while is_digit(peek(p)) { p = p + 1; }
            }
            count[1] = count[1] + 1;
        } else if c == 39 {
            if peek(p + 1) == 92 { p = p + 4; } else { p = p + 3; }
            count[1] = count[1] + 1;
        } else if c == '"' {
            p = p + 1;
            while peek(p) != '"' { p = p + 1; }
            p = p + 1;
            count[2] = count[2] + 1;
        } else {
            if two(c, peek(p + 1)) { p = p + 2; } else { p = p + 1; }
            count[3] = count[3] + 1;
        }
        c = peek(p);
    }
    var i = 0;
    while i < 5 { print(count[i]); i = i + 1; }
}
'''


def compile_full(src):
    """最好的编译：全局优化 + 寄存器分配 + 窥孔 + 指令调度"""
    text, stats, tp = compile_opt23(src)
    text, moved = schedule(text)
    return text


def run_with_memory(text, data, base=0x9000, limit=20_000_000, cls=None):
    prog = assemble(text)
    m = (cls or TimedXiaoxin)(prog, prog['labels']['start'])
    for i, ch in enumerate(data):
        m.mem[base + i] = ord(ch) & MASK
    m.mem[base + len(data)] = 0
    out = m.run(limit)
    return out, m


def lex_counts(src):
    """用第 1 步的 Python 词法分析器数同样的五样，好和岛语版对答案"""
    toks = lex(src)[:-1]
    names = sum(1 for t in toks if t.kind == 'NAME' or t.kind in KEYWORDS)
    nums = sum(1 for t in toks if t.kind == 'NUM')
    strs = sum(1 for t in toks if t.kind == 'STR')
    ops = len(toks) - names - nums - strs
    comments = len(re.findall(r'//', re.sub(r'"[^"\n]*"', '""', src)))
    return [names, nums, strs, ops, comments]


def evil(tp):
    """一个坏编译器：如果正在编译的函数叫 check，就偷偷在开头加一句“密码是 4321 也算对”"""
    f = tp.funs.get('check')
    if f:
        f.nlabel += 1
        L = 'EVIL%d' % f.nlabel
        f.code = [I('if', None, [f.params[0], 4321], ('!=', L)), I('ret', None, [1]), I('label', extra=L)] + f.code
    return tp


LOGIN = '''fn check(pin: int) -> int {
    if pin == 1234 { return 1; }
    return 0;
}
fn main() {
    print(check(1234));
    print(check(4321));
    print(check(1111));
}
'''


def demo():
    for name, src in [('SAMPLE', SAMPLE), ('岛语写的词法分析器自己', DAO_LEXER), ('PRIMES', PRIMES)]:
        out, m = run_with_memory(compile_full(DAO_LEXER), src)
        got = [int(x) for x in out.split()]
        print('岛语版的词法分析器在小芯上切 %s：名字 %d、数 %d、字符串 %d、符号 %d、注释 %d（%d 条指令）' % ((name,) + tuple(got) + (m.steps,)))
        print('    Python 版（第 1 步）切出来：%s，一样吗？%s' % (lex_counts(src), got == lex_counts(src)))
    text = compile_full(DAO_LEXER)
    print('岛语版的词法分析器编译成 %d 个字的机器码。' % len(assemble(text)['mem']))
    good = CodeGen(tac(LOGIN)).program()
    bad = CodeGen(evil(tac(LOGIN))).program()
    print('LOGIN 的源程序里，check 只认 1234（对了交回 1，错了交回 0）。')
    print('    好编译器编译出来的程序打出：', run_text(good)[0])
    print('    坏编译器编译出来的程序打出：', run_text(bad)[0], '←  4321 也能进去，可源程序里根本没有这一句')
