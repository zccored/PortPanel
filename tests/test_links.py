# -*- coding: utf-8 -*-
"""公共连接方式注册表：tcp/udp 可用，ssh/frpc 已登记但未实现（抛 LinkUnavailable）。"""
import os
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from portpanel.engine import links


def test_tcp_probe_ok_and_fail():
    srv = socket.socket(); srv.bind(('127.0.0.1', 0)); srv.listen(1)
    port = srv.getsockname()[1]
    try:
        ok, info = links.probe('tcp', {'host': '127.0.0.1', 'port': port}, timeout=2)
        assert ok, info
    finally:
        srv.close()
    ok2, _ = links.probe('tcp', {'host': '127.0.0.1', 'port': port}, timeout=1)
    assert ok2 is False


def test_udp_probe_and_unimplemented():
    ok, info = links.probe('udp', {'host': '127.0.0.1', 'port': 9}, timeout=1)
    assert ok, info
    ok, info = links.probe('ssh', {'host': 'x', 'port': 22})
    assert ok is False and '未实现' in info
    ok, info = links.probe('frpc', {})
    assert ok is False
    try:
        links.open_link('ssh', {'host': 'x', 'port': 22})
        raise AssertionError('应该抛 LinkUnavailable')
    except links.LinkUnavailable:
        pass


def test_register_new_kind_and_unknown():
    links.register('dummy', {'label': '假方式', 'fields': [], 'available': False, 'note': '测试'})
    ok, info = links.probe('dummy', {})
    assert ok is False and '未实现' in info
    ok, info = links.probe('nope', {})
    assert ok is False and '未知' in info
