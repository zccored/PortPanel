# -*- coding: utf-8 -*-
"""分章教程的「联动指引」与「一口气学完」。

- `start_linked_guide(host, chapter_file)`：跑某一章的逐步指引；
  第 2 章特殊 —— 先讲「点 📷 图源配置」→ 检测到窗口出现 → 在窗口里跑它自带的新手引导
  （tour_script_image_source.image_source_tour_steps）→ 窗口关闭 → 回到主窗口继续剩余步骤。
- `start_continuous(host)`：「一口气学完」—— 按章节顺序把 6 章接起来跑：
  每章开始前先自动打开该章的临时演示图纸（章节间图纸不同，切换靠这个衔接），
  本章引导走完 → 自动进入下一章；用户中途 Esc 则停止。
"""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

__all__ = ['start_linked_guide', 'start_continuous', 'find_source_dialog']


def find_source_dialog():
    """找当前可见的「图源配置」窗口（按类名，避免循环导入）。"""
    for w in QApplication.topLevelWidgets():
        if type(w).__name__ == 'ImageSourceConfigDialog' and w.isVisible():
            return w
    return None


# ---------------- 单章 ----------------

def start_linked_guide(host, chapter_file: str, panel=None) -> bool:
    """启动某章的逐步指引；第 2 章走「点进去 → 窗口内引导 → 回到图纸」的联动流程。"""
    return _start_chapter(host, chapter_file, panel, on_done=None)


def _start_chapter(host, chapter_file: str, panel=None, on_done=None) -> bool:
    from portpanel.ui.tour_layer import GuidedTour
    from portpanel.ui.tutorial_steps import build_steps

    # 进章节先放一张「临时演示图纸」：章节间图纸各不相同，换章必须先切到对应演示图纸，
    # 否则引导指向的框不在当前画布上（用户把演示删了也不影响）。
    try:
        if hasattr(host, '_open_demo_drawing'):
            host._open_demo_drawing(chapter_file)
    except Exception:
        pass

    steps = build_steps(chapter_file, host)
    if not steps:
        if on_done is not None:
            QTimer.singleShot(0, on_done)
        return False

    if str(chapter_file).startswith('02'):
        return _start_chapter2(host, steps, on_done=on_done)

    tour = GuidedTour(steps, host)
    host._tour = tour

    def _finished(done):
        if done and on_done is not None:
            QTimer.singleShot(0, on_done)

    tour.finished.connect(_finished)
    tour.start()
    return True


# ---------------- 一口气学完 ----------------

def start_continuous(host, panel=None, start_index: int = 0) -> bool:
    """从第 start_index 章开始，一章接一章地把整套教程走完。

    每章开始前自动 `_open_demo_drawing()` 切到该章演示图纸（解决跨章图纸不同的衔接）；
    一章的引导走完（finished(True)）才进下一章；中途 Esc / 跳过 → 停。
    """
    from portpanel import tutorial as tut

    state = {'i': max(0, int(start_index)), 'done': False}

    def run_next():
        i = state['i']
        if i >= len(tut.CHAPTERS):
            state['done'] = True
            try:
                host.api_log_text.append('🎓 教程全部章节已学完，可以开始画自己的图纸了')
            except Exception:
                pass
            return
        state['i'] = i + 1
        fname = tut.CHAPTERS[i][0]
        if panel is not None:
            try:
                panel.show_chapter(i)      # 同步面板里的章节高亮/正文
            except Exception:
                pass
        _start_chapter(host, fname, panel=panel, on_done=run_next)

    run_next()
    return True


# ---------------- 第 2 章联动 ----------------

def _start_chapter2(host, steps, on_done=None) -> bool:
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
        QTimer.singleShot(0, lambda: _start_dialog_tour(host, dlg, rest, on_done))

    main_tour.finished.connect(_on_first_closed)
    main_tour.start()
    return True


def _start_dialog_tour(host, dlg, rest, on_done=None):
    """在图源配置窗口里跑它自带的新手引导；结束后等窗口关闭再回图纸。"""
    from portpanel.ui.tour_layer import GuidedTour
    try:
        from portpanel.ui.tour_script_image_source import image_source_tour_steps
        sub_steps = image_source_tour_steps(dlg)
    except Exception:
        sub_steps = []
    if not sub_steps:
        _watch_dialog_close(host, dlg, rest, on_done)
        return

    sub = GuidedTour(sub_steps, dlg)
    dlg._tour = sub

    def _after(_done=False):
        QTimer.singleShot(0, lambda: _watch_dialog_close(host, dlg, rest, on_done))

    sub.finished.connect(_after)
    sub.start()


def _watch_dialog_close(host, dlg, rest, on_done=None):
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
        _resume_main(host, rest, on_done)

    timer.timeout.connect(_tick)
    host._dialog_watch_timer = timer
    timer.start()


def _resume_main(host, rest, on_done=None):
    from portpanel.ui.tour_layer import GuidedTour
    if not rest:
        if on_done is not None:
            QTimer.singleShot(0, on_done)
        return
    tour = GuidedTour(rest, host)
    host._tour = tour

    def _finished(done):
        if done and on_done is not None:
            QTimer.singleShot(0, on_done)

    tour.finished.connect(_finished)
    tour.start()
