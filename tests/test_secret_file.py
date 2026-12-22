# -*- coding: utf-8 -*-
"""本机密钥库 data/secrets.local.json 的 DPAPI 密文（本地客户端不明文落盘）。"""
import json
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_dpapi_seal_roundtrip():
    from portpanel.core.secret_file import seal, unseal, is_sealed
    tok = seal('cookie-value-例子-123')
    assert is_sealed(tok) and tok.startswith('dpapi1:')
    assert 'cookie-value' not in tok and '例子' not in tok       # 密文里看不到明文
    assert unseal(tok) == 'cookie-value-例子-123'
    assert unseal('plain-old') == 'plain-old'                    # 旧明文兼容
    assert unseal('dpapi1:not-base64') == ''                     # 解不开 → 按缺失处理


def test_seal_store_migrates_plaintext_and_lookup(tmp_path):
    from portpanel.core import secret_file as SF
    p = str(tmp_path / 'secrets.local.json')
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump({'A': 'plain-a', 'B': 'plain-b'}, fh)
    os.environ.pop('PP_TEST_X', None)
    n = SF.seal_store(p)
    assert n == 2
    d = json.load(open(p, encoding='utf-8'))
    assert all(v.startswith('dpapi1:') and 'plain' not in v for v in d.values())
    assert SF.seal_store(p) == 0                                # 幂等
    assert SF.lookup('A', p) == 'plain-a'
    assert SF.save('C', 'plain-c', p) is True
    d = json.load(open(p, encoding='utf-8'))
    assert d['C'].startswith('dpapi1:') and SF.lookup('C', p) == 'plain-c'


def test_image_source_reads_sealed_store(tmp_path, monkeypatch):
    from portpanel.ui import image_source as IS
    from portpanel.core import secret_file as SF
    p = str(tmp_path / 'secrets.local.json')
    SF.save('PP_TEST_SEALED', 'token-xyz', p)
    monkeypatch.setattr(IS, '_secrets_path', lambda: p)
    monkeypatch.setattr(IS, '_SECRETS_CACHE', {'path': '', 'mtime': 0.0, 'data': {}})
    monkeypatch.delenv('PP_TEST_SEALED', raising=False)
    assert IS._secret_value('PP_TEST_SEALED') == 'token-xyz'
    assert IS.lookup_env_value('PP_TEST_SEALED') == 'token-xyz'
    # 发送链路解析 ${ENV:...} 也能取到
    final, missing, _ = IS.resolve_header_placeholders({'cookie': '${ENV:PP_TEST_SEALED}'})
    assert final['cookie'] == 'token-xyz' and missing == []
    # save_secret_value 写出来是密文
    assert IS.save_secret_value('PP_TEST_SEALED2', 'v2') is True
    raw = json.load(open(p, encoding='utf-8'))
    assert raw['PP_TEST_SEALED2'].startswith('dpapi1:')
