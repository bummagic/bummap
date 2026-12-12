---
name: ship
description: 고친 지도 화면을 GitHub Pages에 게시한다 — 템플릿·게시 파일 일치 확인, 빌드 번호 올리기, CHANGELOG 한 줄, 커밋, 봇 커밋 위로 rebase, main에 push.
disable-model-invocation: true
argument-hint: "[커밋 메시지(없으면 바뀐 내용으로 지음)]"
---

# /ship — 사이버 임장지도 게시

열려 있는 휴대폰 화면은 `version.json`의 빌드 번호가 바뀌어야 새 판을 불러온다. 그래서 화면을 고친 커밋에는 항상 `index.html`·템플릿·`version.json`·`pipeline/CHANGELOG.md`가 함께 들어간다(기존 커밋 관례).

## 순서
1. `git status --short`와 `git diff --stat`으로 바뀐 파일을 본다. 바뀐 게 없으면 "게시할 변경 없음"으로 끝낸다.
2. `python3 pipeline/sync_pages.py --check` — 템플릿과 게시 파일(index.html·old.html·bld.html)이 자리표시자 말고 같은지 확인. 다르면 `python3 pipeline/sync_pages.py`로 맞춘 뒤 다시 확인.
3. 화면(템플릿·v3d.html)이 바뀌었으면 `python3 pipeline/sync_pages.py --bump` — index.html의 빌드 번호와 version.json을 지금 시각(KST)으로 함께 바꾼다. 자료·스크립트·문서만 바뀌었으면 건너뛴다.
4. `pipeline/CHANGELOG.md` 맨 끝에 `- YYYY-MM-DD: 무엇을 왜 바꿨는지` 한 줄(오늘 날짜 KST, 기존 줄과 같은 말투·한국어). 같은 날 같은 기능이면 새 줄 대신 그 줄을 보완.
5. 커밋: 바뀐 파일만 이름으로 `git add`(`git add -A` 금지 — data/·bld/의 큰 파일이 실수로 들어가지 않게). 메시지는 $ARGUMENTS, 없으면 기존 커밋처럼 짧은 한국어 한 줄(예: `정비구역 이름표(이름+단계 카드형)`).
6. `git pull --rebase origin main` — 매일 GitHub Actions 봇이 data/를 커밋하므로 거의 항상 필요하다.
   - 충돌이 data/·pipeline/*_cache* 등 봇 파일에서만 나면 원격 판을 택한다: `git checkout --ours <파일> && git add <파일> && git rebase --continue` (rebase 중에는 `--ours`가 원격 쪽이다).
   - 템플릿·index.html·version.json에서 충돌하면 멈추고 사용자에게 알린다.
7. `git push origin HEAD:main`.
8. 확인: `gh run list --workflow pages-build-deployment -L 1`(gh가 있으면)로 Pages 배포가 시작됐는지 보고, 1~2분 뒤 https://bummagic.github.io/bummap/version.json 이 새 빌드 번호인지 확인.
9. 보고: 커밋 한 줄, 빌드 번호, 배포 상태만 짧게.

## 하지 않는 것
- vwkey.js, jj/, lib/는 커밋에 넣지 않는다(바꾼 적이 없어야 정상).
- `git push --force` 금지.
