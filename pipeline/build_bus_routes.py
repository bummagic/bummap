# 버스 노선·경유 정류소·경로 모으기 + 검증 → data/busr/
# GitHub Actions(.github/workflows/bus-routes.yml)에서 매일 돈다. 키: Secret DATA_GO_KR_KEY(값은 기록하지 않음)
#  - 서울: 서울특별시_노선정보조회 서비스(ws.bus.go.kr busRouteInfo) getBusRouteList / getStaionByRoute / getRoutePath
#  - 경기: 경기도_버스노선 조회(apis.data.go.kr/6410000/busrouteservice/v2) getBusRouteListv2 / getBusRouteStationListv2 / getBusRouteLineListv2
#  - 그 밖(인천·대전·세종·충북·충남·전북): 국토교통부_(TAGO)_버스노선정보 getRouteNoList / getRouteAcctoThrghSttnList (경로 좌표 없음 → 정류소를 이어 그림)
#  - API 셋을 동시에 돌리고, 서버가 한도 응답(또는 빈 응답 40번 연속)을 주거나 시간 예산(BUSR_BUDGET_MIN 190분)이 끝나면 멈춤. TAGO는 덜 모인 시군부터 돌아가며 하나씩. 다음 날 캐시에 없는 노선부터 이어 받는다.
#  - 다 모이면 30일 넘은 노선부터 다시 받는다(노선 개편 반영).
# 캐시: busr_cache.json.gz (Actions 캐시에 보관, 저장소에는 넣지 않음)
# 출력(data/busr/):
#   routes.json {ref, src, n:{지역:노선 수}, r:[[키, 번호, 종류, 지역, 기점, 종점, 정류소 수, 검증 표시, 받은 날]]}
#     종류: W 광역·직행·좌석·M  G 간선·일반  B 지선  T 마을  C 순환  N 심야  A 공항  E 기타
#     검증 표시: J 정류소 사이 비정상 간격, O 경로에서 벗어난 정류소, X 국토부 정류장 위치와 안 맞는 정류소 많음, P 경로 좌표 없음(정류소 이어 그림)
#   s/<위도×10>_<경도×10>.json [[정류소 이름, 위도×1e5, 경도×1e5, [노선 순번…]]] (같은 이름 30m 안은 한 정류소)
#   g/<노선 순번 // 50>.json {순번: {s:[[위도×1e5, 경도×1e5, 이름]…], p:[[경도, 위도]…]}}
#   check.json 지역별 검증 요약
import gzip, json, math, os, re, sys, time, urllib.parse, urllib.request, collections
from datetime import date, datetime

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get('BUSR_CACHE', os.path.join(ROOT, 'busr_cache.json.gz'))
OUTD = os.path.join(ROOT, 'data', 'busr')
MAX = {k: int(os.environ.get(k + '_MAX', d)) for k, d in (('SEOUL', '9000'), ('GG', '9000'), ('TAGO', '9000'))}  # 서버가 한도 응답을 주면 그 API만 멈춤(Quota)
BUDGET = float(os.environ.get('BUSR_BUDGET_MIN', '190')) * 60  # 이 시간(분)이 지나면 모으기를 멈추고 저장(작업 시간 제한 300분 안에 캐시 저장되게)
T0 = time.time()
TODAY = date.today().isoformat()
STALE = int(os.environ.get('BUSR_STALE_DAYS', '30'))
TAGO_SKIP = ('11', '31')  # 전국(2026-12-09~). 서울·경기는 각자 API로 받으므로 TAGO에서는 뺌(경기 시군 코드 31xxx)

calls = collections.Counter()
class Quota(Exception): pass

def fetch(api, url):
    if calls[api] >= MAX[api]: raise Quota(api)
    for t in range(3):
        calls[api] += 1
        try:
            with urllib.request.urlopen(url, timeout=30) as r: txt = r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code == 429: raise Quota(api + ' 429')
            if t == 2: return None
            time.sleep(2); continue
        except Exception:
            if t == 2: return None
            time.sleep(2); continue
        if 'LIMITED_NUMBER_OF_SERVICE_REQUESTS' in txt or '"returnReasonCode":"22"' in txt or '한도' in txt[:300]: raise Quota(api + ' 한도')
        if 'SERVICE_KEY_IS_NOT_REGISTERED' in txt or 'SERVICE_ACCESS_DENIED' in txt or '등록되지 않은 키' in txt[:400]:
            print(api, '키 미등록/권한 없음:', txt[:200].replace(KEY, '***')); raise Quota(api + ' 키')
        try: return json.loads(txt)
        except ValueError:
            if t == 2: return None
            time.sleep(2)
    return None
