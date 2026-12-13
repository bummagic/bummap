#!/usr/bin/env python3
"""청약홈 APT 분양 단지 — 최근 2년 모집공고 + 주택형별 분양가 + 청약 경쟁률.

출처(공공데이터포털, 자동승인, 키: Secret DATA_GO_KR_KEY)
  - 한국부동산원_청약홈 분양정보 조회 서비스(15098547): /ApplyhomeInfoDetailSvc/v1/getAPTLttotPblancDetail, getAPTLttotPblancMdl
  - 한국부동산원_청약홈 청약접수 경쟁률 및 특별공급 신청현황 조회 서비스(15098905): /ApplyhomeInfoCmpetRtSvc/v1/getAPTLttotPblancCmpet
위치: 공급위치(HSSPLY_ADRES)를 브이월드 지오코더로 찾고(해외 서버라 막히면 건너뜀), 모르는 주소는 pipeline/apply_loc.json에 모아 내장 브라우저로 채움.
결과 data/apply.json
  {"ref":날짜,"a":[[단지명, 경도, 위도, 공급위치, 모집공고일, 청약 시작, 당첨 발표, 입주 예정(YYYYMM), 총 공급 세대, 시행사, 시공사, 공고 URL,
                   [[주택형, 공급면적, 일반공급 세대, 분양 최고가(만원), 1순위 경쟁률(해당지역), 1순위 접수 건수], ...]], ...]}
"""
import os, sys, json, re, time, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
if not KEY: sys.exit('DATA_GO_KR_KEY 없음')
KST = timezone(timedelta(hours=9)); TODAY = datetime.now(KST).date()
SINCE = (TODAY - timedelta(days=int(os.environ.get('APPLY_DAYS', '730')))).isoformat()
BASE = 'https://api.odcloud.kr/api'

def get(path, params):
    q = urllib.parse.urlencode(params, safe=':[]')
    u = f'{BASE}{path}?{q}&serviceKey={KEY}'
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'bummap'}), timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:300]
            if e.code in (401, 403): raise SystemExit(f'{e.code} — 청약홈 API 활용신청(승인) 확인 필요: {body}')
            print('  HTTP', e.code, body[:120], flush=True); time.sleep(3 + 3 * t)
        except Exception as e:
            print('  다시', path, str(e)[:80], flush=True); time.sleep(3 + 3 * t)
    raise RuntimeError('실패 ' + path)

def all_pages(path, cond):
    out = []; page = 1
    while True:
        j = get(path, dict({'page': page, 'perPage': 1000}, **cond))
        d = j.get('data') or []
        out += d
        if page == 1 and d: print(path.split('/')[-1], '항목 예:', sorted(d[0].keys()), flush=True)
        if len(out) >= (j.get('matchCount') or j.get('totalCount') or 0) or not d: break
        page += 1
    return out

def main():
    D = all_pages('/ApplyhomeInfoDetailSvc/v1/getAPTLttotPblancDetail', {'cond[RCRIT_PBLANC_DE::GTE]': SINCE})
    print('공고', len(D), flush=True)
    M = all_pages('/ApplyhomeInfoDetailSvc/v1/getAPTLttotPblancMdl', {})
    C = all_pages('/ApplyhomeInfoCmpetRtSvc/v1/getAPTLttotPblancCmpet', {})
    print('주택형', len(M), '경쟁률', len(C), flush=True)
    keep = {d['HOUSE_MANAGE_NO'] for d in D}
    MD = {}
    for m in M:
        if m.get('HOUSE_MANAGE_NO') in keep: MD.setdefault(m['HOUSE_MANAGE_NO'], []).append(m)
    CM = {}
    for c in C:
        if c.get('HOUSE_MANAGE_NO') not in keep: continue
        if str(c.get('SUBSCRPT_RANK_CODE') or c.get('RANK') or '') not in ('1', '1순위'): continue
        rs = str(c.get('RESIDE_SECD') or c.get('RESIDNT_PRIOR_AT') or '')
        k = (c['HOUSE_MANAGE_NO'], str(c.get('HOUSE_TY', '')).strip())
        if k in CM and rs not in ('01', '1', '해당지역'): continue
        CM[k] = c
    LOCF = P('pipeline', 'apply_loc.json')
    LOC = json.load(open(LOCF)) if os.path.exists(LOCF) else {}
    VW = ''
    try: VW = re.search(r"'([^']+)'", open(P('vwkey.js')).read()).group(1)
    except Exception: pass
    fails = 0
    out = []
    for d in D:
        adr = (d.get('HSSPLY_ADRES') or '').strip()
        if adr and adr not in LOC and VW and fails < 6:
            u = 'https://api.vworld.kr/req/address?' + urllib.parse.urlencode({'service': 'address', 'request': 'getcoord', 'version': '2.0', 'crs': 'epsg:4326', 'address': adr, 'refine': 'true', 'simple': 'false', 'format': 'json', 'type': 'PARCEL', 'key': VW, 'domain': 'https://bummagic.github.io'})
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={'Referer': 'https://bummagic.github.io/bummap/'}), timeout=8) as r: j = json.loads(r.read())
                pt = j['response']['result']['point']; LOC[adr] = [round(float(pt['x']), 5), round(float(pt['y']), 5)]
            except Exception: fails += 1
        p = LOC.get(adr)
        if not p or not p[0]: continue
        H = d['HOUSE_MANAGE_NO']; ty = []
        for m in sorted(MD.get(H, []), key=lambda m: str(m.get('HOUSE_TY', ''))):
            t = str(m.get('HOUSE_TY', '')).strip(); c = CM.get((H, t), {})
            def n(v):
                try: return float(str(v).replace(',', ''))
                except Exception: return None
            ty.append([t, n(m.get('SUPLY_AR')), n(m.get('SUPLY_HSHLDCO')), n(m.get('LTTOT_TOP_AMOUNT')), str(c.get('CMPET_RATE', '') or '').strip(), n(c.get('REQ_CNT'))])
        out.append([d.get('HOUSE_NM', '').strip(), p[0], p[1], adr, d.get('RCRIT_PBLANC_DE', ''), d.get('RCEPT_BGNDE', '') or d.get('GNRL_RNK1_CRSPAREA_RCPTDE', ''), d.get('PRZWNER_PRESNATN_DE', ''),
                    str(d.get('MVN_PREARNGE_YM', '')), d.get('TOT_SUPLY_HSHLDCO'), d.get('BSNS_MBY_NM', ''), d.get('CNSTRCT_ENTRPS_NM', ''), d.get('PBLANC_URL', '') or d.get('HMPG_ADRES', ''), ty])
    need = sorted({(d.get('HSSPLY_ADRES') or '').strip() for d in D} - set(LOC) - {''})
    for a in need: LOC.setdefault(a, [None, None])
    json.dump(LOC, open(LOCF, 'w'), ensure_ascii=False, indent=0)
    out.sort(key=lambda a: a[4], reverse=True)
    json.dump({'ref': TODAY.isoformat(), 'since': SINCE, 'a': out}, open(P('data', 'apply.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'공고 {len(D)} · 지도에 {len(out)} · 위치 모름 {len(need)}', flush=True)

if __name__ == '__main__':
    main()
