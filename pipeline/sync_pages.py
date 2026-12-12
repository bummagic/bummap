#!/usr/bin/env python3
"""템플릿(pipeline/*.tpl.html)을 고친 뒤 게시 파일(index.html 등)을 맞추는 도구.

gen.py는 kr-rail-map 클론·data 파일이 모두 있어야 돌아가므로, 화면만 고칠 때는 이 도구를 쓴다.
자리표시자(__MUNI__ 등)의 값은 지금 게시 파일에서 그대로 읽어 다시 채운다. 자료 날짜를 바꿀 때는 gen.py.

  python3 pipeline/sync_pages.py            템플릿 → 게시 파일 (빌드 번호는 그대로)
  python3 pipeline/sync_pages.py --bump     위 + 빌드 번호(index.html B, version.json)를 지금 시각으로
  python3 pipeline/sync_pages.py --check    템플릿과 게시 파일이 자리표시자 말고 같은지만 확인(다르면 종료코드 1)
  python3 pipeline/sync_pages.py index.html 특정 게시 파일만
  python3 pipeline/sync_pages.py --set NRAIL=90 --set RAILDATE=2026.12.20   자리표시자 값을 바꿔서 채움(자료 날짜·개수 갱신)
저장소 루트에서 실행한다(다른 곳에서 실행해도 루트를 찾아감).
"""
import json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = {'index.html': 'pipeline/ml.tpl.html', 'old.html': 'pipeline/index.tpl.html', 'bld.html': 'pipeline/bld.tpl.html'}
PH = re.compile(r'__([A-Z0-9]+)__')


def rd(p):
    with open(os.path.join(ROOT, p), encoding='utf-8', newline='') as f:
        return f.read()


def wr(p, s):
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8', newline='') as f:
        f.write(s)


def line_re(tl):
    parts, names, pos = [], [], 0
    for m in PH.finditer(tl):
        parts.append(re.escape(tl[pos:m.start()]))
        if m.group(1) in names:  # 같은 줄에 같은 자리표시자가 두 번
            parts.append(f'(?P={m.group(1)})')
        else:
            parts.append(f'(?P<{m.group(1)}>.*?)')
            names.append(m.group(1))
        pos = m.end()
    parts.append(re.escape(tl[pos:]))
    return re.compile(''.join(parts) + r'\Z', re.S)


def values(tpl, out):
    """게시 파일에서 자리표시자 값을 읽는다. 자리표시자가 든 템플릿 줄과 맞는 줄을 게시 파일 전체에서 찾음."""
    ol, val, miss = out.split('\n'), {}, []
    for tl in tpl.split('\n'):
        if not PH.search(tl):
            continue
        rx = line_re(tl)
        hit = next((m for m in (rx.match(x) for x in ol) if m), None)
        if not hit:
            miss.append(tl[:120])
            continue
        for k, v in hit.groupdict().items():
            if k in val and val[k] != v:
                sys.exit(f'자리표시자 __{k}__ 값이 두 곳에서 다름 — gen.py로 다시 만들어야 함')
            val[k] = v
    return val, miss


def check(name):
    tpl, out = rd(PAIRS[name]), rd(name)
    tl, ol = tpl.split('\n'), out.split('\n')
    if len(tl) != len(ol):
        return [f'{name}: 줄 수 다름(템플릿 {len(tl)} / 게시 {len(ol)})']
    bad = []
    for i, (a, b) in enumerate(zip(tl, ol), 1):
        if a != b and not (PH.search(a) and line_re(a).match(b)):
            bad.append(f'{name}:{i} 템플릿과 다름: {a[:90]!r}')
    return bad


def sync(name, bump, sets):
    tpl, out = rd(PAIRS[name]), rd(name)
    val, miss = values(tpl, out)
    if miss:
        sys.exit(f'{name}: 자리표시자가 든 줄을 게시 파일에서 못 찾음(그 줄 자체를 고쳤으면 gen.py 필요):\n  ' + '\n  '.join(miss))
    for k, v in sets.items():
        if k in val:
            val[k] = v
    if bump and 'BUILD' in val:
        val['BUILD'] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y%m%d%H%M')
    left = sorted({k for k in PH.findall(tpl)} - set(val))
    if left:
        sys.exit(f'{name}: 값을 모르는 자리표시자 {left} — gen.py 필요')
    new = PH.sub(lambda m: val[m.group(1)], tpl)
    if new != out:
        wr(name, new)
        print(f'{name} 갱신')
    if bump and 'BUILD' in val:
        wr('version.json', json.dumps({'b': val['BUILD']}))
        print(f"빌드 번호 {val['BUILD']} (index.html·version.json)")


def main():
    a, sets, rest = sys.argv[1:], {}, []
    it = iter(a)
    for x in it:
        if x == '--set':
            k, _, v = next(it, '=').partition('=')
            if not k:
                sys.exit('--set 이름=값 형식')
            sets[k.strip('_')] = v
        else:
            rest.append(x)
    a = rest
    names = [x for x in a if not x.startswith('--')] or list(PAIRS)
    for n in names:
        if n not in PAIRS:
            sys.exit(f'모르는 게시 파일: {n} (가능: {", ".join(PAIRS)})')
    if '--check' in a:
        bad = [m for n in names for m in check(n)]
        print('\n'.join(bad[:20]) if bad else '템플릿·게시 파일 일치')
        sys.exit(1 if bad else 0)
    for n in names:
        sync(n, '--bump' in a and n == 'index.html', sets)


if __name__ == '__main__':
    main()