q = lambda **p: urllib.parse.urlencode(p)
def lst(j, *path):
    o = j
    for k in path:
        if not isinstance(o, dict): return []
        o = o.get(k)
    if isinstance(o, dict): o = [o]
    return o or []
def fnum(x):
    try: return float(x)
    except (TypeError, ValueError): return None

# ── 서울
S = 'http://ws.bus.go.kr/api/rest/busRouteInfo'
SCL = {'1': 'A', '2': 'T', '3': 'G', '4': 'B', '5': 'C', '6': 'W', '7': 'W', '8': 'W', '0': 'E'}
def seoul_list():
    R = {}
    for ch in '0123456789':
        for x in lst(fetch('SEOUL', f'{S}/getBusRouteList?ServiceKey={KEY}&{q(strSrch=ch, resultType="json")}'), 'msgBody', 'itemList'):
            if x.get('routeType') == '9': continue  # 폐지
            nm = x.get('busRouteNm', ''); c = 'N' if re.match(r'^(N|심야|새벽)', nm) else SCL.get(x.get('routeType'), 'E')
            R[str(x['busRouteId'])] = {'no': nm, 'c': c, 'rg': '서울', 'st': x.get('stStationNm', ''), 'ed': x.get('edStationNm', ''),
                                         'tm': fnum(x.get('term')), 'f': str(x.get('firstBusTm') or '')[8:12], 'l': str(x.get('lastBusTm') or '')[8:12]}
    return R
def seoul_route(rid):
    st = [[x.get('station'), x.get('stationNm'), fnum(x.get('gpsX')), fnum(x.get('gpsY'))] for x in
          lst(fetch('SEOUL', f'{S}/getStaionByRoute?ServiceKey={KEY}&{q(busRouteId=rid, resultType="json")}'), 'msgBody', 'itemList')]
    p = [[fnum(x.get('gpsX')), fnum(x.get('gpsY'))] for x in
         lst(fetch('SEOUL', f'{S}/getRoutePath?ServiceKey={KEY}&{q(busRouteId=rid, resultType="json")}'), 'msgBody', 'itemList')]
    return st, p

# ── 경기
G = 'https://apis.data.go.kr/6410000/busrouteservice/v2'
GCL = {11: 'W', 12: 'W', 14: 'W', 16: 'W', 21: 'W', 22: 'W', 13: 'G', 15: 'G', 23: 'G', 30: 'T', 51: 'A', 52: 'A', 53: 'A'}
def gg_list():
    R = {}
    for ch in '0123456789':
        for x in lst(fetch('GG', f'{G}/getBusRouteListv2?serviceKey={KEY}&{q(keyword=ch, format="json")}'), 'response', 'msgBody', 'busRouteList'):
            tc = int(x.get('routeTypeCd') or 0)
            if tc in (41, 42, 43): continue  # 시외버스 제외
            nm = str(x.get('routeName', ''))
            R[str(x['routeId'])] = {'no': nm, 'c': 'N' if re.search(r'^N|심야', nm) else GCL.get(tc, 'E'), 'rg': '경기',
                                    'st': x.get('startStationName', ''), 'ed': x.get('endStationName', ''), 'adm': x.get('adminName', '')}
    return R
def gg_route(rid):
    st = [[x.get('stationId'), x.get('stationName'), fnum(x.get('x')), fnum(x.get('y'))] for x in
          lst(fetch('GG', f'{G}/getBusRouteStationListv2?serviceKey={KEY}&{q(routeId=rid, format="json")}'), 'response', 'msgBody', 'busRouteStationList')]
    p = [[fnum(x.get('x')), fnum(x.get('y'))] for x in
         lst(fetch('GG', f'{G}/getBusRouteLineListv2?serviceKey={KEY}&{q(routeId=rid, format="json")}'), 'response', 'msgBody', 'busRouteLineList')]
    return st, p

