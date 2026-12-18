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
        ev = dock._anim.endValue()
        dock._anim.stop()
        if ev is not None:
            dock.w.move(ev)          # 离屏没有真正的事件循环 → 直接把窗口挪到动画终点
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


def test_drag_overshoot_snaps_left_right(app):
    """按标题栏拖时窗口多半已越过屏幕边缘：越过也要算贴边（之前左右吸不上）。"""
    from portpanel.ui.edge_dock import EdgeDock
    geo = app.primaryScreen().availableGeometry()
    for side, dx in (('left', -150), ('right', 120)):
        w = QWidget()
        w.resize(300, 200)
        w.show()
        g = w.frameGeometry()
        if side == 'left':
            w.move(geo.left() - 150, geo.top() + 40)        # 大半截在屏幕外
        else:
            w.move(geo.right() - g.width() + 1 + 120, geo.top() + 40)
        dock = EdgeDock(w).attach()
        dock.on_drag_end()
        assert dock.side == side, (side, dock.side)
        assert dock.hidden is True
        _settle(dock)
        # 收起后定位到该边：只留 STRIP 像素可见
        hg = w.frameGeometry()
        if side == 'left':
            assert hg.left() == geo.left() - hg.width() + dock.STRIP
        else:
            assert hg.left() == geo.right() - dock.STRIP + 1
        w.close()


def test_drag_near_edge_still_snaps(app):
    """原来的边界情况（边缘在 24px 内）不能坏。"""
    from portpanel.ui.edge_dock import EdgeDock
    geo = app.primaryScreen().availableGeometry()
    w = QWidget(); w.resize(300, 200); w.show()
    g = w.frameGeometry()
    w.move(geo.right() - g.width() + 1 - 10, geo.top() + 60)   # 距右边 10px
    dock = EdgeDock(w).attach(); dock.on_drag_end()
    assert dock.side == 'right'
    w.close()
    # 屏幕中间 → 不吸附
    w2 = QWidget(); w2.resize(300, 200); w2.show()
    w2.move(geo.center().x() - 150, geo.center().y() - 100)
    d2 = EdgeDock(w2).attach(); d2.on_drag_end()
    assert d2.side is None
    w2.close()
