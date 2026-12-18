# -*- coding: utf-8 -*-
"""分章教程的「联动指引」：在第 2 章点开「图源配置」时，把引导接力到弹窗里，
等窗口关闭后自动回到图纸，接着讲后面的步骤。

普通章节直接 GuidedTour(build_steps(...), host).start()；
第 2 章特殊：先讲「点 📷 图源配置」→ 检测到窗口出现 → 在窗口里跑它自带的新手引导
（tour_script_image_source.image_source_tour_steps）→ 窗口关闭 → 回到主窗口继续剩余步骤。
"""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

__all__ = ['start_linked_guide', 'find_source_dialog']


def find_source_dialog():
    """找当前可见的「图源配置」窗口（按类名，避免循环导入）。"""
    for w in QApplication.topLevelWidgets():
        if type(w).__name__ == 'ImageSourceConfigDialog' and w.isVisible():
            return w
    return None


def start_linked_guide(host, chapter_file: str, panel=None) -> bool:
    """启动某章的逐步指引；第 2 章走「点进去 → 窗口内引导 → 回到图纸」的联动流程。"""
    from portpanel.ui.tour_layer import GuidedTour
    from portpanel.ui.tutorial_steps import build_steps

    # 进章节先放一张「临时演示图纸」：用户把之前的演示删了也不会对着空气讲
    try:
        if hasattr(host, '_open_demo_drawing'):
            host._open_demo_drawing(chapter_file)
    except Exception:
        pass

    steps = build_steps(chapter_file, host)
    if not steps:
        return False

    if str(chapter_file).startswith('02'):
        return _start_chapter2(host, steps)

    host._tour = GuidedTour(steps, host)
    host._tour.start()
    return True


def _start_chapter2(host, steps) -> bool:
    from portpanel.ui.tour_layer import GuidedTour

    first, rest = steps[:1], list(steps[1:])
    # 第 1 步改成「真的把图源配置点开了才继续」
    first[0].done = lambda: find_source_dialog() is not None
    first[0].hint = '点高亮里的「📷 图源配置」——窗口打开后会自动接力进入窗口内指引'

    main_tour = GuidedTour(first, host)
    host._tour = main_tour

    def _on_first_closed(_completed=False):
        # 用户点开了图源配置 → 把引导接力到弹窗；否则（中途 Esc）什么都不做
        dlg = find_source_dialog()
        if dlg is None:
            return
        QTimer.singleShot(0, lambda: _start_dialog_tour(host, dlg, rest))

    main_tour.finished.connect(_on_first_closed)
    main_tour.start()
    return True


def _start_dialog_tour(host, dlg, rest):
    """在图源配置窗口里跑它自带的新手引导；结束后等窗口关闭再回图纸。"""
    from portpanel.ui.tour_layer import GuidedTour
    try:
        from portpanel.ui.tour_script_image_source import image_source_tour_steps
        sub_steps = image_source_tour_steps(dlg)
    except Exception:
        sub_steps = []
    if not sub_steps:
        _watch_dialog_close(host, dlg, rest)
        return

    sub = GuidedTour(sub_steps, dlg)
    dlg._tour = sub

    def _after(_done=False):
        QTimer.singleShot(0, lambda: _watch_dialog_close(host, dlg, rest))

    sub.finished.connect(_after)
    sub.start()


def _watch_dialog_close(host, dlg, rest):
    """等图源配置窗口关闭（用户保存/取消/关窗），随后回到主窗口继续后面的步骤。"""
    timer = QTimer(host)
    timer.setInterval(250)

    def _tick():
        try:
            visible = dlg.isVisible()
        except RuntimeError:      # C++ 对象已销毁
            visible = False
        if visible:
            return
        timer.stop()
        timer.deleteLater()
        _resume_main(host, rest)

    timer.timeout.connect(_tick)
    host._dialog_watch_timer = timer
    timer.start()


def _resume_main(host, rest):
    from portpanel.ui.tour_layer import GuidedTour
    if not rest:
        return
    tour = GuidedTour(rest, host)
    host._tour = tour
    tour.start()
