# -*- coding: utf-8 -*-
"""断点命中 → 断点管理贴边栏常态伸出 + 高亮边框；断点关闭/放行后解除。"""
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QWidget


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


def _settle(dock):
    try:
        ev = dock._anim.endValue()
        dock._anim.stop()
        if ev is not None:
            dock.w.move(ev)
    except Exception:
        pass
    dock._on_anim_finished()


def _dock_left(app, w):
    from portpanel.ui.edge_dock import EdgeDock
    w.resize(260, 300)
    geo = app.primaryScreen().availableGeometry()
    w.move(geo.left(), geo.top() + 60)
    w.show()
    dock = EdgeDock(w).attach()
    dock.on_drag_end()
    _settle(dock)
    return dock, geo


def test_edge_dock_pin_slides_in_and_blocks_hide(app):
    w = QWidget()
    dock, geo = _dock_left(app, w)
    assert dock.side == 'left' and dock.hidden is True
    assert dock.pinned is False

    # 断点命中：锁定 → 立刻滑回可见、hidden=False
    dock.set_pinned(True)
    _settle(dock)
    assert dock.pinned is True
    assert dock.hidden is False

    # 锁定期间：指针贴边到点也不收起；slide_out 被拒绝
    dock._on_edge_still()
    assert dock.hidden is False
    dock.slide_out()
    _settle(dock)
    assert dock.hidden is False
    dock._pointer = lambda: QPoint(geo.left() - 3, w.frameGeometry().center().y())
    dock._poll_tick()
    assert dock.hidden is False

    # 解除锁定 → 恢复自动收起（不在面板内 → 启动延时收起）
    dock._pointer = lambda: QPoint(geo.left() - 3, w.frameGeometry().center().y())
    dock.set_pinned(False)
    assert dock.pinned is False
    assert dock._timer.isActive()
    dock.slide_out()
    _settle(dock)
    assert dock.hidden is True
    w.close()


def test_breakpoint_panel_alert_on_off_toggles_border_and_pin(app):
    from portpanel.ui.debug.breakpoint_manager import BreakpointManagerPanel
    _ = app
    p = BreakpointManagerPanel(None)
    # 未贴边、未显示：alert_on 只置高亮 + show
    p.alert_on()
    assert p._alert is True
    assert p._edge is not None and p._edge.pinned is True
    p.alert_off()
    assert p._alert is False
    assert p._edge.pinned is False
    p.hide()
    p.deleteLater()


def test_breakpoint_panel_docked_alert_extends_then_retracts(app):
    from portpanel.ui.debug.breakpoint_manager import BreakpointManagerPanel
    p = BreakpointManagerPanel(None)
    dock = p._edge
    geo = app.primaryScreen().availableGeometry()
    p.resize(260, 300)
    p.move(geo.left(), geo.top() + 60)
    p.show()
    dock.on_drag_end()
    _settle(dock)
    assert dock.side == 'left' and dock.hidden is True

    # 命中断点 → 常态伸出（hidden=False、pinned=True、边框高亮）
    p.alert_on()
    _settle(dock)
    assert p._alert is True
    assert dock.pinned is True
    assert dock.hidden is False
    assert p.isVisible()

    # 指针离开且贴边：锁定期间仍不收回
    dock._pointer = lambda: QPoint(geo.left() + 1, p.frameGeometry().center().y())
    dock._poll_tick()
    assert dock.hidden is False

    # 关闭该断点（nodeArmedChanged(on=False)）→ 解除高亮，允许收回
    p._on_node_armed_changed(object(), False)
    assert p._alert is False
    assert dock.pinned is False
    dock.slide_out()
    _settle(dock)
    assert dock.hidden is True
    p.hide()
    p.deleteLater()
