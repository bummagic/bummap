# 초·중·고 학교 위치 전국 → data/edu.json 의 "s"(학교)와 "ref"(기준일)를 바꿈. 대학("u")은 그대로 둠.
# 원본: 공공데이터포털 15021148 '전국초중등학교위치표준데이터'(한국교육시설안전원, 키 필요 없음, 반기 갱신)
#   페이지가 내려받기에 쓰는 /download/standard.json 을 그대로 불러 1,000줄씩 받는다(전체 약 1.2만 곳).
# GitHub Actions(.github/workflows/edu-std.yml)에서 1월·7월에 자동, 또는 손으로 실행.
# 학교 줄 형식(기존 build_edu.py와 같음): [이름(학교급 접미사는 ~), 유형, 위도×1e5, 경도×1e5]
#   유형 = e/m/h(초·중·고) + s(사립)/n(국립) + b(분교). 운영 중(OPER_STTUS=운영)만.
import json, os, re, sys, time, urllib.request, urllib.parse, http.cookiejar
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PK = '15021148'
CJ = http.cookiejar.CookieJar()
OP = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ))
UA = {'User-Agent': 'Mozilla/5.0 (bummap; github.com/bummagic/bummap)', 'X-Requested-With': 'XMLHttpRequest'}
PAGE = f'https://www.data.go.kr/data/{PK}/standard.do'

def get(url, tries=4):
    for t in range(tries):
        try:
            with OP.open(urllib.request.Request(url, headers={**UA, 'Referer': PAGE}), timeout=120) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:
            print('  재시도', t + 1, e, flush=True); time.sleep(5 + t * 10)
    raise SystemExit('공공데이터포털 응답 없음 — 다음에 다시: ' + url[:80])

try: get(PAGE, 1)  # 쿠키(해외 서버에서는 이 페이지가 500을 줄 때가 있어 실패해도 계속)
except SystemExit: pass
h = json.loads(get(f'https://www.data.go.kr/download/columList.json?pk={PK}&ext=JSON'))
# 페이지의 preProcessDataParam과 같은 값: 표 이름·열 목록·전체 건수
txt = json.dumps(h, ensure_ascii=False)
tbl = re.search(r'tn_pubr_[a-z_]+_svc', txt)
tbl = tbl.group(0) if tbl else 'tn_pubr_public_elesch_mskul_lc_svc'
TOT = int((re.search(r'"totalCount":\s*(\d+)', txt) or [0, 12004])[1])
COLS = ['SCHOOL_ID', 'SCHOOL_NM', 'SCHOOL_SE', 'FOND_DATE', 'FOND_TYPE', 'BNHH_SE', 'OPER_STTUS', 'LNMADR', 'RDNMADR', 'CDDC_CODE',
        'CDDC_NM', 'EDC_SPORT', 'EDC_SPORT_NM', 'CREAT_DATE', 'CHANGE_DATE', 'LATITUDE', 'LONGITUDE', 'REFERENCE_DATE']
rows, page, per = [], 1, 1000
while True:
    # 페이지(jQuery traditional)와 같은 순서·항목: colNmList…, totalCount, svcTableNm, perPage, page (totalCount가 없으면 404)
    q = [('publicDataPk', PK)] + [('colNmList', c) for c in COLS] + [('totalCount', TOT), ('svcTableNm', tbl), ('perPage', per), ('page', page)]
    a = json.loads(get('https://www.data.go.kr/download/standard.json?' + urllib.parse.urlencode(q)))
    if isinstance(a, dict): a = a.get('data') or a.get('list') or []
    rows += a
    print('쪽', page, len(a), flush=True)
    if len(a) < per or len(rows) >= TOT: break
    page += 1; time.sleep(1)
if len(rows) < 10000: raise SystemExit(f'받은 학교가 {len(rows)}곳뿐 — 원본 확인 필요(게시 안 함)')

SUF = [('초등학교', 'e'), ('중학교', 'm'), ('고등학교', 'h')]
S, ref = [], Counter()
for r in rows:
    if (r.get('OPER_STTUS') or '').strip() not in ('운영', ''): continue
    se = r.get('SCHOOL_SE') or ''
    lv = next((c for k, c in SUF if se.startswith(k[0])), None)
    if not lv: continue
    try: la, lo = float(r['LATITUDE']), float(r['LONGITUDE'])
    except Exception: continue
    if not (33 < la < 39 and 124 < lo < 132): continue
    nm = (r.get('SCHOOL_NM') or '').strip()
    for k, c in SUF:
        if nm.endswith(k): nm = nm[:-len(k)] + '~'; break
    ty = lv + ('s' if '사립' in (r.get('FOND_TYPE') or '') else 'n' if '국립' in (r.get('FOND_TYPE') or '') else '') + ('b' if '분교' in (r.get('BNHH_SE') or '') else '')
    S.append([nm, ty, round(la * 1e5), round(lo * 1e5)])
    ref[r.get('REFERENCE_DATE') or ''] += 1
S.sort(key=lambda x: (x[2], x[3]))
P = os.path.join(ROOT, 'data', 'edu.json')
E = json.load(open(P, encoding='utf-8'))
E['s'] = S
E['ref'] = ref.most_common(1)[0][0] or E.get('ref')
E['src'] = '전국초중등학교위치표준데이터(공공데이터포털 15021148) 전국 · 대학은 OSM(8개 시도)'
json.dump(E, open(P, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('학교', len(S), Counter(x[1][0] for x in S), '기준일', E['ref'])
