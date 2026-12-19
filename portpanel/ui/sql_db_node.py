# -*- coding: utf-8 -*-
"""SQL / 表格 数据库框节点（与 CSV 数据库框样式相近但配色不同：青绿色）。

两种来源：
  · 本地表单 —— 选一个本地表格文件（csv / xlsx …）；
  · 数据库表 —— 选 SQL 类型（SQLite / MySQL / PostgreSQL / SQL Server），
    按类型填写连接信息（各类型字段不同，界面按 engine.sql_db.DB_KINDS 生成）+ 表名。
双击节点打开配置对话框；配置保存在节点上，随 .wbt 序列化。
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPen, QColor, QPainter, QFont
from PySide6.QtWidgets import (QGraphicsItem, QGraphicsRectItem, QDialog, QVBoxLayout, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QComboBox, QFileDialog,
                               QRadioButton, QButtonGroup, QFormLayout, QMessageBox,
                               QPlainTextEdit, QWidget)

from portpanel.engine import sql_db

__all__ = ['SQLDatabaseNode', 'SQLDatabaseDialog']

_ACCENT = '#1fb3a6'       # 青绿：和 CSV 数据库框（橙黄系）区分开


class SQLDatabaseDialog(QDialog):
    """数据库框配置：本地表单 or 数据库表（SQL）。"""

    def __init__(self, parent=None, node=None):
        super().__init__(parent)
        self.setWindowTitle('数据库框 · 配置')
        self._node = node
        self._edits = {}
        lay = QVBoxLayout(self)

        row = QHBoxLayout()
        self.rb_local = QRadioButton('本地表单')
        self.rb_sql = QRadioButton('数据库表（SQL）')
        grp = QButtonGroup(self)
        grp.addButton(self.rb_local)
        grp.addButton(self.rb_sql)
        row.addWidget(QLabel('数据来源：'))
        row.addWidget(self.rb_local)
        row.addWidget(self.rb_sql)
        row.addStretch()
        lay.addLayout(row)

        # ---- 本地表单 ----
        self.w_local = QWidget()
        fl = QHBoxLayout(self.w_local)
        self.ed_file = QLineEdit()
        self.ed_file.setPlaceholderText('选择本地表格文件（.csv / .xlsx）')
        btn_browse = QPushButton('浏览…')
        btn_browse.clicked.connect(self._browse)
        fl.addWidget(self.ed_file, 1)
        fl.addWidget(btn_browse)
        lay.addWidget(self.w_local)

        # ---- 数据库表 ----
        self.w_sql = QWidget()
        sv = QVBoxLayout(self.w_sql)
        f1 = QHBoxLayout()
        f1.addWidget(QLabel('类型：'))
        self.cb_kind = QComboBox()
        for k, spec in sql_db.DB_KINDS.items():
            self.cb_kind.addItem(spec['label'], k)
        self.cb_kind.currentIndexChanged.connect(self._rebuild_fields)
        f1.addWidget(self.cb_kind, 1)
        sv.addLayout(f1)
        self.form_host = QWidget()
        self.form = QFormLayout(self.form_host)
        self.form.setContentsMargins(0, 0, 0, 0)
        sv.addWidget(self.form_host)
        f2 = QHBoxLayout()
        f2.addWidget(QLabel('表名：'))
        self.ed_table = QLineEdit()
        self.ed_table.setPlaceholderText('例如 items（可留空，双击配置时再选）')
        f2.addWidget(self.ed_table, 1)
        sv.addLayout(f2)
        f3 = QHBoxLayout()
        self.btn_test = QPushButton('测试连接')
        self.btn_test.clicked.connect(self._test)
        self.btn_tables = QPushButton('列出表…')
        self.btn_tables.clicked.connect(self._show_tables)
        f3.addWidget(self.btn_test)
        f3.addWidget(self.btn_tables)
        f3.addStretch()
        sv.addLayout(f3)
        self.lb_status = QLabel('')
        self.lb_status.setWordWrap(True)
        sv.addWidget(self.lb_status)
        lay.addWidget(self.w_sql)

        btns = QHBoxLayout()
        btns.addStretch()
        ok = QPushButton('确定')
        ok.clicked.connect(self._on_ok)
        cancel = QPushButton('取消')
        cancel.clicked.connect(self.reject)
        btns.addWidget(cancel)
        btns.addWidget(ok)
        lay.addLayout(btns)

        self.rb_local.toggled.connect(self._sync_vis)
        self._rebuild_fields()
        self._load_from_node()
        self._sync_vis()

    # ---- 初始化/切换 ----
    def _sync_vis(self):
        local = self.rb_local.isChecked()
        self.w_local.setVisible(local)
        self.w_sql.setVisible(not local)

    def _rebuild_fields(self):
        while self.form.rowCount():
            self.form.takeRow(0)
        self._edits = {}
        kind = self.cb_kind.currentData()
        spec = sql_db.DB_KINDS.get(kind, {})
        for key, label, default, ftype, secret in spec.get('fields', []):
            ed = QLineEdit()
            ed.setText(str(default or ''))
            if secret:
                ed.setEchoMode(QLineEdit.Password)
            if ftype == 'file':
                h = QHBoxLayout()
                h.addWidget(ed, 1)
                b = QPushButton('浏览…')
                b.clicked.connect(lambda _=False, e=ed: self._pick_into(e))
                h.addWidget(b)
                w = QWidget()
                w.setLayout(h)
                self.form.addRow(label + '：', w)
            else:
                self.form.addRow(label + '：', ed)
            self._edits[key] = ed

    def _pick_into(self, ed):
        fp, _ = QFileDialog.getOpenFileName(self, '选择 SQLite 数据库文件', '',
                                            'SQLite 数据库 (*.db *.sqlite *.sqlite3);;所有文件 (*.*)')
        if fp:
            ed.setText(fp)

    def _browse(self):
        fp, _ = QFileDialog.getOpenFileName(self, '选择本地表格文件', '',
                                            '表格文件 (*.csv *.xlsx *.xls);;所有文件 (*.*)')
        if fp:
            self.ed_file.setText(fp)

    def _load_from_node(self):
        n = self._node
        if n is None:
            self.rb_local.setChecked(True)
            return
        if getattr(n, 'mode', 'local') == 'sql':
            self.rb_sql.setChecked(True)
            idx = self.cb_kind.findData(getattr(n, 'kind', 'sqlite'))
            if idx >= 0:
                self.cb_kind.setCurrentIndex(idx)
            self._rebuild_fields()
            cfg = getattr(n, 'config', {}) or {}
            for k, ed in self._edits.items():
                ed.setText(str(cfg.get(k, ed.text()) or ''))
            self.ed_table.setText(getattr(n, 'table', '') or '')
        else:
            self.rb_local.setChecked(True)
            self.ed_file.setText(getattr(n, 'file_path', '') or '')

    def _cfg_from_ui(self):
        return {k: ed.text().strip() for k, ed in self._edits.items() if ed.text().strip() != ''}

    def _test(self):
        kind = self.cb_kind.currentData()
        ok, info = sql_db.test_connection(kind, self._cfg_from_ui())
        self.lb_status.setText(('✅ 连接成功：' if ok else '❌ 失败：') + str(info))
        self.lb_status.setStyleSheet('color:#4ec97a;' if ok else 'color:#ff8f8f;')

    def _show_tables(self):
        kind = self.cb_kind.currentData()
        try:
            tables = sql_db.list_tables(kind, self._cfg_from_ui())
            self.lb_status.setText('表：' + ('、'.join(tables) if tables else '（空）'))
        except Exception as exc:
            self.lb_status.setText('读取表列表失败：%s' % str(exc)[:200])

    def _on_ok(self):
        n = self._node
        if n is None:
            self.accept()
            return
        if self.rb_local.isChecked():
            path = self.ed_file.text().strip()
            if not path:
                QMessageBox.warning(self, '提示', '请选择本地表格文件')
                return
            n.set_local(path)
        else:
            n.set_sql(self.cb_kind.currentData(), self._cfg_from_ui(), self.ed_table.text().strip())
        self.accept()


class SQLDatabaseNode(QGraphicsRectItem):
    """数据库框（青绿色）：本地表单 / SQL 数据库表。"""

    W, H = 250, 78

    def __init__(self, mode='local', file_path='', kind='sqlite', config=None, table=''):
        super().__init__(0, 0, self.W, self.H)
        self.setFlag(QGraphicsRectItem.ItemIsMovable, True)
        self.setFlag(QGraphicsRectItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)
        self.setZValue(2)
        self.mode = mode or 'local'
        self.file_path = file_path or ''
        self.kind = kind or 'sqlite'
        self.config = dict(config or {})
        self.table = table or ''
        self.setToolTip('数据库框（SQL / 表格）—— 双击配置')

    # ---- 状态设置 ----
    def set_local(self, path):
        self.mode = 'local'
        self.file_path = path
        self.update()

    def set_sql(self, kind, cfg, table=''):
        self.mode = 'sql'
        self.kind = kind
        self.config = dict(cfg or {})
        self.table = table or ''
        self.update()

    # ---- 序列化 ----
    def to_dict(self):
        return {'mode': self.mode, 'file_path': self.file_path, 'kind': self.kind,
                'config': dict(self.config), 'table': self.table}

    @classmethod
    def from_dict(cls, d):
        return cls(mode=d.get('mode', 'local'), file_path=d.get('file_path', ''),
                   kind=d.get('kind', 'sqlite'), config=d.get('config') or {},
                   table=d.get('table', ''))

    # ---- 绘制 ----
    def boundingRect(self):
        return QRectF(-16, -16, self.W + 32, self.H + 32)

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(0, 0, self.W, self.H)
        painter.setPen(QPen(QColor(_ACCENT), 1.5))
        painter.setBrush(QColor(16, 40, 38, 235))
        painter.drawRoundedRect(r, 8, 8)
        painter.setPen(QColor('#bfeee6'))
        f = QFont('Microsoft YaHei', 8)
        painter.setFont(f)
        if self.mode == 'sql':
            title = '数据库表 · %s' % (self.cb_label())
            sub = '%s / %s' % ((self.config.get('host') or self.config.get('file') or '-'),
                               self.table or '（未选表）')
        else:
            title = '本地表单'
            sub = self.file_path or '（未选文件）'
        painter.drawText(QRectF(10, 8, self.W - 20, 20), Qt.AlignLeft | Qt.AlignVCenter, title)
        painter.setPen(QColor('#8fc9c0'))
        painter.drawText(QRectF(10, 30, self.W - 20, 36), Qt.TextWordWrap, sub)

    @staticmethod
    def cb_label(kind=None):
        return sql_db.DB_KINDS.get(kind or '', {}).get('label', kind or '')

    # ---- 双击 = 打开配置 ----
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._open_dialog()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def _open_dialog(self):
        dlg = SQLDatabaseDialog(self._win(), node=self)
        dlg.exec()
        self.update()

    def _win(self):
        sc = self.scene()
        if sc is not None:
            for v in sc.views():
                return v.window()
        return None
