# -*- coding: utf-8 -*-
"""引导气泡定位：气泡不得盖住被高亮的目标（挡不住就翻到对侧）。"""
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication, QWidget

import pytest


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


def _bubble(app):
    from portpanel.ui.tour_layer import _Bubble
    win = QWidget()
    win.resize(1000, 700)
    win.show()
    b = _Bubble(win)
    return win, b


def test_bubble_does_not_cover_bottom_target(app):
    win, b = _bubble(app)
    bounds = QRect(0, 0, 1000, 700)
    hole = QRect(620, 640, 200, 40)          # 底部选项卡
    b.place(hole, 'above', bounds)
    assert not b.geometry().intersects(hole), b.geometry()
    win.close()


def test_bubble_flips_when_no_room_above(app):
    win, b = _bubble(app)
    bounds = QRect(0, 0, 1000, 700)
    hole = QRect(400, 8, 200, 40)            # 贴在顶部，上面放不下
    b.place(hole, 'above', bounds)
    assert not b.geometry().intersects(hole), b.geometry()
    win.close()


def test_bubble_side_anchor_flips_when_blocked(app):
    win, b = _bubble(app)
    bounds = QRect(0, 0, 1000, 700)
    hole = QRect(0, 300, 120, 60)            # 贴左边，左边放不下
    b.place(hole, 'left', bounds)
    assert not b.geometry().intersects(hole), b.geometry()
    win.close()


def test_bubble_min_overlap_when_no_side_fits(app):
    """四周都放不下（目标很大）→ 选压住面积最小的位置，bubble 仍不出界。"""
    win, b = _bubble(app)
    bounds = QRect(0, 0, 1000, 700)
    hole = QRect(250, 150, 500, 400)
    b.place(hole, 'right', bounds)
    r = b.geometry()
    inter = r.intersected(hole)
    overlap = inter.width() * inter.height() if not inter.isEmpty() else 0
    assert overlap < b.width() * b.height() * 0.5, (overlap, r)
    assert bounds.contains(r)
    win.close()


def test_bubble_is_draggable_and_stays(app):
    """气泡可用鼠标拖走；拖过之后 place() 不再把它挪回原位（换步骤才复位）。"""
    from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from portpanel.ui.tour_layer import _Bubble
    win = QWidget(); win.resize(900, 600); win.show()
    b = _Bubble(win); b.show(); b.move(100, 100)
    gp = b.mapToGlobal(QPoint(20, 10))
    b.mousePressEvent(QMouseEvent(QEvent.Type.MouseButtonPress, QPointF(20, 10),
                                   QPointF(gp), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))
    gp2 = b.mapToGlobal(QPoint(220, 180))
    b.mouseMoveEvent(QMouseEvent(QEvent.Type.MouseMove, QPointF(220, 180),
                                  QPointF(gp2), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
    assert b._user_moved is True
    pos = (b.x(), b.y())
    b.place(QRect(0, 0, 100, 50), 'right', win.rect())
    assert (b.x(), b.y()) == pos
    win.close()
