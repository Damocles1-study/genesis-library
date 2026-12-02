# 第 24 步新写的代码
# ---------- 第 24 步 · 电子邮件：SMTP 送信，POP3 取信，MIME 装附件 ----------
# 小格（xiaoge@sky.test）给豆子（doudou@island.test）写信：
#   小格的邮件程序 —SMTP→ 小格的邮件服务器 mail.sky.test —（查 MX）—SMTP→ 豆子的邮件服务器 mail.island.test
#   豆子的邮件程序 —POP3→ mail.island.test，把信取回来
import base64
import email

MAILLOG = []


def readline(c, buf):
    while b'\n' not in buf:
        d = yield ('recv', c)
        if not d:
            return None
        buf += d
    i = buf.index(b'\n')
    ln = bytes(buf[:i]).decode().rstrip('\r')
    del buf[:i + 1]
    return ln


def tx(c, who, line):
    MAILLOG.append(f'  {who}：{line}')
    yield ('send', c, (line + '\r\n').encode())


def dot_stuff(lines):
    """信里有一行正好是“.”就会被当成信的结尾，所以凡是以“.”开头的行，前面再加一个“.”"""
    return ['.' + x if x.startswith('.') else x for x in lines]


def dns_q(name, qtype):
    s = yield ('socket', 'udp')
    yield ('sendto', s, dns_msg(9, name, qtype), ('10.0.0.4', 53))
    data, _ = yield ('recvfrom', s)
    return dns_parse(data)


def smtp_send(ip, me, helo, frm, rcpt, msg):
    """SMTP 的客户一方：每说一句，都要等服务器回一个三位数的应答码"""
    c = yield from tcp_open(ip, 25)
    buf = bytearray()
    yield from readline(c, buf)                        # 服务器的应答（服务器那边自己会记下来）
    for line, ok in ((f'HELO {helo[1]}', '250'), (f'MAIL FROM:<{frm}>', '250'), (f'RCPT TO:<{rcpt}>', '250'), ('DATA', '354')):
        yield from tx(c, me, line)
        r = yield from readline(c, buf)
        if not r.startswith(ok):
            return False
    body = dot_stuff(msg.split('\r\n'))
    MAILLOG.append(f'  {me}：（信的内容，{len(body)} 行，最后一行是一个“.”）')
    yield ('send', c, ('\r\n'.join(body) + '\r\n.\r\n').encode())
    yield from readline(c, buf)                        # 服务器的应答（服务器那边自己会记下来）
    yield from tx(c, me, 'QUIT')
    yield from readline(c, buf)                        # 服务器的应答（服务器那边自己会记下来）
    yield ('close', c)
    return True


def smtp_server(host, domain, boxes):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 25)
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, smtp_conn(c, host, domain, boxes))


def smtp_conn(c, host, domain, boxes):
    buf, rcpts, frm = bytearray(), [], None
    yield from tx(c, host, f'220 {host} 准备好了')
    while True:
        ln = yield from readline(c, buf)
        if ln is None:
            return
        up = ln.upper()
        if up.startswith(('HELO', 'EHLO')):
            yield from tx(c, host, f'250 {host} 你好')
        elif up.startswith('MAIL FROM:'):
            frm = ln[10:].strip('<> ')
            yield from tx(c, host, '250 OK')
        elif up.startswith('RCPT TO:'):
            rcpts.append(ln[8:].strip('<> '))
            yield from tx(c, host, '250 OK')
        elif up == 'DATA':
            yield from tx(c, host, '354 请写信，单独一行“.”表示写完')
            lines_ = []
            while True:
                x = yield from readline(c, buf)
                if x == '.':
                    break
                lines_.append(x[1:] if x.startswith('..') else x)          # 去掉发信时多加的那个“.”
            msg = '\r\n'.join(lines_)
            for r in rcpts:
                user, dom = r.split('@')
                if dom == domain:
                    boxes.setdefault(user, []).append(msg)
                else:
                    spawn(c.k.m, relay(host, frm, r, msg))                # 不是我这儿的人：替他转送
            yield from tx(c, host, f'250 收下了，一共 {len(msg.encode())} 字节')
        elif up == 'QUIT':
            yield from tx(c, host, f'221 {host} 再见')
            yield ('close', c)
            return
        else:
            yield from tx(c, host, '500 看不懂')


def relay(host, frm, rcpt, msg):
    dom = rcpt.split('@')[1]
    m = yield from dns_q(dom + '.', MX)
    mx = m['an'][0][3][1]
    a = yield from dns_q(mx, A)
    ip = a['an'][0][3]
    MAILLOG.append(f'{host} 问 DNS：{dom} 的 MX 是 {mx.rstrip(".")}，它的 A 是 {ip}。{host} → {mx.rstrip(".")}：')
    yield from smtp_send(ip, host, (mx.rstrip('.'), host), frm, rcpt, msg)


def pop3_server(host, boxes, passwords):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 110)
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, pop3_conn(c, host, boxes, passwords))


