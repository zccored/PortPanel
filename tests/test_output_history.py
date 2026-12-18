# -*- coding: utf-8 -*-
"""输出历史（output_history）：随 .wbt 保存/恢复；空结果不生成假历史。"""
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


def test_output_history_roundtrip(app, monkeypatch):
    for name in ('warning', 'information', 'critical'):
        monkeypatch.setattr(QMessageBox, name, staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(QMessageBox, 'question', staticmethod(lambda *a, **k: QMessageBox.Yes))

    from portpanel.ui.flow_editor import FlowEditorDialog
    d = FlowEditorDialog()
    d.show()
    app.processEvents()
    d._open_demo_drawing('04-output-drag.md')
    app.processEvents()
    assert len(d._output_items) == 0          # 没跑过的图纸不能有历史块

    node = [n for n in d.scene.nodes if type(n).__name__ == 'APINode'][0]
    d._record_output_history(node, {'title': 'a', 'id': 1})
    d._record_output_history(node, {'title': 'b', 'id': 2})
    out = os.path.join('temp', 'tutorial_demos', '_hist_test.wbt')
    d._save_flow_to(out, include_transfer=False)
    assert os.path.exists(out)

    d.output_layout_clear()
    d._output_history = []
    d._load_flow_from(out)
    app.processEvents()
    assert len(d._output_history) == 2
    assert len(d._output_items) == 2
    try:
        os.remove(out)
    except OSError:
        pass


def test_empty_result_does_not_create_history(app, monkeypatch):
    for name in ('warning', 'information', 'critical'):
        monkeypatch.setattr(QMessageBox, name, staticmethod(lambda *a, **k: None))
    from portpanel.ui.flow_editor import FlowEditorDialog
    d = FlowEditorDialog()
    d.show()
    app.processEvents()
    d._open_demo_drawing('07-storage.md')
    app.processEvents()
    assert len(d._output_items) == 0
