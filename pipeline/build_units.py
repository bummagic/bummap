#!/usr/bin/env python3
"""아파트 동별 세대 타입(전용면적별 세대 수) — 건축물대장 전유공용면적으로 만든다(먼저 서울).

출처: 국토교통부 건축HUB 건축물대장정보 서비스(공공데이터포털 15134735)
      getBrExposPubuseAreaInfo(전유공용면적) — 동명칭·호명칭·층·전유/공용 구분·면적·주용도
키:   저장소 Secret DATA_GO_KR_KEY (같은 키로 '건축HUB 건축물대장정보 서비스' 활용신청 필요)

1) 지번 → 법정동코드: 실거래가 상세 API(RTMSDataSvcAptTradeDev)가 주는 umdCd 로 (시군구, 동 이름)→법정동코드 표를 만든다.
2) data/apt.json 의 서울 단지마다 대지 지번(본번·부번)으로 전유공용면적을 받아 '전유' 줄만 모아
   동별로 전용면적(소수 둘째 자리)마다 세대 수·최저·최고층을 센다.
3) 결과: data/units/<시군구코드>.json  {"단지 이름|동 지번": {"동명칭": [[전용면적, 세대 수, 최저층, 최고층], ...]}}
   하루 호출 한도 안에서 큰 단지부터 이어서 채우고(이미 받은 단지는 건너뜀), 매주 한 번은 오래된 것부터 다시 받는다.
"""
import json, os, re, sys, threading, time, urllib.parse, urllib.request, urllib.error, glob, datetime

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
LIMIT = int(os.environ.get('UNIT_CALLS', '9000'))   # 이번 실행 최대 호출 수
SIDO = os.environ.get('UNIT_SIDO', '11')            # 먼저 서울
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'units')
HUB = 'https://apis.data.go.kr/1613000/BldRgstHubService/getBrExposPubuseAreaInfo'
RT = 'https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev'
calls = 0
T_END = time.time() + float(os.environ.get('UNIT_TBUDGET', '250')) * 60   # 이 시간이 되면 멈추고 저장(전에는 5시간 제한에 걸려 한 건도 못 남김)
LK = threading.Lock()
FAILS = 0   # 응답이 아예 없던 요청 수(연속) — 많으면 그날은 끝냄

def get(url, tries=3):
    global calls, FAILS
    for t in range(tries):
        if time.time() > T_END or FAILS >= 40: return ''
        try:
            with LK: calls += 1
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'bummap/1.0'}), timeout=60) as r:
                x = r.read().decode('utf-8', 'replace'); FAILS = 0
                return x
        except urllib.error.HTTPError as e:
            if e.code == 403:   # 활용신청 안 됨 — 기다려도 소용없음
                raise SystemExit('403 Forbidden — 공공데이터포털에서 이 키로 해당 API 활용신청(승인)이 필요합니다: ' + url.split('?')[0])
            print('  재시도', t + 1, e, flush=True); time.sleep(3 + t * 5)
        except Exception as e:
            FAILS += 1
            if t: print('  재시도', t + 1, e, flush=True)
            time.sleep(1 + t * 5)
    return ''

def umd_table(sggs):
    """(시군구, 법정동 이름) → 법정동코드 5자리 — 실거래 API 응답의 umdCd"""
    cache = os.path.join(OUT, '_umd.json')
    T = json.load(open(cache)) if os.path.exists(cache) else {}
    ym = (datetime.date.today().replace(day=1) - datetime.timedelta(days=40)).strftime('%Y%m')
    fails = 0
    for s in sggs:
        if any(k.startswith(s + '|') for k in T):
            continue
        if fails >= 8:   # 응답 자체가 8번 연속 없으면(시간 초과) 표 만들기는 여기서 멈추고, 지금까지 찾은 동 코드로 세대 타입 수집은 계속
            print('apis.data.go.kr 응답 없음(시간 초과) 8번 — 동 코드 표는 다음 실행에서 이어서', flush=True); break
        before = len(T); noresp = True
        for back in (0, 1, 2):
            y = (datetime.date.today().replace(day=1) - datetime.timedelta(days=40 + 31 * back)).strftime('%Y%m')
            x = get(f'{RT}?serviceKey={KEY}&' + urllib.parse.urlencode({'LAWD_CD': s, 'DEAL_YMD': y, 'numOfRows': 1000, 'pageNo': 1}))
            if x: noresp = False
            for it in re.findall(r'<item>(.*?)</item>', x, re.S):
                nm = re.search(r'<umdNm>(.*?)</umdNm>', it); cd = re.search(r'<umdCd>(\d+)</umdCd>', it)
                if nm and cd:
                    T[f'{s}|{nm.group(1).strip()}'] = cd.group(1)[-5:]
            if any(k.startswith(s + '|') for k in T):
                break
        # 전에는 '최근 거래가 없는 시군구'도 실패로 세어 8곳 연속이면 전체를 버리고 끝났음 → 응답이 아예 없을 때만 셈, 찾은 것은 바로 저장
        fails = fails + 1 if noresp else 0
        if len(T) > before: json.dump(T, open(cache, 'w'), ensure_ascii=False)
    if T:
        json.dump(T, open(cache, 'w'), ensure_ascii=False)
    return T

