#!/usr/bin/env python3
"""PostToolUse(Edit|Write|MultiEdit): 고친 파일 종류에 따라 바로 검사하고 짝 파일을 맞춘다.

- pipeline/*.tpl.html : 안의 <script> 문법 검사(node --check) → 통과하면 게시 파일(index.html 등) 자동 갱신
- v3d.html            : 문법 검사 → pipeline/v3d.html로 복사
- pipeline/*.py       : 문법·치명 오류 검사(py_compile, ruff 있으면 E9·F63·F7·F82)
문제가 있으면 종료코드 2 + 오류를 Claude에게 돌려준다(템플릿 줄 번호 그대로).
"""
import json, os, re, shutil, subprocess, sys, tempfile

d = json.load(sys.stdin)
p = (d.get('tool_input') or {}).get('file_path') or ''
root = os.path.abspath(os.environ.get('CLAUDE_PROJECT_DIR') or d.get('cwd') or os.getcwd())
if not p:
    sys.exit(0)
ap = os.path.abspath(p)
rel = os.path.relpath(ap, root).replace(os.sep, '/')
if rel.startswith('..') or not os.path.exists(ap):
    sys.exit(0)

PAIR = {'pipeline/ml.tpl.html': 'index.html', 'pipeline/index.tpl.html': 'old.html', 'pipeline/bld.tpl.html': 'bld.html'}
errs = []


def js_check(path):
    node = shutil.which('node')
    if not node:
        return
    s = open(path, encoding='utf-8').read()
    for m in re.finditer(r'<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>', s, re.S):
        if 'json' in m.group(1) or 'importmap' in m.group(1):
            continue
        body = re.sub(r'__[A-Z0-9]+__', '0', m.group(2))
        pad = '\n' * s.count('\n', 0, m.start(2))  # 오류 줄 번호 = 원본 html 줄 번호
        kind = '.mjs' if 'module' in m.group(1) else '.js'
        with tempfile.NamedTemporaryFile('w', suffix=kind, delete=False, encoding='utf-8') as f:
            f.write(pad + body)
        r = subprocess.run([node, '--check', f.name], capture_output=True, text=True)
        os.unlink(f.name)
        if r.returncode:
            msg = r.stderr.replace(f.name, rel).strip().split('\n')
            errs.append('\n'.join(msg[:6]))


if rel in PAIR or rel == 'v3d.html':
    js_check(ap)
    if not errs:
        if rel in PAIR:
            r = subprocess.run([sys.executable, os.path.join(root, 'pipeline', 'sync_pages.py'), PAIR[rel]],
                               capture_output=True, text=True, cwd=root)
            if r.returncode:
                errs.append(f'{PAIR[rel]} 자동 갱신 실패: {(r.stderr or r.stdout).strip()}')
        else:
            shutil.copyfile(ap, os.path.join(root, 'pipeline', 'v3d.html'))
elif rel.startswith('pipeline/') and rel.endswith('.py'):
    r = subprocess.run([sys.executable, '-m', 'py_compile', ap], capture_output=True, text=True)
    if r.returncode:
        errs.append(r.stderr.strip())
    elif shutil.which('ruff'):
        r = subprocess.run(['ruff', 'check', '--quiet', '--select', 'E9,F63,F7,F82', ap], capture_output=True, text=True)
        if r.returncode:
            errs.append(r.stdout.strip()[:1500])

if errs:
    print(f'[after_edit] {rel} 검사 실패 — 고친 뒤 다시 저장하세요:\n' + '\n\n'.join(errs), file=sys.stderr)
    sys.exit(2)
sys.exit(0)
