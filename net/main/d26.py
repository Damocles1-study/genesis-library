# 第 26 步新写的代码
# ---------- 第 26 步 · 安全：加密、校验、证书，和一个小小的 TLS ----------
# 这一步的密码学是“玩具”：数字太小、写法太简单，只用来看懂道理，千万别拿去保护真东西。
# 真的程序用 Python 的 ssl 模块（底下是 OpenSSL）。为了每次输出一样，随机数用了固定的种子；
# 真的程序必须用 secrets 模块产生随机数。
import hashlib
import hmac
from math import gcd

CRYPTO_RNG = random.Random(26)
P_DH, G_DH = 2 ** 127 - 1, 3          # 迪菲—赫尔曼用的大质数和底数（真的要 2048 位以上，或者用椭圆曲线）
WIRE = []                              # 路上偷看的人看到的东西
TAMPER = {'on': False}


def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def keystream(key, nonce, n):
    """用散列函数一块一块“吐”出一长串看起来随机的字节，和明文异或就是密文（计数器模式的思路）"""
    out, i = b'', 0
    while len(out) < n:
        out += hashlib.sha256(key + nonce + i.to_bytes(4, 'big')).digest()
        i += 1
    return out[:n]


def is_prime(n):
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d, r = d // 2, r + 1
    for a in small:                     # 米勒—拉宾检验：对 64 位的数，用这 12 个底数就够了
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def prime(bits):
    while True:
        n = CRYPTO_RNG.getrandbits(bits) | 1 << (bits - 1) | 1
        if is_prime(n):
            return n


def rsa_keys(bits=64):
    """RSA：公钥 (n, e) 给大家，私钥 (n, d) 自己藏好。n 只有 128 位：玩具"""
    while True:
        p, q = prime(bits), prime(bits)
        phi = (p - 1) * (q - 1)
        if p != q and gcd(65537, phi) == 1:
            n = p * q
            return (n, 65537), (n, pow(65537, -1, phi))


def h_int(data, n):
    return int.from_bytes(hashlib.sha256(data).digest(), 'big') % n


def sign(priv, data):
    n, d = priv
    return pow(h_int(data, n), d, n)            # 用私钥“签”：只有有私钥的人算得出来


def verify(pub, data, sig):
    n, e = pub
    return pow(sig, e, n) == h_int(data, n)     # 用公钥“验”：谁都能验


CA_PUB, CA_PRIV = rsa_keys()                   # 认证机构：大家的电脑里都预先装着它的公钥


def make_cert(name, pub, ca_priv):
    body = f'{name}|{pub[0]}|{pub[1]}'.encode()
    return body + b'|' + str(sign(ca_priv, body)).encode()


def check_cert(cert, name):
    body, _, sig = cert.rpartition(b'|')
    nm, n, e = body.decode().split('|')
    if not verify(CA_PUB, body, int(sig)):
        return None, '证书上的签名对不上：不是装在我电脑里的那个认证机构签的'
    if nm != name:
        return None, f'证书是发给 {nm} 的，不是 {name}'
    return (int(n), int(e)), '证书没问题'


def send_frame(c, who, kind, data):
    out = data
    if TAMPER['on'] and kind == '密文':
        out = data[:3] + bytes([data[3] ^ 1]) + data[4:]      # 路上有人偷偷改了一位
        TAMPER['on'] = False
    WIRE.append((who, kind, out))
    yield ('send', c, len(out).to_bytes(2, 'big') + out)       # 第 21 章的长度前缀分帧


def recv_frame(c, buf):
    while len(buf) < 2 or len(buf) < 2 + int.from_bytes(buf[:2], 'big'):
        d = yield ('recv', c)
        if not d:
            return None
        buf += d
    n = int.from_bytes(buf[:2], 'big')
    f = bytes(buf[2:2 + n])
    del buf[:2 + n]
    return f


def derive(shared, cr, sr):
    base = hashlib.sha256(shared.to_bytes(16, 'big') + cr + sr).digest()
    return {k: hashlib.sha256(base + k.encode()).digest() for k in ('c-enc', 'c-mac', 's-enc', 's-mac')}


def seal(keys, side, seq, data):
    nonce = seq.to_bytes(8, 'big')
    ct = xor(data, keystream(keys[side + '-enc'], nonce, len(data)))
    return ct + hmac.new(keys[side + '-mac'], nonce + ct, hashlib.sha256).digest()[:16]   # 后面附 16 字节校验码


def unseal(keys, side, seq, rec):
    nonce, ct, tag = seq.to_bytes(8, 'big'), rec[:-16], rec[-16:]
    if not hmac.compare_digest(tag, hmac.new(keys[side + '-mac'], nonce + ct, hashlib.sha256).digest()[:16]):
        return None
    return xor(ct, keystream(keys[side + '-enc'], nonce, len(ct)))


def tls_server(cert, priv, log):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 443)
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, tls_conn(c, cert, priv, log))


def tls_conn(c, cert, priv, log):
    buf = bytearray()
    hello = yield from recv_frame(c, buf)
    _, a_pub, cr = hello.split(b'\n')
    b = CRYPTO_RNG.randrange(2, P_DH - 2)
    sr = CRYPTO_RNG.getrandbits(128).to_bytes(16, 'big')
    part = hello + b'\n' + str(pow(G_DH, b, P_DH)).encode() + b'\n' + sr.hex().encode()
    yield from send_frame(c, '服务器', '握手', b'SERVER\n' + str(pow(G_DH, b, P_DH)).encode() + b'\n' + sr.hex().encode() + b'\n' + cert + b'\n' + str(sign(priv, part)).encode())
    keys = derive(pow(int(a_pub), b, P_DH), bytes.fromhex(cr.decode()), sr)
    rec = yield from recv_frame(c, buf)
    if rec is None:
        yield ('close', c)
        return
    req = unseal(keys, 'c', 0, rec)
    if req is None:
        log.append('服务器：校验码对不上，这条记录在路上被改过！断开连接')
        yield ('close', c)
        return
    resp, _ = http_respond(req)
    yield from send_frame(c, '服务器', '密文', seal(keys, 's', 0, resp))
    yield ('close', c)