def parse_jb(jb):
    m = re.match(r'^\s*(\S+?)\s+(산\s*)?(\d+)(?:-(\d+))?', jb or '')
    if not m:
        return None
    return m.group(1), '1' if m.group(2) else '0', m.group(3).zfill(4), (m.group(4) or '0').zfill(4)

def units_of(sgg, bj, plat, bun, ji):
    rows = []; page = 1; n = 1000
    while True:
        q = {'sigunguCd': sgg, 'bjdongCd': bj, 'platGbCd': plat, 'bun': bun, 'ji': ji, 'numOfRows': n, 'pageNo': page, '_type': 'json'}
        t = get(f'{HUB}?serviceKey={KEY}&' + urllib.parse.urlencode(q))
        try:
            j = json.loads(t)
        except Exception:
            t and print('  응답 이상:', t[:200].replace('\n', ' '), flush=True); return None
        body = (j.get('response') or {}).get('body') or {}
        if (j.get('response') or {}).get('header', {}).get('resultCode') not in ('00', None):
            print('  오류:', j['response']['header'], flush=True); return None
        it = (body.get('items') or {}).get('item') or []
        if isinstance(it, dict):
            it = [it]
        rows += it
        tot = int(body.get('totalCount') or 0); got = int(body.get('numOfRows') or n)
        if page * got >= tot or not it:
            break
        page += 1
        if calls >= LIMIT or time.time() > T_END or FAILS >= 40:
            return None
    D = {}
    for r in rows:
        if str(r.get('exposPubuseGbCd')) != '1':      # 1 = 전유
            continue
        if '아파트' not in str(r.get('mainPurpsCdNm') or '') and str(r.get('mainPurpsCd')) != '02001':
            continue
        dn = str(r.get('dongNm') or '').strip() or '-'
        try:
            a = round(float(r.get('area') or 0), 2)
        except Exception:
            continue
        if a < 10:
            continue
        fl = r.get('flrNo')
        try: fl = int(fl)
        except Exception: fl = None
        k = (dn, a); v = D.setdefault(k, [0, 999, -999])
        v[0] += 1
        if fl is not None:
            v[1] = min(v[1], fl); v[2] = max(v[2], fl)
    out = {}
    for (dn, a), (c, lo, hi) in sorted(D.items(), key=lambda x: (x[0][0], x[0][1])):
        out.setdefault(dn, []).append([a, c, lo if lo != 999 else None, hi if hi != -999 else None])
    return out

def main():
    if not KEY:
        print('DATA_GO_KR_KEY 없음 — 건너뜀'); return
    os.makedirs(OUT, exist_ok=True)
    apts = []
    for ln in open(os.path.join(ROOT, 'data', 'apt.json'), encoding='utf-8'):
        ln = ln.strip().rstrip(',')
        if ln.startswith('["'):
            try:
                a = json.loads(ln)
            except Exception:
                continue
            if str(a[4]).startswith(SIDO):
                apts.append(a)
    # 큰 단지(거래 많은)부터
    apts.sort(key=lambda a: -(a[7] if len(a) > 7 and isinstance(a[7], (int, float)) else 0))
    sggs = sorted({str(a[4]) for a in apts})
    T = umd_table(sggs)
    print('단지', len(apts), '시군구', len(sggs), '법정동 코드', len(T), flush=True)
    files = {}
    def load(s):
        if s not in files:
            p = os.path.join(OUT, s + '.json')
            files[s] = json.load(open(p)) if os.path.exists(p) else {}
        return files[s]
    done = new = miss = 0
    todo = []
    for a in apts:
        s = str(a[4]); key = f'{a[0]}|{a[5]}'
        if key in load(s):
            done += 1; continue
        pj = parse_jb(a[5])
        if not pj:
            continue
        dong, plat, bun, ji = pj
        bj = T.get(f'{s}|{dong}')
        if not bj:
            miss += 1; continue
        todo.append((s, key, bj, plat, bun, ji))
    def save():
        for k, v in files.items():
            json.dump(v, open(os.path.join(OUT, k + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    # 한 요청이 20초 넘게 걸리는 날이 많아 여러 단지를 동시에 받음(하루 호출 한도는 그대로)
    it = iter(todo)
    def work():
        nonlocal new
        while calls < LIMIT and time.time() < T_END and FAILS < 40:
            with LK: x = next(it, None)
            if x is None: return
            s, key, *q = x
            r = units_of(s, *q)
            if r is None: continue
            with LK:
                files[s][key] = r; new += 1
                if new % 20 == 0:
                    save(); print(f'  {new}곳 · 호출 {calls} · 남은 시간 {round((T_END - time.time()) / 60)}분', flush=True)
    th = [threading.Thread(target=work) for _ in range(int(os.environ.get('UNIT_THREADS', '6')))]
    [t.start() for t in th]; [t.join() for t in th]
    for k, v in files.items():
        json.dump(v, open(os.path.join(OUT, k + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'새로 {new}곳 · 이미 {done}곳 · 법정동 못 찾음 {miss} · 호출 {calls}')

if __name__ == '__main__':
    main()
