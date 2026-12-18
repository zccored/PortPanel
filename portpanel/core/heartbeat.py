# -*- coding: utf-8 -*-
"""服务心跳（文件判活）：本地进程心跳 + 目标卷「最后成功写入」标记。

来源：NAS 服务登记簿 §0.3「判活只认心跳文件，不看计划任务 LastTaskResult」。

为什么是两个指标：
    beat()       写在本地盘 → 证明**进程**还活着（SMB 掉了也写得出）；
    mark_write() 写在目标卷 → 证明**链路**还能写（进程活着但盘掉了 = 它停更）。
    只看一个都分不清「进程死」和「链路死」。

落盘方式：同目录 `.part` + fsync + `os.replace`，读的一方永远看不到半个 JSON。

节流：beat 30 s / mark_write 60 s（每进程）。每个文件都摸一次 SMB 没意义，
      还会把下载时间耗在心跳上；进程重启后第一次调用立即写。
"""
from __future__ import annotations

import json
import os
import time

from portpanel.core.paths import project_root

THROTTLE = {'beat': 30.0, 'target': 60.0}
_LAST: dict = {}


def _dir() -> str:
    d = os.path.join(project_root(), '.private', 'heartbeat')
    os.makedirs(d, exist_ok=True)
    return d


def _write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    part = path + '.part'
    with open(part, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(part, path)


def _merge(path: str, fields: dict) -> dict:
    payload = {}
    try:
        with open(path, encoding='utf-8') as f:
            old = json.load(f)
        if isinstance(old, dict):
            payload = old
    except Exception:
        payload = {}
    payload.update({k: v for k, v in fields.items() if v is not None})
    payload['ts'] = int(time.time())
    payload['utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    payload['pid'] = os.getpid()
    payload['writes'] = int(payload.get('writes') or 0) + 1
    return payload


def _skip(key: str, min_interval: float) -> bool:
    now = time.time()
    last = _LAST.get(key)
    if last is not None and min_interval and now - last < min_interval:
        return True
    _LAST[key] = now
    return False


def beat(name: str, min_interval: float | None = None, **fields) -> bool:
    """本地心跳。返回是否真的写了（节流期间返回 False）。"""
    path = os.path.join(_dir(), '%s.json' % name)
    interval = THROTTLE['beat'] if min_interval is None else min_interval
    if _skip('beat:' + path, interval):
        return False
    _write_json(path, _merge(path, fields))
    return True


def mark_write(root: str, min_interval: float | None = None, **fields) -> bool:
    """目标卷写入标记：`<root>/.state/last_write.json`。"""
    path = os.path.join(root, '.state', 'last_write.json')
    interval = THROTTLE['target'] if min_interval is None else min_interval
    if _skip('target:' + path, interval):
        return False
    _write_json(path, _merge(path, fields))
    return True


def read(name: str) -> dict:
    try:
        with open(os.path.join(_dir(), '%s.json' % name), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def read_target(root: str) -> dict:
    try:
        with open(os.path.join(root, '.state', 'last_write.json'), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}