def pop3_conn(c, host, boxes, passwords):
    buf, user, ok = bytearray(), None, False
    yield from tx(c, host, '+OK POP3 准备好了')
    while True:
        ln = yield from readline(c, buf)
        if ln is None:
            return
        cmd, _, arg = ln.partition(' ')
        box = boxes.get(user, []) if ok else []
        if cmd == 'USER':
            user = arg
            yield from tx(c, host, '+OK')
        elif cmd == 'PASS':
            ok = passwords.get(user) == arg
            yield from tx(c, host, f'+OK 你有 {len(boxes.get(user, []))} 封信' if ok else '-ERR 密码不对')
        elif cmd == 'STAT' and ok:
            yield from tx(c, host, f'+OK {len(box)} {sum(len(m.encode()) for m in box)}')
        elif cmd == 'RETR' and ok:
            m = box[int(arg) - 1]
            yield from tx(c, host, f'+OK {len(m.encode())} 字节')
            MAILLOG.append(f'  {host}：（信的内容……最后一行“.”）')
            yield ('send', c, ('\r\n'.join(dot_stuff(m.split('\r\n'))) + '\r\n.\r\n').encode())
        elif cmd == 'DELE' and ok:
            box[int(arg) - 1] = None
            yield from tx(c, host, '+OK 删了')
        elif cmd == 'QUIT':
            if ok:
                boxes[user] = [m for m in box if m is not None]
            yield from tx(c, host, '+OK 再见')
            yield ('close', c)
            return
        else:
            yield from tx(c, host, '-ERR')


def pop3_fetch(ip, me, user, pw, out):
    c = yield from tcp_open(ip, 110)
    buf = bytearray()
    yield from readline(c, buf)
    for line in (f'USER {user}', f'PASS {pw}', 'STAT', 'RETR 1'):
        yield from tx(c, me, line)
        yield from readline(c, buf)
    msg = []
    while True:
        x = yield from readline(c, buf)
        if x == '.':
            break
        msg.append(x[1:] if x.startswith('..') else x)
    out.append('\r\n'.join(msg))
    for line in ('DELE 1', 'QUIT'):
        yield from tx(c, me, line)
        yield from readline(c, buf)
    yield ('close', c)


PNG = b'\x89PNG\r\n\x1a\n' + bytes(range(64))          # 假装是一张 72 字节的小图


def mime_letter(frm, to, subject, text, fname, data):
    """信封（MAIL FROM、RCPT TO）之外，信纸本身也有“首部”；汉字和图片都要先变成 ASCII 字母（base64）"""
    bd = 'island-boundary-42'
    b64 = lambda b: base64.b64encode(b).decode()
    att = base64.encodebytes(data).decode().rstrip('\n').split('\n')     # 每 76 个字母一行
    return '\r\n'.join([f'From: {frm}', f'To: {to}', f'Subject: =?UTF-8?B?{b64(subject.encode())}?=', 'MIME-Version: 1.0',
                        f'Content-Type: multipart/mixed; boundary="{bd}"', '',
                        f'--{bd}', 'Content-Type: text/plain; charset=utf-8', 'Content-Transfer-Encoding: base64', '', b64(text.encode()),
                        f'--{bd}', f'Content-Type: image/png; name="{fname}"', 'Content-Transfer-Encoding: base64',
                        f'Content-Disposition: attachment; filename="{fname}"', ''] + att + [f'--{bd}--'])


def demo():
    MAILLOG.clear()
    ms, cache, stats = dns_town([('小格', '10.0.0.5'), ('豆子', '10.0.0.6'), ('mail.island', '10.0.0.11'), ('mail.sky', '10.0.0.12')],
                                {'mail.island': 4000, 'mail.sky': 1000})
    boxes_i, boxes_s = {}, {}
    spawn(ms['mail.island'], smtp_server('mail.island.test', 'island.test', boxes_i))
    spawn(ms['mail.island'], pop3_server('mail.island.test', boxes_i, {'doudou': 'dou-123'}))
    spawn(ms['mail.sky'], smtp_server('mail.sky.test', 'sky.test', boxes_s))
    letter = mime_letter('xiaoge@sky.test', 'doudou@island.test', '明天一起挖矿', '豆子：\n明天下午三点，方格岛见。我带镐子，你带火把。\n小格', 'duck.png', PNG)

    def send():
        MAILLOG.append('小格的邮件程序 → mail.sky.test（小格自己的邮件服务器）：')
        yield from smtp_send('10.0.0.12', '小格', ('mail.sky.test', 'xiaoge-laptop'), 'xiaoge@sky.test', 'doudou@island.test', letter)
    got = []
    spawn(ms['小格'], send())
    SIM.at(2e6, lambda: (MAILLOG.append('（两秒以后）豆子的邮件程序 → mail.island.test，用 POP3 取信：'), spawn(ms['豆子'], pop3_fetch('10.0.0.11', '豆子', 'doudou', 'dou-123', got))))
    SIM.run()
    print('\n'.join(MAILLOG))
    raw = got[0]
    print(f'\n豆子收到的信一共 {len(raw.encode())} 字节，开头几行：')
    print('  ' + '\n  '.join(raw.split('\r\n')[:5]))
    m = email.message_from_string(raw.replace('\r\n', '\n'))
    subject = str(email.header.make_header(email.header.decode_header(m['Subject'])))
    parts = [p for p in m.walk() if not p.is_multipart()]
    text = parts[0].get_payload(decode=True).decode()
    pic = parts[1].get_payload(decode=True)
    print(f'用 Python 自带的 email 库拆开：主题“{subject}”；正文“{text.splitlines()[1]}”；附件 {parts[1].get_filename()} {len(pic)} 字节，和原图一样吗？{pic == PNG}')
    print(f'  附件变成 base64 以后有 {len(base64.b64encode(PNG))} 个字母：每 3 个字节变 4 个字母，多了三分之一')
    print(f'  POP3 取完信用 DELE 删了它，现在豆子的信箱里还有 {len(boxes_i.get("doudou", []))} 封')
    print('  点号加倍：', dot_stuff(['.隐藏的一行', '.', '普通的一行']))
