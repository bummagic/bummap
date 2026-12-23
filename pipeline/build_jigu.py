# 택지·신도시 지구 경계 → data/jigu.json
# 원본: 택지정보시스템 자료제공(openapi.jigu.go.kr, 국토교통부·LX) '지구경계 [전국]' SHP(EPSG:5186)
#   = 공공데이터포털 15149148 '국토교통부_택지정보'(택지개발사업 관련 18개 법령으로 고시·공고된 전국 공공택지개발사업지구)
#   받는 법: 내장 브라우저로 openapi.jigu.go.kr → 택지정보 공간자료 → 지구경계 → 시도 '전국' → SHP EPSG:5186 (로그인 없음, 매달 갱신)
#   (Actions·작업 컨테이너에서는 그 주소가 막혀 있어 브라우저로 받아 다운로드 폴더에서 가져옴)
# usage: python3 pipeline/build_jigu.py <지구경계_전국_YYYYMMDD_5186.zip> <자료생성일 YYYY-MM-DD> <최종 고시월 YYYY-MM>
# 속성: n 지구명, c 지구코드, s 단계(DA 개발계획 RA 실시계획 SA 분양 PC 부분준공 CP 준공 — 코드정의서 bls_Code_Info_v1.1),
#       a 면적㎡, k 종류(이름으로 나눔: i 혁신도시 h 행복도시(세종) c 기업도시 p 공공주택지구 t 택지개발 u 도시개발 n 산업·업무단지 e 기타), g 신도시 세대(1·2·3, 국토교통부 발표 기준), gn 신도시 이름
import io, json, os, re, sys, zipfile
import shapefile
from pyproj import Transformer
from shapely.geometry import shape, mapping
from shapely import transform as stf
from shapely import set_precision

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
zp, REF, NTFC = sys.argv[1], sys.argv[2], sys.argv[3]
z = zipfile.ZipFile(zp)
nm = {n.rsplit('.', 1)[-1].lower(): n for n in z.namelist()}
r = shapefile.Reader(shp=io.BytesIO(z.read(nm['shp'])), shx=io.BytesIO(z.read(nm['shx'])), dbf=io.BytesIO(z.read(nm['dbf'])), encoding='cp949')
T = Transformer.from_crs(5186, 4326, always_xy=True)

# 신도시(국토교통부: 1기 5곳, 제2기 수도권·충청 12곳 molit.go.kr 정책자료 id=522·524, 3기 5곳 + 광명시흥) — 택지정보 지구명 그대로
GEN = {
    1: {'성남분당': '분당', '고양일산': '일산', '안양평촌': '평촌', '군포산본': '산본', '안양산본': '산본', '부천중동': '중동'},
    2: {'성남판교지구 택지개발사업': '판교', '화성동탄지구 택지개발사업': '동탄1', '화성동탄2 택지개발사업': '동탄2', '김포한강': '김포한강',
        '파주운정지구 택지개발사업': '파주운정', '파주운정3 택지개발사업': '파주운정3', '광교지구 택지개발사업': '광교',
        '양주신도시(옥정)택지개발사업': '양주옥정', '양주신도시(회천)택지개발사업': '양주회천', '위례 택지개발사업 예정지구': '위례',
        '고덕 국제화계획지구 및 택지개발지구': '평택고덕', '인천검단지구 택지개발지구': '인천검단', '아산탕정 택지개발사업': '아산탕정',
        '아산배방지구 택지개발사업': '아산배방', '대전도안': '대전도안'},
    3: {'남양주왕숙 공공주택지구': '남양주왕숙', '남양주왕숙2 공공주택지구': '남양주왕숙2', '하남교산 공공주택지구': '하남교산',
        '인천계양 테크노밸리 공공주택지구': '인천계양', '고양창릉 공공주택지구': '고양창릉', '부천대장 공공주택지구': '부천대장',
        '광명시흥 공공주택지구': '광명시흥'},
}
def kind(n):
    if '혁신도시' in n: return 'i'
    if '행정중심복합도시' in n: return 'h'
    if '기업도시' in n: return 'c'
    if '공공주택' in n or '국민임대' in n or '보금자리' in n: return 'p'
    if re.search(r'산업단지|산단|테크노|밸리|클러스터|물류|지식산업', n): return 'n'
    if '도시개발' in n: return 'u'
    if '택지' in n or re.fullmatch(r'[가-힣]{2,8}\d?', n): return 't'
    return 'e'

F = []
for sr in r.iterShapeRecords():
    a = sr.record.as_dict()
    try:
        g = stf(shape(sr.shape.__geo_interface__), lambda a: __import__('numpy').column_stack(T.transform(a[:, 0], a[:, 1])))
        g = set_precision(g.simplify(0.00006, preserve_topology=True), 0.00001)
    except Exception:
        continue
    if g.is_empty: continue
    n = (a.get('zoneName') or '').strip()
    p = {'n': n, 'c': a.get('zoneCode'), 's': a.get('stepCode'), 'a': round(float(str(a.get('ar') or '0').replace(',', '')) or 0), 'k': kind(n)}
    for gen, D in GEN.items():
        if n in D: p['g'] = gen; p['gn'] = D[n]
    m = json.loads(json.dumps(mapping(g)))
    F.append({'type': 'Feature', 'properties': p, 'geometry': m})

out = {'ref': REF, 'ntfc': NTFC, 'src': '택지정보시스템(국토교통부·LX) 지구경계 — 택지개발 관련 18개 법령 고시 공공택지지구', 'type': 'FeatureCollection', 'features': F}
json.dump(out, open(os.path.join(ROOT, 'data', 'jigu.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
from collections import Counter
print('지구', len(F), Counter(f['properties']['k'] for f in F), '신도시', sum('g' in f['properties'] for f in F))
