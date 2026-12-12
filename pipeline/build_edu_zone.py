#!/usr/bin/env python3
"""배정 초등학교 — 학구도(초등학교 통학구역)로 단지마다 배정 초등학교를 정한다.

출처: 한국교육시설안전원 학구도 공공데이터(공공데이터포털, 매년 3월·9월 배포)
  - 초등학교통학구역(SHP, 15159265): 통학구역·공동통학구역 도면(학구ID·학구명·학구분류)
  - 학교학구도연계정보(CSV, 15159266): 학구ID → 학교ID·학교명·학교급
  - 초중등학교위치(SHP, 15159184): 학교ID → 위치
결과
  - data/eszone/<시도 2자리>.json : {"ref":..,"z":[{"i":학구ID,"n":학구명,"k":분류,"s":[[학교명,경도,위도],..],"c":[[[경도,위도],..],..]}]}
  - data/apt_esch.json : {"단지이름|지번": [[학교명,경도,위도,공동(0/1)],..]}  (data/apt.json 단지 좌표가 들어가는 통학구역)
"""
import io, os, re, json, zipfile, glob, datetime, urllib.request, urllib.parse, http.cookiejar
import shapefile                         # pyshp
from pyproj import CRS, Transformer
from shapely.geometry import shape, Point, mapping
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = os.path.join(ROOT, 'pipeline', '_eszone')
DS = {'zone': '15159265', 'link': '15159266', 'loc': '15159184'}
CJ = http.cookiejar.CookieJar()
OP = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ))
UA = {'User-Agent': 'Mozilla/5.0 (bummap; github.com/bummagic/bummap)'}

def http(url, data=None, ref=None):
    h = dict(UA)
    if ref: h['Referer'] = ref
    if data is not None:
        data = urllib.parse.urlencode(data).encode(); h['Content-Type'] = 'application/x-www-form-urlencoded; charset=UTF-8'
    with OP.open(urllib.request.Request(url, data=data, headers=h), timeout=300) as r:
        return r.read()

def download(pk):
    """공공데이터포털 파일데이터: 페이지에서 상세키를 찾고 → 첨부파일 번호를 받아 → 내려받기"""
    os.makedirs(TMP, exist_ok=True)
    page = f'https://www.data.go.kr/data/{pk}/fileData.do'
    html = http(page).decode('utf-8', 'replace')
    m = re.search(r"fn_fileDataDown\('(\d+)',\s*'([^']+)'", html)
    if not m: raise SystemExit(f'{pk}: 다운로드 정보를 못 찾음')
    j = json.loads(http('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do',
                        {'publicDataDetailPk': m.group(2), 'publicDataPk': pk, 'atchFileId': '', 'fileDetailSn': '1', 'publicDataTyCode': 'PR0051'}, page))
    if not j.get('status'): raise SystemExit(f'{pk}: {j.get("error")}')
    name = j['dataSetFileDetailInfo'].get('dataNm', pk)
    b = http(f"https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={j['atchFileId']}&fileDetailSn={j['fileDetailSn']}", ref=page)
    print(pk, name, len(b), 'bytes', flush=True)
    if len(b) < 2000 and b'<html' in b[:200].lower():
        raise SystemExit(f'{pk}: 파일 대신 웹페이지가 옴(보안문자 등) — 사용자에게 파일을 받아 달라고 요청')
    p = os.path.join(TMP, pk)
    os.makedirs(p, exist_ok=True)
    if b[:2] == b'PK':
        zipfile.ZipFile(io.BytesIO(b)).extractall(p)
        for z in glob.glob(os.path.join(p, '**', '*.zip'), recursive=True):   # 안에 또 zip
            zipfile.ZipFile(z).extractall(os.path.dirname(z))
    else:
        open(os.path.join(p, 'data.csv'), 'wb').write(b)
    return p, name

def dec(b):
    for e in ('utf-8-sig', 'cp949', 'euc-kr'):
        try: return b.decode(e)
        except Exception: pass
    return b.decode('utf-8', 'replace')

def files(folder, ext):
    return sorted([f for f in glob.glob(os.path.join(folder, '**', '*'), recursive=True) if f.lower().endswith(ext)], key=os.path.getsize)

