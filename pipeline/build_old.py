#!/usr/bin/env python3
"""노후도 — 국토부 GIS건물통합정보(bld 타일)의 사용승인 연도로
1) data/old.json: 약 250m 칸마다 건물 수와 30년 넘은 건물 수(지금 / 5년 뒤 / 10년 뒤)
2) data/jeongbi.json 의 서울 정비구역마다 같은 통계(o)와 용도 구성(u), 구역 안 지번 목록 pipeline/jb_parcels.json(실거래 붙이기용)
기준 연도 OLDREF(기본 올해): 30년 = 사용승인 연도 ≤ 기준-30.
"""
import json, gzip, os, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = int(os.environ.get('OLDREF', datetime.date.today().year))
def iter_bld():
    I = json.load(open(os.path.join(ROOT, 'bld', 'index.json'))); cache = {}
    for k, (bk, off, ln, n) in I['t'].items():
        if bk not in cache:
            cache.clear(); cache[bk] = open(os.path.join(ROOT, 'bld', bk + '.txt'), 'rb').read()
        t = json.loads(gzip.decompress(cache[bk][off:off + ln])); ox, oy = t['o']; D = t['d']
        for r in t['r']:
            fl = r[8]; x = y = sx = sy = m = 0
            for i in range(0, len(fl), 2):
                x += fl[i]; y += fl[i + 1]; sx += x; sy += y; m += 1
            if m: yield ox + sx / m / 1e5, oy + sy / m / 1e5, r[0], r[3], D[r[4]], r[5]
CX, CY = 0.0028, 0.00225   # 약 250m 칸
def inside(x, y, ring):
    o = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: o = not o
    return o
JB = json.load(open(os.path.join(ROOT, 'data', 'jeongbi.json')))
Z = JB['z']; ZB = []
for i, z in enumerate(Z):
    xs = [p[0] for r in z['c'] for p in r]; ys = [p[1] for r in z['c'] for p in r]
    ZB.append((min(xs), min(ys), max(xs), max(ys)))
zg = {}
for i, (a, b, c, d) in enumerate(ZB):
    for gx in range(int(a / .01), int(c / .01) + 1):
        for gy in range(int(b / .01), int(d / .01) + 1): zg.setdefault((gx, gy), []).append(i)
G = {}; ZS = {}; ZP = {}
y30, y25, y20 = REF - 30, REF - 25, REF - 20
for x, y, cat, yr, dong, jb in iter_bld():
    k = (int(x / CX), int(y / CY)); g = G.setdefault(k, [0, 0, 0, 0])
    if yr > 0:
        g[0] += 1; g[1] += yr <= y30; g[2] += yr <= y25; g[3] += yr <= y20
    for i in zg.get((int(x / .01), int(y / .01)), ()):
        a, b, c, d = ZB[i]
        if not (a <= x <= c and b <= y <= d): continue
        if not any(inside(x, y, r) for r in Z[i]['c'][:1]): continue
        s = ZS.setdefault(i, [0, 0, 0, 0, {}])
        if yr > 0:
            s[0] += 1; s[1] += yr <= y30; s[2] += yr <= y25; s[3] += yr <= y20
        s[4][cat] = s[4].get(cat, 0) + 1
        if jb: ZP.setdefault(i, set()).add(dong.split()[-1] + '|' + jb)
cells = [[k[0], k[1], *v] for k, v in G.items() if v[0] >= 5]
json.dump({'ref': REF, 'cx': CX, 'cy': CY, 'c': cells}, open(os.path.join(ROOT, 'data', 'old.json'), 'w'), separators=(',', ':'))
for i, s in ZS.items():
    Z[i]['o'] = s[:4]; Z[i]['u'] = s[4]
JB['oref'] = REF
json.dump(JB, open(os.path.join(ROOT, 'data', 'jeongbi.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({str(i): sorted(v) for i, v in ZP.items()}, open(os.path.join(ROOT, 'pipeline', 'jb_parcels.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('cells', len(cells), 'zones with stats', len(ZS), 'parcels', sum(len(v) for v in ZP.values()), 'bytes', os.path.getsize(os.path.join(ROOT, 'data', 'old.json')))
