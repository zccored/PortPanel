# -*- coding: utf-8 -*-
"""图纸压缩包：导出 / 校验 / 解包 / 拒绝危险内容。"""
import json
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from portpanel.ui.drawing_bundle import (BundleError, MANIFEST_NAME, export_bundle,
                                          extract_bundle, validate_bundle)


def _mk(tmp_path, name, entries):
    p = os.path.join(str(tmp_path), name)
    with zipfile.ZipFile(p, 'w') as zf:
        for n, data in entries.items():
            zf.writestr(n, data)
    return p


def test_export_validate_extract_roundtrip(tmp_path):
    wbt = os.path.join(str(tmp_path), '示例图纸.wbt')
    with open(wbt, 'w', encoding='utf-8') as f:
        f.write('{"version":1,"nodes":[],"connections":[],"classes":[]}')
    z = os.path.join(str(tmp_path), '示例图纸.zip')
    export_bundle(wbt, z)
    info = validate_bundle(z)
    assert info['wbt'] == '示例图纸.wbt'
    assert info['manifest']['format'] == 'portpanel-bundle'
    dest = os.path.join(str(tmp_path), 'out')
    out = extract_bundle(z, dest)
    assert os.path.isfile(out['wbt_path'])


def test_reject_executable_inside(tmp_path):
    z = _mk(tmp_path, 'bad.zip', {'a.wbt': '{}', 'evil.exe': b'MZ'})
    with pytest.raises(BundleError) as ei:
        validate_bundle(z)
    assert '.exe' in str(ei.value) or '不允许' in str(ei.value)


def test_reject_bat_and_ps1(tmp_path):
    for ext in ('.bat', '.cmd', '.ps1', '.dll', '.py', '.vbs'):
        z = _mk(tmp_path, 'bad%s.zip' % ext, {'a.wbt': '{}', 'x' + ext: 'x'})
        with pytest.raises(BundleError):
            validate_bundle(z)


def test_reject_path_traversal(tmp_path):
    z = _mk(tmp_path, 'trav.zip', {'../a.wbt': '{}'})
    with pytest.raises(BundleError):
        validate_bundle(z)


def test_reject_absolute_entry(tmp_path):
    z = _mk(tmp_path, 'abs.zip', {'/etc/x.wbt': '{}'})
    with pytest.raises(BundleError):
        validate_bundle(z)


def test_require_exactly_one_wbt(tmp_path):
    with pytest.raises(BundleError):
        validate_bundle(_mk(tmp_path, 'none.zip', {'a.json': '{}'}))
    with pytest.raises(BundleError):
        validate_bundle(_mk(tmp_path, 'two.zip', {'a.wbt': '{}', 'b.wbt': '{}'}))


def test_allow_wbt_and_json(tmp_path):
    z = _mk(tmp_path, 'ok.zip', {'a.wbt': '{}', 'x.json': '{"k":1}',
                                 MANIFEST_NAME: json.dumps({'format': 'portpanel-bundle'})})
    info = validate_bundle(z)
    assert info['wbt'] == 'a.wbt' and info['json'] == ['x.json']
