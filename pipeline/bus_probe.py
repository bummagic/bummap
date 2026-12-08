# 버스 노선 API 시험 호출: 응답 형식(항목 이름)과 접속 가능 여부만 기록 → pipeline/bus_probe.json
# GitHub Actions(.github/workflows/bus-routes.yml, mode=probe)에서 돌린다. 키: Secret DATA_GO_KR_KEY. 키 값은 기록하지 않는다.
import json, os, urllib.parse, urllib.request
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bus_probe.json')
res = {}

def call(name, url):
    try:
        with urllib.request.urlopen(url, timeout=25) as r:
            txt = r.read().decode('utf-8', 'replace'); code = r.status
    except urllib.error.HTTPError as e:
        txt = e.read().decode('utf-8', 'replace'); code = e.code
    except Exception as e:
        res[name] = {'error': repr(e)[:300]}; return None
    rec = {'http': code, 'head': txt[:700].replace(KEY, '***')}
    try:
        j = json.loads(txt); rec['json'] = True
    except ValueError:
        j = None; rec['json'] = False
    res[name] = rec
    return j

def first_list(o, depth=0):
    """JSON 안에서 처음 나오는 객체 목록(또는 객체 하나)을 찾음"""
    if depth > 6: return None
    if isinstance(o, list) and o and isinstance(o[0], dict): return o
    if isinstance(o, dict):
        for k in ('itemList', 'item', 'items', 'busRouteList', 'busRouteStationList', 'busRouteLineList'):
            v = o.get(k)
            if isinstance(v, list) and v and isinstance(v[0], dict): return v
            if isinstance(v, dict) and k in ('item', 'itemList'): return [v]
        for v in o.values():
            r = first_list(v, depth+1)
            if r: return r
    return None

def note(name, j):
    L = first_list(j) if j is not None else None
    if L:
        res[name]['n'] = len(L); res[name]['keys'] = sorted(L[0].keys()); res[name]['sample'] = L[:2]
    return L or []

q = lambda **p: urllib.parse.urlencode(p)
# 서울 (data.go.kr 키로 ws.bus.go.kr)
S = 'http://ws.bus.go.kr/api/rest/busRouteInfo'
L = note('seoul_list', call('seoul_list', f'{S}/getBusRouteList?ServiceKey={KEY}&{q(strSrch="741", resultType="json")}'))
rid = next((x.get('busRouteId') for x in L if x.get('busRouteId')), None)
if rid:
    note('seoul_station', call('seoul_station', f'{S}/getStaionByRoute?ServiceKey={KEY}&{q(busRouteId=rid, resultType="json")}'))
    note('seoul_path', call('seoul_path', f'{S}/getRoutePath?ServiceKey={KEY}&{q(busRouteId=rid, resultType="json")}'))
# 경기
G = 'https://apis.data.go.kr/6410000/busrouteservice/v2'
L = note('gg_list', call('gg_list', f'{G}/getBusRouteListv2?serviceKey={KEY}&{q(keyword="7770", format="json")}'))
gid = next((x.get('routeId') for x in L if x.get('routeId')), None)
if gid:
    note('gg_station', call('gg_station', f'{G}/getBusRouteStationListv2?serviceKey={KEY}&{q(routeId=gid, format="json")}'))
    note('gg_line', call('gg_line', f'{G}/getBusRouteLineListv2?serviceKey={KEY}&{q(routeId=gid, format="json")}'))
    note('gg_info', call('gg_info', f'{G}/getBusRouteInfoItemv2?serviceKey={KEY}&{q(routeId=gid, format="json")}'))
# TAGO (인천 23)
T = 'https://apis.data.go.kr/1613000/BusRouteInfoInqireService'
note('tago_city', call('tago_city', f'{T}/getCtyCodeList?serviceKey={KEY}&{q(_type="json")}'))
L = note('tago_list', call('tago_list', f'{T}/getRouteNoList?serviceKey={KEY}&{q(cityCode=23, numOfRows=5, pageNo=1, _type="json")}'))
tid = next((x.get('routeid') or x.get('routeId') for x in L if (x.get('routeid') or x.get('routeId'))), None)
if tid:
    note('tago_station', call('tago_station', f'{T}/getRouteAcctoThrghSttnList?serviceKey={KEY}&{q(cityCode=23, routeId=tid, numOfRows=3, pageNo=1, _type="json")}'))
json.dump(res, open(OUT, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ('http', 'json', 'n', 'keys', 'error')} for k, v in res.items()}, ensure_ascii=False, indent=1))
