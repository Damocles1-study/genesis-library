# 第 27 步新写的代码
# ---------- 第 27 步 · 方格岛，用岛语重写 ----------
# 最后一步：把方格岛写成岛语，用整本书写出来的编译器编译，在小芯上玩。
# 地图放在内存 9000 起的 160 格（像一块只读的卡带），屏幕在 F000 起的 160 格，键盘在 FF00：读一下就交出下一个键，没有了就交 0。
ISLAND = [
    '~~~~~~~~~~~~~~~~',
    '~~....TT..::~~~~',
    '~...T.....:::~~~',
    '~..##..@...::~~~',
    '~..###......~~~~',
    '~~..~~~.....T.~~',
    '~~..~~~..T....~~',
    '~~~.......##..~~',
    '~~~~~::....~~~~~',
    '~~~~~~~~~~~~~~~~',
]

ISLAND_DAO = '''// 方格岛，用岛语重写：走到树上砍三棵树就赢；团团每两步追你一步，被它碰到就输
var map: [int; 160];
var px = 0;
var py = 0;
var mx = 12;
var my = 7;
var wood = 0;

fn tile(x: int, y: int) -> int {
    if x < 0 or x >= 16 or y < 0 or y >= 10 { return '~'; }
    return map[y * 16 + x];
}
fn walkable(x: int, y: int) -> bool {
    var t = tile(x, y);
    return t == '.' or t == ':';
}
fn draw() {
    var i = 0;
    while i < 160 { poke(0xF000 + i, map[i]); i = i + 1; }
    poke(0xF000 + my * 16 + mx, 'o');
    poke(0xF000 + py * 16 + px, '@');
}
fn abs(v: int) -> int {
    if v < 0 { return -v; }
    return v;
}
fn sign(v: int) -> int {
    if v > 0 { return 1; }
    if v < 0 { return -1; }
    return 0;
}
fn chase() {
    var sx = sign(px - mx);
    var sy = sign(py - my);
    if abs(px - mx) >= abs(py - my) {
        if sx != 0 and walkable(mx + sx, my) { mx = mx + sx; return; }
        if sy != 0 and walkable(mx, my + sy) { my = my + sy; }
    } else {
        if sy != 0 and walkable(mx, my + sy) { my = my + sy; return; }
        if sx != 0 and walkable(mx + sx, my) { mx = mx + sx; }
    }
}
fn main() {
    var i = 0;
    while i < 160 {
        var c = peek(0x9000 + i);
        if c == '@' { px = i % 16; py = i / 16; c = '.'; }
        map[i] = c;
        i = i + 1;
    }
    draw();
    var moves = 0;
    while true {
        var k = peek(0xFF00);
        if k == 0 { break; }
        var nx = px;
        var ny = py;
        if k == 'w' { ny = ny - 1; }
        else if k == 's' { ny = ny + 1; }
        else if k == 'a' { nx = nx - 1; }
        else if k == 'd' { nx = nx + 1; }
        else { continue; }
        moves = moves + 1;
        if tile(nx, ny) == 'T' {
            map[ny * 16 + nx] = '.';
            wood = wood + 1;
        } else if walkable(nx, ny) and not (nx == mx and ny == my) {
            px = nx;
            py = ny;
        }
        if moves % 2 == 0 { chase(); }
        draw();
        if mx == px and my == py { puts("caught by tuantuan!"); break; }
        if wood >= 3 { puts("you win!"); break; }
    }
    print(moves);
    print(wood);
}
'''


class IslandXiaoxin(TimedXiaoxin):
    """多了一个键盘：读 FF00 交出下一个键，没有了交 0"""
    keys = ''

    def load(self, a):
        if a == 0xFF00:
            if self.keys:
                k, self.keys = self.keys[0], self.keys[1:]
                return ord(k)
            return 0
        return self.mem[a]


def play(text, keys):
    prog = assemble(text)
    m = IslandXiaoxin(prog, prog['labels']['start'])
    m.keys = keys
    data = ''.join(ISLAND)
    for i, ch in enumerate(data):
        m.mem[0x9000 + i] = ord(ch)
    out = m.run(5_000_000)
    screen = [''.join(chr(m.mem[0xF000 + y * 16 + x]) for x in range(16)) for y in range(10)]
    return out, screen, m


def show_screen(screen):
    return '\n'.join('    ' + row.replace('~', '～').replace('.', '．').replace(':', '：').replace('#', '＃').replace('T', '木').replace('@', '你').replace('o', '团') for row in screen)


def demo():
    full = compile_full(ISLAND_DAO)
    naive = compile_dao(ISLAND_DAO)[0]
    print('方格岛的岛语程序 %d 行，编译成 %d 个字的机器码（不优化是 %d 个字）。' % (len(ISLAND_DAO.strip().split('\n')), len(assemble(full)['mem']), len(assemble(naive)['mem'])))
    for title, keys in [('去砍三棵树', 'wwawaa'), ('往团团那边走', 'ddddssss')]:
        out, screen, m = play(full, keys)
        out0, screen0, m0 = play(naive, keys)
        print('按键 %s（%s）：' % (keys, title))
        print(show_screen(screen))
        print('    打出：%s' % out.replace('\n', ' / '))
        print('    小芯：不优化 %d 条指令、%d 拍 → 全部优化 %d 条、%d 拍（快 %.1f 倍）；两种编译结果一样吗？%s' % (
            m0.steps, m0.cycles, m.steps, m.cycles, m0.cycles / m.cycles, out == out0 and screen == screen0))
    try:
        ans = input('\n要不要自己玩一局？（y/n）')
    except EOFError:
        ans = 'n'
    if not ans.strip().lower().startswith('y'):
        print('好的。想玩的时候再运行这个文件，回答 y。')
        return
    print('每次输入几个键（w 上、s 下、a 左、d 右），回车；空行结束。')
    keys = ''
    while True:
        line = input('> ').strip().lower()
        if not line:
            break
        keys += ''.join(ch for ch in line if ch in 'wasd')
        out, screen, m = play(full, keys)
        print(show_screen(screen))
        if 'win' in out or 'caught' in out:
            print('   ', out.split('\n')[0])
            break
