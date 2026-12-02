# 第 23 步新写的代码
# ---------- 第 23 步 · HTTP：一问一答的网页 ----------
# HTTP/1.1 是一行一行的文字：请求行、几行首部、一个空行，后面是内容。
# Web 服务器跑在 www.island.test（10.0.0.10）的 80 号端口上，用的是第 16—19 步写的 TCP。
import re

ISLAND_TXT = '\n'.join([
    '~~~~~~~~~~~~~~~~',
    '~~....T...::~~~~',
    '~..T.....#..:~~~',
    '~....##.....T.~~',
    '~.T........#..:~',
    '~...:..T.......~',
    '~~..##.....T..~~',
    '~~~.....T....~~~',
    '~~~~~..::...~~~~',
    '~~~~~~~~~~~~~~~~'])
SITE = {
    '/': ('text/html; charset=utf-8', '<h1>方格岛</h1>\n<p><a href="/map.txt">地图</a></p>\n'
          '<img src="/duck.png"><img src="/tree.png"><img src="/stone.png">\n'.encode()),
    '/map.txt': ('text/plain; charset=utf-8', ISLAND_TXT.encode()),
    '/duck.png': ('image/png', bytes(i % 251 for i in range(2600))),    # 假装是图片：一串字节
    '/tree.png': ('image/png', bytes(i % 241 for i in range(1800))),
    '/stone.png': ('image/png', bytes(i % 233 for i in range(900))),
}
MOVED = {'/old': '/'}
REASON = {200: 'OK', 301: 'Moved Permanently', 400: 'Bad Request', 404: 'Not Found'}


def town_known(spec, delays=None):
    """和 town 一样，只是大家先互相认识（ARP 缓存填好），量时间时不把问 MAC 算进去"""
    ms = town(spec, delays)
    for m in ms.values():
        m.arp = {o.if0.ip: o.if0.mac for o in ms.values() if o is not m}
    return ms


def http_parse_req(raw):
    head = raw.split(b'\r\n\r\n')[0].decode()
    first, *rest = head.split('\r\n')
    method, path, ver = first.split(' ')
    h = {}
    for ln in rest:
        k, _, v = ln.partition(':')
        h[k.strip().lower()] = v.strip()
    return method, path, ver, h


def http_respond(raw):
    """一个请求（字节）→ 一个回答（字节），以及回答完要不要关掉连接"""
    try:
        method, path, ver, h = http_parse_req(raw)
    except ValueError:
        return b'HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\nConnection: close\r\n\r\n', True
    jar = dict(x.split('=', 1) for x in h.get('cookie', '').split('; ') if '=' in x)
    extra = [('Set-Cookie', 'visits=%d' % (int(jar.get('visits', 0)) + 1))]   # 服务器记不住人，让浏览器替它记
    if path in MOVED:
        code, ctype, body = 301, 'text/plain; charset=utf-8', b'moved'
        extra.append(('Location', MOVED[path]))
    elif path in SITE:
        code, (ctype, body) = 200, SITE[path]
    else:
        code, ctype, body = 404, 'text/html; charset=utf-8', '<h1>404 这里什么也没有</h1>'.encode()
    close = ver == 'HTTP/1.0' or h.get('connection', '').lower() == 'close'
    hs = [('Content-Type', ctype), ('Content-Length', str(len(body)))] + extra + ([('Connection', 'close')] if close else [])
    head = f'HTTP/1.1 {code} {REASON[code]}\r\n' + ''.join(f'{k}: {v}\r\n' for k, v in hs) + '\r\n'
    return head.encode() + (b'' if method == 'HEAD' else body), close


def http_server(port=80):
    s = yield ('socket', 'tcp')
    yield ('listen', s, port)
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, http_conn(c))                     # 每个连接一个“服务员”进程


def http_conn(c):
    buf = bytearray()
    while True:
        while b'\r\n\r\n' not in buf:                  # 首部以一个空行结束
            d = yield ('recv', c)
            if not d:
                yield ('close', c)
                return
            buf += d
        i = buf.index(b'\r\n\r\n') + 4
        raw = bytes(buf[:i])
        del buf[:i]
        resp, close = http_respond(raw)
        yield ('send', c, resp)
        if close:
            yield ('close', c)
            return


def get_req(path, close=False, cookie=None):
    h = f'GET {path} HTTP/1.1\r\nHost: www.island.test\r\nUser-Agent: xiaoge-browser/0.1\r\n'
    if cookie:
        h += f'Cookie: {cookie}\r\n'
    if close:
        h += 'Connection: close\r\n'
    return (h + '\r\n').encode()


def read_resp(c, buf):
    """读一个回答：先读到空行，再按 Content-Length 读够内容"""
    while b'\r\n\r\n' not in buf:
        d = yield ('recv', c)
        if not d:
            return None
        buf += d
    i = buf.index(b'\r\n\r\n') + 4
    head = bytes(buf[:i]).decode()
    del buf[:i]
    n = int(re.search(r'Content-Length: (\d+)', head).group(1))
    while len(buf) < n:
        d = yield ('recv', c)
        if not d:
            break
        buf += d
    body = bytes(buf[:n])
    del buf[:n]
    return head, body