def tls_client(ip, name, log, out):
    c = yield from tcp_open(ip, 443)
    buf = bytearray()
    a = CRYPTO_RNG.randrange(2, P_DH - 2)
    cr = CRYPTO_RNG.getrandbits(128).to_bytes(16, 'big')
    hello = b'HELLO\n' + str(pow(G_DH, a, P_DH)).encode() + b'\n' + cr.hex().encode()
    yield from send_frame(c, '小格', '握手', hello)
    m = yield from recv_frame(c, buf)
    _, b_pub, sr, cert, sig = m.split(b'\n')
    pub, why = check_cert(cert, name)
    log.append('小格查证书：' + why)
    if not pub:
        yield ('close', c)
        return
    part = hello + b'\n' + b_pub + b'\n' + sr
    if not verify(pub, part, int(sig)):
        log.append('小格：证书是真的，可是对方签不出这次握手——它没有这张证书的私钥，是冒充的！')
        yield ('close', c)
        return
    log.append('小格：对方用证书里的公钥签了这次握手，确实是 ' + name)
    keys = derive(pow(int(b_pub), a, P_DH), cr, bytes.fromhex(sr.decode()))
    yield from send_frame(c, '小格', '密文', seal(keys, 'c', 0, get_req('/')))
    rec = yield from recv_frame(c, buf)
    if rec:
        out.append(unseal(keys, 's', 0, rec))
    yield ('close', c)


def tls_run(target, name='www.island.test', tamper=False):
    ms = town_known([('小格', '10.0.0.5'), ('www', '10.0.0.10'), ('坏人', '10.0.0.66')], {'www': 9500})
    pub, priv = SERVER_KEYS
    log, out = [], []
    spawn(ms['www'], tls_server(make_cert('www.island.test', pub, CA_PRIV), priv, log))
    BAD['setup'](ms['坏人'])
    WIRE.clear()
    TAMPER['on'] = tamper
    spawn(ms['小格'], tls_client(target, name, log, out))
    SIM.run()
    return log, out


SERVER_KEYS = rsa_keys()
BAD = {}


def demo():
    letter = '明天下午三点，方格岛见。'.encode()
    print('散列（SHA-256）是信的“指纹”：')
    print('  “' + letter.decode() + '” → ' + hashlib.sha256(letter).hexdigest()[:32] + '…')
    print('  “' + letter.decode().replace('三', '四') + '” → ' + hashlib.sha256(letter.decode().replace('三', '四').encode()).hexdigest()[:32] + '…（只改一个字，指纹全变了）')
    a, b = CRYPTO_RNG.randrange(2, P_DH - 2), CRYPTO_RNG.randrange(2, P_DH - 2)
    A_, B_ = pow(G_DH, a, P_DH), pow(G_DH, b, P_DH)
    print('迪菲—赫尔曼：小格只把 A 发出去，服务器只把 B 发出去，两人却算出同一个秘密：')
    print(f'  A = {A_}\n  B = {B_}\n  小格算 B^a = {pow(B_, a, P_DH)}\n  服务器算 A^b = {pow(A_, b, P_DH)}')
    BAD['setup'] = lambda m: None
    log, out = tls_run('10.0.0.10')
    print('\n小格连 www.island.test 的 443 号端口（玩具 TLS）：')
    print('\n'.join('  ' + x for x in log))
    print('  小格解开回答，第一行：' + out[0].decode().split('\r\n')[0])
    print('  路上偷看的人看到的：')
    for who, kind, data in WIRE:
        print(f'    {who} 发出 {kind} {len(data)} 字节：' + (data[:40].decode(errors="replace").replace("\n", " / ") + '…' if kind == '握手' else data[:24].hex(' ') + ' …'))
    print('  线上有没有出现明文的 “GET”？', any(b'GET' in d for _, _, d in WIRE))
    log, out = tls_run('10.0.0.10', tamper=True)
    print('\n路上有人把小格的密文改了一位：')
    print('\n'.join('  ' + x for x in log[1:]))
    fake_pub, fake_priv = rsa_keys()
    my_ca_pub, my_ca_priv = rsa_keys()
    cases = [('坏人自己当认证机构，给自己签了一张 www.island.test 的证书', make_cert('www.island.test', fake_pub, my_ca_priv), fake_priv),
             ('坏人有一张真的证书，可那是发给 evil.test 的', make_cert('evil.test', fake_pub, CA_PRIV), fake_priv),
             ('坏人抄来了 www.island.test 的真证书，可是没有它的私钥', make_cert('www.island.test', SERVER_KEYS[0], CA_PRIV), fake_priv)]
    print('\nDNS 被人骗了，小格以为 10.0.0.66 就是 www.island.test（中间人）：')
    for title, cert, priv in cases:
        BAD['setup'] = lambda m, cert=cert, priv=priv: spawn(m, tls_server(cert, priv, []))
        log, out = tls_run('10.0.0.66')
        print(f'  {title}：{log[-1]}')
