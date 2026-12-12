#!/usr/bin/env python3
"""지하철·도시철도 노선(data/rail.json 의 k=='m')을 OSM 실제 선로 모양으로 다시 그린다.

배경
----
data/rail.json 은 kr-rail-map(OSM route relation)을 25m로 솎은 선이라 대체로 맞지만,
relation 에 빠진 구간은 역과 역을 곧게 이어 그려 몇 km씩 직선이 생긴다(예: 2호선 5.7km).

방법(지도 맞추기)
----------------
1) Overpass 로 한국 전체 철도 선로(way: subway·light_rail·monorail·rail·narrow_gauge·construction,
   측선·차량기지선 제외)를 노드 id 와 함께 받아 선로 그래프를 만든다.
2) 노선의 지금 선(기준선)을 150m 간격 점으로 나누고, 각 점을 120m 안 가장 가까운 선로 노드에 붙인다.
3) 붙은 점끼리 선로 그래프의 최단 경로(A*)로 잇는다. 경로가 두 점 직선거리의 1.6배+0.4km 보다
   길면(다른 노선으로 돌아가는 길) 버리고 기준선을 그대로 쓴다.
4) 선로에 못 붙는 구간(계획 노선 등)은 기준선 그대로.
5) 결과를 3m로 솎고 소수 5자리로. 노선마다 선로로 그린 비율(m)을 함께 적는다.

출력: data/rail_osm.json  {"ref": 날짜, "L": {노선 이름: {"l": [[[lon,lat],...],...], "m": 0~1}}}
지도는 처음 화면 뒤에 이 파일을 받아 노선 선을 바꿔 그린다(없으면 원래 선).
"""
import json, math, sys, time, heapq, urllib.request, urllib.parse, datetime, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
Q = """[out:json][timeout:900][maxsize:2000000000];
area["ISO3166-1"="KR"][admin_level=2]->.a;
way["railway"~"^(subway|light_rail|monorail|rail|narrow_gauge|construction)$"]["service"!~"^(yard|siding|spur)$"](area.a);
out body;>;out skel qt;"""

QB = """[out:json][timeout:300];
way["railway"~"^(subway|light_rail|monorail|rail|narrow_gauge|construction)$"]["service"!~"^(yard|siding|spur)$"]({s},{w},{n},{e});
out body;>;out skel qt;"""

def boxes():
    """지하철 노선이 지나는 0.5° 칸만(전국 한 번에 받으면 Overpass가 시간 초과)"""
    rail = json.load(open(os.path.join(ROOT, 'data', 'rail.json')))
    S = set()
    for r in rail:
        if r['k'] != 'm': continue
        for ln in r['l']:
            for x, y in ln: S.add((math.floor(x / .5), math.floor(y / .5)))
    return sorted(S)

def get1(q):
    last = None
    for t in range(5):
        for ep in EPS:
            try:
                req = urllib.request.Request(ep, data=urllib.parse.urlencode({'data': q}).encode(),
                                             headers={'User-Agent': 'bummap-rail/1.0 (github.com/bummagic/bummap)'})
                with urllib.request.urlopen(req, timeout=400) as r:
                    return json.load(r)
            except Exception as e:
                last = e; print('  overpass 실패', ep, e, flush=True); time.sleep(15 + 30 * t)
    raise SystemExit(f'overpass 모두 실패: {last}')

def fetch():
    cache = os.path.join(ROOT, 'pipeline', '_osm_rail.json')
    if os.path.exists(cache) and time.time() - os.path.getmtime(cache) < 86400 * float(os.environ.get('RAIL_OSM_CACHE_DAYS', '1')):
        return json.load(open(cache))
    E = {}; B = boxes(); cd = os.path.join(ROOT, 'pipeline', '_osm_cells'); os.makedirs(cd, exist_ok=True)
    for k, (bx, by) in enumerate(B):
        cf = os.path.join(cd, f'{bx}_{by}.json')   # 칸마다 저장해 두어 Overpass가 중간에 멈춰도 다음 실행에서 이어 받음
        if os.path.exists(cf) and time.time() - os.path.getmtime(cf) < 86400 * float(os.environ.get('RAIL_OSM_CACHE_DAYS', '1')):
            d = json.load(open(cf))
        else:
            d = get1(QB.format(s=by * .5, w=bx * .5, n=by * .5 + .5, e=bx * .5 + .5)); json.dump(d, open(cf, 'w'))
        for el in d.get('elements', []): E[(el['type'], el['id'])] = el
        print(f'칸 {k + 1}/{len(B)} ({bx * .5},{by * .5}) 누적 {len(E)}', flush=True); time.sleep(2)
    d = {'elements': list(E.values())}
    if not d['elements']: raise SystemExit('선로 요소 없음')
    json.dump(d, open(cache, 'w'))
    return d

K = 111320.0
def xy(p, c):
    return (p[0] * K * c, p[1] * K)
def dist(a, b):
    c = math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot((a[0] - b[0]) * K * c, (a[1] - b[1]) * K)

def build_graph(d):
    nd = {}
    for e in d['elements']:
        if e['type'] == 'node':
            nd[e['id']] = (e['lon'], e['lat'])
    adj = {}
    for e in d['elements']:
        if e['type'] != 'way':
            continue
        ns = [n for n in e.get('nodes', []) if n in nd]
        for a, b in zip(ns, ns[1:]):
            w = dist(nd[a], nd[b])
            adj.setdefault(a, []).append((b, w))
            adj.setdefault(b, []).append((a, w))
    # 격자(약 220m 칸)로 가까운 노드 찾기
    grid = {}
    for n in adj:
        p = nd[n]
        grid.setdefault((int(p[0] / 0.0025), int(p[1] / 0.002)), []).append(n)
    return nd, adj, grid

