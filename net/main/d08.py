# 第 8 步新写的代码
# ---------- 第 8 步 · IP 分组：能跨过好几个局域网的信封 ----------
# MAC 地址只在一个局域网里管用。IP 地址分成“哪个网”和“网里第几台”，路由器只看前一半就知道往哪儿送。
# IPv4 首部 20 字节：版本和首部长度、服务类型、总长度、标识、标志和片偏移、TTL、协议、首部校验和、源地址、目的地址。
IP_HDR = 20


def ip_aton(s):
    return bytes(int(x) for x in s.split('.'))


def ip_ntoa(b):
    return '.'.join(str(x) for x in b)


def ip_int(s):
    return int.from_bytes(ip_aton(s), 'big')


def ip_str(n):
    return ip_ntoa(n.to_bytes(4, 'big'))


def ip_packet(src, dst, proto, payload, ttl=64, ident=0, df=0, mf=0, offset=0):
    total = IP_HDR + len(payload)
    h = (bytes([0x45, 0]) + total.to_bytes(2, 'big') + ident.to_bytes(2, 'big')
         + ((df << 14) | (mf << 13) | offset).to_bytes(2, 'big') + bytes([ttl, proto]) + b'\0\0'
         + ip_aton(src) + ip_aton(dst))
    h = h[:10] + checksum16(h).to_bytes(2, 'big') + h[12:]          # 第 4 步的互联网校验和
    return h + payload


def ip_parse(pkt):
    total = int.from_bytes(pkt[2:4], 'big')
    fo = int.from_bytes(pkt[6:8], 'big')
    return {'ver': pkt[0] >> 4, 'ihl': pkt[0] & 15, 'total': total, 'ident': int.from_bytes(pkt[4:6], 'big'),
            'df': (fo >> 14) & 1, 'mf': (fo >> 13) & 1, 'offset': fo & 0x1FFF, 'ttl': pkt[8], 'proto': pkt[9],
            'src': ip_ntoa(pkt[12:16]), 'dst': ip_ntoa(pkt[16:20]), 'ok': checksum16(pkt[:20]) == 0,
            'data': pkt[20:total]}


def set_ttl(pkt, ttl):
    """路由器每转一次，TTL 减 1；首部变了，校验和要重算"""
    h = bytearray(pkt[:20])
    h[8] = ttl
    h[10:12] = b'\0\0'
    h[10:12] = checksum16(bytes(h)).to_bytes(2, 'big')
    return bytes(h) + pkt[20:]


def fragment(pkt, mtu):
    """包比下一段线的 MTU 大，就切成几片；每片的数据长度（最后一片除外）必须是 8 的倍数"""
    if len(pkt) <= mtu:
        return [pkt]
    p = ip_parse(pkt)
    if p['df']:
        return None                                 # 不许分片：只能扔掉（第 10 步会回一个 ICMP）
    room = (mtu - IP_HDR) // 8 * 8
    out = []
    for i in range(0, len(p['data']), room):
        chunk = p['data'][i:i + room]
        mf = 1 if i + room < len(p['data']) else p['mf']
        out.append(ip_packet(p['src'], p['dst'], p['proto'], chunk, p['ttl'], p['ident'], 0, mf, p['offset'] + i // 8))
    return out


def reassemble(frags):
    """目的主机按标识收齐所有片，按片偏移排好，拼回去"""
    ps = sorted((ip_parse(f) for f in frags), key=lambda p: p['offset'])
    data, at = b'', 0
    for p in ps:
        if p['offset'] * 8 != at:
            return None                             # 中间缺了一片
        data += p['data']
        at += len(p['data'])
    if ps[-1]['mf']:
        return None                                 # 最后一片还没到
    return data


def demo():
    pkt = ip_packet('10.0.1.10', '10.0.2.20', 253, '你好，丙'.encode(), ident=7)
    p = ip_parse(pkt)
    print('一个 IP 分组的首部（20 字节）：', pkt[:20].hex(' '))
    print(f"  版本 {p['ver']}  首部长 {p['ihl']}×4={p['ihl'] * 4} 字节  总长 {p['total']}  标识 {p['ident']}  TTL {p['ttl']}"
          f"  协议 {p['proto']}  {p['src']} → {p['dst']}  校验和对吗？{p['ok']}")
    big = ip_packet('10.0.1.10', '10.0.2.20', 17, bytes(3980), ident=42)
    frags = fragment(big, 1500)
    print(f'一个总长 {len(big)} 字节的分组，要过 MTU 1500 的线，切成 {len(frags)} 片：')
    for f in frags:
        q = ip_parse(f)
        print(f"  总长 {q['total']:4}  数据 {len(q['data']):4}  片偏移 {q['offset']:3}（= {q['offset'] * 8} 字节）  MF {q['mf']}")
    print('  拼回去和原来一样吗？', reassemble(frags) == bytes(3980), '  少一片还能拼吗？', reassemble(frags[:2]) is not None)
    print('  再过一段 MTU 576 的线：第一片又切成', len(fragment(frags[0], 576)), '片（片偏移接着原来的往下数）')
