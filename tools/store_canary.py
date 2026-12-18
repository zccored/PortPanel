# -*- coding: utf-8 -*-
"""落盘通道 canary：用真实存储函数往目标卷写一遍，验证原子发布 / 留量闸门 / 双心跳。

不开界面（offscreen），不碰网络：只测「文件从下载暂存到最终路径」这一段。
用在 NAS 上新卷第一次落地时：写 N 个 1 MiB 文件 → 校验 → 默认自删。

用法：
    python tools/store_canary.py --root 'V:\\gallery-download' --files 20 --mb 1
    python tools/store_canary.py --root '<scratch>\\store' --files 200 --mb 1 --keep

退出码：0 = 全过；1 = 有失败项。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from portpanel.ui import flow_editor as fe          # noqa: E402
from portpanel.core import heartbeat               # noqa: E402


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True, help='目标存储根目录（NAS 上就是 V:\\gallery-download）')
    ap.add_argument('--files', type=int, default=20)
    ap.add_argument('--mb', type=float, default=1.0)
    ap.add_argument('--keep', action='store_true', help='保留写出的文件（供跨机 md5 对照）')
    ap.add_argument('--reserve', type=float, default=None,
                    help='临时覆盖留量阈值（GiB），默认沿用环境变量 PORTPANEL_STORE_RESERVE_GB')
    args = ap.parse_args(argv)

    if args.reserve is not None:
        fe.STORE_RESERVE_GIB = args.reserve

    root = os.path.abspath(args.root)
    stamp = time.strftime('%Y%m%d_%H%M%S')
    target = os.path.join(root, '_canary', stamp)
    tmp_dir = os.path.join(ROOT, 'temp', 'canary')
    os.makedirs(target, exist_ok=True)
    os.makedirs(tmp_dir, exist_ok=True)

    size = max(1, int(args.mb * 1024 * 1024))
    results = {'root': root, 'target': target, 'files': args.files, 'size': size}

    # 1) 正常发布 N 个文件
    ok_n = fail_n = 0
    msgs = []
    t0 = time.time()
    for i in range(args.files):
        tmp = os.path.join(tmp_dir, 'c_%s_%d.bin' % (stamp, i))
        with open(tmp, 'wb') as f:
            f.write(os.urandom(size))
        ok, msg, fp, _sha256 = fe._io_store_data_from_file(
            tmp, 'https://example.invalid/pic_%d.jpg' % i, 'image/jpeg', target)
        if ok:
            ok_n += 1
        else:
            fail_n += 1
            msgs.append(msg[:120])
    dt = max(time.time() - t0, 1e-6)
    results['publish'] = {'ok': ok_n, 'fail': fail_n, 'seconds': round(dt, 2),
                          'MiB_per_s': round(ok_n * args.mb / dt, 2), 'msgs': msgs[:3]}

    names = sorted(os.listdir(target))
    parts = [n for n in names if n.endswith('.part')]
    finals = [n for n in names
              if not n.endswith('.part') and os.path.isfile(os.path.join(target, n))]
    total = sum(os.path.getsize(os.path.join(target, n)) for n in finals)
    mismatch = 0
    for n in finals[:min(5, len(finals))]:
        p = os.path.join(target, n)
        if _sha(p) + '.jpg' != n:
            mismatch += 1
    results['verify'] = {'count': len(finals), 'parts_left': len(parts),
                         'bytes': total, 'sha_name_mismatch_5': mismatch}

    # 2) 半路失败必须不留半成品
    bad_tmp = os.path.join(tmp_dir, 'boom_%s.bin' % stamp)
    with open(bad_tmp, 'wb') as f:
        f.write(os.urandom(size))
    real_copy = shutil.copyfileobj

    def _boom(src, dst, length=0):
        dst.write(src.read(1024))
        dst.flush()
        raise RuntimeError('模拟 SMB 掉线')

    shutil.copyfileobj = _boom
    try:
        ok, msg, fp, _ = fe._io_store_data_from_file(
            bad_tmp, 'https://example.invalid/boom.jpg', 'image/jpeg', target)
    finally:
        shutil.copyfileobj = real_copy
    names2 = os.listdir(target)
    parts2 = [n for n in names2 if n.endswith('.part')]
    files2 = [n for n in names2 if not n.endswith('.part')
              and os.path.isfile(os.path.join(target, n))]
    results['atomic'] = {'ok': ok, 'msg': msg[:80],
                         'count_delta': len(files2) - len(finals),
                         'parts_left': len(parts2)}

    # 3) 留量闸门
    old_reserve = fe.STORE_RESERVE_GIB
    fe.STORE_RESERVE_GIB = 1e9
    try:
        gate_tmp = os.path.join(tmp_dir, 'gate_%s.bin' % stamp)
        with open(gate_tmp, 'wb') as f:
            f.write(b'x' * 4096)
        ok_g, msg_g, _, _ = fe._io_store_data_from_file(
            gate_tmp, 'https://example.invalid/gate.jpg', 'image/jpeg', target)
    finally:
        fe.STORE_RESERVE_GIB = old_reserve
    results['reserve_gate'] = {'blocked': (not ok_g), 'msg': msg_g[:100]}

    # 4) 双心跳
    hb = heartbeat.read('gallery_downloader')
    tw = heartbeat.read_target(target)
    results['heartbeat'] = {'local_writes': hb.get('writes'), 'local_pid': hb.get('pid'),
                            'local_ts': hb.get('ts'),
                            'target_ts': tw.get('ts'), 'target_file': tw.get('file')}

    passed = (fail_n == 0 and len(finals) == args.files and not parts
              and mismatch == 0 and (not results['atomic']['ok'])
              and results['atomic']['parts_left'] == 0
              and results['atomic']['count_delta'] == 0
              and results['reserve_gate']['blocked']
              and bool(results['heartbeat']['local_ts'])
              and bool(results['heartbeat']['target_ts']))
    results['pass'] = bool(passed)

    if not args.keep:
        shutil.rmtree(target, ignore_errors=True)
        results['cleanup'] = True
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
