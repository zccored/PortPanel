# -*- coding: utf-8 -*-
"""贴边隐藏 EdgeDock：指针贴屏幕边缘 → 面板收起（不必把边框拖到边）。"""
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
    """离屏测试里没有真正的事件循环推进动画 → 直接收尾，让 _anim_running() 为 False。"""
    try:
        dock._anim.stop()
    except Exception:
        pass
    dock._on_anim_finished()


def _dock_left(app):
    from portpanel.ui.edge_dock import EdgeDock
    w = QWidget()
    w.resize(220, 300)
    geo = app.primaryScreen().availableGeometry()
    w.move(geo.left(), geo.top() + 60)
    w.show()
    dock = EdgeDock(w).attach()
    dock.on_drag_end()            # 贴左边 → 收起
    _settle(dock)
    return w, dock, geo


def test_pointer_at_edge_slides_panel_in_then_hides(app):
    w, dock, geo = _dock_left(app)
    assert dock.side == 'left' and dock.hidden is True

    edge_pt = QPoint(geo.left() + 1, w.frameGeometry().center().y())
    inner_pt = QPoint(geo.left() + 60, w.frameGeometry().center().y())
    dock._pointer = lambda: edge_pt

    # 指针贴边 → 面板滑出（原来是这个行为，保留）
    dock._poll_tick()
    _settle(dock)
    assert dock.hidden is False

    # 刚滑出时指针还停在边缘 → 不能立刻又缩回去（未武装）
    dock._poll_tick()
    assert dock.hidden is False
    assert not dock._edge_timer.isActive()

    # 指针进到面板内部 → 武装
    dock._pointer = lambda: inner_pt
    dock._poll_tick()
    _settle(dock)
    assert dock._edge_armed is True

    # 指针再次贴到屏幕边缘 → 启动延时收起
    dock._pointer = lambda: edge_pt
    dock._poll_tick()
    _settle(dock)
    assert dock._edge_timer.isActive()

    # 延时到点 → 面板收起
    dock._on_edge_still()
    assert dock.hidden is True
    w.close()


def test_edge_timer_cancelled_when_pointer_returns(app):
    w, dock, geo = _dock_left(app)
    edge_pt = QPoint(geo.left() + 1, w.frameGeometry().center().y())
    inner_pt = QPoint(geo.left() + 60, w.frameGeometry().center().y())
    # 先让面板滑出来并停稳
    dock._pointer = lambda: edge_pt
    dock._poll_tick()
    _settle(dock)
    assert dock.hidden is False
    # 指针进面板 → 武装
    dock._pointer = lambda: inner_pt
    dock._poll_tick()
    _settle(dock)
    # 指针贴边 → 延时收起启动
    dock._pointer = lambda: edge_pt
    dock._poll_tick()
    _settle(dock)
    assert dock._edge_timer.isActive()
    # 指针又回面板里 → 取消收起
    dock._pointer = lambda: inner_pt
    dock._poll_tick()
    assert not dock._edge_timer.isActive()
    assert dock.hidden is False
    w.close()