# ── TAGO
T = 'https://apis.data.go.kr/1613000/BusRouteInfoInqireService'
def tcls(tp, no):
    tp = str(tp)
    if re.search(r'광역|좌석|직행|급행', tp): return 'W'
    if '마을' in tp: return 'T'
    if '지선' in tp: return 'B'
    if '순환' in tp: return 'C'
    if '심야' in tp or str(no).startswith('N'): return 'N'
    if '공항' in tp: return 'A'
    if re.search(r'간선|일반|시내', tp): return 'G'
    return 'E'
def tago_cities():
    return [(str(x['citycode']), x['cityname']) for x in
            lst(fetch('TAGO', f'{T}/getCtyCodeList?serviceKey={KEY}&{q(_type="json")}'), 'response', 'body', 'items', 'item')
            if not str(x.get('citycode', '')).startswith(TAGO_SKIP)]
def tago_list(city, cname):
    R = {}; page = 1
    while True:
        b = fetch('TAGO', f'{T}/getRouteNoList?serviceKey={KEY}&{q(cityCode=city, numOfRows=1000, pageNo=page, _type="json")}')
        it = lst(b, 'response', 'body', 'items', 'item')
        for x in it:
            R[city + ':' + str(x['routeid'])] = {'no': str(x.get('routeno', '')), 'c': tcls(x.get('routetp', ''), x.get('routeno', '')),
                                                 'rg': cname, 'st': x.get('startnodenm', ''), 'ed': x.get('endnodenm', '')}
        tot = (b or {}).get('response', {}).get('body', {}).get('totalCount', 0) or 0
        if page * 1000 >= int(tot) or not it: break
        page += 1
    return R
def tago_route(key):
    city, rid = key.split(':', 1)
    it = lst(fetch('TAGO', f'{T}/getRouteAcctoThrghSttnList?serviceKey={KEY}&{q(cityCode=city, routeId=rid, numOfRows=1000, pageNo=1, _type="json")}'),
             'response', 'body', 'items', 'item')
    it.sort(key=lambda x: int(x.get('nodeord') or 0))
    return [[x.get('nodeid'), x.get('nodenm'), fnum(x.get('gpslong')), fnum(x.get('gpslati'))] for x in it], []

# ── 배차 간격(분)·첫차·막차: 서울은 목록에 있음, 경기·TAGO는 노선마다 정보 한 번 더 부름
def hm(v):
    v = re.sub(r'[^0-9]', '', str(v or ''))
    return v[-4:] if len(v) >= 4 else (v.zfill(4) if v else '')
def gg_info(rid):
    x = lst(fetch('GG', f'{G}/getBusRouteInfoItemv2?serviceKey={KEY}&{q(routeId=rid, format="json")}'), 'response', 'msgBody', 'busRouteInfoItem')
    x = x[0] if isinstance(x, list) and x else (x if isinstance(x, dict) else {})
    pk, npk = fnum(x.get('peekAlloc')), fnum(x.get('nPeekAlloc'))
    return {'tm': pk or npk, 'tm2': npk, 'f': hm(x.get('upFirstTime')), 'l': hm(x.get('upLastTime'))}
def tago_info(key):
    city, rid = key.split(':', 1)
    it = lst(fetch('TAGO', f'{T}/getRouteInfoIem?serviceKey={KEY}&{q(cityCode=city, routeId=rid, _type="json")}'), 'response', 'body', 'items', 'item')
    x = it[0] if isinstance(it, list) and it else (it if isinstance(it, dict) else {})
    return {'tm': fnum(x.get('intervaltime')), 'tm2': fnum(x.get('intervalsuntime')), 'f': hm(x.get('startvehicletime')), 'l': hm(x.get('endvehicletime'))}
INFO = {'GG': gg_info, 'TAGO': tago_info}

# ── 기하
def mdist(a, b):
    return math.hypot((a[0]-b[0])*88.8e3*math.cos(math.radians(a[1]))/math.cos(math.radians(37.0)), (a[1]-b[1])*111.2e3)
def segd(p, a, b):
    k = math.cos(math.radians(p[1]))*111.2e3
    ax, ay, bx, by, px, py = a[0]*k, a[1]*111.2e3, b[0]*k, b[1]*111.2e3, p[0]*k, p[1]*111.2e3
    dx, dy = bx-ax, by-ay; L = dx*dx+dy*dy
    t = max(0, min(1, ((px-ax)*dx+(py-ay)*dy)/L)) if L else 0
    return math.hypot(px-ax-t*dx, py-ay-t*dy)
