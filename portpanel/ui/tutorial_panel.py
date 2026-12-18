# -*- coding: utf-8 -*-
"""分章教程面板：左侧章节目录、右侧直接渲染 Markdown，可一键加载本章演示图纸。

不需要另外的文本编辑器：正文用 Qt 自带的 Markdown 导入（QTextBrowser.setMarkdown）
渲染标题、表格、列表、代码、加粗等；点正文里的「下一章 / 上一章」链接会跳转。
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices, QTextDocument
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QListWidget,
                               QMessageBox, QPushButton, QSplitter,
                               QTextBrowser, QVBoxLayout, QWidget)
from PySide6.QtCore import QUrl

from portpanel import tutorial as tut

__all__ = ['TutorialPanel']


class TutorialPanel(QDialog):
    def __init__(self, parent=None, host=None):
        super().__init__(parent)
        self.setWindowTitle('使用教程 · 端口画板')
        self.resize(1040, 720)
        self._host = host
        self._idx = 0

        root = QVBoxLayout(self)

        # ---- 顶部：标题 + 章节导航 ----
        top = QHBoxLayout()
        top.addWidget(QLabel('📖 使用教程（分章）'))
        top.addStretch()
        self.btn_all = QPushButton('⚡ 一口气学完')
        self.btn_all.setToolTip('从第 1 章一路学到最后一章：自动切换每章的演示图纸，一章学完自动接下一章（Esc 可随时退出）')
        self.btn_all.clicked.connect(self._start_all)
        top.addWidget(self.btn_all)
        self.btn_prev = QPushButton('◀ 上一章')
        self.btn_prev.clicked.connect(lambda: self.show_chapter(self._idx - 1))
        top.addWidget(self.btn_prev)
        self.btn_next = QPushButton('下一章 ▶')
        self.btn_next.clicked.connect(lambda: self.show_chapter(self._idx + 1))
        top.addWidget(self.btn_next)
        root.addLayout(top)

        # ---- 主体：左目录 / 右正文 ----
        split = QSplitter(Qt.Horizontal)
        self.list = QListWidget()
        self.list.setFixedWidth(260)
        for fname, title, _key in tut.CHAPTERS:
            self.list.addItem(title)
        self.list.currentRowChanged.connect(self.show_chapter)
        split.addWidget(self.list)

        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(False)
        self.view.setOpenLinks(False)
        self.view.anchorClicked.connect(self._on_anchor)
        self.view.setStyleSheet(
            'QTextBrowser{background:#10161f;color:#dfe7f2;border:1px solid #2a3646;'
            'padding:10px;font-size:14px;}')
        bl.addWidget(self.view, 1)

        bar = QHBoxLayout()
        self.btn_guide = QPushButton('🧭 开始本章逐步指引')
        self.btn_guide.setToolTip('高亮遮罩 + 气泡，一步步教这一章的操作（Esc 退出）')
        self.btn_guide.clicked.connect(self._start_guide)
        bar.addWidget(self.btn_guide)

        self.btn_demo = QPushButton('▶ 加载本章演示图纸')
        self.btn_demo.setToolTip('在画布上生成一张可运行的演示图纸（指向上游占位接口）')
        self.btn_demo.clicked.connect(self._load_demo)
        bar.addWidget(self.btn_demo)
        bar.addStretch()
        self.status = QLabel('')
        self.status.setStyleSheet('color:#8b98a8;')
        bar.addWidget(self.status)
        bl.addLayout(bar)

        split.addWidget(body)
        split.setStretchFactor(1, 1)
        root.addWidget(split, 1)

        self.show_chapter(0)

    # ---------- 章节 ----------
    def show_chapter(self, idx: int):
        idx = max(0, min(idx, len(tut.CHAPTERS) - 1))
        self._idx = idx
        fname, title, key = tut.CHAPTERS[idx]
        text = tut.load_chapter(fname)
        doc = QTextDocument()
        doc.setMarkdown(text)          # Qt 自带 Markdown 导入：标题/表格/列表/代码块
        self.view.setDocument(doc)
        self.view.setProperty('chapter_file', fname)
        if self.list.currentRow() != idx:
            self.list.blockSignals(True)
            self.list.setCurrentRow(idx)
            self.list.blockSignals(False)
        self.btn_prev.setEnabled(idx > 0)
        self.btn_next.setEnabled(idx < len(tut.CHAPTERS) - 1)
        self.btn_demo.setEnabled(bool(key))
        self.btn_demo.setText('▶ 加载本章演示图纸' if key else '本章无演示图纸')
        self.status.setText('%d / %d · %s' % (idx + 1, len(tut.CHAPTERS), title))
        self.view.verticalScrollBar().setValue(0)

    def _on_anchor(self, url: QUrl):
        target = url.toString()
        if target.endswith('.md'):
            for i, (fname, _t, _k) in enumerate(tut.CHAPTERS):
                if fname == target:
                    self.show_chapter(i)
                    return
        elif target.startswith('#') and self._idx >= 0:
            # 章内标题锚点：跳到对应位置
            self.view.scrollToAnchor(target[1:])
            return

    # ---------- 一口气学完 ----------
    def _start_all(self):
        """从第 1 章起按顺序把整套教程跑完（自动切演示图纸、自动接下一章）。"""
        host = self._host
        if host is None:
            self.status.setText('没有主窗口，无法启动')
            return
        try:
            from portpanel.ui.tutorial_chain import start_continuous
            self.hide()
            start_continuous(host, panel=self)
        except Exception as exc:
            self.show()
            self.status.setText('一口气学完启动失败：%s' % str(exc)[:80])

    # ---------- 逐步指引 ----------
    def _start_guide(self):
        """启动本章的 GuidedTour 逐步指引（隐藏本面板，结束后可再打开）。"""
        fname, title, _key = tut.CHAPTERS[self._idx]
        host = self._host
        if host is None:
            self.status.setText('没有主窗口，无法启动指引')
            return
        try:
            from portpanel.ui.tutorial_chain import start_linked_guide
            self.hide()
            ok = start_linked_guide(host, fname, panel=self)
            if not ok:
                self.show()
                self.status.setText('这一章没有逐步指引')
        except Exception as exc:
            self.show()
            self.status.setText('指引启动失败：%s' % str(exc)[:80])

    # ---------- 演示图纸 ----------
    def _load_demo(self):
        fname, title, key = tut.CHAPTERS[self._idx]
        if not key:
            return
        host = self._host
        if host is None or not hasattr(host, '_open_demo_drawing'):
            self.status.setText('没有画布可加载（请在主窗口里打开本面板）')
            return
        try:
            tab = host._open_demo_drawing(fname)
            if tab is None:
                self.status.setText('这一章没有演示图纸')
            else:
                self.status.setText('已打开临时演示图纸「%s」（不会进入已保存流程图）' % tab.get('name'))
        except Exception as exc:
            self.status.setText('加载失败：%s' % str(exc)[:80])
