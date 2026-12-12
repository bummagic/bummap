# 사이버 임장지도 (bummap) — 작업 규칙

정적 사이트(GitHub Pages, https://bummagic.github.io/bummap/). 빌드 도구·npm 없음. 지도는 MapLibre(`lib/`), 3D 실사는 브이월드 WebGL(`v3d.html`). 자료는 `pipeline/*.py`가 만들고, GitHub Actions(`.github/workflows/`)가 매일 data/를 갱신해 main에 직접 커밋한다. 사용자는 한국어로 소통하며, 화면 문구·커밋 메시지·CHANGELOG도 한국어로 쓴다.

## 어디를 고치나
| 바꾸려는 것 | 고칠 파일 | 고치지 않는 파일 |
|---|---|---|
| 새 지도 화면(기본) | `pipeline/ml.tpl.html` | `index.html` (자동 생성) |
| 이전 D3 지도 | `pipeline/index.tpl.html` | `old.html` |
| 건물 지도 | `pipeline/bld.tpl.html` | `bld.html` |
| 실사 3D 창 | 루트 `v3d.html` | `pipeline/v3d.html` (자동 복사) |
| 자료 | `pipeline/build_*.py` 후 다시 실행 | `data/**`, `bld/**` JSON 직접 수정 |

- 템플릿을 저장하면 hook(`.claude/hooks/after_edit.py`)이 `<script>` 문법을 검사하고 게시 파일을 `pipeline/sync_pages.py`로 자동으로 맞춘다. 문법 오류면 템플릿 줄 번호로 알려 준다 → 고쳐서 다시 저장.
- 템플릿의 `__MUNI__`, `__NRAIL__`, `__BUILD__` 같은 자리표시자는 그대로 둔다. 값(자료 날짜·개수)을 바꿀 때는 `python3 pipeline/sync_pages.py --set NRAIL=90`, 자료 전체를 다시 만들 때는 `pipeline/gen.py`(README D절).
- 손대지 않음: `vwkey.js`(사용자가 관리하는 브이월드 공용 키), `jj/`·`lib/`(외부 라이브러리 원본), `version.json`(게시 때만 `sync_pages.py --bump`).

## 게시
- `/ship` 스킬: 일치 확인 → 빌드 번호(`index.html` B·`version.json`) → `pipeline/CHANGELOG.md` 한 줄 → 커밋 → `git pull --rebase` → push. 사용자가 부를 때만.
- 봇이 매일 main에 커밋하므로 push 전에는 항상 `git pull --rebase origin main`. force push 금지.
- 화면을 크게 바꿨으면 게시 전에 `map-qa` 서브에이전트, 자료를 다시 만들었으면 `data-sanity` 서브에이전트로 점검.

## 코드 관례
- 템플릿 JS는 한 줄이 긴 압축 스타일, 짧은 이름(`$`, `S`, `L`, `vis`, `onId`). 주변 코드 스타일을 따르고 대규모 정리·포맷터 적용 금지(게시 파일 diff가 커짐).
- 화면 틀 색·디자인 규칙: `pipeline/README.md` Q절(틀은 먹색·종이색, 색은 지도 자료에만).
- 각 기능의 자료 기준·출처·갱신 주기는 `pipeline/README.md`(런북)에 절별로 있다. 기능을 바꾸면 해당 절도 갱신.
- 화면에 숫자를 보일 때 출처·기준 날짜를 함께 표시하는 것이 이 지도의 원칙(예: 학원 학년은 '이름 기준').
- 공공데이터포털 키는 Actions Secret `DATA_GO_KR_KEY`에만 있다. 키·토큰을 코드나 커밋에 넣지 않는다.

## 확인 명령
- `python3 pipeline/sync_pages.py --check` — 템플릿·게시 파일 일치
- `gh run list -L 10` / `gh run view <id> --log-failed` — 매일 도는 수집 Actions 실패 원인(API 하루 한도, 활용신청 안 된 API 403 등)
- 로컬 미리보기: `python3 -m http.server 8765` → http://localhost:8765/ (브이월드 키는 도메인 제한이라 로컬에서는 OSM·Esri 배경)
