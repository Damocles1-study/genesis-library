# 第 1 步新写的代码
# ---------- 第 1 步 · 手写词法分析器 ----------
# 编译器读程序的第一件事：把一长串字母切成一个个“记号”（token），就像读句子先分出词来。
# 例子：while i < 10 { 切成  while  i  <  10  {  五个记号；空格和注释扔掉。
KEYWORDS = {'fn', 'var', 'if', 'else', 'while', 'return', 'break', 'continue',
            'true', 'false', 'and', 'or', 'not', 'int', 'bool'}
TWO_CHAR = {'==', '!=', '<=', '>=', '->'}
ONE_CHAR = set('+-*/%<>=(){}[],;:')


class Token:
    def __init__(self, kind, text, value, line, col):
        self.kind, self.text, self.value, self.line, self.col = kind, text, value, line, col

    def __repr__(self):
        return '%s(%s)' % (self.kind, self.text) if self.kind in ('NUM', 'NAME', 'STR') else self.kind

    def same(self, o):
        return (self.kind, self.text, self.value, self.line, self.col) == (o.kind, o.text, o.value, o.line, o.col)


class LexError(Exception):
    pass


ESC = {'n': 10, 't': 9, '\\': 92, "'": 39, '"': 34, '0': 0}


def lex(src):
    """手写的词法分析器：一个字一个字往前看。返回记号的列表，最后一个是 EOF"""
    toks, i, line, col = [], 0, 1, 1
    n = len(src)
    while i < n:
        c = src[i]
        start, scol = i, col
        if c == '\n':
            i, line, col = i + 1, line + 1, 1
            continue
        if c in ' \t\r':
            i, col = i + 1, col + 1
            continue
        if src.startswith('//', i):                     # 注释：一直到这一行的末尾
            while i < n and src[i] != '\n':
                i += 1
            col += i - start
            continue
        if c.isdigit():                                 # 数：十进制或者 0x 开头的十六进制
            if src.startswith(('0x', '0X'), i):
                i += 2
                while i < n and src[i] in '0123456789abcdefABCDEF':
                    i += 1
                if i == start + 2:
                    raise LexError('第 %d 行第 %d 列：0x 后面要有十六进制数字' % (line, scol))
                value = int(src[start:i], 16)
            else:
                while i < n and src[i].isdigit():
                    i += 1
                value = int(src[start:i])
            if i < n and (src[i].isalpha() or src[i] == '_'):
                raise LexError('第 %d 行第 %d 列：数后面紧跟着字母“%s”' % (line, col + i - start, src[i]))
            toks.append(Token('NUM', src[start:i], value, line, scol))
        elif c.isalpha() or c == '_':                   # 名字或者关键字：最长匹配，while1 是名字不是 while
            while i < n and (src[i].isalnum() or src[i] == '_') and ord(src[i]) < 128:
                i += 1
            word = src[start:i]
            toks.append(Token(word if word in KEYWORDS else 'NAME', word, None, line, scol))
        elif c == "'":                                  # 字符：'a' 就是数 97
            j = i + 1
            if j < n and src[j] == '\\' and j + 1 < n and src[j + 1] in ESC:
                value, j = ESC[src[j + 1]], j + 2
            elif j < n and src[j] not in "'\n\\":
                value, j = ord(src[j]), j + 1
            else:
                raise LexError('第 %d 行第 %d 列：字符常量写错了' % (line, scol))
            if j >= n or src[j] != "'":
                raise LexError('第 %d 行第 %d 列：字符常量少了右边的单引号' % (line, scol))
            i = j + 1
            toks.append(Token('NUM', src[start:i], value, line, scol))
        elif c == '"':                                  # 字符串：只能写在一行里
            j = i + 1
            while j < n and src[j] not in '"\n':
                j += 1
            if j >= n or src[j] != '"':
                raise LexError('第 %d 行第 %d 列：字符串没有结束' % (line, scol))
            i = j + 1
            toks.append(Token('STR', src[start:i], src[start + 1:j], line, scol))
        elif src[i:i + 2] in TWO_CHAR:                  # 先试两个字的符号，再试一个字的
            i += 2
            toks.append(Token(src[start:i], src[start:i], None, line, scol))
        elif c in ONE_CHAR:
            i += 1
            toks.append(Token(c, c, None, line, scol))
        else:
            raise LexError('第 %d 行第 %d 列：不认识的字符“%s”' % (line, scol, c))
        col += i - start
    toks.append(Token('EOF', '', None, line, col))
    return toks


def demo():
    toks = lex(SAMPLE)
    print('SAMPLE 一共切出 %d 个记号（含最后的 EOF）。前 24 个：' % len(toks))
    print('  ' + ' '.join(map(repr, toks[:24])))
    kinds = Counter('关键字' if t.kind in KEYWORDS else '名字' if t.kind == 'NAME' else '数' if t.kind == 'NUM'
                    else '字符串' if t.kind == 'STR' else '结束' if t.kind == 'EOF' else '符号' for t in toks)
    print('  分类：', dict(kinds))
    print('第 4 行的记号和位置：', ['%s@%d:%d' % (t.text, t.line, t.col) for t in toks if t.line == 4])
    for bad in ['var x = 3 @ 4;', 'var s = "没有结束', 'var n = 12abc;', "var c = 'ab';"]:
        try:
            lex(bad)
        except LexError as e:
            print('  %-22s → %s' % (bad, e))
    print('最长匹配：', lex('while1 <= while -> 0x1F'))
