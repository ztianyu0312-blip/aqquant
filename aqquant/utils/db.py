"""
Simple MySQL persistence utilities for AQQuant.
Default connection can be configured via environment variables:
  MYSQL_HOST (default 127.0.0.1)
  MYSQL_PORT (default 3306)
  MYSQL_USER (default root)
  MYSQL_PASSWORD (default root)
  MYSQL_DB (default aqquant)
Also supports AQ_ prefixed variants (e.g., AQ_MYSQL_HOST).

Usage:
    from aqquant.utils.db import get_store
    store = get_store()
    store.save_df("market_top300", df, mode="replace")

Notes:
- Requires PyMySQL installed. If not installed or connection fails, operations are no-op with error captured in .last_error.
- Table will be created automatically if not exists using inferred schema from DataFrame dtypes.
"""
from __future__ import annotations

from typing import Optional, Iterable
import os
import pandas as pd

try:
    import pymysql
except Exception:
    pymysql = None  # optional, allow code to run without hard dependency


def _env(name: str, default: str | int | None = None):
    val = os.environ.get(name)
    if val is None:
        val = os.environ.get(f"AQ_{name}")
    return val if val is not None else default


def _env_dbname() -> str:
    # accept MYSQL_DB or MYSQL_DATABASE
    return os.environ.get("MYSQL_DB") or os.environ.get("MYSQL_DATABASE") or os.environ.get("AQ_MYSQL_DB") or os.environ.get("AQ_MYSQL_DATABASE") or "aqquant"


_DEFAULT_CFG = {
    "host": _env("MYSQL_HOST", "127.0.0.1"),
    "port": int(_env("MYSQL_PORT", 3306)),
    "user": _env("MYSQL_USER", "root"),
    "password": _env("MYSQL_PASSWORD", "root"),
    "database": _env_dbname(),
    "charset": "utf8mb4",
}


