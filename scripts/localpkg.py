# -*- coding: utf-8 -*-
"""本机安装包盘点：下载任何依赖 / 安装包之前先跑这个，别上来就下载。

用法：
  python localpkg.py --name electron                 只盘点到手有哪些包
  python localpkg.py --name electron --version 45.7.0 再比对版本，给结论
  python localpkg.py --name electron --roots "D:\\packages"  加扫自定义目录
  python localpkg.py --selftest                       自测三种判定

结论三档：
  直接装   本机已有同版本安装包 —— 用它，不联网
  版本不符 本机只有别的版本 —— 去下最新版
  没有     本机没有 —— 去下载

跨平台扫描范围（存在才扫）：
  Windows   %LOCALAPPDATA%\\<name>\\Cache、%LOCALAPPDATA%\\<name>-cache、
            %LOCALAPPDATA%\\Cache\\<name>、%APPDATA%\\<name>\\Cache
  Linux     $XDG_CACHE_HOME\\<name>（缺省 ~/.cache/<name>）
  macOS     ~/Library/Caches/<name>、~/.cache/<name>
  公共      ~/Downloads、~/下载，以及 --roots 给的目录
只看安装包/压缩包，不认目录名；版本从文件名里抽第一段 x.y[.z]。
"""
import argparse
import os
import re
import shutil
import sys
import tempfile

ARCHIVE_EXT = ('.zip', '.7z', '.msi', '.exe', '.tgz', '.tar.gz', '.tar.xz', '.tar.bz2',
               '.whl', '.dmg', '.pkg', '.deb', '.rpm', '.appimage')

VERDICT = {
    'same': '直接装（本机已有同版本安装包，不联网）',
    'other': '版本不符（本机只有别的版本，去下最新版）',
    'none': '没有（需要下载）',
    'any': '有（没指定版本，直接取用）',
}


def roots_for(name, extra=None):
    """各平台常见的包缓存与下载位置，按存在与否自行过滤。"""
    home = os.path.expanduser('~')
    out = []
    lo = os.environ.get('LOCALAPPDATA', '')       # Windows
    ro = os.environ.get('APPDATA', '')            # Windows
    xdg = os.environ.get('XDG_CACHE_HOME', '')    # Linux / BSD
    if lo:
        out += [os.path.join(lo, name, 'Cache'), os.path.join(lo, name + '-cache'),
                os.path.join(lo, 'Cache', name)]
    if ro:
        out.append(os.path.join(ro, name, 'Cache'))
    out.append(os.path.join(xdg, name) if xdg else os.path.join(home, '.cache', name))
    out.append(os.path.join(home, 'Library', 'Caches', name))   # macOS
    out += [os.path.join(home, 'Downloads'), os.path.join(home, '下载')]
    out += list(extra or [])
    return out


def parse_version(fn):
    m = re.search(r'(\d+\.\d+(?:\.\d+)?)', fn)
    return m.group(1) if m else ''


def scan(name, extra=None, only=False):
    hits = []
    seen = set()
    bases = list(extra or []) if only else roots_for(name, extra)
    for base in bases:
        if not base or not os.path.isdir(base):
            continue
        for dirpath, _dirs, files in os.walk(base):
            for fn in files:
                low = fn.lower()
                if not low.endswith(ARCHIVE_EXT):
                    continue
                # 只收跟目标名字沾边的包，别把整个下载夹的数据都当安装包
                if name.lower() not in low:
                    continue
                p = os.path.join(dirpath, fn)
                if p in seen:
                    continue
                seen.add(p)
                try:
                    sz = os.path.getsize(p)
                except OSError:
                    sz = 0
                hits.append({'path': p, 'file': fn, 'version': parse_version(fn), 'size': sz})
    hits.sort(key=lambda h: (-h['size'], h['path']))
    return hits


def pick(hits, want):
    if not hits:
        return 'none', None
    if not want:
        return 'any', hits[0]
    same = [h for h in hits if h['version'] == want]
    if same:
        return 'same', same[0]
    return 'other', hits[0]


def selftest():
    tmp = tempfile.mkdtemp(prefix='localpkg-')
    made = []
    try:
        for fn in ('electron-v45.7.0-win32-x64.zip', 'electron-v44.0.0-win32-x64.zip'):
            p = os.path.join(tmp, fn)
            with open(p, 'wb') as f:
                f.write(b'x' * 1024)
            made.append(p)
        hits = scan('electron', [tmp], only=True)
        cases = [
            ('扫到两个包', len(hits), 2),
            ('版本从文件名抽出', sorted(h['version'] for h in hits), ['44.0.0', '45.7.0']),
            ('同版本 → 直接装', pick(hits, '45.7.0')[0], 'same'),
            ('别的版本 → 版本不符', pick(hits, '46.0.0')[0], 'other'),
            ('没有包 → 需要下载', pick(scan('electron', [os.path.join(tmp, 'nope')], only=True), '45.7.0')[0], 'none'),
            ('不指定版本 → 有就用', pick(hits, '')[0], 'any'),
            ('不相干的包不收', len(scan('electron', [tmp], only=True)), 2),
        ]
        bad = 0
        for name, got, want in cases:
            okv = got == want
            if not okv:
                bad += 1
            print('  ' + ('✓' if okv else '✗') + ' ' + name + ('' if okv else '（得到 %r，期望 %r）' % (got, want)))
        # 不相干的包不该被收进来
        odd = os.path.join(tmp, 'python-3.12.0-amd64.exe')
        with open(odd, 'wb') as f:
            f.write(b'x')
        if any('python' in h['file'] for h in scan('electron', [tmp])):
            print('  ✗ 不相干的包被收进来了')
            bad += 1
        print('\n本机包盘点自测：%d 条 / %d 条未通过' % (len(cases) + 1, bad))
        return bad
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description='下载前先查本机有没有现成安装包')
    ap.add_argument('--name', help='包名 / 软件名，例如 electron')
    ap.add_argument('--version', default='', help='想要的版本，例如 45.7.0')
    ap.add_argument('--roots', action='append', default=[], help='额外扫描目录，可多次给')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()

    if a.selftest:
        return 1 if selftest() else 0
    if not a.name:
        ap.print_help()
        return 2

    hits = scan(a.name, a.roots)
    print('\n扫描 %s：' % a.name)
    for base in roots_for(a.name, a.roots):
        print('  ' + ('有 ' if os.path.isdir(base) else '-- ') + base)
    if not hits:
        print('\n本机没找到 %s 的安装包 → %s' % (a.name, VERDICT['none']))
        return 1
    print('\n找到 %d 个：' % len(hits))
    for h in hits[:20]:
        print('  %-8s %8.1f MB  %s' % (h['version'] or '?', h['size'] / 1048576.0, h['path']))
    kind, best = pick(hits, a.version)
    print('\n结论：%s' % VERDICT[kind])
    if best:
        print('用这个：' + best['path'])
    return 0 if kind in ('same', 'any') else 1


if __name__ == '__main__':
    sys.exit(main())
