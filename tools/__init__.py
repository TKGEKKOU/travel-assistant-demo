"""
MySQL 数据库连接层
使用 SQLAlchemy engine 提供统一的数据库访问接口。
"""
from contextlib import contextmanager

from sqlalchemy import text as sa_text

from db import engine


class _MySQLCursor:
    """Wrapper that auto-converts ? to %s for MySQL compatibility."""

    def __init__(self, raw_cursor):
        self._c = raw_cursor

    def execute(self, sql, params=None):
        mysql_sql = sql.replace("?", "%s") if isinstance(sql, str) else sql
        return self._c.execute(mysql_sql, params)

    def fetchall(self):
        return self._c.fetchall()

    def fetchone(self):
        return self._c.fetchone()

    @property
    def description(self):
        return self._c.description

    @property
    def rowcount(self):
        return self._c.rowcount

    def close(self):
        self._c.close()

    def __iter__(self):
        return iter(self._c)


@contextmanager
def cursor():
    """
    获取 MySQL 数据库游标的上下文管理器。
    用法与 sqlite3 的 cursor 一致，? 占位符自动转换为 %s。

    用法:
        with cursor() as c:
            c.execute("SELECT * FROM flights WHERE flight_id = ?", (id,))
            rows = c.fetchall()
    """
    raw_conn = engine.raw_connection()
    try:
        yield _MySQLCursor(raw_conn.cursor())
        raw_conn.commit()
    except Exception:
        raw_conn.rollback()
        raise
    finally:
        raw_conn.close()


def query(sql, params=None):
    """
    简易查询：执行 SQL 并返回字典列表。
    ? 占位符自动转换为 %s。

    用法:
        rows = query("SELECT * FROM flights WHERE flight_id = ?", (id,))
    """
    mysql_sql = sql.replace("?", "%s") if isinstance(sql, str) else sql
    with engine.connect() as conn:
        result = conn.execute(sa_text(mysql_sql), params or {})
        if result.returns_rows:
            return [dict(zip(result.keys(), row)) for row in result.fetchall()]
        return []


def execute(sql, params=None):
    """
    简易执行：执行 INSERT/UPDATE/DELETE 并返回影响行数。
    ? 占位符自动转换为 %s。

    用法:
        n = execute("UPDATE hotels SET booked = 1 WHERE id = ?", (hotel_id,))
    """
    mysql_sql = sql.replace("?", "%s") if isinstance(sql, str) else sql
    with engine.connect() as conn:
        result = conn.execute(sa_text(mysql_sql), params or {})
        conn.commit()
        return result.rowcount