def dp(pts, eps=8):
    if len(pts) < 3: return pts
    st = [(0, len(pts)-1)]; keep = {0, len(pts)-1}
    while st:
        i, j = st.pop(); md, mi = 0, -1
        for k in range(i+1, j):
            d = segd(pts[k], pts[i], pts[j])
            if d > md: md, mi = d, k
        if md > eps: keep.add(mi); st += [(i, mi), (mi, j)]
    return [pts[k] for k in sorted(keep)]

# ── 경로 좌표가 없는 노선(TAGO 등): 정류소를 차례로 이어 도로 길찾기(OSRM 공개 서버)로 경로를 만듦
OSRM = os.environ.get('OSRM_URL', 'https://router.project-osrm.org')
OSRM_MAX = int(os.environ.get('OSRM_MAX', '3600'))  # 1초에 1번 → 최대 약 65분
OSRM_MIN = float(os.environ.get('OSRM_MIN', '65')) * 60  # 모으기 예산 뒤 도로 길찾기에 쓸 시간
def osrm_legs(pts):
    u = OSRM + '/route/v1/driving/' + ';'.join(f'{x:.6f},{y:.6f}' for x, y in pts) + '?overview=false&steps=true&geometries=geojson&continue_straight=false'
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'bummap-bus/1.0'}), timeout=40) as r: j = json.load(r)
            if j.get('code') != 'Ok': return None
            out = []
            for lg in j['routes'][0]['legs']:
                g = []
                for st in lg['steps']:
                    for c in st['geometry']['coordinates']:
                        if not g or g[-1] != c: g.append(c)
                out.append((lg['distance'], g))
            return out
        except Exception as e:
            print('OSRM 다시', t, str(e)[:80]); time.sleep(5)
    return None
def road_paths(C):
    R = C['routes']; n = ok = 0
    todo = [k for k, r in R.items() if r.get('s') and not (r.get('p') and len(r['p']) > 1) and r.get('pr') != r.get('d')]
    print('도로 길찾기로 경로 만들 노선', len(todo))
    for k in todo:
        if n >= OSRM_MAX or time.time() - T0 > BUDGET + OSRM_MIN: break
        S = [s for s in R[k]['s'] if s[2] and s[3] and not re.search(r'\(경유\)|경유\)|미정차|가상', s[1] or '')]
        if len(S) < 2: continue
        P = []; fail = False
        for i0 in range(0, len(S)-1, 79):
            ch = S[i0:i0+80]
            if len(ch) < 2: break
            n += 1; legs = osrm_legs([(s[2], s[3]) for s in ch]); time.sleep(1.05)
            if not legs: fail = True; break
            for (dist, g), a, b in zip(legs, ch, ch[1:]):
                st = mdist(a[2:], b[2:])
                seg = g if g and dist <= max(2.5*st, st+1500) else [[a[2], a[3]], [b[2], b[3]]]  # 엉뚱하게 돌아가면 그 구간만 직선
                P += seg if not P else seg[1:]
        if fail: continue
        R[k]['p'] = [[round(x, 5), round(y, 5)] for x, y in dp(P, 6)]; R[k]['pr'] = R[k].get('d'); ok += 1
    # 경로가 있어도 빈 구간(2km 넘게 건너뜀: 서울 API는 시 경계 밖 경로를 빼는 경우가 있음)을 두 점 길찾기로 채움
    fill = 0
    for k, r in R.items():
        if n >= OSRM_MAX or time.time() - T0 > BUDGET + OSRM_MIN + 5*60: break
        P = r.get('p') or []
        if len(P) < 2 or r.get('pr') or r.get('pf') == r.get('d'): continue
        gaps = [i for i in range(len(P)-1) if mdist(P[i], P[i+1]) > 2000]
        if not gaps: continue
        NP = P[:gaps[0]+1]; good = True
        for gi, i in enumerate(gaps):
            n += 1; legs = osrm_legs([tuple(P[i]), tuple(P[i+1])]); time.sleep(1.05)
            st = mdist(P[i], P[i+1])
            if legs and legs[0][1] and legs[0][0] <= max(2.5*st, st+3000): NP += [[round(x, 5), round(y, 5)] for x, y in dp(legs[0][1], 6)][1:]
            else: NP.append(P[i+1]); good = False
            NP += P[i+2:(gaps[gi+1]+1 if gi+1 < len(gaps) else len(P))]
        r['p'] = NP; r['pf'] = r.get('d'); r['pfn'] = len(gaps); fill += 1
    print('도로 길찾기 호출', n, '경로 만든 노선', ok, '빈 구간 채운 노선', fill)

