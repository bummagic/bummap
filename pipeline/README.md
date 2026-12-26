# 사이버 임장지도 (구 전국 규제지역·철도·고속도로 지도) — 정기 업데이트 런북

대상 아티팩트: slug `debdbe3c-466e-42f4-b2ed-73ea93bf6edc` (https://claude.ai/artifact/UWHvcGvhKkYKYSgm6baSGB)
파이프라인 파일은 이 프로젝트의 `kr-map/` 문서에 있다: README.md, index.tpl.html, gen.py, build_rail.py, build_hwy.py, build_edu.py, build_hagwon.py, build_pop.py, build_bld.py, build_road.py, build_shop.py, build_shop_zone.py, shop_extract.py, bld.tpl.html, osm_raw.json, muninames_kr.json, overpass_hwy.js, CHANGELOG.md

## 작업 폴더 준비 (매번 새 세션)
1. `mkdir -p ~/krmap/data && cd ~/krmap`
2. Projects 도구로 `kr-map/` 문서 9개를 읽어 같은 이름의 파일로 저장 (index.tpl.html, gen.py, build_rail.py, build_hwy.py, osm_raw.json, muninames_kr.json, overpass_hwy.js, README.md, CHANGELOG.md).
   - Projects 도구를 쓸 수 없으면 같은 파일이 아티팩트의 `pipeline/` 폴더에도 있다: `read_file(slug, paths=["pipeline/index.tpl.html", "pipeline/gen.py.txt", "pipeline/build_rail.py.txt", "pipeline/build_hwy.py.txt", "pipeline/osm_raw.json", "pipeline/muninames_kr.json", "pipeline/overpass_hwy.js.txt", "pipeline/CHANGELOG.md"])` 후 `.txt`를 뗀 이름으로 저장.
   - 템플릿·스크립트·CHANGELOG를 고치면 프로젝트 문서와 아티팩트 `pipeline/`(같은 publish_files 호출에 포함) 양쪽을 갱신한다.
3. 아티팩트 현재 데이터 받기: `mcp__claude-artifacts__read_file(slug, paths=["data/hwy.json"])` → `data/hwy.json`에 저장. (sub.json·terrain.json·water.json은 다시 만들지 않으므로 받지 않아도 된다. 게시는 patch 모드라 그대로 유지된다.)
4. `git clone --depth 1 https://github.com/plazalabs/kr-rail-map.git` (GitHub는 컨테이너에서 접근 가능)

## A. 규제지역 (매월)
- WebSearch로 최근 소식 확인: "조정대상지역 지정 해제", "투기과열지구 지정", "토지거래허가구역 연장 해제", "부동산 대책" (최근 한 달). 국토교통부·정책브리핑·주요 언론으로 교차 확인.
- 특히 서울 25개구+경기 12곳 토지거래허가구역은 **2026.12.31 만료**, 12월 중 연장 여부 결정 예정 → 결정 내용을 반드시 반영.
- 바뀐 것이 있으면 **ml.tpl.html(새 지도 = index.html)과 index.tpl.html(이전 지도 = old.html) 두 템플릿을 똑같이** 고친다:
  - 지역 코드 배열(2013 통계청 시군구 코드 5자리 / 읍면동 7자리): `A12`(경기 3중규제 12곳), `B5`·`DT`(2026.7.1 신규: 화성 동탄구·용인 기흥구·구리시), `W5`·`BJ`(지정 거론), `FX`(외국인 토허 제외), `OLD4`(10·15 이전부터 지정된 강남·서초·송파·용산). 서울(11xxx)은 전체가 A로 처리됨(`cat` 함수).
  - 패널 문구: `const DESC`의 A/B/W 설명, 범례 `<small>` 문구, 상단 "2026년 11월 17일 기준" 날짜와 요약 수치, 하단 출처 링크.
  - 시군구 코드는 muninames_kr.json에서 이름으로 찾는다.
- 바뀐 것이 없으면 두 템플릿의 상단 "기준" 날짜만 이번 확인 날짜로 갱신.

## B. 철도 (매월)
- `python3 build_rail.py` → data/rail.json, data/stations.json (kr-rail-map 최신 + osm_raw.json 수도권 공사·계획 노선)
- 철도를 다시 만들었으면 교차점도 다시 만든다: `python3 pipeline/build_xing.py data/rail.json data/stations.json data/future.json data/xing.json` (저장소 루트에서) → data/xing.json(환승역 현재·예정, 도보 환승, 선만 교차·역 확인 필요). 지도 '후보지' 탭 '교차점 찾기'가 이 파일을 읽는다. 커밋할 때 data/xing.json도 함께 넣는다. 출력 줄 '역 정보 확인 필요'와 '환승역에 합친 확인 필요 노선'은 역 자료(future.json)에서 정차역이 빠졌을 수 있는 곳이니 보고에 적는다.
- build_rail.py의 `META`(공사·계획 노선 개통 목표 문구)는 최근 보도로 점검해 바뀐 것만 고친다(예: 개통 연기, 착공, 개통 완료 → 개통이면 META에서 빼고 kr-rail-map open 노선으로 들어오는지 확인).

## C. 고속도로 (반기: 1월·7월, 내장 브라우저 필요)
- 사용자 PC 내장 브라우저에서 `https://maps.mail.ru/osm/tools/overpass/api/status` 탭을 연다(사이트 승인 필요할 수 있음).
- overpass_hwy.js 내용을 javascript_tool로 실행 → 30~60초 간격으로 `JSON.stringify(KRH.status())` 확인(수 분~수십 분). done이면 `KRH.chunks[i]`를 순서대로 받아 그대로 이어 붙여 `hw.raw`에 저장(JSON 문자열 이스케이프 상태 그대로).
- `python3 build_hwy.py` → data/hwy.json. 노선 수가 기존(50)보다 크게 줄면 실패로 보고 기존 hwy.json 유지.
- 성공하면 D단계에서 `HWYDATE="YYYY년 M월 D일 조회"`로 gen.py를 실행하고 data/hwy.json도 함께 게시한다.
- 브라우저에 연결할 수 없으면 C는 건너뛰고 보고.

## E. 학교 (반기: 1월·7월, 내장 브라우저 + PC '다운로드' 폴더 접근 필요)
- 초·중·고: 내장 브라우저에서 `https://www.data.go.kr/data/15021148/standard.do` 열고 javascript_tool로 페이지 자체 함수 사용:
  `const m=new StdDownloadManager();const h=await m.getHeader('JSON');const p=m.preProcessDataParam(h);let all=[];for(let c=1;c<=Math.ceil(p.totalCount/p.perPage);c++){p.page=c;all=all.concat(await m.getData(p))}`
  → 주소 첫 단어가 서울특별시·경기도·인천광역시·대전광역시·세종특별자치시·충청북도·충청남도·전북특별자치도인 행만 `이름(학교급 접미사는 ~로),유형,위도×1e5,경도×1e5` 줄로 만든다. 유형 = e/m/h + (사립 s, 국립 n) + (분교 b). 데이터기준일자(REFERENCE_DATE)도 기록.
  → Blob 다운로드(a.download)로 PC 다운로드 폴더에 저장 → device_bash로 `~/mnt/Downloads`에서 최신 `.tmp`/파일 확인 → device_stage_files → `raw/schools_raw.txt`.
- 대학: maps.mail.ru Overpass 탭에서 `[out:json][timeout:180];(nwr["amenity"~"^(university|college)$"](35.25,125.8,38.4,129.0););out center tags;` → `이름\t종류\t위도×1e5\t경도×1e5` 줄로 같은 방식 저장 → `raw/uni_osm.txt`.
- `EDUDATE=YYYY-MM-DD python3 build_edu.py data/sub.json` (sub.json은 아티팩트에서 read_file) → data/edu.json. 학교 6,000개·대학 250개 이상이면 게시(data/edu.json 포함).
- 사용자 PC가 꺼져 있거나 폴더 접근이 없으면 E는 건너뛰고 보고.
- 2026-12-19부터 초·중·고는 전국 자동: pipeline/build_edu_std.py + .github/workflows/edu-std.yml(1월·7월, 키 없음 — 페이지가 쓰는 /download/standard.json을 1,000줄씩). data/edu.json의 s·ref만 바꾸고 대학(u, OSM 8개 시도)은 그대로. 위 브라우저 방법은 Actions가 막힐 때 대신.

## F. 학원 (분기: 상가(상권)정보는 분기마다 갱신 — 1·4·7·10월 반기 작업 때 함께, PC 필요)
- 2026-12-19 전국: `REGIONS=all python3 pipeline/hagwon_extract.py <상가정보.zip> raw/hagwon_kr.txt`(위 device_bash 과정을 스크립트로, 8개 시도로 돌리면 이전과 같은 86,553행) → 저장소 루트에서 `HAGDATE="2026년 9월" PYTHONPATH=pipeline python3 pipeline/build_hagwon.py` → 114,908행. 2026-09판부터 광주·전남은 '전남광주' 파일 하나(hagwon_extract·shop_extract가 함께 읽음).
- 원본: 공공데이터포털 '소상공인시장진흥공단_상가(상권)정보'(data.go.kr/data/15083033) ZIP(약 350MB, 시도별 CSV). 다운로드에 로그인이 필요하고 용량이 커서 **사용자가 자기 크롬으로 받아 다운로드 폴더에 저장**하는 방식이 가장 확실하다. 자동 실행 시에는 다운로드 폴더에 더 새 ZIP이 있을 때만 진행하고, 없으면 사용자에게 받아 달라고 보고.
- device_bash로 다운로드 폴더에서 ZIP을 열어 서울·경기·인천·대전·세종·충북·충남·전북 CSV만 읽고, 상권업종소분류명이 입시·교과학원(a)·외국어학원(f)·음악/미술/태권도·무술/기타 예술·스포츠 교육기관(p)·컴퓨터/전문자격·고시학원(c)인 행만 `상호명(+지점명)\t분류\t위도e5\t경도e5\t건물명\t행정동명` 줄로 `hagwon_kr.txt`에 쓴다 → device_stage_files → `raw/hagwon_kr.txt`.
- `HAGDATE="YYYY년 M월" python3 build_hagwon.py` → data/hagwon_grid.json(250m 격자·학원가 이름표), data/hagwon_pts.json(개별 학원, 확대 시 지연 로딩). 행 80,000 이상이면 게시.
- 학년 구분·학원가 집계(2026-11-21): build_hagwon.py 끝에서 `hagwon_lv.py`가 자동 실행돼 hagwon_grid.json의 칸(g)에 [초등, 중등, 고등·입시, 학년 표시 없음] 4개 값을, 학원가(L)에 [입시·교과, 외국어, 예체능, 컴퓨터·자격, 초등, 중등, 고등, 표시 없음]을 덧붙인다(원본 raw 없이 `python3 hagwon_lv.py data/hagwon_grid.json data/hagwon_pts.json`로도 다시 만들 수 있음, 학원가 합계 불일치 0이어야 함). **상가(상권)정보와 나이스 학원교습소정보(분야·계열·교습과정 = 보습·논술·입시 등) 모두 대상 학년 항목이 없다** → 입시·교과·외국어 학원 이름에 초등·초중·키즈·주니어 / 중등·중학·초중·중고 / 고등·고교·중고·입시·수능·재수·대입·기숙이 있을 때만 학년으로 센다(2026년 9월 자료: 초등 498·중등 224·고등 2,062, 나머지 약 5만 곳은 표시 없음). 화면에는 반드시 '이름 기준'으로 적는다.
- 지도: 학원가 이름표 = 이름 + 입시·교과·외국어 수 두 줄(맨 위 레이어로 올려 먼저 자리 잡음), 누르면 종류·학년(이름 기준)별 수. 칸·개별 학원 정보창에도 학년. 단지 카드 '주변 학원'·관심 단지 비교 '학원 1km' = 단지에서 1km 안에 중심이 든 250m 칸 합계(대략값).

## G. 인구밀도·유동인구 (반기, PC 필요)
- 2026-12-19 전국: SGIS ZIP의 `(인구)`·`(가구)` `*_1K.csv`를 컨테이너에서 직접 읽어 raw/grid1k.txt(7.5만 칸, 총인구 5,183만) → `REGIONS=all POPDATE="2024년" PYTHONPATH=pipeline python3 pipeline/build_pop.py data/sub.json` → pop.json 72,993칸(유동인구 flow.json은 서울만 그대로, 행정동 geojson이 없으면 pop.json만 쓰고 멈춤).
- 인구밀도: 공공데이터포털 'SGIS 격자 통계 및 경계'(data.go.kr/data/15141768, 반기 갱신, ZIP 약 100MB, 로그인 필요 → 사용자가 크롬으로 받아 다운로드 폴더에 저장). device_bash로 ZIP 안 `1. 통계/1. ... (인구)`·`2. ... (가구)`의 `*_1K.csv`(cp949; 기준연도,격자코드,통계항목,통계값)를 읽어 격자별 to_in_001(총인구), in_age_002~004 합(5~19세), to_ga_001(가구), ga_sd_005(1인가구)를 `코드\t총인구\t5~19세\t가구\t1인가구`로 `grid1k.txt`에 쓴다. 격자코드 '다사0038' = EPSG:5179 x=700000+100000×('가나다라마바사아' 첫 글자 순번)+앞 2자리 km, y=1300000+100000×(둘째 글자 순번)+뒤 2자리 km.
- 유동인구(서울): 서울 열린데이터광장 OA-14991 '행정동 단위 서울 생활인구(내국인)' 최신 월 ZIP(로그인 불필요, 사용자가 받아 둠) → 행정동코드(8자리)별 총생활인구수 평균, 9~18시 평균, 19~6시 평균을 `seoul_lp.txt`로.
- 경기도 '유동인구 행정동별 시간대별 집계'는 동 값이 시군구 값 복제라 쓰지 않는다. 행정동 경계는 GitHub vuski/admdongkor 최신 ver 폴더 geojson(컨테이너에서 git sparse checkout) → `raw/HangJeongDong.geojson`.
- `POPDATE="2024년" SEOULYM="YYYY년 M월" python3 build_pop.py data/sub.json` → data/pop.json, data/flow.json.

## H. 건물 2D·3D (분기 또는 요청 시, PC 필요)
- 원본: 브이월드 '공간정보 다운로드' > GIS건물통합정보 (`https://www.vworld.kr/dtmk/dtmk_ntads_s002.do?svcCde=NA&dsId=18`, 로그인 필요 — 사용자가 내장 브라우저에서 로그인). 목록은 같은 주소에 `datPageIndex`·`datPageSize=100`을 POST해 읽고, 구분 '전체데이터'·기준일(매월 9일) 시도 파일의 `listFnc.download('20171128DS00010', 파일번호, 용량KB)`를 실행(confirm은 페이지에서 true로 바꿔 둠). 다운로드 폴더에 `AL_D010_{시도}_{기준일}.zip`으로 저장됨(경기 약 377MB도 2026-11에는 한 번에 받아짐). 대상 11·28·30·36·41·43·44·52.
- **원본에는 모양 없이 면적 0~수㎡ 점으로만 들어 있는 건물이 있다**(예: 금호동 래미안하이리버 101~108동 — 건축물대장 정보만 있고 도형 미작성). 8개 시도 약 19.6만 동, 그중 용도가 있는 것 약 4.6만 동. 이런 건물은 도로명주소 건물 도형으로 채운다:
  1. `python3 bld_degen.py /tmp/degen.json AL_D010_*.zip` → 점 건물 목록. 용도가 있는 것만 0.002° 칸으로 묶어(우선순위: 공동주택·3층↑·연면적 300㎡↑) 임시 브랜치 geo-tmp에 올림.
  2. 내장 브라우저를 `https://api.vworld.kr/` 탭에 두고(탭이 뒤에 있으면 타이머가 느려지므로 앞으로) vwkey.js를 fetch해 키를 쓰고, 칸마다 `/req/data?service=data&request=GetFeature&data=LT_C_SPBD&domain=bummagic.github.io&size=1000&geomFilter=BOX(...)`로 도로명주소 건물 도형을 받아, 점 건물이 안에 있거나 30m 안인 도형만 모은다(2026-11: 2.8만 칸, 23.9만 도형, 130ms 간격 9개 동시로 약 1시간). gzip 두 개로 나눠 다운로드.
  3. `python3 spbd_filter.py spbd_raw.json spbd_ok.json AL_D010_*.zip` → 이미 그려진 GIS 건물과 겹치는 도형 제외(2026-11: 6.1만 남음).
- `SPBD=spbd_ok.json BLDDATE=YYYY-MM-DD python3 build_bld.py bld AL_D010_*.zip` → bld/{z11묶음}.txt + bld/index.json. 여러 조각 건물은 가장 큰 링을 쓰고, 단순화로 면적이 20% 넘게 줄면 원본 유지. 점 건물은 같은 자리 도로명주소 도형으로 채우고 레코드 끝에 1을 붙여 정보창에 '도로명주소 건물 도형으로 채움'을 표시, 못 채운 점 건물은 버림.
- **2026-12-26 전국**: 나머지 8개 파일(12 전남광주·26 부산·27 대구·31 울산·47 경북·48 경남·50 제주·51 강원, 2026-12-09 기준)을 시도별로 `build_bld.py`로 따로 만든 뒤 `merge_bld.py`로 기존 bld/에 합침(650만 → 1,390만 동, bld/ 114 → 235MB, 사이트 735MB). 새 지역의 점 건물(모양 없는 건물)은 아직 도로명주소 도형으로 채우지 않음(위 1~3 미실시) — 단색 지도에서는 실시간 도로명주소 건물로 보임. 기존 8개 시도는 2026-11-09 그대로.
- **파일을 PC 폴더 연결 없이 옮기는 법**: 크롬(브이월드·깃허브 로그인)에서 브이월드 페이지가 fetch로 ZIP을 받고, 그 페이지가 연 깃허브 '릴리스 초안' 창에 postMessage로 넘겨 첨부 → 작업 공간에서 `gh api …/releases/assets/{id}`로 받음(1.27GB에 약 6분).
- 메인 지도(index.html)·old.html·bld.html이 같은 bld/ 파일을 쓴다. GitHub 저장소에 커밋(파일 하나 100MB 미만).

## I. 도로 (반기: 1월·7월, PC 필요)
- 2026-12-19 전국: build_road.py의 대상 시도를 regions.py(SGIS)로 바꿈 → `REGIONS=all ROADDATE=2026-11-11 PYTHONPATH=pipeline python3 pipeline/build_road.py /tmp/nl/MOCT_LINK data/sub.json`(pyshp·pyproj 필요).
- 원본: 국토교통부 ITS 국가교통정보센터 '표준노드링크' 전국 SHP(https://www.its.go.kr/nodelink/nodelinkRef, 로그인 없이 받음). 내장 브라우저로 받으면 다운로드 폴더에 GUID .tmp로 저장될 수 있어 `ls -t`로 최신 파일 확인 → device_stage_files → `/tmp/nl`에 MOCT_LINK.* 압축 해제.
- `ROADDATE=YYYY-MM-DD python3 build_road.py /tmp/nl/MOCT_LINK data/sub.json` → data/roads_big.json(고속국도·도시고속 + 한 방향 4차로↑ = 왕복 8차선↑), data/roads_main.json(국도·시도·지방도 한 방향 2차로↑). 좌표계는 EPSG:5186(GRS80 TM 중부원점, FN 600000), 수도권·충청·전북만 남김.
- LANES는 링크(한 방향) 차로 수라 왕복 차선 = 2×LANES로 추정(일방통행·분리 구간은 오차 가능).

## J. 상권 (분기, F 학원 작업과 같은 ZIP 사용, PC 필요)
- 2026-12-19 전국: `REGIONS=all python3 shop_extract.py <zip> raw/shop_cells.txt`(275만 점포) → `SHOPDATE="2026년 9월" python3 pipeline/build_shop.py` → 83,000칸·상권 이름표 718. 상권 경계(shop_zone.json)는 원본이 서울·주요상권(2024-01)이라 그대로.
- 점포 밀집도: 다운로드 폴더의 `소상공인시장진흥공단_상가(상권)정보_YYYYMMDD.zip`을 device_bash에서 `python3 shop_extract.py <zip> shop_cells.txt`로 8개 시도 점포를 250m 칸(학원과 같은 격자)·업종 대분류(I2 음식, G2 소매, S2 개인서비스, Q1 보건의료, P1 교육, R1 예술·스포츠, I1 숙박, L1 부동산, M1 과학·기술, N1 시설관리·임대)별로 센다 → device_stage_files → `raw/shop_cells.txt` → `SHOPDATE="YYYY년 M월" python3 build_shop.py` → data/shop.json(칸 + 상권 이름표: 생활업종 40곳 이상 칸을 이어 붙이고 너무 큰 덩어리는 기준을 1.6배씩 올려 나눔, 합계 400곳 이상만).
- 상권 경계: ① 서울 열린데이터광장 OA-15560 '서울시 상권분석서비스(영역-상권)' ZIP(로그인 불필요, 페이지의 `downloadFile('5')`) → `raw/seoul.*`(EPSG:5181, UTF-8) ② 공공데이터포털 15090955 '소상공인시장진흥공단_주요상권현황'(로그인 불필요, 2024-01-01 기준 1회성, cp949, 좌표는 '경도,위도|…' 문자열) → `raw/major_zones.csv`. 내장 브라우저로 받으면 GUID .tmp로 저장됨. `SEOULZONE="2023년 10월 파일" python3 build_shop_zone.py` → data/shop_zone.json. 두 원본 모두 갱신이 드물어 새 파일이 올라왔을 때만 다시 만든다.

## K. 지도 페이지 구성 (2026-11-19 MapLibre 전환 완료)
- `index.html` = 새 지도(MapLibre, 템플릿 `ml.tpl.html`). 모든 레이어: 규제지역·지형·강·경계·이름표, 철도·역(노선 목록)·역세권, 도로·고속도로, 학교·대학, 학원 밀집도·위치, 인구밀도·유동인구, 상권 밀집도·경계, 정비사업, 건물 2D·3D(용도·연식 색), 배경 단색·일반·위성(위성 3D = 브이월드 실사, v3d.html).
- `old.html` = 이전 D3 지도(템플릿 `index.tpl.html`, 같은 데이터로 계속 생성). `ml.html` = index.html로 넘겨 주는 페이지(예전 링크용).
- gen.py 한 번으로 index.html·old.html·ml.html·bld.html을 모두 만든다. 글자는 Hangul만 브라우저 글꼴로 그리고, 숫자·영문은 `fonts/Noto Sans Regular|Medium/{범위}.pbf`(protomaps/basemaps-assets, OFL).
- 칸·면 레이어(인구·유동·상권·학원·정비구역)와 학교·도로는 켤 때 data/*.json을 불러온다. 기존 지도의 확대 배율 k는 `zk(k)=Z0+log2(k)`(Z0=전국 맞춤 줌)로 환산해 표시 기준을 맞춘다.
- 브이월드 키: 브라우저에 저장한 키가 먼저, 없으면 저장소 루트 `vwkey.js`(GitHub에만, 프로젝트 문서에는 넣지 않음).
- 정비사업(L. 반기 또는 요청 시, PC 다운로드 폴더 필요): ① 서울 경계 = 서울열린데이터광장 OA-22712 '서울시 도시계획사업 현황(서울플랜+) 공간정보'. 내장 브라우저로 https://datafile.seoul.go.kr/ 탭을 열고 `fetch('/bigfile/iot/inf/nio_download.do?&useCache=false',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:'infId=OA-22712&seqNo=&seq=5&infSeq=1'})` → Blob 다운로드(seq는 데이터셋 페이지 downloadFile(n)의 최신 번호). ② 전국 목록 = 공공데이터포털 15160169 '전국 도시정비사업 통합 데이터' CSV(로그인 불필요; 페이지에서 `/tcs/dss/selectFileDataDownload.do?recommendDataYn=Y&publicDataPk=15160169&publicDataDetailPk=<uddi>` → atchFileId → `/cmm/cmm/check-limit.json` POST → `/cmm/cmm/fileDownload.do?atchFileId=..&fileDetailSn=1`). 다운로드 폴더에 GUID .tmp로 저장됨 → device_stage_files → ZIP 안 SHP(EPSG:5174) 추출 → `JBDATE="YYYY년 M월" JBNDATE=YYYY-MM-DD python3 build_jeongbi.py <SHP 경로(확장자 제외)> <national.csv> muninames_kr.json` → data/jeongbi.json(서울 경계, 지도에서 켤 때 불러옴), data/jeongbi_n.json(서울 밖 시군구별 목록, 동 정보창에 표시). 전국 경계는 브이월드 dsId=30335(로그인 필요)라 아직 미포함.
- 기존 지도의 확대 배율 k는 `zk(k)=Z0+log2(k)`(Z0=전국 맞춤 줌)로 환산해 표시 기준을 맞춘다.

## I-2. 모든 도로 (데이터 갱신 없음, 2026-11-22)
- '교통·역세권'의 '모든 도로 (OpenStreetMap)'와 빠른 켜기 '도로' 단추. 켤 때 OpenFreeMap 벡터 타일(`https://tiles.openfreemap.org/planet`, OpenMapTiles 스키마, 키·가입 없음, 매주 갱신)을 원본으로 붙이고 화면에 보이는 타일만 받는다 → 저장소에 자료를 넣지 않음. source-layer `transportation`(class: motorway·trunk·primary·secondary·tertiary·minor·service·track·path·pedestrian)·`transportation_name`(name:ko/name).
- 레이어 osrc(테두리)·osr(면)는 국토부 도로(rdm) 아래, 이름 osrn은 역(stc) 아래. 보기: 골목길까지 전부(기본) / 간선+보조간선·집산 / 간선만 / 보행로까지. 노란 길 = motorway·trunk·primary. 누르면 이름·종류·다리/터널·일방통행(차선 수는 없음 → 국토부 도로 레이어). 출처 표시: © OpenFreeMap · OpenMapTiles · OpenStreetMap contributors.
- 컨테이너에서는 tiles.openfreemap.org에 닿지 않으므로, 시험할 때는 국토부 도로 자료로 같은 스키마의 가짜 타일을 만들어 Playwright route로 응답한다.
- MapLibre 4.7은 line-dasharray에 데이터 식(case·match)을 못 써서 레이어 추가가 조용히 실패한다 → 쓰지 않음.

## M. 버스정류장 (연 1회, 원본이 11월경 갱신, PC 다운로드 폴더 필요)
- 원본: 공공데이터포털 15067528 '국토교통부_전국 버스정류장 위치정보'(CSV 약 22MB, 로그인 불필요, TAGO 연계 지자체 BIS 수집일 기준 연 1회). 내장 브라우저로 데이터 페이지를 열고 `fn_fileDataDown` 버튼의 uddi로 `/tcs/dss/selectFileDataDownload.do` → `/cmm/cmm/check-limit.json` → `/cmm/cmm/fileDownload.do`를 fetch, 페이지 안에서 도시명이 서울·경기·인천·대전·세종·충청북도·충청남도·전라북도(전북)인 행만 `정류장명\t위도\t경도\t모바일단축번호\t도시명\t정류장번호`로 골라 gzip Blob으로 다운로드(`krmap_busstop_8.tsv.gz`, 22MB 원본을 그대로 받으면 다운로드 폴더에 남지 않는 경우가 있었음).
- `BUSDATE=YYYY-MM-DD(정보수집일) python3 build_bus.py krmap_busstop_8.tsv.gz` → data/bus/{위도×10}_{경도×10}.json(0.1° 칸, 2026-11-09 기준 447칸 11.8만 곳) + data/bus/index.json. 지도는 확대(z14↑)했을 때 화면 안 칸만 불러온다. 10만 곳 미만이면 기존 유지.
- 9개 시도(부산·대구·광주·울산·강원·전남·경북·경남·제주) 대신 표시(2026-12-19): 국토부 정류장 칸이 없거나 노선 경유 정류소의 30% 미만인 칸은 W절 버스 노선 자료의 경유 정류소(data/busr/s/<칸>.json, 칸 목록 data/busr/s/index.json — build_bus_routes.py가 매일 함께 씀)로 그림. 정보창에 'TAGO 노선정보 ○○ 기준 · 지나는 노선 N개'로 출처 표시, 모바일 단축번호는 없음. 원본 CSV를 17개 시도로 다시 받으면 이 대신 표시는 저절로 줄어듦(국토부 칸이 우선).

## N. 아파트 실거래가 (매월 권장, 내장 브라우저 + PC 다운로드 폴더 필요)
- 원본: 국토교통부 아파트 매매 실거래가 상세(`RTMSDataSvcAptTradeDev`)·전월세(`RTMSDataSvcAptRent`) 오픈API(공공데이터포털, 사용자 인증키). **인증키는 저장소·페이지·프로젝트 문서 어디에도 쓰지 않는다** — 수집할 때 사용자에게 받아 브라우저 안에서만 쓴다. 컨테이너·PC 셸에서는 apis.data.go.kr에 닿지 않으므로 내장 브라우저 탭을 `https://apis.data.go.kr/`에 열어 같은 출처 fetch로 받는다.
- 대상 시군구: 행정동 경계(vuski/admdongkor 최신판)의 sgg 코드 중 11·28·30·36·41·43·44·52 (2026-11 기준 134개 + 화성 옛 코드 41590). 최근 12개월 × 매매·전월세. 초당 호출 제한(429)이 있으므로 3개 동시·호출 간격 260ms 이상, 429면 3초 쉬고 재시도. 해제 거래(cdealType=O) 제외. 2026-11 수집: 매매 32.4만·전월세 73.9만 건, 약 50분.
- 페이지 안에서 `{T,M}`·`{R,M}`을 gzip Blob으로 다운로드(`krmap_rt_T.json.gz`·`krmap_rt_R.json.gz`, XML 문서 페이지라 a 요소는 `createElementNS('http://www.w3.org/1999/xhtml','a')`) → device_stage_files.
- 위치: 실거래 자료에 좌표가 없다. ① `python3 build_bld_addr.py ../bld /tmp/bld_addr.json`(건물자료의 '시도|시군구|동리|지번' → 건물 중심, 경기 제외) ② 못 찾은 주소(경기 대부분)는 브이월드 지오코더(`api.vworld.kr/req/address`, type=PARCEL, 브이월드 탭에서 vwkey.js를 fetch해 키를 씀)로 찾아 `{주소:[lon,lat]}`를 다운로드 → geo_extra.json. 주소 목록은 공개 주소뿐이라 임시 브랜치(geo-tmp)에 올려 raw.githubusercontent.com에서 브라우저로 읽는다. 브이월드는 6개 동시·무지연으로 돌리면 IP가 몇 분 막힌다 → 3개 동시·400ms 간격. 건물 매칭 검증(지오코더 대비 120곳): 중앙값 15m, 90% 70m, 최대 160m.
- `APTDATE=YYYY-MM-DD python3 build_apt.py rt_raw.json.gz bld_addr.json sgg_codes.json geo_extra.json ../data/apt.json [unmatched.json]` → data/apt.json(단지: 이름·좌표·준공연도·시군구코드·동 지번·평당가(전용 3.3㎡, 최근 6개월 매매 중앙값, 없으면 12개월)·12개월 매매 수·전세가율(같은 면적끼리 전세 중앙값÷매매 중앙값, 건수 가중)·최근 3개월 변동(평당가 중앙값, 7~12개월 전 대비, 최근 3개월 2건 이상일 때)·전세·월세 수·면적별 [전용㎡, 최근 매매가, 날짜, 층, 전세 중앙값, 전세 수, 매매 수, 최근 월세 보증금, 월세]). gen.py가 기간(__APTFROM__·__APTTO__)을 채운다.

### N-1. 실거래가 매일 자동 갱신(GitHub Actions `.github/workflows/apt.yml`, 2026-11-27~)
- 매일 05:23(KST) `pipeline/update_apt.py`가 돈다. **저장소 Secret `DATA_GO_KR_KEY`**(공공데이터포털 인코딩 키, 활용신청: 아파트 매매 실거래가 상세·아파트 전월세 실거래가)가 있어야 한다. 키는 Secret에만 두고 파일·문서에 쓰지 않는다.
- 원본 월 묶음(`T_YYYYMM.json.gz`·`R_YYYYMM.json.gz`)은 저장소가 아니라 Actions 캐시(`rtcache`)에 둔다. 최근 3개월은 매일 다시 받고(신고 30일·해제 반영), 36개월까지 빈 달은 API별 하루 9,500회 안에서 최근 달부터 채운다(처음 한두 날). 캐시가 지워지면 다시 채운다.
- 최근 12개월이 다 모이면 `build_apt.py`로 `data/apt.json`(한 줄에 한 단지 — git이 바뀐 줄만 저장)과 **`data/apt_h/<시군구코드>.json`**(전체 기간 면적별 월별 [월 번호, 매매 중앙값(만원), 건수]·전세 같은 꼴, 키 "동 지번|단지명")을 만든다. 12개월이 덜 모였으면 빌드하지 않는다(지도 자료가 줄지 않게).
- 위치: `pipeline/apt_loc.json`("시군구코드|동 지번" → [lon,lat], 기존 apt.json에서 만듦). 새 단지 위치: 브이월드는 GitHub(해외) 서버 요청에 502를 돌려줘 Actions에서는 못 찾는다(8번 연속 실패하면 중단). 못 찾은 주소는 `pipeline/apt_need.json`([키, 전체 주소])에 남으므로, 가끔 내장 브라우저로 사이트(bummagic.github.io)를 열어 vwkey.js 키로 브이월드 지오코더를 JSONP(callback, domain=bummagic.github.io, PARCEL→ROAD)로 불러 찾은 좌표를 apt_loc.json에 보탠다(2026-11-30: 157곳 중 61곳; 나머지는 지번이 아직 등록 안 된 신규 단지 등). 다음 자동 실행 때 지도에 들어간다.
- 관심 단지 알림(선택): Secret `WATCH_KEYS`(지도 아파트 탭 '즐겨찾는 단지 → 알림 목록 복사' 내용: 줄마다 `시군구코드|동 지번|단지명`), `TELEGRAM_TOKEN`(텔레그램 @BotFather로 만든 봇 토큰), `TELEGRAM_CHAT`(내 대화방 번호: 봇에게 아무 말을 보낸 뒤 `https://api.telegram.org/bot<토큰>/getUpdates`의 chat.id). 다시 받은 달에 새로 생긴 매매가 있으면 보낸다.
- 화면: 지도 문구의 실거래 기간은 apt.json의 from·to·ref를 읽어 표시. 단지 카드 '면적별 흐름'(최대 36개월, 면적 고르기), 즐겨찾기 비교 그림 '최대 3년 · 대표 면적'.
- 시험: `RTDIR=<원본 폴더> APT_DRY=1 python3 pipeline/update_apt.py`(받기 없이 캐시만으로 빌드).

## O. 호재 역 (철도 B와 함께 매월)
- `FUTDATE=YYYY-MM-DD python3 build_future.py data/rail.json future_st_osm.json data/future.json kr-rail-map/data` → data/future.json: kr-rail-map 역 중 공사·계획·제안 노선이 지나는 역(기존 운행역에 새 노선이 들어오는 경우 포함) + OSM 공사·계획 역(Overpass: railway=construction+construction=station, construction:railway=station, railway=proposed+proposed=station, proposed:railway=station 등, overpass-api.de를 내장 브라우저에서 fetch) 중 250m 안 중복 제외. 2026-11: 247곳. 신안산선·대장홍대선·9호선 4단계·7호선 청라·옥정포천선 역은 아직 일부만 있음.
- 지도: '공사 중'·'계획' 체크 시 주황/보라 테 동그라미, 아파트 정보창 '호재 역', 아파트 색 기준 '호재 역 거리', 보기 '호재 역 1km 안', 후보지 찾기·내 조건으로 아파트 찾기의 호재 역 조건.

## O-2. 호재 점수·개통 연도 (호재 역 O와 함께, 노선 소식이 바뀌면)
- build_future.py의 `YR`(노선 이름 → (개통 목표 연도, 근거 문구))를 최근 보도로 점검해 고친다. 0 = 미정·구상. future.json 역마다 [8] 가장 이른 개통 목표 연도 [9] 노선 무게(GTX 1·경전철 0.5·그 밖 0.7) [10] 근거 [11] 그 노선 이름이 붙는다. 철도 정보창 문구는 build_rail.py META(rail.json 'i')를 같이 고친다.
- 지도(ml.tpl.html aptLoad): 단지마다 1.5km 안 호재 역으로 호재 점수(0~100, 이 지도 자체 기준) = 역마다 거리(500m 1·1km 0.6·1.5km 0.3) × 개통 시기(2년 안 1·5년 안 0.7·10년 안 0.4·그 밖·미정 0.2) × 노선 무게 × (기존 운행역이면 0.8), 역 이름별 가장 큰 값 하나 + 다음 두 역 0.3배씩, 100에서 자름. 1km 안 가장 이른 개통 연도(a.fy)로 '2028·2031년까지 개통할 역 1km 안' 보기·추천 조건.
- 2026-11-22 확인: GTX-A 서울역~수서 2027 상반기(삼성 무정차), 동북선 2027.11, 신안산선 2028 하반기, 7호선 청라 2031 상반기 전망(당초 2027).

## P. 단지 검색·추천·거리 재기 (데이터 갱신 없음)
- 검색창에 두 글자 이상 치면 apt.json 단지 이름 후보가 붙는다(최대 15개). '내 조건으로 아파트 찾기': 목적(매매/전세/갭), 예산, 면적, 지역, 역·호재 역 거리, 준공 연수, 정렬 → 면적별 최근 매매가·전세 중앙값으로 맞는 단지 100곳까지 목록·지도 표시. '📏 거리' 버튼: 점을 차례로 눌러 직선거리 합계.
- 단지 정보창: 가까운 역·호재 역·초등학교 직선거리, 월별 평당 매매·전세 중앙값 그림(apt.json 13번째 값, `m`에 월 목록).
- 관심 단지 비교('내 장소' 탭 아래, 2026-11-21): 저장한 곳 중 apt.json 단지와 좌표가 같거나(±2e-5°) 같은 이름으로 300m 안인 곳을 2~4곳 골라 표로 비교. 행 = 면적·최근 매매·전세 중앙값·갭(최근 매매−전세 중앙값)·전세가율·3.3㎡당·3개월 변동·가까운 역·호재 역(3km 안)·준공·12개월 거래. 비교 면적은 고른 면적대(전체면 84㎡에 가장 가까운 것) 중 거래 많은 면적 하나로 매매·전세를 함께 봄. 고른 단지는 localStorage 'krmap_cmp'(좌표 키), 단지 카드에서 저장하면 4곳 미만일 때 자동으로 비교에 들어가고 '관심 단지 비교' 단추가 생김. apt.json을 쓰므로 데이터 갱신 없음, 탭을 열 때 불러옴.

## P-2. 임장 코스 자동 재생 (데이터 갱신 없음, 2026-11-22)
- 단지 카드 '▶ 임장 코스': 동네(z13) → 단지(z16.6, 기울여 천천히 돌기, 최근 매매·전세·전세가율) → 가까운 역(3km 안) → 초등학교(2km 안) → 호재 역(호재 점수 상위 2곳, 같은 자리 중복 제외) → 정리(전체 경로가 보이게, 호재 점수·거리·거래 수 + 출처 한 줄) 순서로 자막과 함께 자동 이동. 역·학교·호재 역은 먼저 단지와 이은 노란 점선이 보이게 두 점을 맞춘 뒤 내려앉음.
- 재생 중에는 검색·버튼·패널·카드·지역 말풍선을 숨기고(body.touring) 지도·단지 가격표·자막·출처 표시만 남김 → 화면 녹화로 임장 영상을 만들 수 있게. 오른쪽 위 작은 막대(일시정지·다음·끝내기), 키보드 Space·→·Esc. 단색·일반지도에서 건물이 켜져 있으면 3D로 바꿨다가 끝나면 되돌림(위성은 실사 3D 창을 띄우지 않고 기울인 2D).
- 거리는 단지 중심 직선거리. 걸어서 걸리는 시간은 `wmin(dk)` = 직선 km × 1.2(실제 걷는 길 보정) × 15분(시속 4km) → 직선 1km ≈ 18분, 2.5km 넘으면 표시 안 함. 단지 카드(가까운 역·초등학교·기차역·버스터미널), 임장 코스 자막('실제 길로 약 …'), 통근 추정의 걷기 구간, 역세권 범례가 같은 값을 씀. 1.2배는 지도 앱 도보 경로와 직선을 비교한 사례(직선 870m→도보 1,045m, 750m→900m대)에서 잡은 대략값. 자막의 값은 apt.json·future.json·edu.json에서 그대로 가져옴.

- (2026-11-22 추가) 시작 전 설정창 tourStart → tourRun(i, O). O = {pill, base(-1 그대로·0·1·2), b3, dem, sky, sp(0.7·1·1.4 = 기다림 배수), g{by,st,el,shop,life,fut}}. 장면은 st.push 때 붙는 g로 거름. b3면 bOn·mode3를 켜고 b3를 용도 색(col)으로, b3h(같은 동·지번 또는 이름 포함 공동주택)를 주황으로, 단계마다 bPre(목적지 z13 타일 3×3 미리 받기). dem면 raster-dem 'dem'(AWS terrarium) setTerrain 1.5배, sky면 setSky. 숨긴 레이어(me.hid)·배경·건물·3D 상태는 tourEnd에서 복구.

## P-3. 지하철 없는 시: 기차역·버스터미널 거리 (2026-11-22)
- 단지가 있는 시(광역·특별자치시는 시 전체, 구가 있는 시는 시 단위)에 운행 중인 전철·도시철도 역(rail.json k='m')이 하나도 없으면, 단지 카드·임장 코스·관심 단지 비교('역·터미널' 행)·내 조건 찾기 목록에서 '가까운 역' 대신 **가까운 기차역**(KTX·일반철도 운행역)과 **버스터미널**까지 직선거리를 보여 준다. 지하철 있는 시의 '가까운 역'은 전철·도시철도 역만으로 계산.
- 2026-11 기준 지하철 없는 곳: 세종, 충북 전체, 충남 대부분(천안·아산 제외), 전북 전체, 경기 일부(여주·안성·포천 대부분·이천 등).
- 버스터미널: data/terminal.json `{ref, t:[[이름, 위도, 경도]]}` 211곳. OpenStreetMap amenity=bus_station 중 이름에 '터미널'이 있는 곳(폐쇄·임시·승하차장·매표소·리무진·도심공항·시내버스터미널 제외, 같은 이름 1.5km·다른 이름 120m 안 중복 제거). 내장 브라우저에서 Overpass(maps.mail.ru 미러) `nwr["amenity"="bus_station"](35.25,125.8,38.4,129.0);out center tags;` → 걸러서 Blob 다운로드. 전국 터미널 좌표를 주는 공식 파일 자료는 2026-11 기준 찾지 못함(지자체별 파일만 있음). 반기마다 철도 B와 함께 갱신 권장.
- stations.json에 일반철도역(k='rail', 210곳)이 들어오도록 build_rail.py를 다시 돌림(1,014 → 1,229곳). 일반철도역은 지도에서 '일반철도' 체크를 따름. 역 순번이 바뀌므로 build_commute.py도 함께 다시 돌림(commute.json은 stations.json 순번 기준).

## Q. 화면 틀(디자인) 규칙 (2026-11-21 다시 씀, ml.tpl.html의 <style> 한 덩어리)
- 원칙: 지도가 주인공. 틀(단추·패널·카드)은 먹색(--ink)·종이색(--panel)만 쓰고 색은 지도 자료(가격 단계·규제·노선)에만 쓴다. 켜고 끄는 단추는 켜지면 먹색 바탕(button.on), 여럿 중 하나를 고르는 묶음(.seg)은 옅은 바탕 + 굵은 글씨. 글꼴은 지도 이름표와 같은 Noto Sans KR.
- 아이콘은 그림 글자(emoji) 대신 body 맨 위 SVG 묶음(symbol id="i-…")을 `<svg class="ic"><use href="#i-…"/></svg>`로 쓴다.
- 지도 위 배치: 왼쪽 위 = 검색(.find) + 지금 지역(.where, 누르면 지역 이동 목록), 그 아래 시세 줄(.abar: '아파트 시세' 켜기 → 매매/전세/평당가/전세가율/변동, 면적), 오른쪽 위 = 배경·건물·2D/3D(.mopt; 화면 너비 1280px 이하에서는 빠른 켜기 맨 위 '지도' 단추의 팝업), 오른쪽 = 빠른 켜기(.rail: 호재역·역세권·학교·학원·정비·버스), 오른쪽 아래 = 내 위치·거리·확대(.zoom), 왼쪽 아래 = 가격 색 범례(.mlg), 왼쪽 위에서 아래로 = 정보 카드(.card; 좁은 화면은 아래 시트). 오른쪽 패널 탭 5개(지도·아파트·후보지·내 장소·안내), 900px 이하는 아래 탭 + 올라오는 패널.
- 시세 표시 단계(aptTier): z<8.3 시도 → z<10.8 시군구 → z<13.4 동(지역 중앙값 말풍선 .rpl; 매매·전세는 고른 면적대만 모음, 전체면 84㎡ 안팎) → z<14.8 단지 점 → 그 위는 단지 가격표(.pill, 겹치면 거래 많은 단지 먼저, 고른 단지는 테두리). 가격 색 단계(APC)는 흰 글자가 읽히는 색만 쓴다. 시세를 켜면 건물은 옅은 회색(건물 색 기준 '용도별 (시세를 켜면 옅게)').
- 지도 정리: 규제지역 면은 확대할수록 옅게(zfo), 역세권 원은 z12.6부터, 지역 말풍선이 떠 있는 동안 같은 단계 지도 이름표는 숨김, 표시 기준 줌(zk)은 좁은 화면에서도 6.1을 바닥으로 계산.
- 보조지표·순위(2026-11-22, 리치고 참고): 시세 막대 끝 '지표 더보기'(#abX 팝업, 키 gap·pj·g6·g12 + y·s·f·h)와 빠른 켜기 맨 위 '순위'(#rank, _rkDraw가 moveend·지표 변경 때 aptVis에서 화면 안 단지를 줄 세움, 변동 지표는 12개월 매매 3건+). g6·g12·pj는 aptLoad에서 a[13] 월별 값(월별 3.3㎡당 중앙값을 거래 수 가중 평균, 앞뒤 3개월 묶음 매매 각 2건+)으로 계산 → 자료 파일 변경 없음. 임장 코스 재생 중에는 둘 다 숨김.
- 읽기·누르기 기준(2026-12-23 화면 점검): 글자 명암비 4.5:1 이상. 색 바탕에 흰 글자를 얹는 표(.pill·.tag·순위 값)는 색을 직접 칠하지 말고 `style="--c:색"`으로 넘기면 CSS가 밝기만 낮춰 칠함(oklch, 색 단계 자체는 그대로). 휴대폰(900px 이하) 단추는 44px. 색 글자는 --or·--bl·--rd·--gn(밝은·어두운 화면 값이 따로 있음).
- 겹치는 창(정보 카드·순위·즐겨찾기·지표 고르기)은 방금 연 것이 맨 위(.front). 정보 카드 이름 줄(#info>h3:first-child)은 스크롤해도 고정. 시세 줄이 넘치면 화살표(#abN). 휴대폰 빠른 버튼 창은 아래 탭 위에서 끝남.
- 그 밖: 단지 카드의 '내 장소에 저장', 시세 표시 상태 기억(localStorage 'krmap_ui'), Esc로 카드·팝업 닫기, 홈 화면에 추가용 파일(저장소 루트 manifest.json·icon.svg·icon-180/192/512.png — gen.py가 만들지 않는 고정 파일).

## R. 추가 지표·통근·시세 민감도 (2026-11-22)
- 지표 더보기(#abX)에 묶음 3개를 더함. 공통 정의는 ml.tpl.html의 `XM`(값·표시·색 단계·지역 말풍선 여부·순위 기본 정렬)에 있고 aptV·LBF·MLT·fmtV·범례·순위가 모두 이걸 씀. 새 지표는 XM과 #abX 단추, #aptc option 세 곳에 넣는다.
- 저평가·거래(apt.json만 사용, aptLoad에서 계산): 동네 대비 가격(nb, 1km 안·준공 ±10년 단지 3곳 이상의 3.3㎡당 중앙값 대비 %) · 입지·연식 대비 가격(lv, 같은 시군구 8단지 이상에서 입지 점수 = 역 거리 1·초등 거리 0.5·학원 1km(log) 0.7·호재 점수 0.5·연식 0.8 가중 표준점수 → 입지 백분위 − 가격 백분위, +면 입지에 비해 쌈) · 거래량 증감(vl, 신고가 다 찬 최근 3개월(수집 월 −1·−2·−3)의 월평균 ÷ 그 앞 달들 월평균, 합계 6건+) · 전세 6개월 변동(j6, g6와 같은 방식으로 전세).
- 통근(추정): `python3 pipeline/build_commute.py data/rail.json data/stations.json data/commute.json` → 역마다 강남·여의도·광화문·판교역까지 분. 운행 중 전철·도시철도·GTX·일반철도(KTX 제외) 선형을 따라가는 그래프(노선별 표정속도, 환승 5분, 첫 대기 4분, 같은 이름 노선은 역 목록 공유). 단지 값 = 2km 안 역 중 (직선 거리×15분 + 역 시간) 최솟값. 철도(B) 갱신 때 같이 다시 돌린다. 시간표·급행 반영 안 됨 → 화면에 '추정' 표시. 선형 자료가 역 사이에서 끊긴 곳은 같은 노선 안 1km까지 곧게 이음(2026-12-23, 99곳·가장 긴 곳 0.68km) — 돌릴 때 '끊긴 선형 이음' 출력에서 새로 긴 곳이 없는지 볼 것.
- 시세 민감도(지역): 한국부동산원 R-ONE 공표보고서 '전국주택가격동향조사(월간) 시계열 통계표'(https://www.reb.or.kr/r-one/portal/bbs/rpt/selectBulletinPage.do?bbCd=RPT&seq=3267, 매월 갱신, 로그인 불필요)의 '시계열(신).xlsx'(약 43MB, 다운로드는 `/r-one/portal/bbs/rpt/downloadAttachFile.do?fileSeq=…&seq=3267`) '매매_아파트'(rId11)·'전세_아파트'(rId15) 시트. 컨테이너에서는 reb.or.kr에 닿지 않으므로 내장 브라우저 탭에서 fetch → 페이지 안에서 zip(DecompressionStream deflate-raw)·시트 XML을 읽어 지역마다 [고점(2020.1~2022.12 최대)·저점(고점~2025.6 최소)·2019.1·최신, 전세도 같게, 2015~2026년 1월 값]을 계산한 줄(코드|이름|구|…27칸)만 꺼내 `pipeline/reb_sens.txt`로 저장(합계 검산). `python3 pipeline/build_sens.py pipeline/reb_sens.txt data/sens.json 2026.10` → data/sens.json. 지표: 지난 상승기 상승폭(sup)·하락기 하락폭(sdn)·하락 민감도(sbt = 지역 하락률 ÷ 전국 하락률)·전고점 대비 지금(svp). 단지는 시군구 코드로 연결(구 없으면 시, 군은 시도 평균, 2026년 새 인천 구는 옛 구: build_sens.py ALIAS). 단지 카드 '지역 시세 민감도'에 연도별 그림.
- 단지 카드: '한눈에'(강점·살필 점, aptSum의 기준은 이 지도 기준), 통근, 동네 대비, 입지·연식 대비, 초등학교까지 직선이 왕복 8차선 이상 큰길(roads_big.json c=x·8)을 건너는지(카드를 열 때 계산).
- 좁은 화면 순위 창은 높이 36%, 제목을 누르면 접힘. 통근·역 거리 지표는 순위 기본이 낮은 순.

## S. 도로 선형·이름 켜고 끄기·큰 상권 (2026-11-22 밤)
- 국토부 표준노드링크(rdb·rdm)와 고속도로(hwy, OSM 25~120m 단순화)는 개략선이라 동네 축척에서 배경지도와 어긋나 보임 → z12.4~13.4에서 서서히 사라지고(FAD), 같은 자리에 OpenFreeMap(OSM) 벡터 타일의 실제 선형(osxc 테두리·osx)을 그림. 고속도로 켜짐 = motorway, 국토부 도로 켜짐 = 보기에 따라 trunk(고속도로만)·trunk+primary(기본)·+secondary(주요도로 전체), 터널 제외. 누르면 여전히 국토부 차선 정보(투명해진 rdb·rdm이 클릭을 받음). 고속도로 노선 이름(hwn)은 z13까지만.
- 이름 표시 묶음(#lblG): 시도·시군구·동·역·호재 역·고속도로·도로·강호수·학교대학·학원가·상권·정비구역·버스정류장·내 장소·단지 이름(가격표)·위성 지명(브이월드 Hybrid) 켜고 끄기, 모두 켜기/끄기. 꺼 둔 레이어 id는 localStorage 'krmap_lbl'에 두고 `vis()`가 늘 숨김(LOFF). 새 이름 레이어를 만들면 체크박스 data-l에 id를 넣는다.
- 큰 상권까지 거리(cb): data/shop_big.json(상권 이름표 중 생활업종 1,000곳 이상, build_shop.py가 함께 만듦)에서 가장 가까운 곳. 지하철 없는 지역의 생활권 지표로 단지 카드·지표 더보기·비교표에.
- 관심 단지 비교표에 통근·큰 상권·동네 대비·입지·연식 대비·지역 하락기·전고점 대비·거래량 행, '내 조건으로 찾기'에 통근·저평가·민감도 조건과 정렬, 임장 코스 정리 자막에 강남 통근·지역 하락기.
- 미완: 호재 역 보강(신안산선·대장홍대선·9호선 4단계·7호선 청라·옥정포천선) — 2026-11-22 밤 Overpass(overpass-api.de 406, maps.mail.ru 504)가 응답하지 않아 다음에.

## I-3. 주요도로 그리기 (2026-11-22)
- 국토부 표준노드링크는 링크마다 LANES가 달라 '8차선 이상'·'4차선 이상'으로 고르면 같은 도로가 토막 나고, 일반시의 시내 큰길은 시군도(107)라 build_road.py에서 빠진다 → 화면의 도로 선은 OpenFreeMap transportation(motorway·trunk·primary·secondary, z7부터, 터널은 osxt 옅은 점선)으로 그리고, rdb의 '8'(왕복 8차선↑ 구간)·'x'(고속국도·도시고속)만 z13.4까지 덧칠, rdm은 투명(누르면 차선 정보용). roads_big.json은 큰길 건넘 판정(bigRoad)에도 계속 씀.

## T-3. 점수·내 조건·상급종합병원·실사 3D 임장 (2026-11-22)
- 객관 점수(scoreParts, 이 지도 기준 0~100): 교통 30(지하철 시: 역 거리 0.3→2km, 강남·여의도·광화문·판교 중 가장 짧은 통근 30→90분 / 지하철 없는 시: KTX역·터미널 차 10→40분) · 교육 20(초등 0.3→1.2km, 큰길 건너면 ×0.8, 학원 1km 로그 300곳=100) · 생활 20(500m 음식·소매·서비스 로그 600=100, 병원·약국 40곳=100, 상급종합병원 차 10→40분, 가장 가까운 공원 0.2→1km) · 단지 20(10대 건설사 100/40, 세대 규모 추정, 연식) · 환경 10(둘레 300m 고도차 10→50m, 공원).
- 내 조건 점수(subjOf): 가족 형태별 가중(FAM), 차량 없음이면 교통 ×1.3·있음 ×0.85, 직장을 넣으면 직장 점수(20→70분) 30% + 나머지 70%. 직장 시간: 차 있음 = OSRM, 없음 = data/rgraph.json(build_commute.py가 함께 만드는 역×노선 축약 그래프, 2km 안 역 걷기 포함). 직장 위치는 검색 목록(역·동·대학·단지)에서 찾음.
- data/bighosp.json: t = 보건복지부 제5기 상급종합병원(2024.1.1~2026.12.31) 47곳 전부(명단 https://www.fnnews.com/news/202312290935491191 의 보건복지부 표, 좌표 OSM·Nominatim, 건양대병원은 브이월드 주소 검색), g = 종합병원급(기준은 파일의 ref2). 만드는 스크립트 없이 손으로 고친 파일. **제6기(2027~2029)는 2026년 12월 말 발표 예정 → 발표되면 t를 새 명단으로 바꾸고, 화면 문구의 '제5기'·'2024~2026'도 함께 고칠 것.** 2026-12-23 전에는 8개 시도 29곳만 있어 나머지 시도의 생활 점수가 낮게 나왔음.
- 임장 코스 tourRun: ① 구름 '준비' 화면에서 bydsOf·kxRoute·bigHosp·shopNear·lifeScan·상권 도로 이름·점수·3D 건물(bPre, 장면 지점 전부)을 미리 받음 ② 장면 = 시작(z15.8)·단지·점수·브역대신평초·역/KTX·초등·상권·상급종합병원(10km 안, 없으면 1km 안 병원)·편의시설·공원·호재 역·정리 ③ 지점 사이 0.7km 넘게 떨어지면 구름으로 덮고 그 사이 카메라를 옮겨 타일·건물이 다 올라온 뒤 펼침. 실사 3D는 vw3On 창(v3d.html)에 postMessage {v3c:'view'|'fly'|'orbit'|'marks'|'tiles'}; 실패하면 지도 3D로.
- 지도에서 공동주택 건물을 누르면 _bldApt(같은 동·지번, 아니면 같은 동 안 이름)로 단지 카드를 띄움.

## T-4. 임장 코스 화면 (2026-11-23)
- 3D 건물: 지도 3D 임장에서는 국토부 건물자료(b3) 대신 브이월드 LT_C_SPBD(도로명주소 건물, JSONP·1,000개씩 최대 6쪽, 장면 지점마다 ±0.005°, 단지는 ±0.008°)를 'bs' 원본·'b3s' 레이어로 그림. 높이 = gro_flo_co × 3.1m(80층 제한), 회색, 이 단지(buld_nm이 단지 이름과 같고 600m 안, 없으면 120m 안 10층↑) 주황. 그동안 bLoad는 멈춤(_bOff).
- 걷는 길: footT = routing.openstreetmap.de/routed-foot table(CORS 허용, 키 없음). 장면·단지 카드·생활권 목록의 거리·시간을 보행 경로로(4km 넘으면 길 거리만), 못 찾으면 직선×1.2 추정 표시.
- 준비 화면: 로딩 바(cloudBar), 장면마다 + 회전 장면은 중간·끝 방향까지 jumpTo 후 idle(8초까지)로 타일을 받아 둠. 재생 중 settle은 2.5초 이내.
- 회전은 '단지'(90°)·'정리'(−90°)만. 왼쪽 위 나침반(.tcomp, 지도 bearing·실사 3D getCam().b). 주변 주요 시설 이름 레이어 tlmc·tlmn(1.6km 안 역, 1.2km 안 초중고, 대학, 3km 안 상급종합병원, 생활권 병원·마트·공원·도서관·주민센터·영화관/체육), 실사 3D에서는 marks에 함께.

## T-5. 단색 지도 상세·길 선 (2026-11-23)
- 단색 배경(baseMode 0)일 때 vbInit()이 OpenFreeMap 원본('ofm')으로 vb_lc(landcover)·vb_lu(landuse)·vb_park·vb_wa(water)·vb_ww(waterway)·vb_rdc/vb_rd(도로 테두리·면, 터널 제외)·vb_bld(건물, z13.5↑)·vb_poi(병원·학교·공원·도서관·관공서·시장 등 이름, z14.5↑ rank 단계)를 'terr' 아래에 넣음. 이때 우리 산지(terr)·물(wb·rv)은 숨기고 물 이름(lw)은 둠. 임장 중 vb_poi는 숨기고 tlm 이름표를 씀.
- 길 선: routeGeo(c,q,'foot'|'car') = routing.openstreetmap.de 보행 / OSRM 자동차 route(overview=full, geojson). rTicks로 걷기 250m(2km 넘으면 500m)·차 1km(12km 넘으면 2km) 눈금. 임장 장면은 단지·목적지·길을 cameraForBounds로 한 화면에(z 11.2~16.3), 2D는 tour 원본(tourlc 흰 테두리 + tourl 주황 걷기/파랑 차), 실사 3D는 marks line·눈금 점.
- 우리 단지 주황: 이름이 같은 SPBD 건물의 지번(bd_mgt_sn 앞 19자리) 또는 실거래 지번(gu = 동, sn[11:15] 본번, sn[15:19] 부번)이 같은 5층 이상 건물.

## T-6. 단색 지도 건물 채우기 (2026-11-23)
- 국토부 GIS건물통합정보(bld/)에 빠진 신축 단지(예: 전북혁신도시)를 채우려고 단색 배경·z14.5↑에서 spView()가 브이월드 LT_C_SPBD를 0.01° 칸마다 JSONP로 받음(칸 캐시 40개). 2D = vb_sp(면, b2 아래), 3D = vb_sp3(기둥, 국토부 건물 bbox 안에 중심이 든 것은 dup=1로 빼서 겹치지 않게). 브이월드 키가 없으면 안 그림.

## T-2. KTX역 실제 이동 시간 (데이터 갱신 없음, 2026-11-22)
- KTX역 목록 = stations.json 중 t='ktx' + 운행 중 KTX 노선(rail.json k='ktx')이 지나는 역 + `KXN`(수서·동탄·평택지제(2026.9 KTX·SRT 통합), 행신, 서대전·계룡·논산(기존선 KTX), 원주·제천·단양(중앙선 KTX-이음), 서울). 노선·정차역이 바뀌면 KXN을 고친다. 단지마다 직선 가장 가까운 KTX역 a.kx, 지하철 없는 시는 a.tr = a.kx.
- 단지 카드·임장 코스·관심 단지 비교: OSRM 공개 서버(router.project-osrm.org, table/v1/driving, 브라우저에서 바로 호출, 키 없음)로 직선 가까운 KTX역 3곳 + 가까운 버스터미널까지 자동차 시간·도로 거리를 받아 가장 빠른 KTX역을 보여 줌. 막힘·신호 대기 반영 안 됨, 서버에 닿지 않으면 직선거리. 카카오맵 '길찾기' 링크(map.kakao.com/link/to).

## T. 브역대신평초·주변 생활권 (데이터 갱신 없음, 2026-11-22)
- 단지 카드 '브역대신평초'(카드를 열 때 계산)와 '주변 생활권' 단추, 임장 코스(동네 → 단지 → 평가 → 역 → 초등학교 → 상권 → 생활권 → 병원 → 편의시설 → 공원 → 호재 역 → 정리).
- 기준(이 지도 기준, ml.tpl.html `BRD`·`bydsOf`): 브 = 국토교통부 2026년 시공능력평가(2026.7.30 공시) 1~10위 건설사 브랜드를 단지 이름에서 찾음(래미안·힐스테이트·디에이치·자이·푸르지오·써밋·e편한세상·아크로·롯데캐슬·르엘·더샵·오티에르·SK뷰·아이파크). **매년 7월 말 시평 발표 뒤 BRD 순위를 고친다.** 역 500m ✓·1km △ / 대 = bld 타일에서 같은 동·지번(또는 이름)인 공동주택 연면적 합 ÷ 100㎡로 세대 규모 추정, 1,000↑ ✓·500↑ △(건물 자료에 빠진 동이 있으면 작게 나옴) / 신 10년 이내 ✓·20년 △ / 평 = AWS Terrain Tiles(terrarium z15, 브라우저에서 바로 읽음) 단지 중심과 300m 둘레 8점의 고도차 10m 미만 ✓·25m △, 1.5km 안 역과의 고도 차 / 초 400m 안이고 roads_big 왕복 8차선 큰길을 안 건너면 ✓·800m △.
- 생활권: 상권 = shop.json 상권 덩어리(1.5km 안, 점포 수 ÷ (1+2×거리) 최대) 또는 서울 shop_zone(1.2km 안 가장 가까운 발달상권·전통시장·관광특구), 도로 이름 = 그곳으로 날아가 OpenFreeMap transportation_name을 화면에서 읽음, 업종 수 = 단지 500m 안 250m 칸 합계. 시설 이름 = OpenFreeMap poi(class hospital·doctors·dentist·pharmacy·grocery·park·library·town_hall·post·cinema·sports_centre) 1km 안. OSM에 동네 의원·편의점은 빠진 곳이 많음 → 병원·약국 수는 상가정보 칸으로 본다. 공식 병의원(건강보험심사평가원)·대규모점포·도시공원 표준데이터로 바꾸려면 PC 다운로드 폴더 접근이 필요(2026-11-22 미승인).

## D. 빌드·검증·게시
- (2026-12-12) 화면만 고칠 때는 gen.py 대신 `python3 pipeline/sync_pages.py`(템플릿 → index.html·old.html·bld.html, 자리표시자 값은 지금 게시 파일에서 유지, `--bump` 빌드 번호, `--set 이름=값`, `--check` 일치 확인). Claude Code에서는 템플릿 저장 시 hook이 자동 실행(CLAUDE.md 참고).
- (GitHub 게시) gen.py는 index.html(새 지도)·old.html·ml.html·bld.html을 만든다. 커밋할 때 이 파일들을 함께 넣고, 저장소 루트의 vwkey.js(브이월드 공용 키)는 건드리지 않으며 프로젝트 문서에 내용을 옮기지 않는다.
1. (ml.tpl.html도 함께 처리됨) `HWYDATE="(hwy 갱신 시 오늘, 아니면 기존 값: 2026년 11월 17일 조회)" python3 gen.py` → index.html
2. 검증: `python3 -c` 로 data/*.json 파싱, rail 노선 수 80개 이상, stations 1000개 이상, index.html에 `__` 자리표시자가 남지 않았는지.
3. 게시: `mcp__claude-artifacts__get_artifact`로 현재 version 확인 → `publish_files(slug, base_version, files=[index.html, data/rail.json, data/stations.json (+ data/hwy.json, data/edu.json, data/hagwon_grid.json, data/hagwon_pts.json, data/pop.json, data/flow.json, data/roads_big.json, data/roads_main.json, data/shop.json, data/shop_zone.json, bld.html)], label="정기 업데이트 YYYY-MM-DD")`. mode는 기본 patch.
4. 템플릿을 고쳤으면 Projects 도구로 `kr-map/index.tpl.html`(및 고친 스크립트)을 덮어쓴다.
5. `kr-map/CHANGELOG.md`에 날짜·바뀐 내용 한 줄 추가.
6. 사용자에게 바뀐 점을 짧게 보고(SendUserMessage). 바뀐 게 없으면 "변경 없음"과 확인한 출처만.

## 손대지 않는 것
- 지형(terrain.json), 강·호수·저수지(water.json), 행정경계(sub.json): 거의 변하지 않으므로 자동 갱신 대상 아님. 사용자가 요청할 때 수동 갱신.

## 전국 확대 준비 (2026-11-24)
- 대상 시도는 `pipeline/regions.py` 한곳에서 관리. 기본값은 지금의 8개 시도, `REGIONS=all`이면 17개 시도, `REGIONS=11,26`처럼 법정동 시도코드로 직접 지정. build_edu·build_pop·build_apt·build_shop_zone·shop_extract·build_bld_addr가 이 파일을 읽음(기본값 결과는 이전과 같음).
- 전국으로 넓힐 때 새로 받아야 하는 원본: 실거래가(매매·전월세) 나머지 9개 시도, GIS건물통합정보 9개 시도, 버스정류장·학원(상가정보)·초중고 위치는 원본이 이미 전국이라 다시 추출만, 한국부동산원 지수는 전국 시군구 포함 여부 확인, 통근 추정 목적지(강남·여의도·광화문·판교)는 권역별 중심지(부산 서면·센텀, 대구 동성로, 광주 상무 등) 추가 필요.
- 화면 쪽 남은 일: apt.json(8개 시도 7.5MB)을 시도별 파일로 나눠 보이는 지역만 받기(전국이면 2배 안팎), 안내 문구의 '서울·경기…' 지역 표기를 자료에서 읽어 오기, 지역 바로가기 목록에 새 시도 추가.
- 주차대수: K-apt(공동주택관리정보시스템) 단지 기본정보의 주차대수(지상·지하)·세대수를 받아 단지에 붙이면 '세대당 주차대수' 표시·점수 반영 가능(공공데이터포털 인증키 또는 K-apt 엑셀 파일 필요, 아직 없음).

## U. 세대수·주차대수 (분기 권장, 내장 브라우저 필요, 로그인 불필요)
- 원본: K-apt 자료실(https://www.k-apt.go.kr/web/board/webReference/boardList.do) '관리비공개의무단지 기본정보(날짜)' 엑셀(매주 금요일, 전국 약 2.2만 단지, 88개 항목: 세대수 14·동수 13·총주차 52·지상 53·지하 54·시공사 22·최고층 69 등). 글을 열고 `dx5.get('BOARD_FILE').getItems()[0].url`을 fetch → 페이지 안에서 xlsx(zip)를 풀어(시트는 inlineStr) 읽는다.
- 같은 페이지에서 사이트의 data/apt.json을 받아 시도코드|동리|지번(안 되면 시도|동리|단지명)으로 잇고, apt.json 순서대로 '세대,주차,지하' 줄을 만든다. 컨테이너로 옮길 때 PC 폴더 접근이 없으면 gzip한 바이트를 화면에 흑백 4px 칸으로 그려 확대 캡처(zoom) 이미지로 받아 풀 수 있다(조각마다 해시 검산, /home/claude/work/dec.py 방식).
- data/kapt.json = {ref, k:{"시군구코드|동 지번"(겹치면 |단지명): [세대수, 총주차, 지하주차]}}. 전국 확대 때는 apt.json만 넓히면 같은 방법으로 붙는다(원본이 전국).
- 2026-12-19 9개 시도 추가: K-apt 자료실 2026.12.18판 엑셀을 내장 브라우저에서 바로 풀어(파일 받기 없이 fetch→zip 해제→sheet1.xml) apt.json과 '시도+동+지번'(여럿이면 단지명)으로 짝짓고, 새 키만 결과(apt.json 순번·세대수·총주차·지하)를 gz로 받아 합침 → 6,860곳 보탬(전체 19,240). kapt.json에 ref9='2026-12-18' — 화면 표기도 시도에 따라 11.20/12.18. 2026.12판부터 광주·전남은 '전남광주통합특별시'(법정동코드는 아직 29·46·12 혼재).

## V. 커뮤니티 시설(부대복리시설) — GitHub Actions가 매일 자동
- `.github/workflows/kapt-fac.yml`이 매일 새벽 3:17(한국)에 `pipeline/build_kapt_fac.py`를 돌려 `data/kapt_fac.json`과 캐시(`pipeline/kapt_fac_cache.json.gz`)를 커밋한다. 하루 호출 한도에 걸리면 멈췄다가 다음 날 이어서 채운다(전국 처음 채우기 3~4일).
- 필요: 공공데이터포털 활용신청 2개(단지목록 15057332, 공동주택 기본·상세 15058453) → 인증키(인코딩)를 저장소 Secret `DATA_GO_KR_KEY`로 등록. 키가 없으면 그냥 건너뛴다.
- data/kapt_fac.json = {ref, src, t:[시설 13종], k:{"시군구코드|동 지번":[시설 비트, 전기차충전기 수]}}. 앞 9종을 '커뮤니티 N종'으로 센다.

## W. 버스 노선 모으기·검증 — GitHub Actions가 매일 자동 (2026-12-08)
- `.github/workflows/bus-routes.yml`이 매일 새벽 4:41(한국)에 `pipeline/build_bus_routes.py`를 돌려 `data/busr/`를 커밋한다. 수동 실행: Actions → '버스 노선 모으기' → mode `collect`(기본) 또는 `probe`(응답 필드 확인 → `pipeline/bus_probe.json`).
- 필요: 공공데이터포털 활용신청 3개(2026-12-08 승인) — 서울특별시_노선정보조회 서비스, 경기도_버스노선 조회, 국토교통부_(TAGO)_버스노선정보. 키는 Secret `DATA_GO_KR_KEY`(V와 같은 키, 파일에 적지 않음).
- 개발계정 하루 한도 때문에 API마다 하루 950번(환경변수 SEOUL_MAX·GG_MAX·TAGO_MAX)에서 멈추고 다음 날 캐시(`busr_cache.json.gz`, Actions cache)에 없는 노선부터 이어 받는다. 노선 목록은 7일마다, 노선 상세는 30일 지나면 다시 받는다. 전부 모이기까지 며칠 걸림 — routes.json의 n(모은 수)/want(목록 수)로 확인.
- 범위: 서울(서울시 API), 경기(경기도 API, 시외버스 41~43 제외), 인천·대전·세종·충북·충남·전북(TAGO, 시도 코드 앞자리 12·23·25·33·34·35). 가상 경유 지점은 정류소에서 뺌.
- 검증 표시(routes.json r[7] 글자): J 정류소 간격이 기준(도시 3km·그 밖 8km)과 그 노선 중앙값 간격의 6배를 모두 넘음(광역·공항버스 제외), O 정류소 일부가 경로에서 120m 넘게 벗어남, X 국토부 전국 정류장 위치(data/bus)와 안 맞는 정류소 30% 초과, P 경로 좌표 없음(정류소를 곧게 이어 그림, TAGO는 경로 API가 없어 전부 P — 지도에서 ⚠ 안 붙임). 요약은 data/busr/check.json.
- 출력: routes.json {ref, src, n, want, tiles, r:[[키, 번호, 종류, 지역, 기점, 종점, 정류소 수, 검증, 받은 날]]} · s/<위도10>_<경도10>.json 정류소→노선 번호 · g/<번호//50>.json 노선별 정류소·경로. 종류: W 광역·직행좌석, G 간선·일반, B 지선, T 마을, C 순환, N 심야, A 공항, E 기타.
- 지도(ml.tpl.html): 역 카드·교차점 카드(역 300m 안), 버스정류장 카드(40m 안)에 노선 목록 — 카드 안 범위 막대로 역 100~1000m·정류장 20~300m 조절(localStorage krmap_brr), 노선을 누르면 경로·정류소를 그리고 검증 결과·카카오맵 확인 단추. 변수 이름 BR은 시세 색에 쓰이므로 버스 쪽은 BRX.
- 버스 뻗어나감(brTree, 역·교차점 카드): 역 둘레 범위 안 정류소에 서는 노선마다 역에 가장 가까운 경로 지점에서 앞뒤로 따라가 '뻗어나감 거리'(1~10km, 기본 3km) 원을 벗어나는 곳까지 그림(레이어 brt 선·brte 끝 점·brtc 원). 반투명이라 여러 노선이 겹친 길이 진하게 보임. 경로 좌표가 없는 TAGO 노선(인천·대전·세종·충북 등)은 정류소를 곧게 이은 선이라 대략.
- 두 단추는 다시 누르면 꺼짐(켜진 단추 먹색). 버스정류장 카드에도 같은 상자: '이 정류장만'(30m) / '주변 정류장 포함'(정류장 둘레 범위 막대) 중 골라 출발, 갈아탈 때는 걷는 거리 막대(krmap_brr.bsm).
- 환승 횟수로 보기(brLevels, 역·교차점 카드): 역에서 '걸어갈 거리'(100~1000m, 기본 500m) 안 정류소에서 출발, 그 정류소에 서는 노선의 정류소 = 1번 탑승(초록), 거기서 같은 거리 안 걸어서 갈아탈 수 있는 노선 = 2번(노랑), 3번(주황), 4번(빨강). 뻗어나감 거리 원 안 정류소만(s 칸 자료), 선은 노선이 처음 닿은 단계 색. 방향·배차·시간은 따지지 않음. localStorage krmap_brr {st, bs, rch, wk}.
- 직선 없애기(2026-12-08): ① 모으기 뒤 road_paths()가 경로 좌표 없는 노선(TAGO 전부)을 정류소 순서대로 OSRM 공개 서버(router.project-osrm.org, 키 없음, 1초 간격, 80정류소씩, 하루 OSRM_MAX=900번)로 이어 경로를 만들고(표시 R), 경로가 있어도 2km 넘게 건너뛰는 빈 구간(서울 API가 시 밖 경로를 빼는 광역버스 등)을 두 점 길찾기로 채움(표시 F). 길찾기 결과가 직선의 2.5배(+1.5km/빈 구간은 +3km)보다 길면 그 구간은 직선 유지. 캐시의 노선이 새로 받아지면(30일) 다시 계산. ② 지도(brRuns)는 경로 없는 노선의 1.2km 넘는 정류소 건너뜀, 경로 있는 노선의 3km 넘는 꼭짓점 건너뜀을 끊어서 그림.

## X. 오른쪽 빠른 버튼 묶음 (2026-12-08)
- 지도 · 순위 · **단지** · **교통**(지하철+버스 함께 보는 것: 교통 편의도 L_acc, 고속도로 IC L_ic, 교차점 찾기 유형 체크(.xgT와 같이 움직임)·이 화면에서 찾기·지우기·자세한 조건=후보지 탭) (시세 L_apt, 단지 이름 lbl:aptnm) · **지하철**(전철 노선·역, 역세권 원(ysm), 공사·계획 노선·호재역) · **학군**(초·중·고, 학원 밀집도·위치) · 정비 · 도로 · **버스**(버스정류장·교통 편의도 + 그린 버스 선 지우기) · **이름**. 항목 id가 lbl:로 시작하면 이름 표시 체크(lblEl)를 바꿈. 묶음 버튼(data-g)은 누르면 작은 창(#rgPop, RGP 정의)에서 골라 켬 — 옆 패널 체크박스를 그대로 바꾸므로 둘이 같이 움직임. 켜진 항목이 하나라도 있으면 버튼이 켜짐(전철 노선은 기본 켜짐이라 셈에서 뺌). 창 밖을 누르거나 Esc면 닫힘.
- 이름 주의: 최상위에 RG가 이미 있어 묶음 정의는 RGP. 빌드 뒤 node --check가 실패하면 커밋하지 않는다.

## Y. 교통 편의도 (지하철 + 버스, 2026-12-08)
- `python3 pipeline/build_bus_acc.py`(저장소 루트, bus-routes.yml이 노선 빌드 뒤 자동 실행) → data/busr/a/<위도10>_<경도10>.json + a/index.json. 칸 = 위도 0.0025°×경도 0.003°(약 280×265m), 정류소 400m·역 1.2km 안 칸만.
- 점수(이 지도 기준): 지하철 A 0~60(가까운 전철·도시철도역 직선 400m 60 → 1.2km 0) · 버스 B 0~60(400m 안 노선 수 N, 광역·직행좌석 2배, 45×log(1+N)/log(31) + 그 노선이 정류소 300m 안으로 지나는 지하철·KTX역 수 S, 15×min(1,S/8)) · 총점 = (큰 쪽 + 작은 쪽×0.4)÷0.84 → 지하철이 없어도 버스가 좋으면 최대 71. 등급 80 매우 편리·65 편리·45 보통·25 불편.
- 버스 자료 일부(p): 0.1° 칸에서 노선 자료가 있는 정류소 ÷ 국토부 전국 정류장(data/bus) < 0.8. 수집이 끝나기 전에는 대부분 일부라 버스 점수가 낮게 나올 수 있음(카드에 안내).
- 지도: 패널 '교통·역세권'과 빠른 버튼 '버스' 창의 '교통 편의도 색칠'(L_acc, 레이어 accf, 시 단위 z10↑ 화면 안 칸만 로드), 칸을 누르면 점수 내역, 단지 카드에 '단지 자리의 교통 편의도'.
- 이름 표시 빠른 버튼(2026-12-08): 오른쪽 '이름'(data-g="lbl") 창 = 분류(지역·교통·자연·생활·학군·내 것·시세·배경) 체크 + 항목 체크 + 기본값·모두 켜기·모두 끄기(LBLC·LBLD). 옆 패널 '이름 표시'에도 '기본값' 단추. 기본값은 버스정류장·상권·단색 지도 시설 이름만 끔. 저장(localStorage krmap_lbl)이 없는 첫 방문은 기본값으로 시작.
- 버스 모으기 속도(2026-12-08 바꿈): API 셋(서울·경기·TAGO)을 동시에 돌림, 기본 상한 각 9,000회(서버가 한도 응답이나 빈 응답 40번 연속이면 그 API만 멈춤), 200분 시간 예산(BUSR_BUDGET_MIN) 뒤 저장. TAGO는 덜 모인 시군부터 한 노선씩 돌아가며 받음(예전엔 인천부터 차례라 전북이 0이었음).

## Z. 임장 코스 추가 항목 (2026-12-08)
- 고속도로 IC: data/ic.json = OpenStreetMap highway=motorway_junction 중 한글 이름(JC·분기점·휴게소·교차로 제외, 같은 이름 2.5km 안 하나로) 875곳. 내장 브라우저에서 Overpass(maps.mail.ru 미러)로 `node["highway"="motorway_junction"]["name"](33.0,124.5,38.7,131.0);out;` → 걸러 다운로드. 임장 첫 교통 장면에 15km 안 가장 가까운 IC를 넣고(IC 점이 본선 위라 길찾기가 다른 IC로 돌아가므로 시간은 직선×1.4·시속 35km 어림) "고속도로는 ○○IC까지 차로 약 N분". 반기마다 고속도로(C)와 함께 갱신 권장.
- 대중교통: 첫 교통 장면 설명에 교통 편의도(data/busr/a, _accAt) — 400m 안 버스 노선 수·광역 수·버스 한 번에 닿는 지하철·KTX역 수·점수와 등급. 버스 자료 수집 중인 곳은 그렇게 말함.
- 남향: bldOf(국토부 건물)·도로명주소 건물(신축 단지)에서 이 단지 5층 이상 동 모양의 긴 축(주성분)에 수직인 방향 중 남쪽에 가까운 쪽을 앞으로 봐서 정남과의 각도 — 22.5° 안 남향, 45° 안 남동·남서향, 그 밖 동·서향. 긴 축/짧은 축 1.6 미만(타워형·ㄱ자)은 판단 안 함(orientOf). 단지 장면 설명, 자랑거리(판상형 80%↑ 남향), 아쉬운 점(남향·준남향 50% 미만). 실제 거실 방향은 평면도로 확인해야 함(이 지도 기준 추정).
- 학군지: 1km 안 입시·교과 학원 수(hgNear, 상가정보 250m 칸) 250↑ '학군지(학원가 한가운데)', 100↑ '학원가 가까움', 30↑ '학원 보통', 그 밖 '학원 적음' + 3km 안 가장 가까운 학원가 이름. 학교 장면 설명·세부, 자랑거리(250↑). 학업성취도·배정은 자료 없음 → 교육청 확인 안내.
- 임장 설정창(2026-12-08): '넣을 장면'(자랑거리 brag·점수 sc·브역대신평초 by·교통 st·학교·학군 el·상권 shop·병원·공원 life·호재 역 fut·주변 단지 비교 cmp·아쉬운 점 bad)과 '설명에 넣을 것'(대중교통 bus·IC ic·남향 sun·학군 hak) 체크 → TOPT.g·TOPT.x(localStorage krmap_tour). 시작·단지·정리는 늘 들어감. 저장된 설정에 없는 키는 켜진 것으로 봄(O.g[k]===0만 뺌).
- 지하철 없는 시 교통: 장면 이름 '교통', 설명 순서 = 매일 쓰는 교통(버스·교통 편의도) → 고속도로 IC → 멀리 갈 때 KTX·터미널. 점수 교통(scoreParts T) = 버스 자료가 다 모인 곳은 교통 편의도 버스 점수 0.6 + KTX 0.2 + 터미널 0.2(d._ac), 아니면 예전대로 KTX·터미널 반반.
- 버스 환승 거점(2026-12-08): build_bus_acc.py 끝에서 data/busr/hub.json — 노선 많은 정류장부터 150m 안 정류장을 한 곳으로 묶고, 같은 지역·같은 번호 노선(방향·변형)은 하나로 셈. 기준은 지역마다(2026-12-08 밤): 그 지역 노선 번호 수의 6%(6~15개, 서울·경기 15) 이상이면서, 지방은 지역 1등 거점의 35% 이상·지역 노선 번호 수/8(5~60곳)까지만(군 지역 변형 노선이 많아 작은 정류장이 쏟아지는 것 막음), 서울·경기·인천은 최대 400곳. 끝에 [12] 그 지역 기준 추가, hub.json min = 지역별 기준. (2026-12-08 밤 2) hub.json에는 노선 번호 5개↑ 묶음을 모두 넣고(약 1.4만 곳, 1.2MB) [13] 방면 = 노선마다 거점 가까운 정류소에서 앞뒤로 2km 넘게 간 정류소의 8방위 비트(북=1, 시계방향, 거점에서 0.6km 안이면 뺌), [14] 기본 표시(위 지역 기준을 통과하면 1). 교통 창 '버스 거점 기준 자동' 체크를 끄면 노선 최소(5~60)·최대(10~200, 200=제한 없음)로 고르고, 방면 최소(1~8)는 늘 적용(localStorage krmap_hubf {a,mn,mx,dr}). 거점 카드에 방면(방향 이름). [이름, 경도, 위도, 노선 번호 수, 광역 수, 정류장 수, 가까운 지하철역 m, 역 이름, 버스 한 번에 닿는 지하철·KTX역 수, 지역]. 지도 '교차점 찾기' 유형 '버스 환승 거점'(t='b', 초록), 카드에 주변 노선·뻗어나감 상자.
- 배차 간격(2026-12-08): 서울은 노선 목록(getBusRouteList)의 term·firstBusTm·lastBusTm(목록에 tm이 없으면 7일 기다리지 않고 다시 받음), 경기는 getBusRouteInfoItemv2(peekAlloc·nPeekAlloc·upFirstTime·upLastTime), TAGO는 getRouteInfoIem(intervaltime·intervalsuntime·startvehicletime·endvehicletime)을 노선 받을 때 한 번 더 불러 캐시 C['info']에 둠(남은 한도로 이미 받은 노선도 채움). routes.json r[9] 배차 분, r[10] 첫차, r[11] 막차(HHMM).
- 교통 편의도 버스 점수는 노선 수 대신 시간당 버스 대수(같은 번호는 한 번, 60÷배차 최대 12대, 모르면 4대, 광역 2배; 60대면 만점). a 칸 [10] 점수용 대수, [11] 그대로 대수. hub [10] 시간당 버스, [11] 배차를 아는 노선 비율.

## AA. 내 생활권까지 대중교통 (2026-12-08)
- 생활권 = 사용자가 고른 최대 5곳(이름은 placeOf로 역·동·대학·단지 검색, 또는 '지도 가운데'), 중요도 높음3·보통2·낮음1. localStorage krmap_life [{n,lng,lat,w}]. 정하는 곳: 교통 창 '생활권 정하기', 카드의 '생활권 정하기/바꾸기'(lifeAsk, meDlg 창 재사용).
- 계산(lifeEval, 이 지도 기준 어림): 0.8km 안이면 걷기. 아니면 ① 버스 직행 = 출발·생활권 각 500m 안 정류소에 함께 서는 노선(brNear), g 조각의 정류소 순서에서 두 지점에 가장 가까운 정류소 사이 거리(방향은 따지지 않음) ② 직행이 없거나 35분 넘으면 1회 환승 = 출발 쪽 노선 40개 × 도착 쪽 노선 40개, 300m 안 걸어서 갈아탈 정류소 쌍 ③ 지하철 = subwayMin(rgraph, 2km 걷기) ④ 2km 안이면 걷기도 후보. 시간 = 걷기 wmin + 기다림(배차 절반, 최대 15분, 모르면 7.5분) + 탄 거리 ÷ 속도(시내 18·광역 30km/h) + 환승 걷기·기다림. 가장 빠른 것. 점수 = 중요도 가중 평균 LIN(분, 15→100점, 75→0점). 등급 25·40·55·75분.
- 표시: 단지 카드(교통 편의도 아래), 역·정류장·교차점 카드(버스 상자 아래), 교통 창 '지도 가운데에서 점검'. '길 보기' = 고른 버스 구간을 brt(1번째 초록 L1·환승 노랑 L2)·brte(생활권 점)로.
- 교통 창 '내 생활권 직행' N곳 이상: 버스 거점 150m 안 노선 번호(지역|번호)가 생활권 500m 안 노선 번호와 겹치면 그 생활권은 직행(_lifeHub, 생활권 0.8km 안이면 걷기로 셈). HF.lf.
- 교차점 보기 고르기(2026-12-09): 교통 창 seg(data-xm) all = .xgT 1·2·3·w·b, sub = 1·2·3·w, bus = b, lk = b 중 h[6](가까운 지하철역 m) 0~300만. HF.xm(krmap_hubf). 창을 다시 그리는 단추를 눌러도 닫히지 않게 바깥 클릭 판정에 e.target.isConnected.
- 장소·주소 찾기(2026-12-09): geoFind(v) = placeOf(지도 목록) + 브이월드 검색 API 2.0(req/search, type=place / address&category=road / 숫자 주소면 parcel, JSONP vwJ, vwkey) 합쳐 이름 같고 200m 안이면 하나로, 최대 10개. 생활권 창은 칠 때 0.35초 뒤 후보 목록(.lfSug), 직장(meAsk)·생활권 저장도 못 찾으면 이걸로.
- 기준점 표시(2026-12-09): 원본 xsel, 레이어 xselr(퍼지는 고리, requestAnimationFrame으로 약 30fps radius 9→33·투명도 1→0, 1.4초 주기)·xselc(분홍 #e64980 점). window._xsel(c|null). SHOW.xpt·showStation·SHOW.bus·지도 가운데 점검에서 켜고, _brClear(카드 닫기·새 카드)·단지 카드에서 끔. 켤 때 moveLayer로 맨 위.
- 생활권 창 개편(2026-12-09): lifeAsk = 검색칸 #lfQ(geoFind, 0.35초, 후보만 #lfS 다시 그림 — 휴대폰 자판 유지) + '지금 지도 가운데' + 목록 줄(.lfW ★ 1→2→3, .lfM 필수, .lfU 위로, .lfD 빼기), 바뀔 때마다 krmap_life 저장. 필수 기준 LMAX(krmap_lifemax, 기본 45분): 카드 머리에 '필수 모두 N분 안'/'필수 n곳 미달', 줄에 '미달'. 카드 버튼 .lfAdd = 카드 제목 이름으로 이 자리를 생활권에.
- 생활권 길찾기(2026-12-09, lifeRoutes): ① 걷기(2km 안) ② 버스 직행(출발·생활권 500m 안 공통 노선, 번호마다 가장 빠른 것) ③ 버스 1회 환승(번호 쌍, 두 번째 노선마다 가장 빠른 것, 최대 4) ④ 지하철 = rgraph 다익스트라, 출발은 1.5km 안 역 걷기 + 출발 쪽 버스로 닿는 역(정류소 300m 안, 출발에서 0.8km 넘는 역만), 도착은 1.5km 안 역 걷기 + 역 300m 안 정류소에서 생활권 쪽 버스(생활권에서 0.8km 넘는 역만); 이전 노드(PV)로 역 순서를 되짚어 같은 역 두 노드 = 환승(5분), 구간 노선 이름은 두 역이 함께 가진 rail 노선(lfLine). 지하철 길은 서로 다른 것 4개까지. 같은 탈것 순서는 하나로, 정류장 4분 미만 버스·12분 넘는 처음/끝 걷기 길은 다른 길이 있으면 뺌, 가장 빠른 길 +25분 안 최대 6개. 카드: 가장 빠른 길 단계, '10분 차이 안 길 N개', <details> 다른 길 + '지도에'(lifeDraw: 버스 구간 초록/노랑, 지하철 보라 역 잇기). brGS = g 조각에서 정류소 좌표·이름·누적 거리.
- geoFind 정렬(2026-12-09): 역 이름은 sts에서 같은 이름을 모두(노선 이름 붙여) 넣음 — idx는 같은 이름 역이 하나만 남아(대구 용산역이 서울 용산역을 덮음) placeOf만 쓰면 엉뚱한 곳. 결과는 이름이 딱 맞는 것(ex) 먼저, 그다음 지도 가운데에서 가까운 순, sub에 '지금 화면에서 N km'. 생활권 줄에 sub(노선·주소) 작게.
- 생활권 보기(2026-12-09): lifeRoutes는 모든 후보(최대 40, sl=어색한 길, nv=탈것 수)를 돌려주고 lfPick(all, LMODE)가 보기별로 거름 — all / bus(지하철 없음) / sub(버스 없음) / one(탈것 1개). 지하철 다익스트라를 버스 섞기(runSub(true))와 걷기만(runSub(false)) 두 번. LMODE는 krmap_lifemode, 카드 .lfMd 단추를 누르면 다시 계산 없이 lfMode로 다시 그림.
- 장소 검색 순위(2026-12-09): vwSearch place size=30(+district L4 '동·읍·면·리·가'로 끝날 때), vwScore = 이름 같음 0 / 앞부분 같음 1+남는 글자/8 / 포함 2+…/ 글자 순서 맞음(줄임말) 1.4+… / 그 밖 4, 분류가 점포·식당·편의·정류장(VWBAD)이면 +1.5(같은 이름이면 +1), 병원·학교·역·관공서·백화점·마트·공원(VWGOOD)이면 −1.2. 0.5 단위로 묶고 묶음 안은 지도 가운데에서 가까운 순.
- 길 지도에(2026-12-09): .lfRt(data-p='생활권,길') 줄 클릭 → lifeDraw(o,ev,pick,1): 그 길만 brt(버스 L1/L2·지하철 C)·brte(시작 점·생활권 점)·brtc(걷기 점선: 앞뒤 탈것 끝점 또는 출발·도착을 잇는 직선). 화면에 다 들어오면 확대 그대로, 벗어나면 fitBounds(카드 자리만큼 여백, 최대 z15).
- 길 고르면 조용히(2026-12-09): window._rtFocus(true) = 보이던 symbol 레이어 전부 + xpt·xwl·bus·accf·icp를 숨기고 목록(RTH, window._rtH)에 기억, vis()는 그 목록 레이어를 다시 켜지 않음. 레이어 rtl(원본 rtl)에 출발·도착·타는 곳·내리는/갈아타는 곳 이름(색 = 그 구간). _brClear(카드 닫기·새 카드)·pick 없는 lifeDraw에서 _rtFocus(false)로 되돌림.

## AB. 조건 찾기에 교통·생활 조건 (2026-12-09)
- 단지(recGo): 바로 거르는 것 = 초등(d.el[1] km, d.el[0]이 학교 기록), 학원(d.hg1), 큰 상권(d.cb[1]), 상급종합병원(bighosp 직선), 버스 거점(hub.json 기본 표시 d=1, hubNear 0.02° 격자). 그다음 비동기 = 교통 편의도(_accAt, 남은 단지 모두), 내 생활권(생활권까지 직선거리 중요도 가중 합이 작은 60곳만 lifeRoutes → lfPick(LMODE); 필수는 LMAX). recL: must/60/40/sort, recC, recH, recE, recG, recM, recQ. 정렬 life·acc·el·hg·cb.
- 동(cdGo): agg 종류 hb(동 안 버스 거점 수)·el(동 가운데에서 가장 가까운 초등 km)·cb(큰 상권 km) 추가, cdT 교통 편의도는 동 가운데 칸 점수, cdL 생활권은 가까운 40개 동만 동 가운데에서 길찾기, 점수순 정렬.
- 생활권이 없는데 생활권 조건을 고르면 생활권 창을 먼저 띄움.

## AC. 지하철 뻗어나감·검토 반영 (2026-12-09)
- subReach(starts,T): rgraph에서 (탑승 횟수, 시간) 순 최단 — 같은 역의 다른 노드로 가는 간선 = 환승(+1), T분·4번 탑승까지. 원본 sbt(역 사이 직선, 색 L1~L4)·sbte(역 점, 누르면 그 역). subBox는 brBlock(k='st') 맨 위에 붙고 250m 안 역이 rgraph에 있을 때만. 시간 막대는 krmap_brr.sbm.
- 길찾기 버스 방향: runs(P,p) = 500m 안에서 노선이 지나가는 곳마다 가장 가까운 정류소(가는 쪽·오는 쪽), pickO/pickT로 탈 곳 < 내릴 곳인 짝만. 한 방향만 실린 노선(TAGO 절반)은 그 방향으로만.
- 버스 수집 범위: build_bus_routes.py TAGO_SKIP=('11','31') — 전국(서울·경기는 각자 API). 덜 모인 시군부터 돌아가며 받으므로 전국 한 바퀴에 1~2주.
- hub.json = 기본 표시(d=1)만, hub_all.json = 노선 5개↑ 전체(교통 창에서 '자동'을 껐을 때만 받음).
- 남은 과제(전국 지도): ① 자료를 저장소 커밋 대신 외부 저장(R2 등)·배포 때만 올리기(.git 270MB) ② apt.json 시도별로 나눠 받기 ③ 실거래가 전국(REGIONS=all) — 새 단지 좌표를 Actions에서 못 찾는 문제(브이월드 502) 먼저 해결 ④ OSRM을 수집 작업 안에서 직접 실행 ⑤ 통근 목적지·학군 기준을 권역별로 ⑥ ml.tpl.html(2,500줄 한 파일)을 기능별 파일로 나누고 자동 시험(Playwright) 추가 ⑦ 건물·도로·학교 등 원본 9개 시도.

## AD. 실거래가 전국 (2026-12-09)
- apt.yml env REGIONS=all → update_apt.py가 SGG에 pipeline/sgg_all.json(admdongkor ver20261001의 시군구 256 + 옛 광주 29xxx·전남 46xxx 27, 값 = 지오코딩용 이름)을 더함. 최근 3개월은 전 시군구 매일, 옛 달은 rtcache/<op>_<ym>.sgg.json에 없는 시군구만 받아 합침(없으면 처음 8개 시도로 봄). API별 하루 9,500회라 60개월 채우기에 2~3일.
- 새 지역 단지 좌표: Actions에서는 브이월드가 막혀 pipeline/apt_need.json에 쌓임 → 내장 브라우저(bummagic.github.io, vwkey)로 JSONP 지오코딩해 apt_loc.json에 보탠 뒤 다음 실행부터 지도에 나옴(N-1 절 방법). 9개 시도 처음은 1만 곳 안팎.
- 미완: apt.json 시도별 분할(전국이면 약 15MB, 전송은 gzip 4MB 안팎), 지역 이동 목록·recR 지역 선택에 새 시도 추가, 2013 경계(sub.json)와 새 코드(12xxx) 연결.

## AE. 첫 화면 속도·자동차·버스+지하철 (2026-12-09)
- 첫 화면: muniGeo는 검색 때 merge(muniG), 이름표는 DCA(동 가장 큰 고리 가운데·면적) 가중 평균(wmean, 평균점이 동 가운데에서 멀면 가장 가까운 동 가운데), wlabMake는 첫 idle 뒤, terr·wb·rv(_terrFill·_watFill)는 켜질 때 1.2초 뒤, ys(_ysFill)는 역세권을 켤 때. 시험: Playwright + CPU 4배 느리게(/tmp/pwprof2.py 방식)로 longtask·줄별 시간.
- 택시: TAXI[SGIS 시도 2자리] = [기본, 기본거리 m, 거리 m/100원, 시간 초/100원], 없는 시도는 TAXI0. taxiTxt = 한산(느린 시간 10%)~혼잡(60%+3분) 범위. carT: 평소 ×1.25, 출퇴근 ×1.6+3분. lifeRoutes(o,t,car)가 kind 'car' 길을 넣고, lfOk는 'car' 보기에서만 차 길, 그 밖 보기에선 줄 아래 '.lfCar' 한 줄.
- carIso(c,[15,30,45]): 24방향×12거리 점 OSRM table 4번(90점씩) → 방향마다 평소 시간 안 가장 먼 거리로 다각형(ciso 원본, cisof·cisol). 교통 창 '자동차'.
- 지하철 상자: subReach(starts,T,'T'|'L'), 'T'는 선 색 = 두 역이 함께 가진 rail 노선 색(sbCol).
- brLevels(...,sub): 운행 중 k='m' 역을 ST에 넣고 노선 키 = -(rail 순번+1), 그림은 RAIL[j].l을 원 안만, properties.sb(굵게). BRv.wsub(기본 켬).

## AF. 배정 초등학교·통학구역 (학구도) — GitHub Actions 자동 (2026-12-13)
- 원본: 한국교육시설안전원 학구도(공공데이터포털 파일데이터, 키 필요 없음) — 초등학교통학구역 SHP(15159265)·학교학구도연계정보 CSV(15159266, 학구ID→학교)·초중등학교위치 CSV(15159184, 학교ID→위도·경도). 원본은 매년 3월·9월 갱신.
- `pipeline/build_edu_zone.py` + `.github/workflows/edu-zone.yml`(push 때·4월·10월 첫째 월요일 자동) → `data/eszone/<시도>.json`(통학구역 경계, 4~5m 단순화, k 0=통학구역·1=공동통학구역) + `index.json`(시도별 범위·기준일) + `data/apt_esch.json`({s:학교 목록, a:{"단지|지번":[통학구역 학교, 공동구역 이름, 공동구역 학교, 단지 반지름(K-apt 세대수×40㎡로 어림, 40~450m) 안 다른 통학구역 학교]}}).
- 지도: 단지 대표점이 들어가는 통학구역 학교를 `a.el`(배정, a.elA=1)로 쓰고 가장 가까운 학교는 `a.eln`. 카드·조건 찾기·비교·점수·임장 코스 모두 배정 학교 기준. 카드 덧말 = 같은 구역 다른 학교·공동통학구역·경계 근처·더 가까운 학교가 배정 아님. 동 배치도 아래 '동별 배정 초등학교'(동 중심점마다 통학구역 판정). 학군 메뉴 '초등학교 통학구역'(L_esz, z≥11, 공동 = 보라 점선).
- 한계: 단지 위치는 실거래 단지 대표점 하나라 큰 단지는 동마다 다를 수 있음(단지 어림 반지름 안에 다른 통학구역이 걸치면 표시). 실제 배정은 교육지원청 확인.

## AG. 어린이집·유치원 — GitHub Actions 자동 (2026-12-13)
- 유치원: 유치원알리미 '공시자료 다운로드'(e-childschoolinfo.moe.go.kr/download/getOpenData.do, 일반현황 gongsiListCode=05, JSON, 가장 최근 공시차수를 openData.do에서 읽음, 시도별). 로그인·키 불필요, 공공누리 1유형. 위도·경도·인가총정원·연령별 원아 수.
- 어린이집: 어린이집정보공개포털 보육정보공개 API '어린이집 기본정보' SHEET(StatCrInfoResult.jsp로 건수 → StatCrInfoExcel.jsp 엑셀, 정기 = 지난달 말일, 시도별). 키 불필요(포털 화면과 같은 요청 항목·Referer 필요). 운영현황 정상·재개만.
- `pipeline/build_kids.py` + `.github/workflows/kids.yml`(매월 5일) → `data/kids.json`({ref:{k,c}, k:[이름,유형,경도,위도,정원,원아], c:[이름,유형,경도,위도,정원,현원,통학차량]}). 유치원 7,119 · 어린이집 25,027(2026.11).
- 지도: 단지 카드 '어린이집·유치원'(국공립 어린이집·가장 가까운 어린이집·500m 안 수, 공립 유치원·가장 가까운 유치원·1km 안 수, 정원·현원), 학군 메뉴 'L_kid' 점(z≥13, 누르면 정원·현원·통학차량), 임장 학교 장면 대본에 국공립 어린이집·공립 유치원(카드를 연 단지의 d._kid).

## AH. 단지를 건물·테두리로 (2026-12-13)
- 시세를 켜고 줌 14부터(`aptTier` 'dot'·'pill'): 화면 가운데 0.01° 칸 20곳(14.8부터 12곳)의 브이월드 도로명주소 건물(LT_C_SPBD, `window._spbd`, 칸별 캐시 abC)을 받아 단지마다 건물을 고름 — 건물관리번호 앞 5자리(시군구)+본번(12~15)+부번(16~19)이 실거래 지번과 같거나 건물명이 단지명과 같고, 단지 점 600m 안. 한 건물이 두 단지에 걸리면 가까운 단지.
- 그림: `aptbf`(건물을 단지 지표 색으로), 고른 단지는 건물에 먹색 테두리(`aptbs`). 볼록 껍질 단지 테두리(`apthf`·`apthl`)는 도로·옆 단지와 겹쳐 그리지 않음(레이어만 남김). 가격표는 줌 14부터 늘 단지 이름과 함께. 동 번호(vb_spn)는 그 위로 옮김. 누르면 단지 카드. 건물을 찾은 단지는 점(apt)을 숨기고, 못 찾은 단지(브이월드 키 없음·자료 없음·화면 가장자리)만 점으로 남김. 지역 말풍선은 줌 14 전까지(전에는 13.4).

## AI. 거리 재기·지하철 실제 선로 (2026-12-13)
- 거리 재기(📏, msb): 점을 차례로 찍으면 직선/걷기/자전거/차로 이어 그림. 걷기·자전거 = routing.openstreetmap.de(routed-foot·routed-bike), 차 = router.project-osrm.org, 모두 route/v1 한 번(점 전부 경유). 화면 아래 가운데 상자(msbox)에 총 거리·시간, 구간별, 마지막 점 지우기·처음부터·끝. 방식은 localStorage krmap_msm. 경로 서버가 응답 없으면 직선.
- 지하철 실제 선로: `pipeline/build_rail_osm.py` + `rail-osm.yml`(매일, Overpass 원본은 지하철이 지나는 0.5° 칸 21곳을 칸별로 받아 Actions 캐시에 25일 보관 → 실패해도 다음 날 이어 받음) → `data/rail_osm.json`. 지도는 처음 화면 1.5초 뒤 받아 노선 이름이 같고 선로 비율 m≥0.5인 노선만 선을 바꿈(`window._railOsm` = 바꾼 노선 수).

## AJ. 시세 자료 시도별로 나눠 받기 (2026-12-13)
- `pipeline/split_apt.py`(apt.yml에서 update_apt.py 다음) → `data/apt/<시도>.json`(apt.json과 같은 형식, 그 시도 단지만) + `data/apt/index.json`(ref·from·to·m + b: 시도별 [서경,남위,동경,북위,단지 수]). apt.json은 학구도 등 다른 파이프라인이 읽으므로 그대로 둠.
- 지도 `aptLoad`: index → 지금 화면에 걸친 시도만 먼저 받아 지표 계산(aptProc) 후 그림 → 나머지는 화면 가운데에서 가까운 시도부터 하나씩 받아 계산·합침(aptD.a 뒤에 붙여 기존 번호 유지), 받을 때마다 `_aptMore`(시세·단지 이름표·즐겨찾기 다시 그림). 전국이 필요한 곳(단지 검색·내 조건으로 찾기)은 `window._aptAll()`로 다 받을 때까지 기다림. index가 없으면 apt.json 하나로.
- 동네 대비 가격(1km)은 시도 경계 근처에서 옆 시도 단지를 빼고 계산될 수 있음. 시군구 안 순위(입지 대비 가격)는 시도 안에서 끝나 영향 없음.

## AK. 분양권 거래·청약 분양 단지 (2026-12-14)
- `pipeline/build_presale.py`: 국토교통부 아파트 분양권전매 실거래(15126471, RTMSDataSvcSilvTrade) 전국 시군구 × 최근 12개월, (시군구,월) 캐시(rtcache_presale, 매일 최근 2개월만 다시), 시간 예산 35분. 해제 거래 제외. 위치 = pipeline/apt_loc.json 같은 열쇠('시군구|동 지번'), 모르는 곳은 pipeline/presale_need.json → 브라우저(사이트 탭, VK) 브이월드 지오코딩으로 apt_loc.json에 보탬. → `data/presale.json`.
- `pipeline/build_apply.py`: 청약홈 분양정보(15098547: getAPTLttotPblancDetail·getAPTLttotPblancMdl)·경쟁률(15098905: getAPTLttotPblancCmpet), api.odcloud.kr, 최근 2년 모집공고. 위치 = pipeline/apply_loc.json(공급위치 → 좌표, 모르면 [null,null]로 남김 → 브라우저 지오코딩). → `data/apply.json`.
- `.github/workflows/newdata.yml` 매일 07:07(청약홈 먼저, 분양권 다음). 키는 `.strip()`(Secret 끝 줄바꿈 때문에 URL 오류 났음).
- 지도: 시세 묶음 'L_pre'(보라 점·이름+최근 가격, 누르면 최근 25건) · 'L_apl'(청록 점, 당첨 발표 전 = 진한 색, 이름+최고 경쟁률, 누르면 일정·주택형별 분양가·1순위 경쟁률·청약홈 링크).
- 브이월드 지오코더는 짧은 시간에 1천 번 넘게 부르면 한동안 막힘 → 천천히(한 줄씩) 부를 것.

## AL. 아파트 탭 가격·준공 조건 (데이터 갱신 없음, 2026-12-14)
- `#aptQ`(ml.tpl.html, `#alg` 위): 기준 `aqK`(pm 매매 / jm 전세), 가격 `aqP0`~`aqP1`(억), 준공 `aqY0`~`aqY1`(년). `aqGet()`가 값 읽고 `aptApply()`의 `okQ`로 `_aptLst`를 거름 → 가격표·건물 색(aptBld)·지역 중앙값이 모두 같은 목록을 씀.
- 가격은 `repT(d,k)` = 면적 선택(aptArea)에 맞는 타입, '전체'면 84㎡에 가까운 타입의 최근 매매가(t[1]) 또는 전세 중앙값(t[4]), 만원 단위라 억×1e4로 비교. 그 값이 없는 단지는 가격 조건이 있으면 빠짐. 준공은 d[3].
- 조건이 있으면 지금 화면을 사방으로 화면 크기만큼 넓힌 범위(`window._aqB`)의 단지만 거름 — 그 밖으로 옮기면 moveend에서 aptApply 다시. 값은 localStorage `krmap_aq`. `#alg`에 '이 화면 둘레 조건에 맞는 단지 N곳'.

## AM. 검색 (데이터 갱신 없음, 2026-12-14)
- 검색창 `#q` 아래 자체 목록 `#qs`(datalist 안 씀 — 띄어 쓴 낱말 검색이 안 됨). `qFind()`: 낱말(공백 구분, '아파트' 제외)이 모두 들어 있으면 맞음. 단지는 이름 + d[5](동 지번) + 시군구(muniName(fs[d.dg])) 묶음(`d._qh` 캐시), 점수 = 이름 일치 정도 − 이름에 든 낱말 수×0.5 + 지도 가운데까지 거리(최대 2). 지역·역·노선(idx)은 낱말로 시작하면 맨 위.
- 받아 둔 aptD로 먼저 찾고, 전국 자료가 다 오면(`_aptAll`) 다시 찾음. 고르면 단지는 goApt, 나머지는 hitGo(이전 go 분기).

## AN. 실사 3D 단지 가격표·건물 저장 (데이터 갱신 없음, 2026-12-15)
- v3d.html 끝 별도 `<script>`: `#apl` 층에 `.ap` 표지. 부모 → `{v3c:'apts',a:[[경도,위도,이름,면적 글,값 글,색,번호,고른 단지]]}`, v3d → 부모 `{v3d:'cam',c:getCam()}`(카메라 moveEnd마다)·`{v3d:'apt',i}`(표지 누름). 부모: `window._v3aptList(c)`(aptVis에서 반경 min(5,max(1.2,1.6·2^(16−z)))km, 220곳)·`_v3aptShow(i)` = SHOW.apt. aptPills가 돌 때마다 `_v3apts()`로 다시 보냄(지표·면적·조건 바꿈 반영).
- 표지 높이 = 땅 높이 + 40m, 화면 위치는 scene.postRender마다 계산, 3.5km 넘으면 숨김, 겹침은 목록 순서(거래 많은 순)로.
- 저장: globe.tileCacheSize=1000, 3D 타일셋 cacheBytes(구버전은 maximumMemoryUsage) 1GB/휴대폰 384MB. 실사 타일셋(TG9ENA) 선택 조각 ≥3이고 상자 건물(LoDALL) 조각의 절반 이상이면 facility_build_all 숨김(window._autoNo), 임장 코스가 세운 건물(_BP)이 있으면 건드리지 않음.
- v3d.html을 고치면 ml.tpl.html의 `v3d.html?v=` 값을 올려 브라우저 캐시를 넘김.

## AO. 임장 코스 섞어 쓰기 (데이터 갱신 없음, 2026-12-15)
- 임장 설정 '화면'에서 섞어 쓰기 · 영상용/가볍게/분석용을 고르면 장면마다 화면이 바뀜. 장면 묶음(시작·단지·점수·교통·갈아타면·학교·상권·호재·정리)별로 직접 바꿀 수 있고 localStorage `krmap_tour`(mix·mixo)에 기억.
- 기본값: 영상용 = 시작·단지·정리 실사 3D, 갈아타면 단색 2D, 호재 역 위성 3D, 나머지 단색 3D / 가볍게 = 단지만 실사(돌기 없음) / 분석용 = 실사 없음, 학교·갈아타면 2D.
- 동작: 지도(단색 3D·건물·지형)를 먼저 준비하고 실사 3D(브이월드)를 그 위에 불러 둔 채 `v3hid` 클래스로 숨겼다 보였다 함. 위성은 setBase를 쓰지 않고 배경만 바꿈(setBase는 실사 창을 닫음). 화면이 바뀌는 장면 사이에는 구름 전환.
- 브이월드 키가 없거나 실사를 못 불러오면 실사 장면은 단색 3D로 대신함.

## AP. 검색 낱말 맞추기·즐겨찾기 단계·목표가·메모 (데이터 갱신 없음, 2026-12-17)
- 검색(qFind): 낱말마다 단지 이름 → 동 지번·시군구 순으로 맞춤. 지역 낱말(시군구 이름과 같은 낱말, 예: 전주·송파)은 꼭 맞아야 하고, 나머지는 이름 낱말이 하나 이상 맞고 전체의 절반 넘게 맞으면 후보(안 맞은 낱말 1개당 점수 −1.2, '일부 낱말 안 맞음' 표시). '1차' 같은 번호는 이름에 숫자가 없으면 1차로 봄. 혁신도시 동(HXA 표: 전주 중동·장동, 완주 이서면, 나주 빛가람동, 진주 충무공동, 김천 율곡동, 원주 반곡동, 대구 동구 신서동, 울산 중구 우정동·유곡동, 진천 덕산, 음성 맹동, 제주 서호동)은 '혁신·혁신도시'로도 찾힘. 목록 최대 30곳, Enter는 이동하지 않음.
- 즐겨찾기(krmap_fav 항목): st 진행 단계 0~4, tg 목표 매매가(억), memo. 목표가 비교는 단지 카드와 같은 대표 매매(repT 'pm')로. 단계 거르기 krmap_favf. '지도에서 모아 보기'는 maplibre Marker 별(단계 색).
- (2026-12-17 추가) 고른 단지 비교: `cmpBuild(II, 면적, 묶음 G, X)`(ml.tpl.html, window._cmpBuild) 하나가 '내 장소' 관심 단지 비교(cmpDraw, X={})와 즐겨찾기 비교(favCmpRun, X={more:1, life})를 함께 그림. 줄 = [이름, 그리기, 값, 방향(1 클수록 좋음·−1 작을수록)], '@이름' 줄은 묶음 제목(GK로 price·tr·life·score). 값이 있는 줄은 가장 나은 칸에 td.bst, 단지별 '앞선 항목 수'. more면 교통 편의도(_accAt)·shopNear·bigHosp·scoreParts/OBJW·hubNear를 더 받고, life면 내 생활권마다 lifeEval(단지당 최대 25초). 즐겨찾기 고름은 localStorage krmap_favsel(키 목록, 5곳까지), 지역 고르기는 시군구 이름(muniName).
- (2026-12-17 추가) 빠른 메뉴 '즐겨찾기'(#favQ): #fav 묶음을 떠 있는 창 #favP(#favPB)로 옮겼다가 닫으면 원래 자리(주석 표시) 뒤로 되돌림(window._fpSet). 순위 창과 같이 열리지 않게 순위를 닫음. 임장 중 숨김. '보고서'(window._favReport): 새 창에 favChart(고르기 select 뺌)·ana(d).L·repT·askOf·메모·목표가 + cmpBuild(more, life) 표(단지 이름 단추는 글자로), 인쇄 단추. 팝업이 막히면 안내.
- (2026-12-17 추가) 단지별 비교 그림 vizHTML(R, o)·favVizDraw: data/apt_h의 a(면적별 [월 번호, 매매 중앙값, 건수]·전세 같은 꼴)로 면적대 안 면적을 거래 수 가중 합쳐 3개월 이동 선, t(매매 건 [계약일, 전용, 가격, 층])·r(전월세 건, 월세 0 = 전세)로 점. 면적대 59 = 50~66, 84 = 76~91, 100 = 95~111, 120 = 111 이상, 대표 = histMain. 설정 localStorage krmap_fviz {m,a,y,dot}. 가격대가 크게 다른 단지끼리는 '상승률(첫 달=100)'로 보는 게 맞음.
- (2026-12-17) 단지 시군구 이름 = aptMuni(d): d[4](실거래 법정 시군구 코드) → SGGN(pipeline/sgg_all.json을 템플릿에 넣은 것, 시군구가 바뀌면 함께 고침) + SGSD(시도 앞 두 자리). 없을 때만 2013 경계 면(d.dg, muniName). 지도 위쪽 '지금 지역'(where)은 아직 2013 경계(data/sub.json) 기준이라 경계가 바뀐 곳은 다를 수 있음.

## AQ. 즐겨찾는 단지 지도 비교 (데이터 갱신 없음, 2026-12-19)
- window._fmSet(on): window._favOnly(키 Set)가 있으면 aptApply가 _aptLst를 그 단지로만 만듦 → 가격표·건물 색칠(aptBld)·점·지역 말풍선이 모두 따라옴. aptnl(단지 이름) 숨김. 끄면 되돌림.
- 도구(FM.T, localStorage krmap_fmt): sum·work·ring·sch·hub·iso·radar·side. 원본 'fm'(레이어 fmF·fmO 면, fmLw·fmL·fmLd 선, fmP 점, fmT 글) + HTML 표지(FM.mk). 점수는 fmScore(d)=비교표와 같은 scoreParts/OBJW(d._fmP에 저장). 출근길 목적지 = ME.work + LIFE. 학군 = esZonesAt 중 공동구역이 아닌 통학구역(fmIn 점-다각형) + 학교까지 routeGeo 걷기. 교통거점 = hubNearest(2.5km, 없으면 hub.json 전체에서 8km 안 가장 가까운 곳) + xing.json 유형 1(운행 중 환승역, 4km; 없으면 stations.json 운행 중 철도역 15km 안). 꼬리표 겹침은 fmDecl(안쪽 margin-bottom으로 위로 비킴, zoomend마다 다시). 차 30분 = carIso(ciso를 빌려 쓰고 비움). 나란히 지도 = OpenFreeMap positron 스타일 작은 지도 최대 4개(#fmSide).

## AR. 오피스텔 실거래 (2026-12-20)
- 수집: `.github/workflows/offi.yml`(매일 06:47 KST) → `KIND=offi APT_HIST=36 python3 pipeline/update_apt.py` → `KIND=offi python3 pipeline/split_apt.py`. 아파트와 같은 스크립트·형식, 자료는 data/offi.json·data/offi/<시도>.json·data/offi_h/<시군구>.json, 원본 캐시는 Actions 캐시 `offi-`(rtcache_offi).
- API: 국토교통부_오피스텔 매매 실거래가(15126464, RTMSDataSvcOffiTrade) · 전월세(15126475, RTMSDataSvcOffiRent) — 둘 다 활용신청 승인(2026-12-14), 하루 1만 건은 아파트와 따로. 응답 이름 칸은 offiNm, 단지 고유번호(aptSeq)·도로명 없음 → '시군구|동 지번|이름'으로 묶음.
- 위치: ① 아파트 위치 표(apt_loc.json)에 같은 지번이 있으면 그대로 ② 국토부 건물 자료(bld/, 8개 시도) 지번 → 좌표(build_bld_addr.py, 실행마다 만듦) ③ 나머지는 pipeline/offi_need.json(내장 브라우저 지오코딩용, apt_need와 같은 형식). 찾은 위치는 pipeline/offi_loc.json(아파트 표와 같은 줄은 빼고 저장).
- 화면: 지도 위 '아파트 | 오피스텔' 단추(#abK, krmap_hk). 바꾸면 새로고침해 자료 경로만 바꿈(data/${HK}/…), 단지 표시는 자동으로 켬. 오피스텔은 '면적 가까운 값' 기준이 30㎡(아파트 84㎡), 59·84·95㎡ 면적 단추는 숨김. 즐겨찾기·비교·단지 카드는 같은 기능을 씀(K-apt 세대수·학교 배정 점수 등 아파트 전용 자료는 오피스텔에선 비어 있을 수 있음).
- 집 종류 공통화(2026-12-20): 템플릿의 `HKS` 표({apt,offi,rh,dd}, on:1 인 것만 고를 수 있음)가 기준. 고르기 단추는 지도 위(#abK)와 오른쪽 '단지' 빠른 버튼 창(.hkSeg) 두 곳. 고른 종류 이름(window._HKN)이 오른쪽 메뉴 탭·창 제목·'○○ 단지' 이름·출처 문구·임장 안내 말·검색 결과 머리글에 들어감. 새 종류를 붙일 때: ① update_apt.py에 KIND와 API(OPS·이름 칸) 추가 ② 워크플로 하나(offi.yml 복사) ③ HKS에서 on:1 — 화면·즐겨찾기·비교·임장·순위는 그대로 따라옴.

## AS. 택지·신도시 지구 경계 (2026-12-23)
- 원본: 택지정보시스템 자료제공 https://openapi.jigu.go.kr → 택지정보 공간자료 → 지구경계 → 시도 '전국' → **SHP EPSG:5186** (로그인 없음). 공공데이터포털 15149148 '국토교통부_택지정보'(택지개발 관련 18개 법령으로 고시·공고된 전국 공공택지지구)와 같은 자료. 매달 '최종 고시월'이 바뀜.
- 받기: 이 주소는 작업 컨테이너·Actions에서 막혀 있어 **내장 브라우저**에서 받음 — 페이지에서 `fetch(_PATH+'/down.do?fileTy=shp&stdrDe=<생성일YYYYMMDD>&ctprvn=00&table=BLS5_GIS_DSTRC_BNDRY&fileNo=<5186 파일 번호>',{method:'POST'})` → blob을 다운로드 폴더에 저장 → device_stage_files로 가져옴. 파일 번호는 상세 화면 목록(`/openApi/api/list.json`)의 SHP EPSG:5186 단추 data-fileno.
- 만들기: `python3 pipeline/build_jigu.py <zip> <자료생성일> <최종고시월>` → data/jigu.json(약 1.8MB, 1,342곳). 단순화 약 6m, 좌표 소수 5자리.
- 종류(k)는 지구 이름으로 나눔(혁신도시/행정중심복합도시/기업도시/공공주택·국민임대·보금자리/산업단지·테크노·밸리/도시개발/택지·옛 지구명). 신도시 세대(g)는 국토교통부 자료 기준 이름표(1기 5곳: 분당·일산·평촌·산본·중동, 2기 12곳: molit.go.kr 정책자료 id=522·524, 3기: 남양주왕숙·하남교산·인천계양·고양창릉·부천대장 + 광명시흥) — 지구명이 바뀌면 GEN 표를 고침.
- 단계(s) 코드: DA 개발계획 · RA 실시계획 · SA 분양 · PC 부분준공 · CP 준공(코드정의서 bls_Code_Info_v1.1.xlsx). 화면은 DA·RA를 점선.
- 화면: '규제·정비' 묶음의 '택지·신도시 지구'(L_jg). 누르면 지구명·신도시 세대·종류·단계·면적, 단지 카드에 '📍 ○○ 안' 한 줄(_jgAt, 점-다각형 판정).

## AT. 단지별 커뮤니티 게시판 (2026-12-23)
- 화면: 단지 정보창의 생활권(내 생활권까지 교통·생활권 정하기) 바로 아래 '💬 이 단지 게시판' → 오른쪽 게시판 창. 맨 위 '글쓰기'(쓰는 칸이 목록 위에 열림) → 분류 탭(전체·자유·질문·임장후기·정보) → 글 목록(댓글 수) → 글 보기·댓글. 단지 키는 `${HK}|akey(d)`(집 종류별로 따로).
- 회원: Supabase Auth 이메일+비밀번호(인증 메일 없이 시작). 나중에 카카오를 붙여도 같은 이메일이면 같은 회원으로 자동 연결(Supabase 'Identity Linking' 문서). 인증 메일·비밀번호 찾기를 쓰려면 Authentication→SMTP에 메일 서버 연결 필요(기본 메일은 팀원에게만, 시간당 2통).
- 표·보안 규칙: `pipeline/board.sql`을 Supabase SQL Editor에 실행. 읽기는 누구나(숨김 제외), 쓰기·삭제는 본인, 신고 3건 자동 숨김, 관리자는 `board_admins`에 넣음(2026-12-23 첫 가입자 닉네임 '운영자' 지정). 관리자는 글 보기에서 숨기기·다시 보이기·삭제, 댓글 삭제 가능.
- 현재: Supabase 조직 bummap·프로젝트 bummap(서울 ap-northeast-2, 무료, 2026-12-23 생성, GitHub 계정 bummagic으로 로그인). 'Confirm email' 끔. board.sql 실행 완료.
- 켜기: Supabase 프로젝트 주소(URL)와 공개용 키(publishable/anon)를 템플릿 `const SB={url:'',key:''}`에 넣고 게시. 비어 있으면 '준비 중' 안내만 나옴. 비밀 키(service_role/secret)는 절대 넣지 않음.
- 무료 요금제는 1주일 안 쓰면 일시 정지 → `.github/workflows/board-ping.yml`이 매일 09:13(KST) 글 목록을 한 번 읽음.
- 개인정보 처리방침: 루트 `privacy.html`(초안, ○○ 칸 채워야 함).

## AU. 임장 코스 점검 기준 (2026-12-23)
- 설명(대본)에 나오는 수는 장면끼리 같은 기준이어야 함: 버스 노선 = 단지 400m 안 정류소의 노선 번호 수(me.nrB), 초등학교 걷는 길 = 학교 장면 길, 공원 점수 = 가장 가까운 공원.
- 이름 뒤 조사는 jo(이름,'은','는')·jro(이름)로. 여러 개를 이을 때는 jo(목록.join(', '),…) — join 뒤에 jo(마지막)를 붙이면 마지막이 두 번 나옴.
- 위성 배경은 setBase 뒤에 baseover(사진에 박힌 지명)를 다시 숨겨야 함. 뻗어나감 장면(fitb)은 frame()으로 다시 맞추지 않음.
- 세대수(K-apt)가 건물 동·층당 16세대를 넘거나 1.5세대에 못 미치면 건물 수가 다른 단지 것이므로 말하지 않음(d._blx). 0인 항목(남향 0개 동, 0가지)은 문장에서 뺌.
- 시간당 버스 대수는 배차를 아는 노선이 절반 이상일 때만(me.ivB). 브랜드는 '단지 이름에 없다'로 말함(시공사를 확인한 것이 아님). '신축을 선호하는 분'은 준공 7년 안일 때만.
- 고친 뒤에는 '대본'(window._tourScript)을 통째로 읽고, 15장면을 '다음'으로 넘기며 PC·휴대폰 폭에서 확인.

## AV. 속도 기준 (2026-12-24)
- 첫 화면에 꼭 필요한 자료(sub·rail·stations·edu)는 `<head>`에서 preload, 강·호수(water.json)는 첫 화면 뒤에 `watGet()`으로 받음. 글꼴 CSS는 화면을 막지 않게 늦게 적용.
- 단지 지표 계산(aptProc)은 `eachY`로 14ms마다 끊음 — 단지마다 도는 계산을 새로 넣을 때 `d.a.forEach` 대신 `await eachY(d.a,…)`. 칸 열쇠는 글자 대신 숫자, 거리는 Math.hypot 대신 sqrt.
- 가격표 글자(sub·lb)는 화면에 놓을 때만 만듦(getter). 화면 밖 시도 자료가 도착하면 다시 그리지 않고 `_aptDirty`만 표시. 단지를 열 때 `aptApply(1)`은 조건이 그대로면 건너뜀(apSig).
- 시세는 화면 가운데가 있는 시도 하나를 먼저 받아 그리고, 화면에 걸친 다른 시도가 뒤따름.
- 배정 초등학교는 시도별 `data/esch/<시도>.json`(split_apt.py가 apt_esch.json에서 나눔, 서울 800KB → 131KB).
- 재는 법: Playwright 390px + CPU 2배 느리게, longtask 합·최대. 2026-12-24: 시세 켜기 긴 작업 합 4.0초 → 1.3초, 가장 긴 멈춤 1.6초 → 0.3초.
- 단지 카드 위 바로가기 줄(.cjump): 카드에 새 묶음을 넣으면 여기에도 넣을지 볼 것.
- 임장 준비 화면: 자료가 모여 '화면 미리 그리기'에 들어가면 '지금 바로 시작'(TR.go)이 나옴, '취소'는 언제나. 실사 3D에 직접 세우는 건물(blds)은 브이월드 지형 높이가 표고 자료와 15m 넘게 다르면 표고 자료를 쓰고, 지형이 자세히 온 뒤 최대 4번 다시 세움.
- 임장 재생이 무거웠던 까닭(2026-12-25, 내장 그래픽 PC 908×906에서 잼): 3D 지형을 켜면 MapLibre가 '면·선 층 묶음 × 땅 조각'마다 그림을 따로 두는데(저장 칸 30장), 이름·건물 층과 섞여 15묶음 × 9조각 = 135장이라 매 화면 전부 다시 그렸음(57~81ms). 임장 동안 tOrd()가 면·선 층을 아래로 모아 1묶음(약 11ms), tourEnd의 tOrdB()가 원래 순서로 되돌림. **임장 중에 새 면·선 층을 더하면 장면마다 tOrd()가 다시 모음.**
- 느린 기기 자동 조절: tWatch()가 움직이는 동안 화면 간격 중앙값 40ms 초과면 tLv를 1씩 올림(1·2 선명도, 3 지형 끔, 실사 3D는 v3c:'lite'로 resolutionScale·조각 세밀함). sessionStorage krmap_tlite라 창을 닫으면 처음부터. 휴대폰은 처음부터 선명도 2배까지만.

## AW. 1분 임장·공유 링크·카드 묶음 (데이터 갱신 없음, 2026-12-25)
- **1분 요약**(TOPT.sh=1, 기본): runO()가 넣을 장면·설명 설정을 정하고, tourRun이 장면을 다 만든 뒤 `if(O.sh)` 묶음이 7장면(시작·단지·시세·교통·학교·생활·정리)으로 다시 짬. 한 장면 = 숫자 하나 + 한두 문장 + 길 하나. 대중교통 뻗어나감·주변 단지 비교는 계산도 건너뜀. 전체 코스는 전과 같음.
- **음성**: 브라우저 speechSynthesis(ko-KR, 기기마다 목소리 다름, 외부 서비스·요금 없음). 말이 끝나야 다음 장면(voEnd, 속도 1.35), 1.8초 안에 시작하지 않으면 기다리지 않음. 휴대폰은 '시작'을 누른 순간 빈 소리를 한 번 내야 그 뒤 나옴.
- **세로 화면**(TOPT.vt, PC만): body.tourv로 .fig를 9:16으로 좁힘. 장면 구도는 휴대폰 여백을 씀.
- **공유 링크**: `?d=시군구번호-값#위도,경도,16`(오피스텔은 앞에 o, 값 = 단지 열쇠 `시군구|동 지번|이름`의 FNV-1a 36진수, hid()). `&t=1`이면 임장 창까지. 단지를 열면 주소창도 같이 바뀜(dUrl), 닫으면 지움. 이름·지번이 바뀐 단지는 링크가 안 맞을 수 있어 안내 글을 냄. 2026-12-25 아파트 39,334곳에서 서로 다른 단지끼리 겹친 값 0.
- **링크 미리보기**: og.png(1200×630)와 og 메타는 사이트 공통 한 가지. 정적 사이트라 단지마다 다른 그림은 안 됨 — 단지 이름·실거래가는 공유 글에 넣음.
- **카드 묶음**: 카드 바로 아래 자식의 `data-ct`(su 요약·pr 시세·tr 교통·학교·li 생활)로 보이고 감춤. 표시가 없으면 늘 보임 — 새 묶음을 넣으면 data-ct를 붙일 것. 나중에 끼워 넣는 것(교통 편의도·내 생활권)은 넣는 자리에서 붙임.
- **점수 계산 근거**(scDet): 항목 점수 × 비중 = 더한 점수, 자료 기준일은 SCSRC — 자료를 갱신하면 여기 날짜도 고칠 것.

## AX. 땅 높이·자연스러운 목소리 (2026-12-25)
- **땅 높이**: AWS terrarium 표고는 도심에서 건물 꼭대기까지 잰 값이라(역삼역 둘레 45→100m) 위성 임장 화면이 울퉁불퉁하고 '둘레 고도차'도 부풀었음. gdTile()이 z12(약 30m 칸)에서 둘레 180m 최솟값 → 최댓값(열기 연산) → 다듬기로 땅만 남김. 지도 지형은 `ground://` 프로토콜(maxzoom 12), 고도차(slopeOf)·3D 상자 건물 높이는 eleG(). 2026-12-25 비교(전→후): 래미안대치팰리스 21→7m, 전주효천우미린 19→8m, 에스케이북한산시티 63→58m, 관악산벽산타운5 125→122m. 폭 360m보다 넓은 높은 건물 숲은 일부 남을 수 있음.
- **목소리**: voice-worker.js가 Supertonic 2(Supertone, 모델 OpenRAIL-M·예제 코드 MIT)를 onnxruntime-web(1.31.1, jsDelivr)으로 브라우저 안에서 돌림. 모델은 허깅페이스 rapidrabbit76/supertonic-2-web(가중치 fp16, 132MB)을 커밋 번호로 고정해 받고 Cache Storage 'krmap-voice-1'에 둠. 서버·키·요금 없음. 이 저장소가 없어지면 원본 supertone-oss-archive/supertonic-2(263MB, od 'onnx/', vd 'voice_styles/')로 NVB를 바꿀 것. 못 받으면 기기 목소리로.
- 숫자는 koT()가 읽는 말로 바꿔 넣음(4,424세대 → 사천사백이십사 세대). 단위·약어를 새로 쓰면 여기 추가.
- PC는 자연스러운 목소리(여성 1)가 기본, 휴대폰은 기기 목소리가 기본(메모리·데이터 때문)이고 고를 수 있음. 화면에 'AI 합성'을 표시(모델 사용 조건·신뢰).
