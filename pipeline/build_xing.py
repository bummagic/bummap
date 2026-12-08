# 교차점(환승) 데이터 → data/xing.json
# usage: python3 build_xing.py data/rail.json data/stations.json data/future.json data/xing.json
#  ① 환승역(현재) ② 환승역 예정(신규 환승 / 노선 추가) ③ 도보 환승(다른 노선 역 200~600m, 공사·계획 노선 포함)
#  ④ 선만 교차(공사·계획 노선이 다른 노선과 엇갈리지만 400m 안에 두 노선을 함께 타는 역이 없음)
# 노선은 '계열'로 묶어 센다(GTX-A 본선·연장 = GTX-A, KTX 노선들 = KTX, 7호선 연장 = 7호선 ...). 일반철도(k=rail)는 환승 수에서 뺀다.
import json, math, sys, re, collections
from datetime import date
RAIL, ST, FU, OUT = sys.argv[1:5]
rail = json.load(open(RAIL, encoding='utf8'))
sts = json.load(open(ST, encoding='utf8'))
fu = json.load(open(FU, encoding='utf8'))['s']

def fam(n):
    n = n.strip()
    if not n: return ''
    if n.startswith('KTX'): return 'KTX'
    m = re.match(r'GTX-[A-Z]', n)
    if m: return m.group(0)
    if n.startswith('신분당선'): return '신분당선'
    m = re.search(r'(\d)호선', n)
    if m and re.match(r'(서울 지하철|수도권 전철|\d호선)', n): return m.group(1) + '호선'
    if n.startswith('부산 2호선'): return '부산 도시철도 2호선'
    return n
K = {x['n']: x['k'] for x in rail}
RS = {x['n']: x['s'] for x in rail}
KIND = {}
for x in rail: KIND.setdefault(fam(x['n']), x['k'])
APPROX = {fam(x['n']) for x in rail if x['ap']}
# 계열별 상태: 운행 중인 구간이 있으면 open(연장 구간 역은 아래에서 역 단위로 따로 봄)
def dist(a, b):  # (lon,lat) m
    return math.hypot((a[0]-b[0])*88.6e3*math.cos(math.radians((a[1]+b[1])/2))/math.cos(math.radians(37)), (a[1]-b[1])*111e3)
def norm(nm): return re.sub(r'\(.*?\)|역$', '', nm).strip()

# 점 모으기: [이름, lon, lat, {계열: (상태, 연도, 출처)}]
P = []
for s in sts:
    L = {}
    for i in s[4]:
        r = rail[i]
        if r['k'] == 'rail': continue
        f = fam(r['n'])
        st = r['s']
        if f not in L or st == 'open': L[f] = (st, 0, 'krm')
    if L: P.append([norm(s[0]), s[1], s[2], L])
for x in fu:
    nm, lat, lon, ri, sc, src, lns, ex, yr = x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8]
    names = [l for l in (lns.split(',') if lns else []) if l.strip()] or ([rail[ri]['n']] if ri >= 0 else [])
    L = {}
    note = x[10] if len(x) > 10 else ''
    for n in names:
        n = n.strip(); f = fam(n)
        if not f or K.get(n) == 'rail' or KIND.get(f) == 'rail': continue
        # 노선별 상태: rail.json의 그 노선 상태(연장 구간처럼 본선이 운행 중이면 역의 공사·계획 표시)
        rs = RS.get(n)
        st = rs if rs in ('construction', 'planned') else ('construction' if sc == 'c' else 'planned')
        # 노선별 개통 연도: 근거 문구 'GTX-C: 2031년 목표 / GTX-E: …2035년 목표'에서 그 노선 몫을 읽음
        y = 0
        for seg in note.split(' / '):
            if seg.startswith(n) or seg.startswith(f):
                m = re.search(r'(20\d\d)년', seg); y = int(m.group(1)) if m else 0; break
        else:
            y = yr if len(names) == 1 else 0
        L[f] = (st, y, src)
    if L: P.append([norm(nm) if nm else '', lon, lat, L])

