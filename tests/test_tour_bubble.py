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