def read_shp(folder):
    L = files(folder, '.shp')
    if not L:
        print('shp 없음:', [os.path.relpath(f, folder) for f in glob.glob(os.path.join(folder, '**', '*'), recursive=True)][:30], flush=True)
        return None
    shp = L[-1]
    base = shp[:-4]
    enc = 'cp949'
    side = {f[-4:].lower(): f for f in glob.glob(base + '.*')}
    if '.cpg' in side: enc = open(side['.cpg']).read().strip() or enc
    prj = open(side['.prj']).read() if '.prj' in side else None
    src = CRS.from_wkt(prj) if prj else CRS.from_epsg(5179)
    tr = Transformer.from_crs(src, CRS.from_epsg(4326), always_xy=True)
    r = shapefile.Reader(shp, encoding=enc)
    flds = [f[0] for f in r.fields[1:]]
    print(os.path.basename(shp), len(r), '개 · 좌표계', src.name, '· 항목', flds, flds and r.record(0), flush=True)
    return r, flds, tr

def fld(flds, *cands):
    for c in cands:
        for f in flds:
            if f.upper() == c.upper() or c in f: return f
    return None

def proj_geom(g, tr):
    def ring(rr): return [list(map(lambda v: round(v, 6), tr.transform(x, y))) for x, y in rr]
    if g['type'] == 'Polygon': return {'type': 'Polygon', 'coordinates': [ring(r) for r in g['coordinates']]}
    if g['type'] == 'MultiPolygon': return {'type': 'MultiPolygon', 'coordinates': [[ring(r) for r in p] for p in g['coordinates']]}
    if g['type'] == 'Point': return {'type': 'Point', 'coordinates': list(tr.transform(*g['coordinates'][:2]))}
    return None

