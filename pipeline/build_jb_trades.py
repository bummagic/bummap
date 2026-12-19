#!/usr/bin/env python3
"""서울 정비구역 안 빌라(연립·다세대) 매매 실거래 — 구역 카드의 '구역 안 실거래·대지지분 평당가'.

출처: 국토교통부 연립다세대 매매 실거래가(RTMSDataSvcRHTrade2) — 법정동·지번·전용·대지권면적·층·건축년도·금액
키:   Secret DATA_GO_KR_KEY 로 '국토교통부_연립다세대 매매 실거래가 자료' 활용신청 필요
구역 매칭: pipeline/build_old.py 가 만든 구역 안 지번 목록(pipeline/jb_parcels.json, 국토부 건물 지번)과 법정동·지번이 같은 거래.
단독·다가구 실거래는 지번 일부가 가려져(예: 1**) 구역에 붙일 수 없어 넣지 않음.
원본 월 묶음은 Actions 캐시(JBRT 폴더), 최근 3개월은 매번 다시 받고 36개월까지 빈 달을 채움.
출력: data/jb_tr.json {"ref": 날짜, "z": {구역 번호: [[계약일, 연/다, 금액(만원), 전용㎡, 대지권㎡, 층, 건축년도, 이름], ...]}}
"""
import json, os, re, time, datetime, urllib.parse, urllib.request, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
RTD = os.environ.get('JBRT', os.path.join(ROOT, 'jbrt'))
MONTHS = int(os.environ.get('JB_MONTHS', '36'))
MAXCALL = int(os.environ.get('JB_CALLS', '3000'))
URL = 'https://apis.data.go.kr/1613000/RTMSDataSvcRHTrade2/getRTMSDataSvcRHTrade2'  # 2026 판올림(옛 주소는 403)
calls = 0

def get(sgg, ym, page):
    global calls
    calls += 1
    q = {'LAWD_CD': sgg, 'DEAL_YMD': ym, 'pageNo': page, 'numOfRows': 1000}
    for t in range(4):
        try:
            with urllib.request.urlopen(f'{URL}?serviceKey={KEY}&' + urllib.parse.urlencode(q), timeout=40) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code == 403:
                raise SystemExit('403 Forbidden — 공공데이터포털에서 이 키로 연립다세대 매매 실거래가 API 활용신청(승인)이 필요합니다')
            print('  재시도', sgg, ym, e, flush=True); time.sleep(3 + 4 * t)
        except Exception as e:
            print('  재시도', sgg, ym, e, flush=True); time.sleep(3 + 4 * t)
    return ''

def tag(it, k):
    m = re.search(f'<{k}>(.*?)</{k}>', it, re.S)
    return (m.group(1) if m else '').strip()

def num(s):
    try: return float(str(s).replace(',', ''))
    except Exception: return 0.0

def month(sgg, ym):
    rows = []; page = 1
    while True:
        x = get(sgg, ym, page)
        code = tag(x, 'resultCode')
        if code not in ('00', '000'):
            print('  오류', sgg, ym, code, tag(x, 'resultMsg') or x[:160].replace('\n', ' '), flush=True)
            return None
        items = re.findall(r'<item>(.*?)</item>', x, re.S)
        for it in items:
            if tag(it, 'cdealType') == 'O': continue      # 해제된 거래
            ymd = int(tag(it, 'dealYear') + tag(it, 'dealMonth').zfill(2) + tag(it, 'dealDay').zfill(2) or 0)
            rows.append([tag(it, 'umdNm'), tag(it, 'jibun'), ymd, '다' if '다세대' in tag(it, 'houseType') else '연',
                         int(num(tag(it, 'dealAmount'))), round(num(tag(it, 'excluUseAr')), 2), round(num(tag(it, 'landAr')), 2),
                         int(num(tag(it, 'floor'))), int(num(tag(it, 'buildYear'))), tag(it, 'mhouseNm')])
        tot = int(num(tag(x, 'totalCount')))
        if page * 1000 >= tot or not items: break
        page += 1
    return rows

def main():
    if not KEY:
        print('DATA_GO_KR_KEY 없음 — 건너뜀'); return
    os.makedirs(RTD, exist_ok=True)
    P = json.load(open(os.path.join(ROOT, 'pipeline', 'jb_parcels.json')))
    idx = {}
    for zi, L in P.items():
        for k in L: idx.setdefault(k, []).append(zi)
    sggs = sorted({str(c) for c in json.load(open(os.path.join(ROOT, 'pipeline', 'sgg_all.json'))) if str(c).startswith('11')}) \
        if os.path.exists(os.path.join(ROOT, 'pipeline', 'sgg_all.json')) else []
    if not sggs:
        sggs = ['11110', '11140', '11170', '11200', '11215', '11230', '11260', '11290', '11305', '11320', '11350', '11380', '11410',
                '11440', '11470', '11500', '11530', '11545', '11560', '11590', '11620', '11650', '11680', '11710', '11740']
    t = datetime.date.today().replace(day=1); yms = []
    for i in range(MONTHS):
        y, m = t.year, t.month - i
        while m <= 0: m += 12; y -= 1
        yms.append(f'{y}{m:02d}')
    ok = 0
    for k, ym in enumerate(yms):
        for s in sggs:
            p = os.path.join(RTD, f'{s}_{ym}.json')
            if os.path.exists(p) and k >= 3: continue
            if calls >= MAXCALL: break
            r = month(s, ym)
            if r is None:
                if calls <= 3: print('첫 호출부터 오류 — 활용신청 확인 필요'); return
                continue
            json.dump(r, open(p, 'w'), ensure_ascii=False); ok += 1
    Z = {}
    for ym in yms:
        for s in sggs:
            p = os.path.join(RTD, f'{s}_{ym}.json')
            if not os.path.exists(p): continue
            for umd, jb, ymd, ty, pr, ex, la, fl, by, nm in json.load(open(p)):
                for zi in idx.get(f'{umd}|{jb}', ()):
                    Z.setdefault(zi, []).append([ymd, ty, pr, ex, la, fl, by, nm])
    for v in Z.values(): v.sort(key=lambda x: -x[0])
    json.dump({'ref': datetime.date.today().isoformat(), 'months': MONTHS, 'z': Z}, open(os.path.join(ROOT, 'data', 'jb_tr.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
    print(f'받은 달 묶음 {ok} · 호출 {calls} · 거래 있는 구역 {len(Z)} · 거래 {sum(len(v) for v in Z.values())}')

if __name__ == '__main__':
    main()