def tcp_open(ip, port):
    s = yield ('socket', 'tcp')
    c = yield ('connect', s, (ip, port))
    c.trace = False
    return c


def browser(ip, mode, out):
    """打开首页，再取首页里的三张图。mode：close 每个对象一条新连接；keep 一条持久连接一问一答；pipe 持久连接、一口气把请求都发出去"""
    t0 = yield ('time',)
    conns = 1
    c = yield from tcp_open(ip, 80)
    yield ('send', c, get_req('/', close=(mode == 'close')))
    buf = bytearray()
    head, body = yield from read_resp(c, buf)
    objs = re.findall(r'src="([^"]+)"', body.decode())
    if mode == 'close':
        yield ('close', c)
        for p in objs:
            c = yield from tcp_open(ip, 80)
            conns += 1
            yield ('send', c, get_req(p, close=True))
            yield from read_resp(c, bytearray())
            yield ('close', c)
    elif mode == 'keep':
        for p in objs:
            yield ('send', c, get_req(p))
            yield from read_resp(c, buf)
        yield ('close', c)
    else:
        yield ('send', c, b''.join(get_req(p) for p in objs))
        for p in objs:
            yield from read_resp(c, buf)
        yield ('close', c)
    t1 = yield ('time',)
    out[mode] = (t1 - t0, conns, len(objs) + 1)


def visit(ip, path, out, cookie=None):
    c = yield from tcp_open(ip, 80)
    yield ('send', c, get_req(path, cookie=cookie))
    out.append((yield from read_resp(c, bytearray())))
    yield ('close', c)


def real_http():
    """用真的套接字当服务器，用 Python 自带的 urllib（一个真的 HTTP 客户端）来取"""
    import urllib.request
    import urllib.error
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 0))
    srv.listen()
    port = srv.getsockname()[1]

    def serve():
        for _ in range(2):
            c, _ = srv.accept()
            raw = b''
            while b'\r\n\r\n' not in raw:
                raw += c.recv(4096)
            c.sendall(http_respond(raw)[0])
            c.close()
        srv.close()
    th = threading.Thread(target=serve)
    th.start()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 不走代理，直接连本机
    r = opener.open(f'http://127.0.0.1:{port}/map.txt', timeout=5)
    a = (r.status, r.headers['Content-Type'], r.read().decode().splitlines()[1])
    try:
        opener.open(f'http://127.0.0.1:{port}/nope', timeout=5)
        b = 200
    except urllib.error.HTTPError as e:
        b = e.code
    th.join(5)
    return port, a, b


def demo():
    spec = [('小格', '10.0.0.5'), ('www', '10.0.0.10')]
    ms = town_known(spec, {'www': 9500})               # 小格到服务器单程约 10 毫秒，往返约 20 毫秒
    spawn(ms['www'], http_server())
    got = []
    spawn(ms['小格'], visit('10.0.0.10', '/', got))
    SIM.run()
    print('小格的浏览器发出的请求：')
    print('  ' + get_req('/').decode().replace('\r\n', '\n  ').rstrip())
    head, body = got[0]
    print('服务器的回答：')
    print('  ' + head.replace('\r\n', '\n  ').rstrip())
    print('  ' + body.decode().replace('\n', '\n  ').rstrip())
    print('\n取首页和里面的三张图（往返时间 20 毫秒）：')
    names = {'close': '非持久连接：每个对象新开一条 TCP 连接', 'keep': '持久连接：一条连接，一问一答', 'pipe': '持久连接 + 流水线：请求一口气发出去'}
    for mode in ('close', 'keep', 'pipe'):
        ms = town_known(spec, {'www': 9500})
        spawn(ms['www'], http_server())
        out = {}
        spawn(ms['小格'], browser('10.0.0.10', mode, out))
        SIM.run()
        t, conns, n = out[mode]
        print(f'  {names[mode]}：{n} 个对象，{conns} 条连接，用了 {t / 1000:.1f} 毫秒（约 {t / 20000:.1f} 个往返）')
    ms = town_known(spec, {'www': 9500})
    spawn(ms['www'], http_server())
    got = []

    def visits():
        yield from visit('10.0.0.10', '/', got)
        cookie = re.search(r'Set-Cookie: (\S+)', got[-1][0]).group(1)
        yield from visit('10.0.0.10', '/', got, cookie)
        yield from visit('10.0.0.10', '/old', got)
        yield from visit('10.0.0.10', '/nope', got)
    spawn(ms['小格'], visits())
    SIM.run()
    print('\nCookie：第一次服务器说 “' + re.search(r'Set-Cookie: \S+', got[0][0]).group(0) + '”，第二次浏览器带上它，服务器说 “' + re.search(r'Set-Cookie: \S+', got[1][0]).group(0) + '”')
    print('GET /old → ' + got[2][0].split('\r\n')[0] + '，' + re.search(r'Location: \S+', got[2][0]).group(0))
    print('GET /nope → ' + got[3][0].split('\r\n')[0])
    try:
        port, a, b = real_http()
        print(f'\n用真的套接字在本机 127.0.0.1:{port} 开同一个服务器，Python 的 urllib 来取：/map.txt 得到 {a[0]}、{a[1]}，第二行是 “{a[2]}”；/nope 得到 {b}')
    except OSError as e:
        print('这台机器上不让开套接字：', e)
