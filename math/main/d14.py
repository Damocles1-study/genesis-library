# 第 14 步新写的代码
# ---------- 第 14 步 · 签名的存档 ----------
# 排行榜上的分数存在本地文件里，谁都能改。给存档签个名：只有拿着私钥的人能签，谁都能用公钥验。
# 这里的 RSA 只有 128 位左右，是教学用的玩具；真正的程序用 2048 位以上，并且用标准库 ssl 或现成的密码库。
import hashlib


def sieve(n):
    """埃拉托斯特尼筛：从 2 开始，把每个质数的倍数划掉"""
    is_p = bytearray([1]) * (n + 1)
    is_p[0] = is_p[1] = 0
    for p in range(2, math.isqrt(n) + 1):
        if is_p[p]:
            is_p[p * p::p] = bytearray(len(range(p * p, n + 1, p)))
    return [i for i in range(n + 1) if is_p[i]]


def fermat_test(n, bases=(2, 3, 5, 7)):
    return all(pow(a, n - 1, n) == 1 for a in bases if a % n)


def miller_rabin(n, rng=None, rounds=20):
    """米勒-拉宾：n − 1 = 2ˢ·d，看 a^d、a^(2d)、…… 里有没有“不该出现的 1 的平方根”"""
    if n < 4:
        return n in (2, 3)
    if n % 2 == 0:
        return False
    s, d = 0, n - 1
    while d % 2 == 0:
        s += 1; d //= 2
    rng = rng or random.Random(1)
    for _ in range(rounds):
        a = rng.randrange(2, n - 1)
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def phi(n):
    """欧拉函数：1 到 n 里和 n 互质的数有几个"""
    r, m = n, n
    for p in range(2, math.isqrt(m) + 1):
        if m % p == 0:
            while m % p == 0:
                m //= p
            r -= r // p
    if m > 1:
        r -= r // m
    return r


def gen_prime(bits, rng):
    while True:
        n = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if miller_rabin(n, rng):
            return n


def rsa_keys(bits, seed):
    rng = random.Random(seed)       # 固定种子只是为了每次运行结果一样；真的密钥要用 secrets 模块
    e = 65537
    while True:
        p, q = gen_prime(bits, rng), gen_prime(bits, rng)
        if p != q and math.gcd(e, (p - 1) * (q - 1)) == 1:
            break
    n, phin = p * q, (p - 1) * (q - 1)
    d = modinv(e, phin)
    return (n, e), (n, d), (p, q)


def digest(data, n):
    """把存档的内容压成一个比 n 小的数（散列）"""
    return int.from_bytes(hashlib.sha256(data.encode('utf-8')).digest(), 'big') % n


def sign(data, priv):
    n, d = priv
    return pow(digest(data, n), d, n)


def verify(data, sig, pub):
    n, e = pub
    return pow(sig, e, n) == digest(data, n)


def demo():
    print('第 14 步 · 签名的存档')
    ps = sieve(100000)
    print(f'\n筛法：10 万以内有 {len(ps)} 个质数（n / ln n 估计 {100000 / math.log(100000):.0f} 个），最大的是 {ps[-1]}')
    print(f'  前 15 个：{ps[:15]}')
    print(f'\n费马小定理：a^(p−1) ≡ 1 (mod p)。2^(101−1) mod 101 = {pow(2, 100, 101)}')
    print(f'  561 = 3 × 11 × 17 不是质数，可它骗过了费马测试（底数 2、5、7）：{fermat_test(561, (2, 5, 7))}')
    print(f'  米勒-拉宾识破了它：{miller_rabin(561)}；10⁹ + 7 是质数吗？{miller_rabin(10 ** 9 + 7)}')
    print(f'  欧拉函数：φ(12) = {phi(12)}，φ(101) = {phi(101)}；欧拉定理 7^φ(12) mod 12 = {pow(7, phi(12), 12)}')
    pub, priv, (p, q) = rsa_keys(64, 2026)
    print(f'\n生成 RSA 钥匙（每个质数 64 位）：')
    print(f'  p = {p}\n  q = {q}\n  n = p × q = {pub[0]}（{pub[0].bit_length()} 位）\n  公钥 e = {pub[1]}，私钥 d = {priv[1]}')
    m = int.from_bytes('团团'.encode('utf-8'), 'big')
    c = pow(m, pub[1], pub[0])
    back = pow(c, priv[1], priv[0])
    print(f'  加密“团团”：明文的数 {m} → 密文 {c} → 解密 {back.to_bytes((back.bit_length() + 7) // 8, "big").decode("utf-8")}')
    save = '玩家=小格；木头=12；石头=5；最快通关=93 秒'
    sig = sign(save, priv)
    print(f'\n存档：{save}\n  签名：{sig}')
    print(f'  用公钥验：{verify(save, sig, pub)}')
    cheat = save.replace('93', '9')
    print(f'  有人把通关时间改成 9 秒：{verify(cheat, sig, pub)}（签名对不上，改过的存档被发现了）')
