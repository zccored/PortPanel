# -*- coding: utf-8 -*-
"""SQL 数据库适配层：SQLite / MySQL / PostgreSQL / SQL Server 统一接口。

各类型需要的字段不同（由 DB_KINDS 声明，界面按它生成表单）：
  sqlite      : file                        （本地文件，无账号）
  mysql       : host port user password database
  postgresql  : host port user password database
  sqlserver   : host port user password database driver(可选, 默认 ODBC Driver 17 for SQL Server)

连接做了**按配置缓存 + 复用**（_POOL）：同一配置只建一条连接，避免每次执行都重连
（性能瓶颈）。调用方用完不用关；配置变更时自动重连；close_all() 可全清。
"""
from __future__ import annotations

import os
import threading

__all__ = ['DB_KINDS', 'connect', 'test_connection', 'run_query', 'list_tables', 'close_all']

# 每种数据库需要填的字段（界面按此生成，含默认值与是否密码）
DB_KINDS = {
    'sqlite': {
        'label': 'SQLite（本地文件）',
        'fields': [('file', '数据库文件', '', 'file', False)],
    },
    'mysql': {
        'label': 'MySQL / MariaDB',
        'fields': [('host', '主机', '127.0.0.1', 'text', False),
                   ('port', '端口', '3306', 'int', False),
                   ('user', '用户名', 'root', 'text', False),
                   ('password', '密码', '', 'password', True),
                   ('database', '数据库', '', 'text', False)],
    },
    'postgresql': {
        'label': 'PostgreSQL',
        'fields': [('host', '主机', '127.0.0.1', 'text', False),
                   ('port', '端口', '5432', 'int', False),
                   ('user', '用户名', 'postgres', 'text', False),
                   ('password', '密码', '', 'password', True),
                   ('database', '数据库', 'postgres', 'text', False)],
    },
    'sqlserver': {
        'label': 'SQL Server',
        'fields': [('host', '主机', '127.0.0.1', 'text', False),
                   ('port', '端口', '1433', 'int', False),
                   ('user', '用户名', 'sa', 'text', False),
                   ('password', '密码', '', 'password', True),
                   ('database', '数据库', 'master', 'text', False),
                   ('driver', 'ODBC 驱动', 'ODBC Driver 17 for SQL Server', 'text', False)],
    },
}

_POOL = {}
_LOCK = threading.Lock()


def _key(kind, cfg):
    return (kind, tuple(sorted((k, str(v)) for k, v in (cfg or {}).items())))


def _check_ascii(cfg, keys):
    """连接参数里有非 ASCII 字符（中文输入法全角/中文）→ 给出明确提示，
    否则 pymysql 在握手阶段会用 latin-1 编码报 cryptic 的 codec 错误。"""
    for k in keys:
        v = str(cfg.get(k, "") or "")
        bad = [ch for ch in v if ord(ch) > 127]
        if bad:
            raise ValueError("字段 %s 含非 ASCII 字符（可能中文输入法打成了全角/中文）：%r"
                             "，请改成英文半角" % (k, v[:20]))


