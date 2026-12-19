# -*- coding: utf-8 -*-
"""SQL 数据库适配层（SQLite 实测）+ 数据库框节点序列化。"""
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from portpanel.engine import sql_db


def test_sqlite_roundtrip(tmp_path):
    p = os.path.join(str(tmp_path), 't.db')
    cfg = {'file': p}
    ok, info = sql_db.test_connection('sqlite', cfg)
    assert ok, info
    sql_db.run_query('sqlite', cfg, 'create table items(id integer primary key, title text)')
    sql_db.run_query('sqlite', cfg, "insert into items(id,title) values(1,'hello'),(2,'world')")
    cols, rows, trunc = sql_db.run_query('sqlite', cfg, 'select id,title from items order by id')
    assert cols == ['id', 'title'] and rows == [[1, 'hello'], [2, 'world']] and trunc is False
    assert sql_db.list_tables('sqlite', cfg) == ['items']
    sql_db.close_all()


def test_db_kinds_describe_fields():
    assert any(f[0] == 'file' for f in sql_db.DB_KINDS['sqlite']['fields'])
    for k in ('mysql', 'postgresql', 'sqlserver'):
        names = [f[0] for f in sql_db.DB_KINDS[k]['fields']]
        assert 'host' in names and 'port' in names and 'user' in names and 'password' in names


def test_db_box_inline_toggle(tmp_path):
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from portpanel.ui.flow_editor import CsvDataNode
    p = os.path.join(str(tmp_path), 'a.csv')
    open(p, 'w', encoding='utf-8').write('id,name' + chr(10) + '1,aa' + chr(10) + '2,bb')
    n = CsvDataNode(p)
    assert n.source_mode == 'local'
    assert n._sql_panel is None or not n._sql_panel.isVisible()
    n._set_source_mode('sql')
    app.processEvents()
    app.processEvents()
    assert n.source_mode == 'sql'
    n._set_sql_kind('mysql')
    n._sql_forms and n._sql_forms['mysql']
    n.sql_cfgs['mysql']['host'] = '1.2.3.4'
    n.sql_tables['mysql'] = 't1'
    n._set_sql_kind('sqlite')
    n._set_source_mode('local')
    n._set_source_mode('sql')
    n._set_sql_kind('mysql')
    assert n.sql_cfgs['mysql']['host'] == '1.2.3.4'
    assert n.sql_tables['mysql'] == 't1'
