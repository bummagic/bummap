#!/usr/bin/env python3
"""어린이집·유치원 위치 — 로그인·키 없이 공개된 기관 자료를 시도별로 받아 data/kids.json 을 만든다.

출처
  - 유치원: 유치원알리미(교육부·한국교육학술정보원) '공시자료 다운로드' 일반현황(JSON, 가장 최근 공시차수)
      e-childschoolinfo.moe.go.kr/download/getOpenData.do — 공공누리 제1유형(출처표시)
  - 어린이집: 어린이집정보공개포털(한국사회보장정보원) 보육정보공개 API '어린이집 기본정보' SHEET(엑셀, 매월 말일 기준)
      info.childcare.go.kr/info_html5/stat/sheet/StatCrInfoExcel.jsp — 출처 표시, 비영리 변경·자유이용
결과 data/kids.json
  {"ref":{"k":"2026년 2차","c":"2026.11"},
   "k":[[이름, 유형, 경도, 위도, 정원, 원아수], ...],            유형: 공립단설·공립병설·사립법인·사립사인 …
   "c":[[이름, 유형, 경도, 위도, 정원, 현원, 통학차량(0/1)], ...]} 유형: 국공립·사회복지법인·법인단체·민간·가정·협동·직장
"""
import io, os, re, json, time, datetime, urllib.request, urllib.parse
import xlrd, http.cookiejar
OP = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {'User-Agent': 'Mozilla/5.0 (bummap; github.com/bummagic/bummap)'}
SIDO = ['11', '12', '26', '27', '28', '30', '31', '36', '41', '43', '44', '47', '48', '50', '51', '52']   # 유치원알리미
CSIDO = ['11', '12', '26', '27', '28', '30', '31', '36', '41', '43', '44', '47', '48', '49', '51', '52']  # 어린이집포털(제주 49)


def get(url, data=None, tries=3, ref=None):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers=dict(UA, **({'Referer': ref} if ref else {})))
            with OP.open(req, timeout=180) as r:
                return r.read()
        except Exception as e:
            print('  다시', k + 1, url[:80], e, flush=True); time.sleep(5 * (k + 1))
    raise SystemExit('받기 실패: ' + url)


def fnum(v):
    try: return round(float(v), 6)
    except Exception: return None


def inum(v):
    try: return int(float(v))
    except Exception: return 0


def kinder():
    base = 'https://e-childschoolinfo.moe.go.kr'
    html = get(base + '/openData.do').decode('utf-8', 'replace')
    tm = re.findall(r'<option value="(\d{5})">(\d{4}년 \d차)</option>', html)
    if not tm: raise SystemExit('유치원 공시차수를 못 찾음')
    code, label = tm[0]
    out = []
    for sd in SIDO:
        b = get(base + '/download/getOpenData.do?' + urllib.parse.urlencode({'combineSidoName': '', 'combineSidoCode': sd, 'timingListCode': code, 'gongsiListCode': '05', 'ExcelCsv': '3'}))
        j = json.loads(b.decode('utf-8-sig'))
        H = j['header']; ix = {h: i for i, h in enumerate(H)}
        n0 = len(out)
        for r in j['body']:
            x, y = fnum(r[ix['경도']]), fnum(r[ix['위도']])
            if not x or not y or not (124 < x < 132 and 33 < y < 39): continue
            t = str(r[ix['설립유형']]).replace('(', '').replace(')', '')
            cur = sum(inum(r[ix[k]]) for k in ('만3세원아수', '만4세원아수', '만5세원아수', '혼합원아수', '특수원아수'))
            out.append([r[ix['유치원명']], t, round(x, 5), round(y, 5), inum(r[ix['인가총정원수']]), cur])
        print('유치원', sd, len(out) - n0, flush=True)
    return label, out


def dec(b):
    for e in ('utf-8', 'cp949'):
        try: return b.decode(e)
        except Exception: pass
    return b.decode('utf-8', 'replace')


def daycare():
    base = 'https://info.childcare.go.kr/info_html5/stat/sheet/'
    get('https://info.childcare.go.kr/info_html5/oais/openapi/OpenApiInfoSl.jsp', {'svcseq': '84', 'flag': 'VIEW'})
    d = datetime.date.today().replace(day=1) - datetime.timedelta(days=1)       # 지난달 말일 기준
    out = []; ym = None
    for sd in CSIDO:
        got = None
        for back in (0, 1):                                                       # 지난달이 아직 없으면 그 전달
            dd = (d.replace(day=1) - datetime.timedelta(days=1)) if back else d
            t0 = datetime.date.today()
            f = {'S_SAVENAME': '', 'flagType': '', 'flag': 'crInfo', 'exlChk': '', 'currYear': str(t0.year), 'currMon': '%02d' % t0.month, 'std_condi': 'Y', 'wkyear': str(dd.year), 'wkmonth': '%02d' % dd.month, 'sido': sd, 'sigun': ''}
            h = dec(get(base + 'StatCrInfoResult.jsp', f, ref='https://info.childcare.go.kr/info_html5/oais/openapi/OpenApiInfoSl.jsp'))
            m = re.search(r'총\s*건수\s*:\s*([\d,]+)', h)
            if not m: print('  ', sd, dd, re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))[:300], flush=True)
            n = int(m.group(1).replace(',', '')) if m else 0
            if n:
                g = {'flag': 'crInfo', 'std_condi': 'Y', 'sido': sd, 'sigun': '', 'wkyear': f['wkyear'], 'wkmonth': f['wkmonth'], 'total': str(n), 'offset': '', 'limit': '10', 'exlChk': 'Y'}
                got = (get(base + 'StatCrInfoExcel.jsp', g, ref=base + 'StatCrInfoResult.jsp'), dd); break
        if not got:
            print('어린이집', sd, '자료 없음', flush=True); continue
        b, dd = got; ym = ym or dd
        sh = xlrd.open_workbook(file_contents=b).sheet_by_index(0)
        hr = next(i for i in range(min(10, sh.nrows)) if '어린이집명' in [str(c).strip() for c in sh.row_values(i)])
        H = [str(c).strip() for c in sh.row_values(hr)]; ix = {h: i for i, h in enumerate(H)}
        n0 = len(out)
        for i in range(hr + 1, sh.nrows):
            r = sh.row_values(i)
            if str(r[ix['운영현황']]).strip() not in ('정상', '재개'): continue
            x, y = fnum(r[ix['경도']]), fnum(r[ix['위도']])
            if not x or not y or not (124 < x < 132 and 33 < y < 39): continue
            t = str(r[ix['어린이집유형구분']]).strip().replace('법인·단체등', '법인단체').replace('사회복지법인', '사회복지법인')
            bus = 1 if str(r[ix.get('통학차량운영여부', 0)]).strip() == '운영' else 0
            out.append([str(r[ix['어린이집명']]).strip(), t, round(x, 5), round(y, 5), inum(r[ix['정원수']]), inum(r[ix['현원수']]), bus])
        print('어린이집', sd, len(out) - n0, flush=True)
    return (f'{ym.year}.{ym.month:02d}' if ym else ''), out


def main():
    kl, K = kinder()
    cl, C = daycare()
    if len(K) < 3000 or len(C) < 10000:
        raise SystemExit(f'건수가 너무 적음: 유치원 {len(K)} 어린이집 {len(C)} — 저장 안 함')
    json.dump({'ref': {'k': kl, 'c': cl}, 'k': K, 'c': C}, open(os.path.join(ROOT, 'data', 'kids.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'유치원 {len(K)}곳({kl}) · 어린이집 {len(C)}곳({cl} 말일)', flush=True)


if __name__ == '__main__':
    main()