def _open(kind, cfg):
    kind = (kind or 'sqlite').lower()
    cfg = cfg or {}
    if kind == 'sqlite':
        path = (cfg.get('file') or '').strip()
        if not path:
            raise ValueError('SQLite 需要填写数据库文件路径')
        import sqlite3
        d = os.path.dirname(os.path.abspath(path))
        if d and not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)
        conn = sqlite3.connect(path)
        conn.row_factory = None
        return conn, 'sqlite'
    if kind == 'mysql':
        _check_ascii(cfg, ('host', 'user', 'password', 'database'))
        try:
            import pymysql
        except Exception as exc:
            raise RuntimeError('缺少 MySQL 驱动 pymysql：%s' % exc)
        conn = pymysql.connect(host=cfg.get('host') or '127.0.0.1',
                               port=int(cfg.get('port') or 3306),
                               user=cfg.get('user') or 'root',
                               password=cfg.get('password') or '',
                               database=cfg.get('database') or None,
                               charset='utf8mb4', autocommit=True,
                               connect_timeout=6)
        return conn, 'mysql'
    if kind == 'postgresql':
        _check_ascii(cfg, ('host', 'user', 'password', 'database'))
        try:
            import psycopg2
        except Exception as exc:
            raise RuntimeError('缺少 PostgreSQL 驱动 psycopg2：%s' % exc)
        conn = psycopg2.connect(host=cfg.get('host') or '127.0.0.1',
                                port=int(cfg.get('port') or 5432),
                                user=cfg.get('user') or 'postgres',
                                password=cfg.get('password') or '',
                                dbname=cfg.get('database') or 'postgres',
                                connect_timeout=6)
        conn.autocommit = True
        return conn, 'postgresql'
    if kind == 'sqlserver':
        _check_ascii(cfg, ('host', 'user', 'password', 'database', 'driver'))
        try:
            import pyodbc
        except Exception as exc:
            raise RuntimeError('缺少 SQL Server 驱动 pyodbc：%s' % exc)
        driver = cfg.get('driver') or 'ODBC Driver 17 for SQL Server'
        cs = ('DRIVER={%s};SERVER=%s,%s;DATABASE=%s;UID=%s;PWD=%s;'
              'Encrypt=no;TrustServerCertificate=yes;Connection Timeout=6' % (
                  driver, cfg.get('host') or '127.0.0.1', cfg.get('port') or 1433,
                  cfg.get('database') or 'master', cfg.get('user') or 'sa',
                  cfg.get('password') or ''))
        conn = pyodbc.connect(cs, autocommit=True)
        return conn, 'sqlserver'
    raise ValueError('不支持的数据库类型：%s' % kind)


def connect(kind, cfg):
    """拿连接（带缓存复用）。返回 (conn, 方言)。"""
    k = _key(kind, cfg)
    with _LOCK:
        hit = _POOL.get(k)
        if hit is not None:
            try:
                conn = hit[0]
                # 探活：sqlite 一直有效；网络库 ping 一下
                if (kind or '').lower() == 'sqlite':
                    return conn, hit[1]
                conn.ping() if hasattr(conn, 'ping') else None
                return conn, hit[1]
            except Exception:
                try:
                    hit[0].close()
                except Exception:
                    pass
                _POOL.pop(k, None)
        conn, dialect = _open(kind, cfg)
        _POOL[k] = (conn, dialect)
        return conn, dialect


def close_all():
    with _LOCK:
        for conn, _d in list(_POOL.values()):
            try:
                conn.close()
            except Exception:
                pass
        _POOL.clear()


def _cursor(conn, dialect):
    cur = conn.cursor()
    return cur


def test_connection(kind, cfg):
    """测试连接：成功返回 (True, 版本字符串)，失败返回 (False, 错误信息)。"""
    try:
        conn, dialect = connect(kind, cfg)
        cur = _cursor(conn, dialect)
        if dialect == 'sqlite':
            cur.execute('select sqlite_version()')
        elif dialect == 'mysql':
            cur.execute('select version()')
        elif dialect == 'postgresql':
            cur.execute('select version()')
        else:
            cur.execute('select @@version')
        row = cur.fetchone()
        try:
            cur.close()
        except Exception:
            pass
        return True, (str(row[0])[:120] if row else dialect)
    except Exception as exc:
        return False, str(exc)[:300]


def list_tables(kind, cfg):
    """列出当前库里的表名。"""
    conn, dialect = connect(kind, cfg)
    cur = conn.cursor()
    if dialect == 'sqlite':
        cur.execute("select name from sqlite_master where type in ('table','view') order by name")
    elif dialect == 'mysql':
        cur.execute('show tables')
    elif dialect == 'postgresql':
        cur.execute("select table_name from information_schema.tables where table_schema='public'")
    else:
        cur.execute("select table_name from information_schema.tables")
    rows = [str(r[0]) for r in cur.fetchall() or []]
    try:
        cur.close()
    except Exception:
        pass
    return rows


def run_query(kind, cfg, sql, params=None, limit=500):
    """执行 SQL：有结果集返回 (columns, rows)，无则返回 (None, rowcount)。"""
    conn, dialect = connect(kind, cfg)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    if cur.description:
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(int(limit) + 1)
        truncated = len(rows) > int(limit)
        rows = rows[:int(limit)]
        out = [[('' if v is None else v) for v in r] for r in rows]
        try:
            cur.close()
        except Exception:
            pass
        return cols, out, truncated
    n = cur.rowcount
    try:
        cur.close()
    except Exception:
        pass
    try:
        conn.commit()
    except Exception:
        pass
    return None, n, False
