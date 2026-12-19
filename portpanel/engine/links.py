# -*- coding: utf-8 -*-
"""公共「连接方式」注册表：tcp / udp / ssh / frpc …（给数据库框和以后的功能复用）。

* 已实现：`tcp`（直连 TCP/IP）、`udp`（UDP 端点，连通性探测）
* 已登记、未实现（available=False，调用会抛 LinkUnavailable，带说明）：
  - `ssh`  ：SSH 隧道（需要 paramiko 或本机 ssh.exe，当前环境缺少依赖）
  - `frpc` ：frp 内网穿透隧道（需要 frpc 可执行文件与配置）
  以后要接新方式只需 `register(...)`，不影响调用方，也不会常驻线程/连接（无常驻开销）。
"""
from __future__ import annotations

import socket

__all__ = ['LINK_KINDS', 'LinkError', 'LinkUnavailable', 'register', 'probe', 'open_link']


class LinkError(Exception):
    pass


class LinkUnavailable(LinkError):
    pass


# kind -> {'label', 'fields': [(key, label, default, type)], 'available': bool, 'note': str}
LINK_KINDS = {
    'tcp': {
        'label': 'TCP / IP 直连',
        'fields': [('host', '主机', '127.0.0.1', 'text'), ('port', '端口', '', 'int')],
        'available': True, 'note': 'socket.create_connection，超时 6s',
    },
    'udp': {
        'label': 'UDP',
        'fields': [('host', '主机', '127.0.0.1', 'text'), ('port', '端口', '', 'int')],
        'available': True, 'note': 'UDP 发一个空包测可达（无连接）',
    },
    'ssh': {
        'label': 'SSH 隧道',
        'fields': [('host', '主机', '', 'text'), ('port', '端口', '22', 'int'),
                   ('user', '用户名', '', 'text'), ('password', '密码', '', 'password'),
                   ('local_port', '本地转发端口', '', 'int'),
                   ('remote_host', '目标主机', '127.0.0.1', 'text'),
                   ('remote_port', '目标端口', '', 'int')],
        'available': False,
        'note': '需要 paramiko（当前环境未安装）；装了以后在这里实现本地端口转发',
    },
    'frpc': {
        'label': 'frpc 隧道',
        'fields': [('config', 'frpc 配置文件/服务器地址', '', 'text'),
                   ('local_port', '本地端口', '', 'int')],
        'available': False,
        'note': '需要 frpc 可执行文件与配置；本机目前没有 frpc',
    },
}


def register(kind: str, spec: dict) -> None:
    """登记一种连接方式（以后扩展用）。spec 同 LINK_KINDS 的条目结构。"""
    if not isinstance(spec, dict) or 'label' not in spec:
        raise ValueError('spec 至少要有 label')
    LINK_KINDS[str(kind)] = spec


def _form(kind):
    spec = LINK_KINDS.get(str(kind).lower())
    if spec is None:
        raise LinkError('未知连接方式：%s' % kind)
    return spec


def probe(kind: str, cfg: dict, timeout: float = 6.0):
    """连通性探测：返回 (True, 说明) 或 (False, 错误说明)；方式未实现也返回 False。"""
    kind = str(kind).lower()
    try:
        spec = _form(kind)
    except LinkError as exc:
        return False, str(exc)
    if not spec.get('available'):
        return False, '未实现/不可用：%s（%s）' % (spec.get('label'), spec.get('note', ''))
    cfg = cfg or {}
    host = (cfg.get('host') or '').strip()
    try:
        port = int(cfg.get('port') or 0)
    except Exception:
        return False, '端口必须是数字'
    if not host or not (0 < port < 65536):
        return False, '需要填主机和端口'
    try:
        if kind == 'tcp':
            with socket.create_connection((host, port), timeout=timeout):
                return True, 'TCP %s:%d 可连' % (host, port)
        if kind == 'udp':
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(timeout)
            try:
                s.sendto(b'', (host, port))
                return True, 'UDP %s:%d 已发送探测包' % (host, port)
            finally:
                s.close()
    except Exception as exc:
        return False, str(exc)[:200]
    return False, '未知连接方式：%s' % kind


def open_link(kind: str, cfg: dict, timeout: float = 6.0):
    """按连接方式建立并返回 socket（给隧道/转发用）；未实现抛 LinkUnavailable。"""
    kind = str(kind).lower()
    spec = _form(kind)
    if not spec.get('available'):
        raise LinkUnavailable('%s 未实现：%s' % (spec.get('label'), spec.get('note', '')))
    cfg = cfg or {}
    host = cfg.get('host') or ''
    port = int(cfg.get('port') or 0)
    if kind == 'tcp':
        return socket.create_connection((host, port), timeout=timeout)
    if kind == 'udp':
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(timeout)
        s.connect((host, port))
        return s
    raise LinkUnavailable(kind)
