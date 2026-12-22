# -*- coding: utf-8 -*-
"""本机密钥库 data/secrets.local.json 的读写 + Windows DPAPI 密文。

为什么要有它
------------
`${ENV:NAME}` 请求头占位符的值（cookie / token 等）要能「设置一次，重启程序仍有效」，
但又不该在本地客户端明文躺着。这里用 Windows 自带的 **DPAPI**
（`CryptProtectData` / `CryptUnprotectData`，当前 Windows 用户 + 当前机器才能解）把
每个值加密后存成 `dpapi1:<base64>`；`unseal()` 读到密文自动解密，旧明文值也照常读
（向后兼容 tools 写的旧文件）。整个过程不需要用户输密码、不写注册表、不落明文副本。

约定
----
* 文件位置：`<项目根>/data/secrets.local.json`（已 gitignore，不进仓库、不进 .wbt）；
* 值格式：明文（旧）或 `dpapi1:<base64(DPAPI blob)>`（新）；
* DPAPI 失败/非 Windows：`protect_text` 退回明文并返回原样（不会抛异常打死保存流程）；
* 密文解不开（例如换了 Windows 账号/机器）：`unseal` 返回 ''（按缺失处理）。
"""
from __future__ import annotations

import base64
import json
import os

__all__ = ['SEAL_PREFIX', 'is_sealed', 'seal', 'unseal', 'store_path',
           'load_store', 'save_store', 'seal_store', 'lookup', 'save']

SEAL_PREFIX = 'dpapi1:'
_ENTROPY = b'portpanel.secrets.v1'      # 绑定本应用：别的程序拿到密文也解不开


# ---------------- Windows DPAPI（ctypes 直接调，不依赖 pywin32） ----------------
def _dpapi():
    """返回 (CryptProtectData, CryptUnprotectData, DATA_BLOB, 熵 blob, kernel32) 或 None。"""
    import ctypes
    import ctypes.wintypes as wt

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [('cbData', wt.DWORD), ('pbData', ctypes.POINTER(ctypes.c_char))]

    try:
        crypt32 = ctypes.windll.crypt32
        k32 = ctypes.windll.kernel32
    except AttributeError:
        return None
    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(DATA_BLOB), wt.LPCWSTR, ctypes.c_void_p,
        ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(DATA_BLOB)]
    crypt32.CryptProtectData.restype = wt.BOOL
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(DATA_BLOB), ctypes.c_void_p, ctypes.POINTER(DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(DATA_BLOB)]
    crypt32.CryptUnprotectData.restype = wt.BOOL
    k32.LocalFree.argtypes = [ctypes.c_void_p]
    k32.LocalFree.restype = ctypes.c_void_p
    return crypt32, k32, DATA_BLOB


def _blob_for(data: bytes, DATA_BLOB):
    import ctypes
    buf = ctypes.create_string_buffer(data, len(data))
    return DATA_BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def _protect_bytes(data: bytes) -> bytes:
    import ctypes
    d = _dpapi()
    if d is None:
        raise OSError('DPAPI unavailable')
    crypt32, k32, DATA_BLOB = d
    inb, _keep = _blob_for(data, DATA_BLOB)
    ent, _keep2 = _blob_for(_ENTROPY, DATA_BLOB)
    outb = DATA_BLOB()
    ok = crypt32.CryptProtectData(ctypes.byref(inb), 'portpanel', ctypes.byref(ent),
                                  None, None, 0, ctypes.byref(outb))
    if not ok:
        raise OSError('CryptProtectData failed')
    try:
        return ctypes.string_at(outb.pbData, outb.cbData)
    finally:
        k32.LocalFree(outb.pbData)


def _unprotect_bytes(data: bytes) -> bytes:
    import ctypes
    d = _dpapi()
    if d is None:
        raise OSError('DPAPI unavailable')
    crypt32, k32, DATA_BLOB = d
    inb, _keep = _blob_for(data, DATA_BLOB)
    ent, _keep2 = _blob_for(_ENTROPY, DATA_BLOB)
    outb = DATA_BLOB()
    ok = crypt32.CryptUnprotectData(ctypes.byref(inb), None, ctypes.byref(ent),
                                    None, None, 0, ctypes.byref(outb))
    if not ok:
        raise OSError('CryptUnprotectData failed')
    try:
        return ctypes.string_at(outb.pbData, outb.cbData)
    finally:
        k32.LocalFree(outb.pbData)


# ---------------- 值级接口 ----------------
def is_sealed(value) -> bool:
    return isinstance(value, str) and value.startswith(SEAL_PREFIX)


def seal(text) -> str:
    """明文字符串 → dpapi1 密文；DPAPI 不可用/失败 → 原样返回明文（保持可用）。"""
    s = '' if text is None else str(text)
    if not s:
        return s
    if is_sealed(s):
        return s
    try:
        blob = _protect_bytes(s.encode('utf-8'))
        return SEAL_PREFIX + base64.b64encode(blob).decode('ascii')
    except Exception:
        return s


def unseal(value) -> str:
    """密文 → 明文；旧明文原样返回；密文解不开（换了用户/机器）→ ''。"""
    if value is None:
        return ''
    s = str(value)
    if not s:
        return ''
    if not is_sealed(s):
        return s
    try:
        raw = base64.b64decode(s[len(SEAL_PREFIX):])
        return _unprotect_bytes(raw).decode('utf-8')
    except Exception:
        return ''


# ---------------- 文件级接口 ----------------
def store_path() -> str:
    """`<项目根>/data/secrets.local.json`（打包后= exe 旁边 `_internal/data/...`）。"""
    try:
        from portpanel.core.paths import project_root
        return os.path.join(project_root(), 'data', 'secrets.local.json')
    except Exception:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return os.path.join(base, 'data', 'secrets.local.json')


def load_store(path=None) -> dict:
    p = path or store_path()
    try:
        if not os.path.exists(p):
            return {}
        with open(p, encoding='utf-8') as fh:
            d = json.load(fh) or {}
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_store(data, path=None) -> bool:
    p = path or store_path()
    try:
        d = os.path.dirname(p)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(data or {}, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
        return True
    except Exception:
        return False


def seal_store(path=None) -> int:
    """把库里所有**明文**条目就地改写成 dpapi1 密文（幂等）；返回转换的条数。"""
    d = load_store(path)
    n = 0
    for k, v in list(d.items()):
        if isinstance(v, str) and v and not is_sealed(v):
            sv = seal(v)
            if sv != v:
                d[k] = sv
                n += 1
    if n:
        save_store(d, path)
    return n


def lookup(name, path=None) -> str:
    """按发送时的顺序取值：进程环境变量 → 本机密钥库（自动解封）。"""
    n = str(name or '').strip()
    if not n:
        return ''
    v = os.environ.get(n)
    if v:
        return v
    return unseal(load_store(path).get(n))


def save(name, value, path=None) -> bool:
    """写入本机密钥库：值先 seal() 成密文；顺手把库里其它明文条目也封上。"""
    n = str(name or '').strip()
    if not n or value is None or str(value) == '':
        return False
    d = load_store(path)
    for k, v in list(d.items()):
        if isinstance(v, str) and v and not is_sealed(v):
            sv = seal(v)
            if sv != v:
                d[k] = sv
    d[n] = seal(str(value))
    return save_store(d, path)
