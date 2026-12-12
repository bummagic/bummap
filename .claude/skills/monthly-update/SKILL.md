---
name: monthly-update
description: 사이버 임장지도의 월간 정기 갱신(규제지역 A, 철도 B, 호재 역 O)을 pipeline/README.md 런북대로 진행하고 바뀐 점을 보고한다. "정기 업데이트", "규제지역 갱신", "철도 갱신", "토허 연장 반영" 요청에 사용.
argument-hint: "[A|B|O 중 일부만 할 때 지정, 없으면 모두]"
---

# /monthly-update — 월간 갱신 (런북 A·B·O)

자세한 기준은 `pipeline/README.md`의 A·B·O·O-2절이다. 시작할 때 그 절들을 읽고 따른다. 이 스킬은 저장소(GitHub Pages) 기준 순서만 정리한다. README 맨 위의 '아티팩트 slug/Projects 문서' 절차는 Pages 이전 전의 것이므로 따르지 않는다.

$ARGUMENTS가 있으면 그 단계만 한다.

## A. 규제지역
1. 웹 검색으로 최근 한 달 소식 확인: 조정대상지역 지정·해제, 투기과열지구, 토지거래허가구역 연장·해제, 부동산 대책. 국토교통부·정책브리핑 원문을 우선으로, 언론은 교차 확인용. 날짜·고시번호를 기록한다.
   - 서울 25개구+경기 12곳 토지거래허가구역은 2026.12.31 만료 — 12월 결정 내용을 반드시 반영.
2. 바뀐 게 있으면 **pipeline/ml.tpl.html(=index.html)과 pipeline/index.tpl.html(=old.html) 두 템플릿을 똑같이** 고친다: 지역 코드 배열(A12·B5·DT·W5·BJ·FX·OLD4), `const DESC` 설명, 범례 문구, 상단 "기준" 날짜·요약 수치, 출처 링크. 시군구 코드는 pipeline/muninames_kr.json에서 이름으로 찾는다.
3. 바뀐 게 없으면 두 템플릿의 "기준" 날짜만 오늘로.
4. 템플릿을 저장하면 hook이 문법 검사 후 index.html·old.html을 자동으로 맞춘다.

## B. 철도 (+ O. 호재 역)
1. `git clone --depth 1 https://github.com/plazalabs/kr-rail-map.git /tmp/kr-rail-map` 후 README B절대로 `build_rail.py` 실행 → data/rail.json, data/stations.json. 노선 80개 이상·역 1,000개 이상이 아니면 실패로 보고 기존 파일 유지.
2. 철도를 다시 만들었으면 `python3 pipeline/build_xing.py data/rail.json data/stations.json data/future.json data/xing.json`. 출력의 '역 정보 확인 필요' 줄은 보고에 적는다.
3. build_rail.py의 `META`(공사·계획 노선 개통 목표)는 최근 보도로 점검해 바뀐 것만 고친다(개통 연기·착공·개통 완료).
4. 개수·날짜 반영: `python3 pipeline/sync_pages.py --set NRAIL=<노선 수> --set RAILDATE=<kr-rail-map 마지막 커밋 날짜 YYYY.MM.DD>`.
5. O·O-2절: 호재 역·개통 연도가 바뀌었으면 data/future.json 관련 절차를 README대로.

## 끝
- `data-sanity` 서브에이전트로 바뀐 data 파일을 점검받는다.
- 게시는 사용자가 `/ship`으로 한다(이 스킬은 push하지 않음). 게시 준비가 되면 그렇게 안내.
- 보고: 단계별로 "바뀜/변경 없음", 확인한 출처(링크·날짜), 확인 필요 항목. 바뀐 게 없으면 "변경 없음"과 출처만.
