# -*- coding: utf-8 -*-
"""图纸压缩包（zip）：一个 `.wbt` + 若干 `.json`（含 `portpanel_bundle.json` 清单）。

导入时做严格校验，防止夹带可执行文件 / 路径穿越 / 超大文件（zip bomb）：

* 只允许 `.wbt` 与 `.json`；任何其他后缀（.exe/.bat/.cmd/.ps1/.dll/.py/.vbs/.js …）→ 整包拒绝；
* 拒绝绝对路径、`..` 路径段、符号链接条目、重名条目、空条目名；
* 条目数 ≤ 200，单个 ≤ 32 MiB，解压总量 ≤ 64 MiB；
* 必须**恰好一个** `.wbt` 文件。
"""
from __future__ import annotations

import json
import os
import time
import zipfile

__all__ = ['BundleError', 'export_bundle', 'validate_bundle', 'extract_bundle',
           'MANIFEST_NAME', 'is_bundle_zip']

MANIFEST_NAME = 'portpanel_bundle.json'
MAX_ENTRIES = 200
MAX_ENTRY = 32 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024
ALLOWED_SUFFIXES = ('.wbt', '.json')


class BundleError(Exception):
    """压缩包校验失败（消息为面向用户的可读说明）。"""


def is_bundle_zip(path: str) -> bool:
    return str(path).lower().endswith('.zip')


def _safe_name(name: str) -> str:
    """把 zip 内的条目名整理成安全的相对路径；不安全就抛 BundleError。"""
    n = str(name or '').replace('\\', '/').strip()
    if not n:
        raise BundleError('压缩包里有空文件名')
    if n.startswith('/') or (len(n) > 1 and n[1] == ':'):
        raise BundleError('压缩包里有绝对路径条目：%s' % n)
    parts = [p for p in n.split('/') if p not in ('', '.')]
    if any(p == '..' for p in parts):
        raise BundleError('压缩包里有向上跳转的路径：%s' % n)
    base = parts[-1] if parts else ''
    if '.' not in base:
        raise BundleError('压缩包里有不带后缀的文件：%s' % n)
    ext = os.path.splitext(base)[1].lower()
    if ext not in ALLOWED_SUFFIXES:
        raise BundleError('压缩包里含有不允许的文件类型：%s\n只允许 .wbt 和 .json。' % n)
    return '/'.join(parts)