# ── 모으기
def load():
    if os.path.exists(CACHE):
        with gzip.open(CACHE, 'rt', encoding='utf8') as f: return json.load(f)
    return {'lists': {}, 'routes': {}}
def save(C):
    with gzip.open(CACHE, 'wt', encoding='utf8') as f: json.dump(C, f, ensure_ascii=False, separators=(',', ':'))

def collect(C):
    if not KEY: print('DATA_GO_KR_KEY 없음 → 모으기 건너뜀'); return
    L = C['lists']
    def fresh(k): return k in L and (date.fromisoformat(TODAY) - date.fromisoformat(L[k]['d'])).days < 7 and (k != 'seoul' or any('tm' in v for v in L[k]['r'].values())) and (k != 'tago_cities' or len(L[k]['r']) > 60)  # 전국으로 넓히기 전 목록(40여 곳)이면 다시 받음
    jobs = []  # (api, 지역 키, 노선 키, 받는 함수)
    try:
        if not fresh('seoul'): L['seoul'] = {'d': TODAY, 'r': seoul_list()}
        if not fresh('gg'): L['gg'] = {'d': TODAY, 'r': gg_list()}
        if not fresh('tago_cities'): L['tago_cities'] = {'d': TODAY, 'r': tago_cities()}
        for city, cname in L['tago_cities']['r']:
            k = 'tago_' + city
            if not fresh(k): L[k] = {'d': TODAY, 'r': tago_list(city, cname)}
    except Quota as e: print('목록 받다가 멈춤:', e)
    for rg, api, fn, pre in (('seoul', 'SEOUL', seoul_route, 'S:'), ('gg', 'GG', gg_route, 'G:')):
        for rid in (L.get(rg) or {}).get('r', {}): jobs.append((api, pre + rid, rid, fn))
    for k, v in L.items():
        if k.startswith('tago_') and k != 'tago_cities':
            for rid in v['r']: jobs.append(('TAGO', 'T:' + rid, rid, tago_route))
    R = C['routes']
    def age(key):
        d = R.get(key, {}).get('d'); return 10**6 if not d else (date.fromisoformat(TODAY) - date.fromisoformat(d)).days
    jobs = [j for j in jobs if age(j[1]) >= STALE]
    jobs.sort(key=lambda j: -age(j[1]))  # 안 받은 것 먼저, 그다음 오래된 것
    # API마다 따로(동시에) 돌림. TAGO는 시군을 돌아가며 하나씩 → 모든 지역이 매일 조금씩 채워짐(예전엔 인천부터 차례라 전북까지 못 옴)
    import threading
    by = collections.defaultdict(list)
    for j in jobs: by[j[0]].append(j)
    if by.get('TAGO'):
        q = collections.defaultdict(list)
        for j in by['TAGO']: q[j[2].split(':', 1)[0]].append(j)
        have = collections.Counter(k[2:].split(':', 1)[0] for k in R if k.startswith('T:'))
        order = sorted(q, key=lambda c: have[c])  # 덜 모인 시군부터
        rr = []
        while any(q[c] for c in order):
            for c in order:
                if q[c]: rr.append(q[c].pop(0))
        by['TAGO'] = rr
    lock = threading.Lock(); cnt = collections.Counter(); IF = C.setdefault('info', {})
    def worker(api):
        empty = 0
        for _, key, rid, fn in by[api]:
            if empty >= 40: print(api, '빈 응답 40번 연속 → 한도로 보고 멈춤'); return
            if time.time() - T0 > BUDGET: print(api, '시간 예산 끝'); return
            try:
                st, p = fn(rid)
            except Quota as e:
                print('멈춤:', e); return
            if not st: empty += 1; continue
            empty = 0
            v = {'d': TODAY, 's': [[s[0], s[1], round(s[2], 6), round(s[3], 6)] for s in st if s[2] and s[3]],
                 'p': [[round(a, 6), round(b, 6)] for a, b in dp([x for x in p if x[0] and x[1]])]}
            iv = None
            if api in INFO:
                try: iv = INFO[api](rid)
                except Quota as e: print('멈춤(배차):', e); iv = None
                except Exception: iv = None
            with lock:
                R[key] = v; cnt[api] += 1
                if iv: IF[key] = {**iv, 'd': TODAY}
                if sum(cnt.values()) % 300 == 0: save(C)
        # 이미 받아 둔 노선 중 배차 정보가 없는 것 채우기(남은 한도·시간 안에서)
        if api in INFO:
            pre = {'GG': 'G:', 'TAGO': 'T:'}[api]
            for key in [k for k in list(R) if k.startswith(pre) and k not in IF]:
                if time.time() - T0 > BUDGET: return
                try: iv = INFO[api](key[2:])
                except Quota as e: print('멈춤(배차 채우기):', e); return
                except Exception: continue
                with lock:
                    IF[key] = {**(iv or {}), 'd': TODAY}; cnt[api + '_info'] += 1
                    if sum(cnt.values()) % 300 == 0: save(C)
    th = [threading.Thread(target=worker, args=(a,)) for a in by]
    for t in th: t.start()
    for t in th: t.join()
    print('이번에 받은 노선', dict(cnt), '호출', dict(calls))

