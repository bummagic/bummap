#!/usr/bin/env python3
"""PreToolUse(Edit|Write|MultiEdit): 손으로 고치면 안 되는 파일을 막고, 고칠 곳을 알려 준다. 막을 때 종료코드 2."""
import json, os, sys

d = json.load(sys.stdin)
p = (d.get('tool_input') or {}).get('file_path') or ''
root = os.environ.get('CLAUDE_PROJECT_DIR') or d.get('cwd') or os.getcwd()
rel = os.path.relpath(os.path.abspath(p), os.path.abspath(root)).replace(os.sep, '/') if p else ''

RULES = [
    (lambda r: r in ('index.html', 'old.html', 'bld.html'),
     '게시 파일은 템플릿에서 만들어집니다. index.html → pipeline/ml.tpl.html, old.html → pipeline/index.tpl.html, '
     'bld.html → pipeline/bld.tpl.html 을 고치세요. 저장하면 hook이 게시 파일을 자동으로 맞춥니다(pipeline/sync_pages.py).'),
    (lambda r: r == 'version.json',
     'version.json은 손으로 고치지 않습니다. 게시할 때 `python3 pipeline/sync_pages.py --bump`(또는 /ship)가 index.html과 함께 바꿉니다.'),
    (lambda r: r == 'ml.html',
     'ml.html은 gen.py가 만드는 이동용 파일입니다. 고칠 일이 있으면 pipeline/gen.py를 고치세요.'),
    (lambda r: r == 'pipeline/v3d.html',
     '실사 3D 창의 원본은 저장소 루트 v3d.html입니다. 루트 파일을 고치면 hook이 pipeline/v3d.html로 복사합니다.'),
    (lambda r: r == 'vwkey.js',
     'vwkey.js(브이월드 공용 키)는 사용자가 직접 관리합니다. 고치지 마세요.'),
    (lambda r: r.startswith('data/') or r.startswith('bld/'),
     'data/·bld/ 자료는 pipeline/ 스크립트와 GitHub Actions가 만듭니다. 스크립트를 고쳐 다시 만들고, JSON을 손으로 고치지 마세요.'),
    (lambda r: r.startswith('jj/') or r.startswith('lib/'),
     'jj/·lib/는 외부 공개 라이브러리 원본입니다. 고치지 말고 새 판으로 통째로 바꿀 때만 사용자와 상의하세요.'),
]

for match, msg in RULES:
    if rel and not rel.startswith('..') and match(rel):
        print(f'[guard] {rel}: {msg}', file=sys.stderr)
        sys.exit(2)
sys.exit(0)
