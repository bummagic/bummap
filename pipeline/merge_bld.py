# 시도별로 따로 만든 건물 자료(build_bld.py 결과 폴더)를 기존 bld/에 합침 — 시도 경계 타일은 건물을 이어 붙임
# usage: BLDDATE='화면에 보일 기준일 글' python3 pipeline/merge_bld.py bld /tmp/gis/out31 /tmp/gis/out50 …
#   같은 시도를 다시 넣을 때는 SIDO='울산광역시,제주특별자치도'처럼 주소 첫 낱말을 주면 기존 것에서 먼저 빼고 넣음
import sys, os, json, gzip
from collections import defaultdict
B, NEW = sys.argv[1], sys.argv[2:]
drop = tuple(x for x in os.environ.get('SIDO', '').split(',') if x)
I = {d: json.load(open(f'{d}/index.json')) for d in [B] + NEW}
def raw(d, k):
    bk, off, ln, n = I[d]['t'][k]
    with open(f'{d}/{bk}.txt', 'rb') as f: f.seek(off); return f.read(ln), n
src = defaultdict(list)
for d in [B] + NEW:
    for k in I[d]['t']: src[k].append(d)
bund = defaultdict(list)
for k in src:
    x, y = map(int, k.split('_')); bund[(x >> 2, y >> 2)].append(k)
touched = {(int(k.split('_')[0]) >> 2, int(k.split('_')[1]) >> 2) for d in NEW for k in I[d]['t']}
idx, dup, out = {}, 0, {}
for bk, ks in bund.items():
    name = f'{bk[0]}_{bk[1]}'
    if bk not in touched:
        for k in ks: idx[k] = I[B]['t'][k]
        continue
    parts, off = [], 0
    for k in ks:
        if len(src[k]) == 1 and not (drop and src[k][0] == B): gz, n = raw(src[k][0], k)
        else:
            m = None; seen = set()
            for d in src[k]:
                j = json.loads(gzip.decompress(raw(d, k)[0]))
                if m is None: m = {'o': j['o'], 'd': [], 'r': []}
                assert m['o'] == j['o'], k
                for r in j['r']:
                    dn = j['d'][r[4]]
                    if d == B and drop and dn.startswith(drop): continue
                    key = (dn, r[5], str(r[8]))
                    if key in seen: dup += 1; continue
                    seen.add(key)
                    if dn not in m['d']: m['d'].append(dn)
                    r[4] = m['d'].index(dn); m['r'].append(r)
            if not m['r']: continue
            gz, n = gzip.compress(json.dumps(m, ensure_ascii=False, separators=(',', ':')).encode(), 9), len(m['r'])
        parts.append(gz); idx[k] = [name, off, len(gz), n]; off += len(gz)
    out[name] = b''.join(parts)
for name, b in out.items(): open(f'{B}/{name}.txt', 'wb').write(b)
json.dump({'z': 13, 't': idx, 'ref': os.environ.get('BLDDATE') or I[B].get('ref', '')}, open(f'{B}/index.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('타일', len(I[B]['t']), '→', len(idx), '· 건물', sum(v[3] for v in I[B]['t'].values()), '→', sum(v[3] for v in idx.values()), '· 새 자료 합', sum(v[3] for d in NEW for v in I[d]['t'].values()), '· 겹쳐 뺀 것', dup)