# ── 정류장 위치 대조용: 국토부 전국 버스정류장(data/bus)
def national_stops():
    D = {}
    bd = os.path.join(ROOT, 'data', 'bus')
    if not os.path.isdir(bd): return D
    for fn in os.listdir(bd):
        if fn == 'index.json' or not fn.endswith('.json'): continue
        for s in json.load(open(os.path.join(bd, fn), encoding='utf8')):
            D.setdefault((int(s[1]/100), int(s[2]/100)), []).append((s[0], s[2]/1e5, s[1]/1e5))
    return D
def norm(n): return re.sub(r'[\s.·()\-]|정류장|정류소|\(.*?\)', '', str(n or ''))

def build(C):
    L, R = C['lists'], C['routes']
    meta = {}
    for rg, pre in (('seoul', 'S:'), ('gg', 'G:')):
        for rid, m in (L.get(rg) or {}).get('r', {}).items(): meta[pre + rid] = m
    for k, v in L.items():
        if k.startswith('tago_') and k != 'tago_cities':
            for rid, m in v['r'].items(): meta['T:' + rid] = m
    NS = national_stops()
    keys = [k for k in meta if k in R and R[k]['s']]
    keys.sort(key=lambda k: (k[0], meta[k]['rg'], meta[k]['no']))
    routes = []; geo = collections.defaultdict(dict); stops = {}  # (이름, 칸) → 정류소
    chk = collections.defaultdict(lambda: collections.Counter())
    for i, k in enumerate(keys):
        m, r = meta[k], R[k]; P = r['p']; fl = ''
        S2 = [s for s in r['s'] if not re.search(r'\(경유\)|경유\)|미정차|가상|차고지대기|출발\(', s[1] or '')] or r['s']  # 경기 노선의 가상 경유 지점 제외
        urban = m['rg'] in ('서울', '경기', '인천광역시', '대전광역시/계룡시', '세종특별시')
        gaps = [mdist(a[2:], b[2:]) for a, b in zip(S2, S2[1:])]
        med = sorted(gaps)[len(gaps)//2] if gaps else 0
        # 광역·공항버스는 고속도로 구간이 길어 제외, 그 밖은 기준 거리를 넘고 그 노선 평소 간격의 6배를 넘을 때만
        jumps = 0 if m['c'] in ('W', 'A') else sum(1 for g in gaps if g > (3000 if urban else 8000) and g > 6 * max(med, 300))
        if jumps: fl += 'J'
        if r.get('pf') and r.get('pfn'): fl += 'F'
        if P and len(P) > 1 and r.get('pr'): fl += 'R'
        elif P and len(P) > 1:
            off = 0
            for s in S2[::max(1, len(S2)//40)]:
                p = s[2:]; d = min(segd(p, P[j], P[j+1]) for j in range(len(P)-1))
                if d > 120: off += 1
            if off > 2: fl += 'O'
        else: fl += 'P'
        miss = tot = 0
        for s in S2[::max(1, len(S2)//30)]:
            c = (int(s[3]*1000), int(s[2]*1000)); near = []
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1): near += NS.get((c[0]+dy, c[1]+dx), [])
            if not near: continue
            tot += 1
            nm = norm(s[1])
            if not any(mdist((x[1], x[2]), (s[2], s[3])) < 100 and (norm(x[0]) == nm or nm in norm(x[0]) or norm(x[0]) in nm) for x in near): miss += 1
        if tot >= 5 and miss / tot > .3: fl += 'X'
        cc = chk[m['rg']]; cc['노선'] += 1; cc['정류소 대조'] += tot; cc['정류소 불일치'] += miss
        for f in fl: cc['표시 ' + f] += 1
        iv = (C.get('info') or {}).get(k) or {}
        tm = m.get('tm') if k.startswith('S:') else iv.get('tm')
        tm = tm if tm and 1 <= tm <= 240 else None
        f0, l0 = (m.get('f'), m.get('l')) if k.startswith('S:') else (iv.get('f'), iv.get('l'))
        routes.append([k, m['no'], m['c'], m['rg'], m['st'], m['ed'], len(S2), fl, r['d'], tm, f0 or '', l0 or ''])  # [9] 배차 분 [10] 첫차 [11] 막차(HHMM)
        geo[i // 50][i] = {'s': [[round(s[3]*1e5), round(s[2]*1e5), s[1]] for s in S2], 'p': P}
        for s in S2:
            cell = (round(s[3], 3), round(s[2], 3)); nm = norm(s[1]) or s[1]
            hit = None
            for dy in (-0.001, 0, 0.001):
                for dx in (-0.001, 0, 0.001):
                    o = stops.get((nm, round(cell[0]+dy, 3), round(cell[1]+dx, 3)))
                    if o and mdist((o[2], o[1]), (s[2], s[3])) < 30: hit = o
            if not hit:
                hit = [s[1], s[3], s[2], set()]; stops[(nm, cell[0], cell[1])] = hit
            hit[3].add(i)
    os.makedirs(os.path.join(OUTD, 's'), exist_ok=True); os.makedirs(os.path.join(OUTD, 'g'), exist_ok=True)
    for d in ('s', 'g'):
        for fn in os.listdir(os.path.join(OUTD, d)): os.remove(os.path.join(OUTD, d, fn))
    tiles = collections.defaultdict(list)
    for nm, la, lo, ix in stops.values():
        tiles[f'{int(la*10)}_{int(lo*10)}'].append([nm, round(la*1e5), round(lo*1e5), sorted(ix)])
    for t, a in tiles.items(): json.dump(a, open(os.path.join(OUTD, 's', t + '.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    # 칸 목록(지도 정류장 레이어가 국토부 정류장 자료 data/bus가 없는 지역에서 이 칸들로 대신 그림)
    json.dump({'ref': TODAY, 'c': {t: len(a) for t, a in tiles.items()}}, open(os.path.join(OUTD, 's', 'index.json'), 'w', encoding='utf8'), separators=(',', ':'))
    for g, a in geo.items(): json.dump(a, open(os.path.join(OUTD, 'g', f'{g}.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    n = collections.Counter(r[3] for r in routes)
    tot_meta = collections.Counter(m['rg'] for m in meta.values())
    json.dump({'ref': TODAY, 'src': '서울특별시_노선정보조회 서비스, 경기도_버스노선 조회, 국토교통부_(TAGO)_버스노선정보',
               'n': dict(n), 'want': dict(tot_meta), 'tiles': sorted(tiles), 'r': routes},
              open(os.path.join(OUTD, 'routes.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    json.dump({'ref': TODAY, 'by': {k: dict(v) for k, v in chk.items()},
               'note': 'J 정류소 사이 3km(도시)·8km(그 밖) 넘게 건너뜀, O 정류소가 경로에서 120m 넘게 벗어남(3곳 이상), X 국토부 정류장 위치(같은 이름 100m 안)와 30% 넘게 안 맞음, P 경로 좌표 없음, R 경로 좌표가 없어 정류소를 따라 도로 길찾기(OSRM)로 만든 추정 경로, F 경로의 빈 구간(2km 넘게 건너뜀)을 도로 길찾기로 채움'},
              open(os.path.join(OUTD, 'check.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('배차 정보 있는 노선', sum(1 for x in routes if x[9]), '/', len(routes)); print('노선', len(routes), '/ 목록', sum(tot_meta.values()), '정류소', len(stops), '칸', len(tiles))
    for k, v in sorted(chk.items(), key=lambda x: -x[1]['노선'])[:12]: print(' ', k, dict(v))

if __name__ == '__main__':
    C = load()
    if 'nocollect' not in sys.argv:
        try: collect(C)
        finally: save(C)
        try: road_paths(C)
        finally: save(C)
    build(C)
