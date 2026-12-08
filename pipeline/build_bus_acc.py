# 교통 편의도(지하철 + 버스) — 약 250m 칸마다 점수
#   python3 pipeline/build_bus_acc.py   (저장소 루트에서, data/busr·data/stations.json·data/bus 사용)
# 점수(0~100, 이 지도 기준): 지하철이든 버스든 한쪽이 좋으면 편리한 곳으로 보이게
#   지하철 A(0~60): 가장 가까운 전철·도시철도역 직선 400m 안 60점 → 1,200m에서 0점(사이는 직선 감소)
#   버스   B(0~60): 버스 45 × log(1+H)/log(61) (400m 안 정류소에 서는 노선들의 시간당 버스 대수 합 H, 같은 번호는 한 번, 광역·직행좌석은 2배; 배차 모르면 노선당 4대로 가정; 시간당 60대면 만점)
#                 + 연결 15 × min(1, S/8) (그 노선들이 정류소 300m 안으로 지나는 지하철·KTX역 수 — 버스 한 번에 철도로 닿는지)
#   총점 = (큰 쪽 + 작은 쪽 × 0.4) ÷ 0.84 → 둘 다 만점 100, 한쪽만 만점 71
# 버스 자료가 덜 모인 곳: 0.1° 칸마다 (노선 자료가 있는 정류소 수 ÷ 국토부 전국 정류장 수)가 0.8 미만이면 그 칸은 '버스 자료 일부'(p=1)
import json, math, os, glob, collections
D = 'data/busr'; OUT = os.path.join(D, 'a')
CY, CX = 0.0025, 0.003   # 칸 크기(위도 약 278m, 경도 약 265m)
def km(a, b): return math.hypot((a[0]-b[0])*88.8, (a[1]-b[1])*111.2)
R = json.load(open(os.path.join(D, 'routes.json')))
rcls = [r[2] for r in R['r']]
# 시간당 버스 대수: 배차 간격(분)이 있으면 60/배차(최대 12대 = 5분 간격), 모르면 4대(15분 간격)로 가정
def bph_of(i):
    r = R['r'][i]; tm = r[9] if len(r) > 9 else None
    return min(12.0, 60.0 / tm) if tm else 4.0
BPH = [bph_of(i) for i in range(len(R['r']))]
KNOWN = [len(r) > 9 and bool(r[9]) for r in R['r']]
stops = []   # (lon, lat, [route idx])
for f in glob.glob(os.path.join(D, 's', '*.json')):
    for x in json.load(open(f)): stops.append((x[2]/1e5, x[1]/1e5, x[3]))
ALL = json.load(open('data/stations.json'))
sts = [(s[1], s[2], s[0]) for s in ALL if s[3] in ('m', 'ktx')]
ism = [s[3] == 'm' for s in ALL if s[3] in ('m', 'ktx')]
# 격자 색인
def gk(lon, lat, g=0.005): return (int(math.floor(lon/g)), int(math.floor(lat/g)))
SG = collections.defaultdict(list)
for i, s in enumerate(stops): SG[gk(s[0], s[1])].append(i)
TG = collections.defaultdict(list)
for i, s in enumerate(sts): TG[gk(s[0], s[1], 0.02)].append(i)
def near_stops(c, r):
    X, Y = gk(*c); o = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for i in SG.get((X+dx, Y+dy), []):
                if km(c, stops[i][:2]) <= r: o.append(i)
    return o
def near_sts(c, r):
    X, Y = gk(c[0], c[1], 0.02); o = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for i in TG.get((X+dx, Y+dy), []):
                d = km(c, sts[i][:2])
                if d <= r: o.append((d, i))
    return o
# 노선마다 정류소 300m 안 지하철역
rst = collections.defaultdict(set)
for s in stops:
    ns = [i for d, i in near_sts(s[:2], 0.3)]
    if ns:
        for r in s[2]: rst[r].update(ns)
# 버스 자료 수집률(0.1° 칸)
cov = {}
for f in glob.glob('data/bus/*_*.json'):
    k = os.path.basename(f)[:-5]
    try: nat = len(json.load(open(f)))
    except Exception: continue
    mine = os.path.join(D, 's', k + '.json')
    cov[k] = (len(json.load(open(mine))) / nat) if os.path.exists(mine) and nat else 0.0
# 칸 고르기: 정류소 400m 안, 역 1.2km 안
cells = set()
def add_around(c, r):
    ny, nx = int(r/111.2/CY)+1, int(r/88.8/CX)+1
    cy, cx = int(math.floor(c[1]/CY)), int(math.floor(c[0]/CX))
    for a in range(-ny, ny+1):
        for b in range(-nx, nx+1):
            cells.add((cy+a, cx+b))
