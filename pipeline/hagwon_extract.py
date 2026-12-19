# 상가(상권)정보 ZIP → raw/hagwon_kr.txt (학원만: 상호명(+지점명)\t분류\t위도e5\t경도e5\t건물명\t행정동명)
# usage: REGIONS=all python3 hagwon_extract.py <상가정보.zip> raw/hagwon_kr.txt
# 분류: a 입시·교과학원, f 외국어학원, p 음악·미술·태권도/무술·기타 예술/스포츠 교육기관, c 컴퓨터 학원·전문자격/고시학원
# 2026-09판부터 광주·전남이 '전남광주' 파일 하나로 나옴(전남광주통합특별시) → 광주나 전남이 대상이면 함께 읽음
import zipfile, io, csv, sys
from regions import SHORT
KEEP = list(SHORT) + (['전남광주'] if ('광주' in SHORT or '전남' in SHORT) else [])
CL = {'입시·교과학원': 'a', '외국어학원': 'f', '음악학원': 'p', '미술학원': 'p', '태권도/무술학원': 'p', '기타 예술/스포츠 교육기관': 'p',
      '컴퓨터 학원': 'c', '전문자격/고시학원': 'c'}
z = zipfile.ZipFile(sys.argv[1]); n = 0
with open(sys.argv[2], 'w', encoding='utf-8') as f:
    for nm in z.namelist():
        if not any('_' + k + '_' in nm for k in KEEP): continue
        r = csv.reader(io.TextIOWrapper(z.open(nm), encoding='utf-8-sig')); h = next(r); I = {k: h.index(k) for k in h}
        for row in r:
            k = CL.get(row[I['상권업종소분류명']])
            if not k: continue
            try: la, lo = float(row[I['위도']]), float(row[I['경도']])
            except ValueError: continue
            name = (row[I['상호명']] + (' ' + row[I['지점명']] if row[I['지점명']] else '')).replace('\t', ' ')
            f.write(f"{name}\t{k}\t{round(la*1e5)}\t{round(lo*1e5)}\t{row[I['건물명']].replace(chr(9),' ')}\t{row[I['행정동명']]}\n"); n += 1
print('학원', n, file=sys.stderr)
