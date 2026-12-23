#!/usr/bin/env python3
"""data/apt.json(전국 단지 실거래 요약, 약 12MB)을 시도별 파일 data/apt/<시도 2자리>.json 으로 나눔.
지도는 지금 보는 화면의 시도를 먼저 받아 그리고, 나머지 시도는 뒤에서 이어 받는다(index.json 의 시도별 범위로 순서 결정).
apt.yml 에서 update_apt.py 다음에 실행. data/apt.json 은 다른 파이프라인(학구도 등)이 읽으므로 그대로 둠."""
import json, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = os.environ.get('KIND', 'apt')   # offi = 오피스텔(data/offi.json → data/offi/)
D = json.load(open(os.path.join(ROOT, 'data', K + '.json'), encoding='utf-8'))
od = os.path.join(ROOT, 'data', K); os.makedirs(od, exist_ok=True)
meta = {k: v for k, v in D.items() if k != 'a'}
G = {}
for a in D['a']:
    if not isinstance(a[1], (int, float)): continue
    G.setdefault(str(a[4])[:2], []).append(a)
for f in glob.glob(os.path.join(od, '*.json')): os.remove(f)
B = {}
for sd, L in G.items():
    with open(os.path.join(od, f'{sd}.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(meta, ensure_ascii=False)[:-1] + ',"a":[\n' + ',\n'.join(json.dumps(a, ensure_ascii=False, separators=(',', ':')) for a in L) + '\n]}\n')
    xs = [a[1] for a in L]; ys = [a[2] for a in L]
    B[sd] = [round(min(xs), 4), round(min(ys), 4), round(max(xs), 4), round(max(ys), 4), len(L)]
json.dump(dict(meta, b=B), open(os.path.join(od, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('시도', len(B), '단지', sum(v[4] for v in B.values()))

# 배정 초등학교(data/apt_esch.json, 전국 2.8MB)도 시도별로 나눔 → data/esch/<시도>.json (같은 형식, 그 시도 단지와 거기 나온 학교만). edu-zone.yml 도 이 스크립트를 부름
EF = os.path.join(ROOT, 'data', 'apt_esch.json')
if K == 'apt' and os.path.exists(EF):
    E = json.load(open(EF, encoding='utf-8')); eo = os.path.join(ROOT, 'data', 'esch'); os.makedirs(eo, exist_ok=True)
    for f in glob.glob(os.path.join(eo, '*.json')): os.remove(f)
    tot = 0
    for sd, L in G.items():
        ix, S, A = {}, [], {}
        def no(i):
            if i not in ix: ix[i] = len(S); S.append(E['s'][i])
            return ix[i]
        for a in L:
            key = f'{a[0]}|{a[5]}'; v = E['a'].get(key)
            if v: A[key] = [[no(i) for i in v[0]], v[1], [no(i) for i in v[2]]] + ([[no(i) for i in v[3]]] if len(v) > 3 else [])
        json.dump({'ref': E.get('ref'), 's': S, 'a': A}, open(os.path.join(eo, sd + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        tot += len(A)
    print('배정 초등학교', tot, '/', len(E['a']))