for s in stops: add_around(s[:2], 0.4)
for s in sts: add_around(s[:2], 1.2)
tiles = collections.defaultdict(list); n = 0
for cy, cx in cells:
    c = ((cx+.5)*CX, (cy+.5)*CY)
    ns = [x for x in near_sts(c, 1.2) if ism[x[1]]]; d = min(ns)[0] if ns else 9.9
    A = 60*max(0, min(1, (1.2-d)/0.8))
    rs = set()
    for i in near_stops(c, 0.4): rs.update(stops[i][2])
    nos = {}
    for r in rs:
        k = R['r'][r][3] + '|' + str(R['r'][r][1]); nos[k] = max(nos.get(k, 0), BPH[r] * (2 if rcls[r] == 'W' else 1))
    raw = {}
    for r in rs:
        k = R['r'][r][3] + '|' + str(R['r'][r][1]); raw[k] = max(raw.get(k, 0), BPH[r])
    H = sum(nos.values()); HR = sum(raw.values()); N = len(nos); nW = len({R['r'][r][3] + '|' + str(R['r'][r][1]) for r in rs if rcls[r] == 'W'})
    S = set()
    for r in rs: S |= rst.get(r, set())
    B = 45*min(1, math.log(1+H)/math.log(61)) + 15*min(1, len(S)/8)
    sc = round((max(A, B) + 0.4*min(A, B))/0.84)
    if sc <= 0: continue
    tk = f'{int(math.floor(c[1]*10))}_{int(math.floor(c[0]*10))}'
    part = 1 if cov.get(tk, 0) < 0.8 else 0
    tiles[tk].append([round(c[1]*1e5), round(c[0]*1e5), sc, round(d*1000) if d < 9 else -1, N, nW, len(S), part, round(A), round(B), round(H), round(HR)]); n += 1
