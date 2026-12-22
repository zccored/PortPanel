# -*- coding: utf-8 -*-
"""敏感请求头 ${ENV:NAME} 持久化：立即生效 → 写本机密钥库，重启后仍可解析。"""
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture()
def store(tmp_path, monkeypatch):
    """把本机密钥库指到临时文件，绝不碰仓库里的 data/secrets.local.json。"""
    from portpanel.ui import image_source as IS
    p = tmp_path / 'secrets.local.json'
    monkeypatch.setattr(IS, '_secrets_path', lambda: str(p))
    monkeypatch.setattr(IS, '_SECRETS_CACHE', {'path': '', 'mtime': 0.0, 'data': {}})
    monkeypatch.delenv('PP_TEST_COOKIE', raising=False)
    return IS, p


def test_save_secret_value_persists_and_lookup_resolves_without_env(store):
    IS, p = store
    assert IS.lookup_env_value('PP_TEST_COOKIE') == ''
    assert IS.save_secret_value('PP_TEST_COOKIE', 'abc123') is True
    assert p.exists()
    # 模拟“重启程序”：进程环境变量没有它，但密钥库里有 → 仍能取到
    assert os.environ.get('PP_TEST_COOKIE') is None
    assert IS.lookup_env_value('PP_TEST_COOKIE') == 'abc123'
    assert IS.env_status_text('PP_TEST_COOKIE').startswith('✅')
    assert '密钥库' in IS.env_status_text('PP_TEST_COOKIE')
    # 发送链路：${ENV:...} 头照样解析出真值；缺失列表为空
    final, missing, _dyn = IS.resolve_header_placeholders(
        {'cookie': '${ENV:PP_TEST_COOKIE}'})
    assert final['cookie'] == 'abc123' and missing == []
    # 摘要也显示 ✅ 长度（不再 ❌）
    d = IS.describe_headers({'cookie': '${ENV:PP_TEST_COOKIE}'})
    assert '✅' in d and '❌' not in d and '长度 6' in d


def test_apply_env_now_writes_local_store(store, app):
    IS, p = store
    dlg = IS.CookieImportDialog(parent=None, base_url='https://pawchive.pw/api', current='')
    dlg.text_edit.setPlainText('sessionid=xyz; token=qqq')
    dlg.env_name_edit.setText('PP_TEST_COOKIE')
    dlg._apply_env_now()
    import json
    raw = json.load(open(p, encoding='utf-8'))
    # 落盘是 DPAPI 密文（dpapi1:...），解出来才是原 cookie
    assert raw.get('PP_TEST_COOKIE', '').startswith('dpapi1:')
    from portpanel.core.secret_file import unseal
    saved_val = unseal(raw['PP_TEST_COOKIE'])
    assert saved_val == dlg.raw_cookie()
    assert '本机密钥库' in dlg.env_result_label.text()
    # 环境变量删掉（模拟重启）→ 状态仍显示就绪、来自本机密钥库
    os.environ.pop('PP_TEST_COOKIE', None)
    dlg._refresh_env_state()
    txt = dlg.env_state_label.text()
    assert '本机密钥库' in txt and '✅' in txt
    dlg.deleteLater()