def near(nd, grid, p, r=120):
    gx, gy = int(p[0] / 0.0025), int(p[1] / 0.002)
    best, bd = None, r
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for n in grid.get((gx + i, gy + j), ()):
                v = dist(nd[n], p)
                if v < bd:
                    bd, best = v, n
    return best

def astar(nd, adj, s, t, limit):
    if s == t:
        return [s]
    tp = nd[t]
    g = {s: 0.0}; prev = {}
    pq = [(dist(nd[s], tp), 0.0, s)]
    seen = set()
    while pq:
        f, gs, u = heapq.heappop(pq)
        if u == t:
            path = [u]
            while u in prev:
                u = prev[u]; path.append(u)
            return path[::-1]
        if u in seen:
            continue
        seen.add(u)
        if f > limit or len(seen) > 60000:
            return None
        for v, w in adj.get(u, ()):
            ng = gs + w
            if ng < g.get(v, 1e18):
                g[v] = ng; prev[v] = u
                heapq.heappush(pq, (ng + dist(nd[v], tp), ng, v))
    return None

def densify(line, step=150):
    out = [line[0]]
    for a, b in zip(line, line[1:]):
        L = dist(a, b); n = max(1, int(L // step))
        for k in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    return out

def dp(pts, eps=3.0):
    if len(pts) < 3:
        return pts
    c = math.cos(math.radians(pts[0][1]))
    P = [xy(p, c) for p in pts]
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    st = [(0, len(pts) - 1)]
    while st:
        i, j = st.pop()
        ax, ay = P[i]; bx, by = P[j]; dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy
        md, mi = 0, -1
        for k in range(i + 1, j):
            px, py = P[k]
            t = ((px - ax) * dx + (py - ay) * dy) / l2 if l2 else 0
            t = max(0, min(1, t))
            v = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if v > md:
                md, mi = v, k
        if md > eps:
            keep[mi] = True; st.append((i, mi)); st.append((mi, j))
    return [p for p, k in zip(pts, keep) if k]

def match_line(nd, adj, grid, line):
    """기준선 한 조각 → [조각들], 선로로 그린 길이, 전체 길이"""
    S = densify([tuple(p) for p in line])
    snaps = [near(nd, grid, p) for p in S]
    out = []; cur = []; on_len = 0.0; tot = 0.0
    def push(p):
        if cur and cur[-1] == p:
            return
        cur.append(p)
    i = 0
    while i < len(S):
        if snaps[i] is None:
            push(S[i]); i += 1; continue
        # 다음 붙은 점
        j = i + 1
        while j < len(S) and snaps[j] is None and j - i < 60:
            j += 1
        if j >= len(S) or snaps[j] is None:
            push(nd[snaps[i]]); i += 1; continue
        a, b = snaps[i], snaps[j]
        chord = sum(dist(S[k], S[k + 1]) for k in range(i, j))
        path = astar(nd, adj, a, b, chord * 1.6 + 400)
        if path:
            pl = sum(dist(nd[x], nd[y]) for x, y in zip(path, path[1:]))
            if pl <= chord * 1.6 + 400:
                for x in path:
                    push(nd[x])
                on_len += chord; tot += chord; i = j; continue
        for k in range(i, j):
            push(S[k])
        tot += chord; i = j
    if len(cur) > 1:
        out.append(cur)
    return out, on_len, tot

def despike(l):
    """앞뒤로 꺾이는 점(선로 붙이기 경계에서 되돌아가는 가시)을 지움 — 두 구간 방향 코사인 < -0.3"""
    def V(a, b): return ((b[0] - a[0]) * 88.8, (b[1] - a[1]) * 111.2)
    ch = True
    while ch and len(l) > 2:
        ch = False; o = [l[0]]; i = 1
        while i < len(l) - 1:
            a, b, c = o[-1], l[i], l[i + 1]; v1, v2 = V(a, b), V(b, c); n1, n2 = math.hypot(*v1), math.hypot(*v2)
            if n1 > 1e-6 and n2 > 1e-6 and (v1[0] * v2[0] + v1[1] * v2[1]) / n1 / n2 < -0.3: ch = True; i += 1; continue
            o.append(b); i += 1
        o.append(l[-1]); l = o
    return l

def main():
    rail = json.load(open(os.path.join(ROOT, 'data', 'rail.json')))
    only = set(sys.argv[1:])
    d = fetch()
    print('요소', len(d['elements']), flush=True)
    nd, adj, grid = build_graph(d)
    print('선로 노드', len(adj), flush=True)
    res = {}
    for r in rail:
        if r['k'] != 'm' or (only and r['n'] not in only):
            continue
        t0 = time.time(); L = []; on = 0; tot = 0
        for ln in r['l']:
            if len(ln) < 2:
                continue
            o, a, b = match_line(nd, adj, grid, ln)
            L += o; on += a; tot += b
        m = on / tot if tot else 0
        L = [[[round(p[0], 5), round(p[1], 5)] for p in dp(l)] for l in L if len(l) > 1]
        res[r['n']] = {'l': [despike(x) for x in L], 'm': round(m, 3)}
        print(f"{r['n']}: 선로 {m*100:.0f}% · 점 {sum(len(l) for l in L)} · {time.time()-t0:.1f}s", flush=True)
    out = {'ref': datetime.date.today().isoformat(), 'src': 'OpenStreetMap 철도 선로(ODbL), 기준선 kr-rail-map', 'L': res}
    json.dump(out, open(os.path.join(ROOT, 'data', 'rail_osm.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print('저장', os.path.getsize(os.path.join(ROOT, 'data', 'rail_osm.json')))

if __name__ == '__main__':
    main()
