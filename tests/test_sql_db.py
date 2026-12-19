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


def test_node_roundtrip():
    from portpanel.ui.sql_db_node import SQLDatabaseNode
    n = SQLDatabaseNode()
    n.set_sql('mysql', {'host': 'h', 'port': '3306', 'user': 'u', 'password': 'p', 'database': 'd'}, 'items')
    d = n.to_dict()
    n2 = SQLDatabaseNode.from_dict(d)
    assert n2.mode == 'sql' and n2.kind == 'mysql' and n2.table == 'items'
    assert n2.config['host'] == 'h'
    n.set_local('C:/tmp/a.csv')
    assert n.to_dict()['mode'] == 'local' and n.to_dict()['file_path'] == 'C:/tmp/a.csv'
