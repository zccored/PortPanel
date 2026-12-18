# -*- coding: utf-8 -*-
"""常驻/定时跑图纸（无界面）：计划任务的入口，带心跳与硬超时。

和 `tools/run_drawing_probe.py` 的区别：探针是「跑 N 秒自己取消」的自测工具；
这个是给计划任务用的——不主动取消（除非给了 --max-seconds），跑完写 done 心跳。

用法：
    python tools/run_drawing_service.py --drawing data/webtree/xxx.wbt
    python tools/run_drawing_service.py --drawing xxx.wbt --max-seconds 1800

心跳：`portpanel/core/heartbeat.py`，默认名字 `gallery_downloader`，文件在
      `.private/heartbeat/<name>.json`；目标卷写入标记由存储函数自己写。
退出码：0 正常收尾；2 图纸加载/分组失败；3 硬超时未退出；4 被 --max-seconds 取消。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

RE_REQ = re.compile(r'▶ 请求 \[[^\]]+\]: (\w+) (\S+)')
RE_FAIL = re.compile(r'✕ 请求失败')


def _clean_stale_dlpack(max_age_hours=24.0):
    """清掉取消/崩溃遗留的下载暂存（默认 24h 前的）。返回 (文件数, 字节)。

    为什么要在服务启动时清：取消是常态（关机、任务被停、--max-seconds），
    而取消路径不保证删 .dlpack；实测本机 temp/dlpack 里积了 200 个 / 814 MiB
    旧暂存，服务化后只会越积越多，最后把本机盘顶满。
    """
    d = os.path.join(ROOT, 'temp', 'dlpack')
    if not os.path.isdir(d):
        return 0, 0
    cutoff = time.time() - max_age_hours * 3600
    n = 0
    total = 0
    for fn in os.listdir(d):
        p = os.path.join(d, fn)
        try:
            st = os.stat(p)
        except OSError:
            continue
        if st.st_mtime >= cutoff:
            continue
        try:
            os.remove(p)
            n += 1
            total += st.st_size
        except OSError as exc:
            print('[cleanup] 删除暂存失败 %s: %s' % (p, exc), file=sys.stderr)
    return n, total


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--drawing', required=True)
    ap.add_argument('--log-dir', default=os.path.join(ROOT, '.private', 'service_logs'))
    ap.add_argument('--beat-name', default='gallery_downloader')
    ap.add_argument('--beat-interval', type=int, default=60,
                    help='心跳间隔秒（<30 会被模块节流吞掉）')
    ap.add_argument('--max-seconds', type=int, default=0,
                    help='0=不限制；>0 到点取消（仍留 20 s 收尾）')
    ap.add_argument('--load-only', action='store_true', help='只加载图纸并列出分组，不执行')
    args = ap.parse_args(argv)

    stale_n, stale_b = _clean_stale_dlpack()

    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QMessageBox

    for _name in ('warning', 'information', 'critical'):
        setattr(QMessageBox, _name, staticmethod(lambda *a, **k: None))
    app = QApplication.instance() or QApplication(sys.argv[:1])  # noqa: F841

    from portpanel.core import heartbeat
    from portpanel.ui.flow_editor import FlowEditorDialog

    stamp = time.strftime('%Y%m%d_%H%M%S')
    os.makedirs(args.log_dir, exist_ok=True)
    log_path = os.path.join(args.log_dir, '%s_%s.log' % (args.beat_name, stamp))
    fh = open(log_path, 'w', encoding='utf-8', newline='\n')
    lines: list[str] = []

    dlg = FlowEditorDialog()
    try:
        dlg._load_flow_from(args.drawing)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({'ok': False, 'stage': 'load', 'error': str(exc)[:200]},
                         ensure_ascii=False))
        return 2

    _orig = dlg.api_log_text.append

    def _append(text):
        _orig(text)
        lines.append(str(text))
        fh.write(str(text) + '\n')
        fh.flush()

    dlg.api_log_text.append = _append

    groups = [(g[0], len(g[1])) for g in dlg._build_group_tree(1, False)]
    if not groups:
        print(json.dumps({'ok': False, 'stage': 'groups', 'error': '未检测到可执行分组'},
                         ensure_ascii=False))
        return 2

    drawing = os.path.basename(args.drawing)

    def _beat(state):
        heartbeat.beat(args.beat_name, state=state, drawing=drawing,
                       groups=len(groups), log=log_path)

    _beat('loaded')
    if args.load_only:
        print(json.dumps({'ok': True, 'stage': 'load-only', 'groups': groups,
                          'stale_removed': [stale_n, stale_b], 'log': log_path},
                         ensure_ascii=False))
        return 0

    timer = QTimer()
    timer.timeout.connect(lambda: _beat('running'))
    timer.start(max(30, args.beat_interval) * 1000)

    cancelled = {'by': ''}

    def _cancel():
        cancelled['by'] = 'max-seconds'
        dlg._inner_cancel = True

    if args.max_seconds > 0:
        QTimer.singleShot(args.max_seconds * 1000, _cancel)
        QTimer.singleShot(args.max_seconds * 1000 + 20000, lambda: os._exit(3))

    started = time.time()
    dlg.run_flow()
    elapsed = round(time.time() - started, 1)
    timer.stop()

    reqs = RE_REQ.findall('\n'.join(lines))
    summary = {
        'ok': True,
        'drawing': drawing,
        'groups': groups,
        'seconds': elapsed,
        'cancelled_by': cancelled['by'],
        'requests': len(reqs),
        'request_failures': len(RE_FAIL.findall('\n'.join(lines))),
        'stale_removed': [stale_n, stale_b],
        'log': log_path,
    }
    _beat('done' if not cancelled['by'] else 'cancelled')
    fh.write('\n=== SUMMARY ===\n' + json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    fh.close()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 4 if cancelled['by'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
