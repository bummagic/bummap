#!/usr/bin/env python3
"""정비구역(data/jeongbi.json)에 재건축/재개발 구분(rk)을 붙인다.

- 사업유형 코드로 정해지는 것: 재건축 = 재건축(단독·공동)·소규모재건축, 재개발 = 재개발(도시정비형·주택정비형)·재정비촉진·소규모재개발·주거환경개선
- 신속통합기획(BZ101)은 유형이 따로 없어 추정(e=1): 이름에 재개발/재건축이 있으면 그대로, 단지·아파트·○차·브랜드 등이면 재건축,
  구역·번지·일대·지번이면 재개발, 그 밖에는 구역 안에 2000년 이전 준공 아파트 단지(실거래 자료)가 있으면 재건축, 없으면 재개발.
build_jeongbi.py 다음에 실행(정기 업데이트 때 함께).
"""
import json, re
K_T = {'BZ104', 'BZ105', 'BZ204'}
R_T = {'BZ102', 'BZ103', 'BZ401', 'BZ402', 'BZ403', 'BZ404', 'BZ107', 'BZ108', 'BZ205'}
KN = re.compile(r'단지|아파트|APT|맨[션숀]|\d+차|빌라|연립|현대|한양|우성|삼익|미성|경남|대우|롯데|극동|쌍용|신동아|럭키|라이프|코오롱|진주|은마|선경|한신|시영|주공|삼호|대림|동아|삼성|미도|청구|한보|금호|두산|벽산|풍림|신안|건영|훼미리|타운|하이츠|가람|청솔|세림|목화|시범|대교')
def inside(pt, poly):
    x, y = pt; o = False
    for ring in poly[:1]:
        for i in range(len(ring)):
            (x1, y1), (x2, y2) = ring[i], ring[i - 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: o = not o
    return o
apts = []
for ln in open('data/apt.json', encoding='utf-8'):
    ln = ln.strip().rstrip(',')
    if ln.startswith('["'):
        try:
            a = json.loads(ln)
            if isinstance(a[1], (int, float)) and a[3] and a[3] <= 2000: apts.append((a[1], a[2]))
        except Exception: pass
D = json.load(open('data/jeongbi.json'))
n = {'k': 0, 'r': 0, 'ek': 0, 'er': 0}
for z in D['z']:
    z.pop('rk', None); z.pop('e', None)
    if z['t'] in K_T: z['rk'] = 'k'
    elif z['t'] in R_T: z['rk'] = 'r'
    elif z['t'] == 'BZ101':
        poly = z['c']; xs = [p[0] for p in poly[0]]; ys = [p[1] for p in poly[0]]
        hit = any(min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys) and inside((x, y), poly) for x, y in apts)
        nm = z['n']
        if '재개발' in nm: rk = 'r'
        elif '재건축' in nm or re.search(r'단지|아파트|APT|\d+차', nm): rk = 'k'
        elif re.search(r'구역|지구|번지|일대|일원|\d+-\d+|동\s*\d', nm): rk = 'r'
        elif KN.search(nm): rk = 'k'
        else: rk = 'k' if hit else 'r'
        z['rk'] = rk; z['e'] = 1
    else: continue
    n[('e' if z.get('e') else '') + z['rk']] += 1
json.dump(D, open('data/jeongbi.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('apts<=2000', len(apts), n)