# 같은 역 묶기: 이름 같고 700m 안, 또는 이름 달라도 120m 안
par = list(range(len(P)))
def fd(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
grid = collections.defaultdict(list)
for i, p in enumerate(P): grid[(int(p[1]*100), int(p[2]*100))].append(i)
for i, p in enumerate(P):
    gx, gy = int(p[1]*100), int(p[2]*100)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for j in grid[(gx+dx, gy+dy)]:
                if j <= i: continue
                q = P[j]; d = dist((p[1], p[2]), (q[1], q[2]))
                if d <= 120 or (p[0] and p[0] == q[0] and d <= 700): par[fd(i)] = fd(j)
CL = collections.defaultdict(list)
for i in range(len(P)): CL[fd(i)].append(i)

def merge(ix):
    L = {}; names = collections.Counter(); lon = lat = 0
    for i in ix:
        p = P[i]; names[p[0]] += 1; lon += p[1]; lat += p[2]
        for f, v in p[3].items():
            o = L.get(f)
            if o is None or o[0] != 'open' and (v[0] == 'open' or (v[1] and (not o[1] or v[1] < o[1]))): L[f] = v
    nm = max((n for n in names if n), key=lambda n: names[n], default='(이름 미정)')
    return nm, lon/len(ix), lat/len(ix), L
NODES = [merge(ix) for ix in CL.values()]

def conf(L):
    fut = [(f, v) for f, v in L.items() if v[0] != 'open']
    if not fut: return 'A'
    if any(v[0] == 'planned' or f in APPROX for f, v in fut): return 'C'
    return 'B'
out_n = []; idx_of = {}
for nm, lon, lat, L in NODES:
    op = sorted(f for f, v in L.items() if v[0] == 'open')
    fu_ = sorted([[f, v[0][0], v[1]] for f, v in L.items() if v[0] != 'open'], key=lambda a: (a[2] or 9999, a[0]))
    if len(op) + len(fu_) < 2: continue
    t = 1 if not fu_ else (2 if len(op) <= 1 else 3)  # 1 현재 환승, 2 신규 환승(예정), 3 노선 추가(예정)
    yr = min([a[2] for a in fu_ if a[2]], default=0)
    idx_of[(round(lon, 5), round(lat, 5))] = len(out_n)
    out_n.append([nm, round(lon, 5), round(lat, 5), t, op, fu_, conf(L), yr])
print('환승역 현재', sum(1 for n in out_n if n[3] == 1), '신규 환승 예정', sum(1 for n in out_n if n[3] == 2), '노선 추가 예정', sum(1 for n in out_n if n[3] == 3))

# ③ 도보 환승: 서로 다른 역(묶음) 200~600m, 노선 계열이 겹치지 않고 공사·계획 노선이 하나 이상
ALL = [(nm, lon, lat, L) for nm, lon, lat, L in NODES]
g2 = collections.defaultdict(list)
for i, a in enumerate(ALL): g2[(int(a[1]*150), int(a[2]*150))].append(i)
walk = []
for i, a in enumerate(ALL):
    gx, gy = int(a[1]*150), int(a[2]*150)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for j in g2[(gx+dx, gy+dy)]:
                if j <= i: continue
                b = ALL[j]
                if set(a[3]) & set(b[3]): continue
                d = dist((a[1], a[2]), (b[1], b[2]))
                if not 200 <= d <= 600: continue
                fut = [f for f, v in list(a[3].items())+list(b[3].items()) if v[0] != 'open']
                if not fut: continue
                c = 'C' if 'C' in (conf(a[3]), conf(b[3])) else 'B'
                yr = min([v[1] for v in list(a[3].values())+list(b[3].values()) if v[0] != 'open' and v[1]], default=0)
                walk.append([a[0], round(a[1], 5), round(a[2], 5), sorted(a[3]), b[0], round(b[1], 5), round(b[2], 5), sorted(b[3]), round(d), c, yr])
print('도보 환승 예정', len(walk))

# ④ 선만 교차
from shapely.geometry import MultiLineString, Point
def P2(c): return (c[0]*88.6e3, c[1]*111e3)
FG = collections.defaultdict(list); FS = {}
for x in rail:
    if x['k'] == 'rail': continue
    f = fam(x['n']); FG[f] += [[P2(c) for c in l] for l in x['l'] if len(l) > 1]
    FS[f] = 'open' if x['s'] == 'open' or FS.get(f) == 'open' else (FS.get(f) if FS.get(f) == 'construction' else x['s'])
G = {f: MultiLineString(ls) for f, ls in FG.items()}
famnodes = collections.defaultdict(list)
for nm, lon, lat, L in NODES:
    for f in L: famnodes[f].append((nm, lon, lat))
fl = sorted(G)
xs = []
for a in range(len(fl)):
    for b in range(a+1, len(fl)):
        fa, fb = fl[a], fl[b]
        if FS[fa] == 'open' and FS[fb] == 'open': continue
        if not G[fa].envelope.intersects(G[fb].envelope): continue
        it = G[fa].intersection(G[fb])
        if it.is_empty: continue
        pts = [g for g in getattr(it, 'geoms', [it]) if g.geom_type == 'Point']
        if any(g.geom_type != 'Point' for g in getattr(it, 'geoms', [it])): continue  # 같은 길을 겹쳐 달림
        cl = []
        for p in pts:
            for c in cl:
                if p.distance(c[0]) < 1500: c.append(p); break
            else: cl.append([p])
        if len(cl) > 4: continue  # 나란히 달리며 여러 번 엇갈림 → 교차점 의미 없음
        for c in cl:
            x0 = sum(p.x for p in c)/len(c); y0 = sum(p.y for p in c)/len(c); ll = (x0/88.6e3, y0/111e3)
            both = [n for n in NODES if fa in n[3] and fb in n[3] and dist(ll, (n[1], n[2])) < 1500]
            if both: continue  # 두 노선을 함께 타는 역이 있음 → ①②
            # 한 노선의 역이 교차점 500m 안에 있고 다른 노선 선이 그 역 150m 안을 지나면 → 다른 노선의 역이 자료에서 빠졌을 가능성(확인 필요)
            chk = None
            for n in NODES:
                if dist(ll, (n[1], n[2])) > 500: continue
                for f1, f2 in ((fa, fb), (fb, fa)):
                    if f1 in n[3] and f2 not in n[3] and G[f2].distance(Point(P2((n[1], n[2])))) < 150: chk = n[0]
            if chk is None and min(dist(ll, (n[1], n[2])) for n in NODES) > 1500 and FS[fa] == 'open' and FS[fb] == 'open': continue
            na = min(famnodes[fa], key=lambda n: dist(ll, (n[1], n[2])), default=None)
            nb = min(famnodes[fb], key=lambda n: dist(ll, (n[1], n[2])), default=None)
            if not na or not nb: continue
            da, db = round(dist(ll, (na[1], na[2]))), round(dist(ll, (nb[1], nb[2])))
            if da < 400 and db < 400: continue  # 두 역이 가까움 → ③에서 다룸
            c_ = 'C' if (fa in APPROX or fb in APPROX or 'planned' in (FS[fa], FS[fb])) else 'B'
            xs.append([round(ll[0], 5), round(ll[1], 5), fa, FS[fa][0], na[0], da, fb, FS[fb][0], nb[0], db, c_, chk or ''])
# 확인 필요 교차가 이미 환승역 목록(n)에 있는 역이면 그 역의 '정차 정보 확인 필요 노선'으로 합침(목록 중복 방지)
for n in out_n: n.append([])
keep = []
for x in xs:
    if x[11]:
        hit = [n for n in out_n if n[0] == x[11] and dist((x[0], x[1]), (n[1], n[2])) < 800]
        if hit:
            n = hit[0]; fams = set(n[4]) | {a[0] for a in n[5]}
            for f in (x[2], x[6]):
                if f not in fams and f not in n[8]: n[8].append(f)
            continue
    keep.append(x)
xs = keep
print('선만 교차', len(xs), '그중 역 정보 확인 필요', sum(1 for x in xs if x[11]), '| 환승역에 합친 확인 필요 노선', sum(len(n[8]) for n in out_n))
json.dump({'ref': date.today().isoformat(), 'n': out_n, 'w': walk, 'x': xs,
           'note': '노선 계열로 묶어 셈. 일반철도 제외. 신뢰도 A=모두 운행 중, B=공사 중 노선 포함(OSM·kr-rail-map 선형), C=계획·개략선 포함'},
          open(OUT, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