os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, '*.json')): os.remove(f)
for k, v in tiles.items(): json.dump(v, open(os.path.join(OUT, k + '.json'), 'w'), separators=(',', ':'))
covr = {k: round(v, 2) for k, v in cov.items()}
json.dump({'ref': R.get('ref'), 'cy': CY, 'cx': CX, 'tiles': sorted(tiles), 'cov': covr,
           'note': '[위도e5, 경도e5, 점수, 가까운 역 m(-1 없음), 400m 안 노선 번호 수, 광역 수, 버스로 닿는 철도역 수, 버스 자료 일부, 지하철 점수 A, 버스 점수 B, 시간당 버스 대수(광역 2배, 점수용), 시간당 버스 대수(그대로)]. 총점 = (큰 쪽 + 작은 쪽×0.4)÷0.84'},
          open(os.path.join(OUT, 'index.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
full = sum(1 for v in cov.values() if v >= 0.8)
print('칸', n, '조각', len(tiles), '수집률 0.8 이상 0.1°칸', full, '/', len(cov))

# ── 버스 환승 거점(버스 교차점): 150m 안 정류장을 한 곳으로 묶어 서는 노선 '번호'를 셈(같은 번호의 방향·변형 노선은 하나로)
#    data/busr/hub.json {ref, h:[[이름, 경도, 위도, 노선 번호 수, 광역·직행 번호 수, 정류장 수, 가까운 지하철역 m(-1 1.2km 밖), 가까운 역 이름, 버스 한 번에 닿는 지하철·KTX역 수, 지역, 시간당 버스 대수, 배차를 아는 노선 비율, 그 지역 기준, 방면 8방위 비트(북=1부터 시계방향), 기본 표시 1/0]]} (노선 번호 5개↑ 모두; 기본 표시 = 지역 노선 번호 수의 6%(6~15개)↑·지역 상위)
def no_key(r):
    return R['r'][r][3] + '|' + str(R['r'][r][1])
# 기준은 지역마다: 노선이 많은 서울·경기는 번호 15개↑, 노선이 적은 지방 도시는 그 지역 노선 번호 수의 6%(최소 6개)
NR = {}
for r in R['r']: NR.setdefault(r[3], set()).add(str(r[1]))
THR = {k: min(15, max(6, round(len(v) * 0.06))) for k, v in NR.items()}
MINALL = 5   # 지도에서 기준을 직접 조절할 수 있게 노선 번호 5개↑ 묶음은 모두 남김(기본 표시는 지역 기준 d=1)
# 방면: 노선마다 거점에서 가장 가까운 정류소로부터 앞뒤로 2km 넘게 간 정류소의 방향(8방위). 노선 정류소 순서는 g 조각에서.
GS = {}
for f in glob.glob(os.path.join(D, 'g', '*.json')):
    for k, v in json.load(open(f)).items(): GS[int(k)] = [(x[1]/1e5, x[0]/1e5) for x in (v.get('s') or [])]
def dirs_of(c, rs):
    m = 0
    for r in rs:
        S = GS.get(r)
        if not S or len(S) < 2: continue
        j = min(range(len(S)), key=lambda t: km(c, S[t]))
        for step in (1, -1):
            t = j; acc = 0.0
            while 0 <= t + step < len(S) and acc < 2.0:
                acc += km(S[t], S[t+step]); t += step
            if t == j: continue
            q = S[t]; dx = (q[0]-c[0])*88.8; dy = (q[1]-c[1])*111.2
            if math.hypot(dx, dy) < 0.6: continue
            m |= 1 << (int(round(math.degrees(math.atan2(dx, dy)) / 45.0)) % 8)
    return m
order = sorted(range(len(stops)), key=lambda i: -len(stops[i][2]))
used = set(); hubs = []
for i in order:
    if i in used: continue
    s = stops[i]; cl = [j for j in near_stops(s[:2], 0.15) if j not in used]
    if i not in cl: cl.append(i)
    for j in cl: used.add(j)
    rs = set()
    for j in cl: rs.update(stops[j][2])
    nos = {no_key(r) for r in rs}
    rg = R['r'][next(iter(rs))][3] if rs else ''
    if len(nos) < MINALL: continue
    nw = len({no_key(r) for r in rs if rcls[r] == 'W'})
    ns = [x for x in near_sts(s[:2], 1.2) if ism[x[1]]]
    d0, si = min(ns) if ns else (9.9, None)
    S = set()
    for r in rs: S |= rst.get(r, set())
    hb = {}
    for r in rs:
        k = no_key(r); hb[k] = max(hb.get(k, 0), BPH[r])
    kn = sum(1 for r in rs if KNOWN[r]) / max(1, len(rs))
    hubs.append([None, round(s[0], 5), round(s[1], 5), len(nos), nw, len(cl), round(d0*1000) if d0 < 9 else -1, sts[si][2] if si is not None else '', len(S), rg, round(sum(hb.values())), round(kn, 2), THR.get(rg, 15), dirs_of(s[:2], rs), 0])
# 이름: 묶음에서 노선이 가장 많은 정류장 이름(원본 s 칸의 이름을 다시 읽음)
names = {}
for f in glob.glob(os.path.join(D, 's', '*.json')):
    for x in json.load(open(f)): names[(round(x[2]/1e5, 5), round(x[1]/1e5, 5))] = x[0]
for h in hubs: h[0] = names.get((h[1], h[2]), '정류장')
hubs.sort(key=lambda h: -h[3])
# 지역마다 상위만: 그 지역 1등 거점의 35% 이상, 개수는 지역 노선 번호 수/8(5~60곳) — 군 지역 변형 노선 때문에 작은 정류장이 쏟아지는 것 막기
top = {}; cnt = {}
for h in hubs:
    rg = h[9]; top.setdefault(rg, h[3])
    cap = 400 if THR.get(rg, 15) >= 15 else max(5, min(60, round(len(NR.get(rg, ())) / 8)))
    if h[3] < THR.get(rg, 15): continue
    if h[3] < 0.35 * top[rg] and THR.get(rg, 15) < 15: continue
    if cnt.get(rg, 0) >= cap: continue
    cnt[rg] = cnt.get(rg, 0) + 1; h[14] = 1
# 지도는 보통 기본 표시(d=1)만 쓰므로 작은 파일 hub.json, 기준을 직접 조절할 때만 전체 hub_all.json(1MB↑)을 받음
json.dump({'ref': R.get('ref'), 'min': THR, 'h': [h for h in hubs if h[14] == 1], 'note': '150m 안 정류장을 하나로 묶고, 같은 지역·같은 번호 노선(방향·변형)은 하나로 셈'},
          open(os.path.join(D, 'hub.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'ref': R.get('ref'), 'min': THR, 'h': hubs, 'note': '150m 안 정류장을 하나로 묶고, 같은 지역·같은 번호 노선(방향·변형)은 하나로 셈'},
          open(os.path.join(D, 'hub_all.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('버스 거점 묶음(5개↑)', len(hubs), '기본 표시', sum(h[14] for h in hubs), '상위', [(h[0], h[3]) for h in hubs[:5]])