def main():
    zf, zn = download(DS['zone']); lf, ln = download(DS['link']); pf, pn = download(DS['loc'])
    # 학교 위치
    import csv
    loc = {}
    R = read_shp(pf)
    if R:
        r, flds, tr = R
        fid = fld(flds, 'SCHUL_ID', '학교ID', 'SCHOOL_ID', 'ID')
        for s in r.iterShapeRecords():
            g = proj_geom(s.shape.__geo_interface__, tr)
            if not g: continue
            c = g['coordinates'] if g['type'] == 'Point' else shape(g).representative_point().coords[0]
            loc[str(s.record[fid])] = [round(c[0], 6), round(c[1], 6)]
    else:
        rows = list(csv.DictReader(io.StringIO(dec(open(files(pf, '.csv')[-1], 'rb').read()))))
        print('학교 위치 csv', list(rows[0].keys()), flush=True)
        ks = next(k for k in rows[0] if '학교ID' in k); ky = next(k for k in rows[0] if '위도' in k); kx = next(k for k in rows[0] if '경도' in k)
        for x in rows:
            try: loc[x[ks].strip()] = [round(float(x[kx]), 6), round(float(x[ky]), 6)]
            except Exception: pass
    print('학교 위치', len(loc), flush=True)
    # 학구 → 학교
    csvf = files(lf, '.csv')[-1]
    rows = list(csv.DictReader(io.StringIO(dec(open(csvf, 'rb').read()))))
    print('연계정보', len(rows), list(rows[0].keys()) if rows else '', flush=True)
    k_h = next(k for k in rows[0] if '학구ID' in k or k.upper() == 'HAKGUDO_ID')
    k_s = next(k for k in rows[0] if '학교ID' in k)
    k_n = next(k for k in rows[0] if '학교명' in k)
    k_g = next((k for k in rows[0] if '학교급' in k), None)
    H = {}
    for x in rows:
        if k_g and x[k_g] and '초' not in x[k_g]: continue
        H.setdefault(x[k_h].strip(), []).append([x[k_n].strip(), x[k_s].strip()])
    # 통학구역
    r, flds, tr = read_shp(zf)
    f_id = fld(flds, 'HAKGUDO_ID', '학구ID', 'ID'); f_nm = fld(flds, 'HAKGUDO_NM', '학구명', 'NM'); f_k = fld(flds, 'HAKGUDO_GB', '학구분류', 'GB')
    f_sd = fld(flds, 'SD_CD', '시도코드', 'SIDO')
    Z = []; geoms = []
    for s in r.iterShapeRecords():
        g = proj_geom(s.shape.__geo_interface__, tr)
        if not g: continue
        G = shape(g).buffer(0).simplify(0.00004, preserve_topology=True)
        if G.is_empty: continue
        rec = dict(zip(flds, s.record))
        hid = str(rec.get(f_id, '')).strip()
        sch = [[n, *(loc.get(sid) or [None, None])] for n, sid in H.get(hid, [])]
        sd = str(rec.get(f_sd) or '')[:2] if f_sd else ''
        if not sd:
            c = G.representative_point(); sd = '%.0f_%.0f' % (c.x, c.y)
        kind = str(rec.get(f_k, '') or '')
        gm = mapping(G)
        polys = [gm['coordinates']] if gm['type'] == 'Polygon' else gm['coordinates']
        Z.append({'i': hid, 'n': str(rec.get(f_nm, '') or '').strip(), 'k': kind, 'sd': sd, 's': sch,
                  'c': [[[round(x, 5), round(y, 5)] for x, y in ring] for p in polys for ring in p[:1]]})
        geoms.append(G)
    print('통학구역', len(Z), '학교 없는 구역', sum(1 for z in Z if not z['s']), flush=True)
    od = os.path.join(ROOT, 'data', 'eszone'); os.makedirs(od, exist_ok=True)
    for f in glob.glob(os.path.join(od, '*.json')): os.remove(f)
    by = {}
    for z in Z: by.setdefault(z['sd'], []).append({k: v for k, v in z.items() if k != 'sd'})
    ref = re.search(r'(\d{8})', zn); ref = ref.group(1) if ref else datetime.date.today().strftime('%Y%m%d')
    for sd, L in by.items():
        json.dump({'ref': ref, 'z': L}, open(os.path.join(od, f'{sd}.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    # 시도별 범위(지도가 화면에 필요한 파일만 받게)
    idx = {}
    for z, G in zip(Z, geoms):
        b = G.bounds; e = idx.setdefault(z['sd'], list(b))
        idx[z['sd']] = [min(e[0], b[0]), min(e[1], b[1]), max(e[2], b[2]), max(e[3], b[3])]
    json.dump({'ref': ref, 'src': zn, 'b': {k: [round(v, 4) for v in b] for k, b in idx.items()}}, open(os.path.join(od, 'index.json'), 'w'), ensure_ascii=False)
    # 단지 → 배정 초등학교 (학구분류 0=통학구역, 1=공동통학구역)
    import math
    try: KA = json.load(open(os.path.join(ROOT, 'data', 'kapt.json'), encoding='utf-8'))['k']
    except Exception: KA = {}
    tree = STRtree(geoms); S = []; SI = {}; out = {}; hit = 0; n = 0
    def sid(t):
        k = (t[0], t[1], t[2])
        if k not in SI: SI[k] = len(S); S.append([t[0], t[1], t[2]])
        return SI[k]
    for ln_ in open(os.path.join(ROOT, 'data', 'apt.json'), encoding='utf-8'):
        ln_ = ln_.strip().rstrip(',')
        if not ln_.startswith('["'): continue
        try: a = json.loads(ln_)
        except Exception: continue
        if not isinstance(a[1], (int, float)): continue
        n += 1; P = Point(a[1], a[2]); e = []; jn = ''; jj = []
        for gi in tree.query(P):
            gi = int(gi)
            if not geoms[gi].contains(P): continue
            z = Z[gi]; joint = z['k'] == '1' or '공동' in z['n'] or '광역' in z['n']
            sc = [sid(t) for t in z['s'] if t[1] is not None]
            if joint:
                jn = jn or z['n']; jj += [x for x in sc if x not in jj]
            else:
                e += [x for x in sc if x not in e]
        # 단지 대표점에서 단지 크기(K-apt 세대수로 어림한 반지름) 안에 다른 통학구역이 걸치면(큰 단지는 동마다 다를 수 있음) 그 학교도 적어 둠
        bb = []
        if e:
            h = (KA.get(f'{a[4]}|{a[5]}') or KA.get(f'{a[4]}|{a[5]}|{a[0]}') or [0])[0]
            rm = min(450, max(40, (h * 40 / 3.1416) ** .5)) if h else 40   # 세대당 대지 약 40㎡로 단지 반지름 어림
            Q = P.buffer(rm / 100000)   # 위도 37° 부근 경도·위도 1e-5도 ≈ 0.9~1.1m
            for gi in tree.query(Q):
                gi = int(gi); z = Z[gi]
                if z['k'] == '1' or '공동' in z['n'] or geoms[gi].contains(P) or not geoms[gi].intersects(Q): continue
                bb += [x for x in (sid(t) for t in z['s'] if t[1] is not None) if x not in e and x not in bb]
        if e or jj:
            hit += 1; out[f'{a[0]}|{a[5]}'] = [e, jn, [x for x in jj if x not in e]] + ([bb] if bb else [])
    json.dump({'ref': ref, 'src': zn, 's': S, 'a': out}, open(os.path.join(ROOT, 'data', 'apt_esch.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'단지 {n} 중 배정 초등학교 찾음 {hit} · 공동통학구역 안 {sum(1 for v in out.values() if v[2])}', flush=True)

if __name__ == '__main__':
    main()