def validate_bundle(zip_path: str) -> dict:
    """校验压缩包内容结构；通过返回 {'manifest','wbt','json'}，否则抛 BundleError。"""
    if not os.path.isfile(zip_path):
        raise BundleError('文件不存在：%s' % zip_path)
    try:
        zf = zipfile.ZipFile(zip_path, 'r')
    except zipfile.BadZipFile:
        raise BundleError('不是有效的 zip 压缩包')
    except Exception as exc:
        raise BundleError('打不开压缩包：%s' % exc)

    names, total = [], 0
    try:
        infos = zf.infolist()
        if len(infos) > MAX_ENTRIES:
            raise BundleError('压缩包条目太多（%d 个，最多 %d 个）' % (len(infos), MAX_ENTRIES))
        seen = set()
        for zi in infos:
            if zi.is_dir():
                continue
            # 符号链接（Unix 权限位 S_IFLNK）一律拒绝
            try:
                mode = (zi.external_attr >> 16) & 0o170000
                if mode == 0o120000:
                    raise BundleError('压缩包含有符号链接条目：%s' % zi.filename)
            except BundleError:
                raise
            except Exception:
                pass
            safe = _safe_name(zi.filename)
            if safe in seen:
                raise BundleError('压缩包里有重名条目：%s' % safe)
            seen.add(safe)
            if zi.file_size > MAX_ENTRY:
                raise BundleError('压缩包内文件过大：%s（%.1f MB）' % (
                    safe, zi.file_size / 1024.0 / 1024.0))
            total += zi.file_size
            if total > MAX_TOTAL:
                raise BundleError('压缩包解压后总体积过大（超过 %d MB 上限）' % (MAX_TOTAL // 1024 // 1024))
            names.append((safe, zi))

        wbts = [s for s, _ in names if s.lower().endswith('.wbt')]
        if len(wbts) != 1:
            raise BundleError('压缩包里必须恰好有 1 个 .wbt 图纸（现在有 %d 个）' % len(wbts))

        manifest = None
        for s, zi in names:
            if os.path.basename(s) == MANIFEST_NAME:
                try:
                    manifest = json.loads(zf.read(zi).decode('utf-8'))
                except Exception:
                    raise BundleError('清单 %s 不是有效的 JSON' % MANIFEST_NAME)
                if not isinstance(manifest, dict):
                    raise BundleError('清单 %s 内容格式不对' % MANIFEST_NAME)
                fmt = manifest.get('format')
                if fmt and fmt != 'portpanel-bundle':
                    raise BundleError('清单格式不是 portpanel-bundle：%s' % fmt)
                break
        if manifest is None:
            manifest = {'format': 'portpanel-bundle', 'version': 1}

        return {
            'manifest': manifest,
            'wbt': wbts[0],
            'json': [s for s, _ in names if s.lower().endswith('.json')
                     and os.path.basename(s) != MANIFEST_NAME],
        }
    finally:
        try:
            zf.close()
        except Exception:
            pass


def extract_bundle(zip_path: str, dest_dir: str) -> dict:
    """校验并解出 .wbt 与 json 到 dest_dir；返回 {'wbt_path', 'json_paths', 'manifest'}。"""
    info = validate_bundle(zip_path)         # 校验不过直接抛错，不动文件系统
    os.makedirs(dest_dir, exist_ok=True)
    out = {'wbt_path': None, 'json_paths': [], 'manifest': info['manifest']}
    with zipfile.ZipFile(zip_path, 'r') as zf:
        for zi in zf.infolist():
            if zi.is_dir():
                continue
            safe = _safe_name(zi.filename)
            base = os.path.basename(safe)
            if safe == info['wbt']:
                target = os.path.join(dest_dir, base)
                with open(target, 'wb') as f:
                    f.write(zf.read(zi))
                out['wbt_path'] = target
            elif os.path.basename(safe) == MANIFEST_NAME:
                continue
            elif safe.lower().endswith('.json'):
                # json 放到 dest_dir 下的 _bundle 子目录，通过清单名定位，避免与图纸混在一起
                sub = os.path.join(dest_dir, '_bundle')
                os.makedirs(sub, exist_ok=True)
                target = os.path.join(sub, base)
                with open(target, 'wb') as f:
                    f.write(zf.read(zi))
                out['json_paths'].append(target)
    return out


def export_bundle(wbt_path: str, zip_path: str, extra_json: dict | None = None) -> str:
    """把一张图纸导出成压缩包：`<name>.wbt` + `portpanel_bundle.json` 清单（+ 可选 json）。"""
    if not os.path.isfile(wbt_path):
        raise BundleError('图纸文件不存在：%s' % wbt_path)
    name = os.path.splitext(os.path.basename(wbt_path))[0]
    manifest = {
        'format': 'portpanel-bundle',
        'version': 1,
        'drawing': os.path.basename(wbt_path),
        'created_at': time.strftime('%Y-%m-%d %H:%M:%S'),
    }
    if extra_json:
        manifest['files'] = sorted(extra_json.keys())
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.write(wbt_path, arcname=os.path.basename(wbt_path))
        zf.writestr(MANIFEST_NAME, json.dumps(manifest, ensure_ascii=False, indent=2))
        for rel, data in (extra_json or {}).items():
            try:
                txt = json.dumps(data, ensure_ascii=False, indent=2) if not isinstance(data, str) else data
            except Exception:
                continue
            zf.writestr(os.path.basename(rel), txt)
    return zip_path
