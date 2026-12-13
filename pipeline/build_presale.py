#!/usr/bin/env python3
"""아파트 분양권·입주권 전매 실거래가 — 입주 전 신축 단지 시세.

출처: 국토교통부_아파트 분양권전매 실거래가 자료(공공데이터포털 15126471, RTMSDataSvcSilvTrade, 자동승인)
키: 저장소 Secret DATA_GO_KR_KEY(어디에도 쓰지 않음)
받기: 전국 시군구(pipeline/sgg_all.json) × 최근 12개월. (시군구, 월)마다 RTDIR 캐시, 매일 최근 2개월만 다시 받음.
위치: pipeline/apt_loc.json(실거래 단지 좌표, '시군구|동 지번')과 같은 열쇠로 붙임. 모르는 주소는 pipeline/presale_need.json(내장 브라우저 지오코딩용).
결과 data/presale.json
  {"ref":날짜,"from":"YYYYMM","to":"YYYYMM",
   "a":[[단지명, 경도, 위도, 시군구, "동 지번", 거래 수, [[계약일 YYYYMMDD, 전용㎡, 층, 가격(만원), 구분(분/입)], ...최근 40건]], ...]}
"""
import os, sys, json, time, threading, urllib.request, urllib.parse, urllib.error, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
if not KEY: sys.exit('DATA_GO_KR_KEY 없음')
RTDIR = os.environ.get('RTDIR', P('rtcache_presale')); os.makedirs(RTDIR, exist_ok=True)
KST = timezone(timedelta(hours=9)); TODAY = datetime.now(KST).date()
OP = 'RTMSDataSvcSilvTrade/getRTMSDataSvcSilvTrade'
NM = int(os.environ.get('PRESALE_MONTHS', '12'))
MAXCALL = 9000
T0 = time.time(); BUDGET = float(os.environ.get('PRESALE_BUDGET_MIN', '35')) * 60   # 이 시간이 지나면 새로 받지 않고 캐시만 씀(다음 실행에서 이어 받음)

def months(n):
    y, m = TODAY.year, TODAY.month; o = []
    for _ in range(n):
        o.append(f'{y}{m:02d}'); m -= 1
        if m == 0: m = 12; y -= 1
    return o[::-1]
MS = months(NM)
SGG = sorted(json.load(open(P('pipeline', 'sgg_all.json'))))
calls = [0]; lock = threading.Lock(); last = [0.0]

def call(sgg, ym, page):
    with lock:
        if calls[0] >= MAXCALL: raise RuntimeError('하루 상한')
        calls[0] += 1
        w = 0.12 - (time.time() - last[0])
        if w > 0: time.sleep(w)
        last[0] = time.time()
    url = f'https://apis.data.go.kr/1613000/{OP}?serviceKey={KEY}&' + urllib.parse.urlencode({'LAWD_CD': sgg, 'DEAL_YMD': ym, 'pageNo': page, 'numOfRows': 1000})
    for t in range(4):
        try:
            with urllib.request.urlopen(url, timeout=15) as r: txt = r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code == 403: raise SystemExit('403 Forbidden — 분양권전매 실거래가 API 활용신청(승인)이 필요하거나 아직 반영 전')
            time.sleep(2 + 2 * t); continue
        except Exception:
            time.sleep(2); continue
        if 'SERVICE_KEY_IS_NOT_REGISTERED' in txt or 'SERVICE_ACCESS_DENIED' in txt: raise SystemExit('키 미등록/활용신청 안 됨: ' + txt[:200])
        if 'LIMITED_NUMBER_OF_SERVICE_REQUESTS' in txt: raise RuntimeError('하루 한도 초과')
        try: return ET.fromstring(txt)
        except ET.ParseError: time.sleep(2)
    raise RuntimeError(f'{sgg} {ym} p{page} 실패')

def fetch(sgg, ym):
    f = os.path.join(RTDIR, f'{sgg}_{ym}.json')
    if os.path.exists(f) and (ym not in MS[-2:] or time.time() - T0 > BUDGET):
        return json.load(open(f))
    if time.time() - T0 > BUDGET: return None
    rows = []; page = 1
    while True:
        x = call(sgg, ym, page)
        items = x.findall('.//item'); tot = int(x.findtext('.//totalCount') or 0)
        for it in items: rows.append({c.tag: (c.text or '').strip() for c in it})
        if page * 1000 >= tot or not items: break
        page += 1
    json.dump(rows, open(f, 'w'), ensure_ascii=False)
    return rows

def main():
    jobs = [(s, m) for m in MS[::-1] for s in SGG]; R = []; first = [True]; done = [0]; skipped = [0]   # 최근 달부터
    def one(j):
        try:
            rows = fetch(*j)
        except SystemExit: raise
        except Exception as e:
            print('실패', j, str(e)[:80], flush=True); return
        if rows is None: skipped[0] += 1; return
        done[0] += 1
        if done[0] % 300 == 0: print(f'  {done[0]}/{len(jobs)} 호출 {calls[0]} {int(time.time()-T0)}초', flush=True)
        for r in rows:
            if first[0]: first[0] = False; print('항목 예:', sorted(r.keys()), flush=True)
            R.append((j[0], r))
    with ThreadPoolExecutor(6) as ex: list(ex.map(one, jobs))
    print('호출', calls[0], '거래', len(R), '시간 넘어 건너뜀', skipped[0], flush=True)
    LOC = json.load(open(P('pipeline', 'apt_loc.json')))
    G = {}
    for sgg, r in R:
        nm = r.get('aptNm', '').strip(); umd = r.get('umdNm', '').strip(); jb = r.get('jibun', '').strip()
        if not nm: continue
        k = (sgg, (umd + ' ' + jb).strip(), nm)
        try:
            ymd = int(r.get('dealYear', '0') + r.get('dealMonth', '0').zfill(2) + r.get('dealDay', '0').zfill(2))
            pr = int(float(r.get('dealAmount', '0').replace(',', '')))
            ar = round(float(r.get('excluUseAr', '0')), 2)
        except Exception: continue
        if r.get('cdealType', '').strip(): continue   # 해제(취소)된 거래 제외
        fl = r.get('floor', '').strip(); gb = r.get('ownershipGbn', '').strip()[:1]
        G.setdefault(k, []).append([ymd, ar, int(fl) if fl.lstrip('-').isdigit() else None, pr, gb])
    out = []; need = {}
    for (sgg, addr, nm), T in G.items():
        p = LOC.get(f'{sgg}|{addr}')
        if not p:
            need[f'{sgg}|{addr}'] = nm; continue
        T.sort(reverse=True)
        out.append([nm, p[0], p[1], sgg, addr, len(T), T[:40]])
    out.sort(key=lambda a: -a[5])
    json.dump({'ref': TODAY.isoformat(), 'from': MS[0], 'to': MS[-1], 'a': out}, open(P('data', 'presale.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(sorted(need.items()), open(P('pipeline', 'presale_need.json'), 'w'), ensure_ascii=False, indent=0)
    print(f'단지 {len(G)} · 위치 붙음 {len(out)} · 위치 모름 {len(need)}', flush=True)

if __name__ == '__main__':
    main()