class MySQLStore:
    def __init__(self, **cfg):
        self.cfg = {**_DEFAULT_CFG, **(cfg or {})}
        self.conn = None
        self.last_error: Optional[str] = None
        self._connect()

    def ok(self) -> bool:
        return self.conn is not None

    def has_table(self, table: str) -> bool:
        if not self.ok():
            return False
        try:
            with self.conn.cursor() as cur:
                cur.execute("SHOW TABLES LIKE %s", (table,))
                return cur.fetchone() is not None
        except Exception:
            return False

    def load_df(self, table: str, limit: Optional[int] = None) -> pd.DataFrame:
        if not self.ok():
            return pd.DataFrame()
        try:
            with self.conn.cursor() as cur:
                sql = f"SELECT * FROM `{table}`"
                if limit and isinstance(limit, int) and limit > 0:
                    sql += f" LIMIT {limit}"
                cur.execute(sql)
                rows = cur.fetchall()
                cols = [d[0] for d in cur.description] if cur.description else []
            return pd.DataFrame(list(rows), columns=cols)
        except Exception as e:
            self.last_error = f"load_df({table}) error: {e}"
            return pd.DataFrame()

    def _connect(self) -> None:
        self.conn = None
        self.last_error = None
        if pymysql is None:
            self.last_error = "PyMySQL not installed"
            return
        host = self.cfg.get("host")
        port = int(self.cfg.get("port", 3306))
        user = self.cfg.get("user")
        password = self.cfg.get("password")
        database = self.cfg.get("database")
        charset = self.cfg.get("charset", "utf8mb4")
        try:
            # Try direct connect to target DB
            self.conn = pymysql.connect(host=host, port=port, user=user, password=password, database=database, charset=charset, autocommit=True)
        except Exception as e:
            # Try to create database then reconnect
            try:
                tmp = pymysql.connect(host=host, port=port, user=user, password=password, charset=charset, autocommit=True)
                with tmp.cursor() as cur:
                    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{database}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")
                tmp.close()
                # reconnect
                self.conn = pymysql.connect(host=host, port=port, user=user, password=password, database=database, charset=charset, autocommit=True)
            except Exception as e2:
                self.last_error = f"connect/create db error: {e2}"
                self.conn = None

    def _infer_sql_type(self, series: pd.Series) -> str:
        if pd.api.types.is_integer_dtype(series):
            return "BIGINT"
        if pd.api.types.is_float_dtype(series):
            return "DOUBLE"
        if pd.api.types.is_bool_dtype(series):
            return "TINYINT"
        # for long texts, upgrade to TEXT when strings are long
        if pd.api.types.is_string_dtype(series):
            try:
                max_len = int(series.astype(str).str.len().max() or 0)
                return "TEXT" if max_len > 255 else "VARCHAR(255)"
            except Exception:
                return "VARCHAR(255)"
        return "VARCHAR(255)"

    def _ensure_table(self, table: str, df: pd.DataFrame) -> None:
        if not self.ok() or df is None or df.empty:
            return
        cols = []
        for col in df.columns:
            sql_type = self._infer_sql_type(df[col])
            safe = f"`{col}`"
            cols.append(f"{safe} {sql_type}")
        cols_sql = ", ".join(cols) if cols else "`id` BIGINT"
        sql = f"CREATE TABLE IF NOT EXISTS `{table}` ({cols_sql}) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;"
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql)
        except Exception as e:
            self.last_error = f"ensure_table({table}) error: {e}"

    def _get_table_columns(self, table: str) -> list[str]:
        if not self.ok():
            return []
        try:
            with self.conn.cursor() as cur:
                cur.execute(f"SELECT * FROM `{table}` LIMIT 0")
                return [d[0] for d in (cur.description or [])]
        except Exception:
            return []

    def _drop_and_create(self, table: str, df_sample: pd.DataFrame) -> None:
        if not self.ok():
            return
        try:
            with self.conn.cursor() as cur:
                cur.execute(f"DROP TABLE IF EXISTS `{table}`")
            self._ensure_table(table, df_sample)
        except Exception as e:
            self.last_error = f"recreate_table({table}) error: {e}"

    def save_df(self, table: str, df: pd.DataFrame, mode: str = "replace") -> bool:
        """Save DataFrame to MySQL.
        mode: "replace" | "append"
        Returns True if success, False otherwise.
        """
        if not isinstance(df, pd.DataFrame) or df.empty:
            return False
        if not self.ok():
            return False
        # normalize types
        out = df.copy()
        for c in out.columns:
            if pd.api.types.is_datetime64_any_dtype(out[c]):
                out[c] = out[c].astype(str)
        # Ensure table exists or schema matches
        if self.has_table(table):
            if mode == "replace":
                # if existing table does not contain all needed columns, drop and recreate
                existing_cols = set(self._get_table_columns(table))
                needed_cols = set(map(str, out.columns))
                if not needed_cols.issubset(existing_cols):
                    self._drop_and_create(table, out.head(1))
                # truncate for fresh write
                try:
                    with self.conn.cursor() as cur:
                        cur.execute(f"TRUNCATE TABLE `{table}`")
                except Exception:
                    pass
        else:
            self._ensure_table(table, out.head(1))
        cols = [f"`{c}`" for c in out.columns]
        placeholders = ",".join(["%s"] * len(cols))
        insert_sql = f"INSERT INTO `{table}` ({','.join(cols)}) VALUES ({placeholders})"
        try:
            with self.conn.cursor() as cur:
                cur.executemany(insert_sql, [tuple(map(self._to_sql_val, row)) for row in out.itertuples(index=False, name=None)])
            return True
        except Exception as e:
            self.last_error = f"save_df({table}) error: {e}"
            return False

    def _to_sql_val(self, v):
        if pd.isna(v):
            return None
        if isinstance(v, (int, float, str)):
            return v
        try:
            return v.item()
        except Exception:
            return str(v)


_STORE_SINGLETON: Optional[MySQLStore] = None


def get_store(**cfg) -> MySQLStore:
    global _STORE_SINGLETON
    if _STORE_SINGLETON is None:
        _STORE_SINGLETON = MySQLStore(**cfg)
    return _STORE_SINGLETON
