"""
新闻和题材数据存储模块
支持：SQLite、MySQL、内存存储
- 采用规范化表结构（主键+外键+关联表）
- 自动建表（SQLite）；MySQL 提供同构 DDL 并在首次连接时自动创建
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import json
import logging
import os
import sqlite3
from pathlib import Path

try:
    import pymysql  # type: ignore
except Exception:
    pymysql = None  # 可选

from aqquant.news.models import NewsItem, ThemeInfo, ThemeStockRelation
from aqquant.utils.net import get_spot_cached

logger = logging.getLogger(__name__)


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    return os.environ.get(name) or os.environ.get(f"AQ_{name}") or default


# ===================== 抽象基类 =====================
class NewsStorage:
    """新闻存储基类"""

    def save_news(self, news_items: List[NewsItem]) -> bool:
        raise NotImplementedError

    def get_news(self, source: str = None, days: int = 7, limit: int = 100) -> List[NewsItem]:
        raise NotImplementedError

    def get_news_by_theme(self, theme_id: str, days: int = 7) -> List[NewsItem]:
        raise NotImplementedError

    def delete_old_news(self, days: int = 30) -> int:
        raise NotImplementedError

    def save_themes(self, themes: List[ThemeInfo]) -> bool:
        raise NotImplementedError

    def get_themes(self) -> List[ThemeInfo]:
        raise NotImplementedError

    def save_relations(self, relations: List[ThemeStockRelation]) -> bool:
        raise NotImplementedError

    def get_relations(self, theme_id: str = None) -> List[ThemeStockRelation]:
        raise NotImplementedError

    def migrate(self) -> None:
        """执行/校验表结构（幂等）"""
        raise NotImplementedError

    # 运行日志
    def log_etl_run(self, started_at: datetime, finished_at: datetime, status: str, sources: Optional[List[str]], news_count: int, themes_updated: int, error: Optional[str] = None) -> None:
        raise NotImplementedError


# ===================== SQLite 实现 =====================
class SQLiteNewsStorage(NewsStorage):
    """SQLite 新闻/题材存储（默认零配置）"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.join(os.path.expanduser("~"), ".aqquant", "news.db")
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.migrate()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def migrate(self) -> None:
        with self._connect() as conn:
            c = conn.cursor()
            # 基础表：stocks
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS stocks (
                    stock_code TEXT PRIMARY KEY,
                    stock_name TEXT,
                    exchange TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            # 新闻表（尽量不用JSON，增加关联表；保留keywords/related_* JSON做兜底）
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS news (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT,
                    publish_time TIMESTAMP,
                    url TEXT,
                    keywords TEXT,
                    sentiment REAL,
                    heat_score REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            # 题材表
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS themes (
                    theme_id TEXT PRIMARY KEY,
                    theme_name TEXT NOT NULL,
                    category TEXT,
                    description TEXT,
                    heat_score REAL,
                    trend TEXT,
                    first_mention_date TIMESTAMP,
                    last_mention_date TIMESTAMP,
                    mention_count INTEGER,
                    related_news_count INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            # 题材关键词
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS theme_keywords (
                    theme_id TEXT NOT NULL,
                    keyword TEXT NOT NULL,
                    PRIMARY KEY (theme_id, keyword),
                    FOREIGN KEY (theme_id) REFERENCES themes(theme_id) ON DELETE CASCADE
                )
                """
            )
            # 关联表：news <-> theme
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS news_themes (
                    news_id TEXT NOT NULL,
                    theme_id TEXT NOT NULL,
                    weight REAL DEFAULT 0,
                    PRIMARY KEY (news_id, theme_id),
                    FOREIGN KEY (news_id) REFERENCES news(id) ON DELETE CASCADE,
                    FOREIGN KEY (theme_id) REFERENCES themes(theme_id) ON DELETE CASCADE
                )
                """
            )
            # 关联表：news <-> stock
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS news_stocks (
                    news_id TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    mention_type TEXT,
                    PRIMARY KEY (news_id, stock_code),
                    FOREIGN KEY (news_id) REFERENCES news(id) ON DELETE CASCADE,
                    FOREIGN KEY (stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
                )
                """
            )
            # 关联表：news keywords（可选）
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS news_keywords (
                    news_id TEXT NOT NULL,
                    keyword TEXT NOT NULL,
                    weight REAL DEFAULT 0,
                    PRIMARY KEY (news_id, keyword),
                    FOREIGN KEY (news_id) REFERENCES news(id) ON DELETE CASCADE
                )
                """
            )
            # 题材-股票关系
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS theme_stock_relations (
                    theme_id TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT,
                    relation_strength REAL,
                    is_leader INTEGER,
                    leader_reason TEXT,
                    mention_count INTEGER,
                    first_mention_date TIMESTAMP,
                    last_mention_date TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (theme_id, stock_code),
                    FOREIGN KEY (theme_id) REFERENCES themes(theme_id) ON DELETE CASCADE,
                    FOREIGN KEY (stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
                )
                """
            )
            # 调度配置（后续页面配置用）
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS scheduler_config (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    update_interval_minutes INTEGER NOT NULL DEFAULT 30,
                    report_time TEXT NOT NULL DEFAULT '15:30',
                    sources TEXT, -- JSON array
                    is_active INTEGER NOT NULL DEFAULT 1,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            # ETL 运行日志
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS etl_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TIMESTAMP,
                    finished_at TIMESTAMP,
                    status TEXT,
                    sources TEXT,
                    news_count INTEGER,
                    themes_updated INTEGER,
                    error TEXT
                )
                """
            )
            # 每日报告落盘记录（可选）
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_reports (
                    report_date TEXT PRIMARY KEY,
                    content TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            # 索引
            c.execute("CREATE INDEX IF NOT EXISTS idx_news_source ON news(source)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_news_publish_time ON news(publish_time)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_nt_theme ON news_themes(theme_id)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_ns_stock ON news_stocks(stock_code)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_tsr_theme ON theme_stock_relations(theme_id)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_tsr_stock ON theme_stock_relations(stock_code)")
            conn.commit()

    # ---------- 写入辅助 ----------
    def _upsert_stock(self, c: sqlite3.Cursor, code: str, name: Optional[str] = None):
        c.execute("INSERT OR IGNORE INTO stocks(stock_code, stock_name) VALUES(?, ?)", (code, name))
        if name:
            c.execute("UPDATE stocks SET stock_name=?, updated_at=CURRENT_TIMESTAMP WHERE stock_code=?", (name, code))

    # ---------- 接口实现 ----------
    def save_news(self, news_items: List[NewsItem]) -> bool:
        try:
            # 获取一次快照用于补全股票名称
            spot = get_spot_cached(ttl_sec=60, force_refresh=False)
            name_map: Dict[str, str] = {}
            if spot is not None and not spot.empty:
                try:
                    name_map = {str(r["代码"]).zfill(6): str(r["名称"]) for _, r in spot.iterrows() if "代码" in r and "名称" in r}
                except Exception:
                    name_map = {}
            with self._connect() as conn:
                c = conn.cursor()
                for n in news_items:
                    c.execute(
                        """
                        INSERT OR REPLACE INTO news(id, source, title, content, publish_time, url, keywords, sentiment, heat_score, updated_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            n.id,
                            n.source,
                            n.title,
                            n.content,
                            (n.publish_time.isoformat() if isinstance(n.publish_time, datetime) else str(n.publish_time)),
                            n.url,
                            json.dumps(n.keywords, ensure_ascii=False),
                            n.sentiment,
                            n.heat_score,
                            datetime.now().isoformat(),
                        ),
                    )
                    # news_keywords
                    if n.keywords:
                        c.executemany(
                            "INSERT OR REPLACE INTO news_keywords(news_id, keyword, weight) VALUES(?,?,?)",
                            [(n.id, kw, 0.0) for kw in set(n.keywords)],
                        )
                    # stocks + news_stocks
                    for code in set(n.related_stocks or []):
                        code6 = str(code).zfill(6)
                        self._upsert_stock(c, code6, name_map.get(code6))
                        c.execute(
                            "INSERT OR REPLACE INTO news_stocks(news_id, stock_code, mention_type) VALUES(?,?,?)",
                            (n.id, code6, None),
                        )
                    # themes + news_themes（若主题不存在，先最小化插入占位）
                    for tid in set(n.related_themes or []):
                        # ensure theme exists
                        c.execute("INSERT OR IGNORE INTO themes(theme_id, theme_name, category, description, heat_score, trend, mention_count, related_news_count) VALUES(?,?,?,?,?,?,?,?)",
                                  (tid, tid, 'concept', '', 0.0, 'stable', 0, 0))
                        c.execute(
                            "INSERT OR REPLACE INTO news_themes(news_id, theme_id, weight) VALUES(?,?,?)",
                            (n.id, tid, 1.0),
                        )
                conn.commit()
            return True
        except Exception as e:
            logger.exception(f"保存新闻失败: {e}")
            return False

    def get_news(self, source: str = None, days: int = 7, limit: int = 100) -> List[NewsItem]:
        try:
            with self._connect() as conn:
                conn.row_factory = sqlite3.Row
                c = conn.cursor()
                cutoff = (datetime.now() - timedelta(days=days)).isoformat()
                if source:
                    c.execute(
                        "SELECT * FROM news WHERE source=? AND publish_time>=? ORDER BY publish_time DESC LIMIT ?",
                        (source, cutoff, limit),
                    )
                else:
                    c.execute(
                        "SELECT * FROM news WHERE publish_time>=? ORDER BY publish_time DESC LIMIT ?",
                        (cutoff, limit),
                    )
                rows = c.fetchall()
                out: List[NewsItem] = []
                for r in rows:
                    out.append(
                        NewsItem(
                            id=r["id"],
                            source=r["source"],
                            title=r["title"],
                            content=r["content"] or "",
                            publish_time=datetime.fromisoformat(r["publish_time"]) if r["publish_time"] else datetime.now(),
                            url=r["url"] or "",
                            keywords=self._load_keywords(conn, r["id"], r["keywords"]),
                            related_stocks=self._load_stocks(conn, r["id"]),
                            related_themes=self._load_themes(conn, r["id"]),
                            sentiment=r["sentiment"] or 0.0,
                            heat_score=r["heat_score"] or 0.0,
                        )
                    )
                return out
        except Exception as e:
            logger.exception(f"获取新闻失败: {e}")
            return []

    def _load_keywords(self, conn: sqlite3.Connection, news_id: str, fallback_json: Optional[str]) -> List[str]:
        try:
            c = conn.cursor()
            c.execute("SELECT keyword FROM news_keywords WHERE news_id=?", (news_id,))
            rows = c.fetchall()
            if rows:
                return [r[0] for r in rows]
        except Exception:
            pass
        try:
            return json.loads(fallback_json or "[]")
        except Exception:
            return []

    def _load_stocks(self, conn: sqlite3.Connection, news_id: str) -> List[str]:
        try:
            c = conn.cursor()
            c.execute("SELECT stock_code FROM news_stocks WHERE news_id=?", (news_id,))
            rows = c.fetchall()
            return [r[0] for r in rows]
        except Exception:
            return []

    def _load_themes(self, conn: sqlite3.Connection, news_id: str) -> List[str]:
        try:
            c = conn.cursor()
            c.execute("SELECT theme_id FROM news_themes WHERE news_id=?", (news_id,))
            rows = c.fetchall()
            return [r[0] for r in rows]
        except Exception:
            return []

    def get_news_by_theme(self, theme_id: str, days: int = 7) -> List[NewsItem]:
        try:
            with self._connect() as conn:
                conn.row_factory = sqlite3.Row
                c = conn.cursor()
                cutoff = (datetime.now() - timedelta(days=days)).isoformat()
                c.execute(
                    """
                    SELECT n.* FROM news n
                    JOIN news_themes nt ON n.id = nt.news_id
                    WHERE nt.theme_id = ? AND n.publish_time >= ?
                    ORDER BY n.publish_time DESC
                    """,
                    (theme_id, cutoff),
                )
                rows = c.fetchall()
                out: List[NewsItem] = []
                for r in rows:
                    out.append(
                        NewsItem(
                            id=r["id"],
                            source=r["source"],
                            title=r["title"],
                            content=r["content"] or "",
                            publish_time=datetime.fromisoformat(r["publish_time"]) if r["publish_time"] else datetime.now(),
                            url=r["url"] or "",
                            keywords=self._load_keywords(conn, r["id"], r["keywords"]),
                            related_stocks=self._load_stocks(conn, r["id"]),
                            related_themes=self._load_themes(conn, r["id"]),
                            sentiment=r["sentiment"] or 0.0,
                            heat_score=r["heat_score"] or 0.0,
                        )
                    )
                return out
        except Exception as e:
            logger.exception(f"获取题材新闻失败: {e}")
            return []

    def delete_old_news(self, days: int = 30) -> int:
        try:
            with self._connect() as conn:
                c = conn.cursor()
                cutoff = (datetime.now() - timedelta(days=days)).isoformat()
                c.execute("DELETE FROM news WHERE publish_time < ?", (cutoff,))
                return c.rowcount
        except Exception as e:
            logger.exception(f"删除旧新闻失败: {e}")
            return 0

    def save_themes(self, themes: List[ThemeInfo]) -> bool:
        try:
            with self._connect() as conn:
                c = conn.cursor()
                for t in themes:
                    c.execute(
                        """
                        INSERT OR REPLACE INTO themes(theme_id, theme_name, category, description, heat_score, trend,
                            first_mention_date, last_mention_date, mention_count, related_news_count, updated_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            t.theme_id,
                            t.theme_name,
                            t.category,
                            t.description,
                            t.heat_score,
                            t.trend,
                            t.first_mention_date.isoformat() if t.first_mention_date else None,
                            t.last_mention_date.isoformat() if t.last_mention_date else None,
                            t.mention_count,
                            t.related_news_count,
                            datetime.now().isoformat(),
                        ),
                    )
                    # 同步关键词
                    if t.keywords:
                        c.executemany(
                            "INSERT OR REPLACE INTO theme_keywords(theme_id, keyword) VALUES(?,?)",
                            [(t.theme_id, kw) for kw in set(t.keywords)],
                        )
                conn.commit()
            return True
        except Exception as e:
            logger.exception(f"保存题材失败: {e}")
            return False

    def get_themes(self) -> List[ThemeInfo]:
        try:
            with self._connect() as conn:
                conn.row_factory = sqlite3.Row
                c = conn.cursor()
                c.execute("SELECT * FROM themes ORDER BY heat_score DESC")
                rows = c.fetchall()
                out: List[ThemeInfo] = []
                for r in rows:
                    # 关键词
                    c2 = conn.cursor()
                    c2.execute("SELECT keyword FROM theme_keywords WHERE theme_id=?", (r["theme_id"],))
                    kws = [x[0] for x in c2.fetchall()]
                    out.append(
                        ThemeInfo(
                            theme_id=r["theme_id"],
                            theme_name=r["theme_name"],
                            category=r["category"] or "concept",
                            description=r["description"] or "",
                            keywords=kws,
                            related_industries=[],
                            heat_score=r["heat_score"] or 0.0,
                            trend=r["trend"] or "stable",
                            first_mention_date=datetime.fromisoformat(r["first_mention_date"]) if r["first_mention_date"] else None,
                            last_mention_date=datetime.fromisoformat(r["last_mention_date"]) if r["last_mention_date"] else None,
                            mention_count=r["mention_count"] or 0,
                            related_news_count=r["related_news_count"] or 0,
                        )
                    )
                return out
        except Exception as e:
            logger.exception(f"获取题材失败: {e}")
            return []

    def save_relations(self, relations: List[ThemeStockRelation]) -> bool:
        try:
            with self._connect() as conn:
                c = conn.cursor()
                for r in relations:
                    # 确保股票存在
                    self._upsert_stock(c, r.stock_code, r.stock_name or None)
                    c.execute(
                        """
                        INSERT OR REPLACE INTO theme_stock_relations(theme_id, stock_code, stock_name, relation_strength, is_leader, leader_reason,
                            mention_count, first_mention_date, last_mention_date, updated_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            r.theme_id,
                            r.stock_code,
                            r.stock_name,
                            r.relation_strength,
                            1 if r.is_leader else 0,
                            r.leader_reason,
                            r.mention_count,
                            r.first_mention_date.isoformat() if r.first_mention_date else None,
                            r.last_mention_date.isoformat() if r.last_mention_date else None,
                            datetime.now().isoformat(),
                        ),
                    )
                conn.commit()
            return True
        except Exception as e:
            logger.exception(f"保存关联失败: {e}")
            return False

    def get_relations(self, theme_id: str = None) -> List[ThemeStockRelation]:
        try:
            with self._connect() as conn:
                conn.row_factory = sqlite3.Row
                c = conn.cursor()
                if theme_id:
                    c.execute(
                        "SELECT * FROM theme_stock_relations WHERE theme_id=? ORDER BY relation_strength DESC",
                        (theme_id,),
                    )
                else:
                    c.execute("SELECT * FROM theme_stock_relations ORDER BY relation_strength DESC")
                rows = c.fetchall()
                out: List[ThemeStockRelation] = []
                for r in rows:
                    out.append(
                        ThemeStockRelation(
                            relation_id=f"{r['theme_id']}_{r['stock_code']}",
                            theme_id=r["theme_id"],
                            stock_code=r["stock_code"],
                            stock_name=r["stock_name"] or "",
                            relation_strength=r["relation_strength"] or 0.0,
                            is_leader=bool(r["is_leader"]),
                            leader_reason=r["leader_reason"] or "",
                            mention_count=r["mention_count"] or 0,
                            first_mention_date=datetime.fromisoformat(r["first_mention_date"]) if r["first_mention_date"] else None,
                            last_mention_date=datetime.fromisoformat(r["last_mention_date"]) if r["last_mention_date"] else None,
                        )
                    )
                return out
        except Exception as e:
            logger.exception(f"获取关联失败: {e}")
            return []


# ===================== MySQL 实现 =====================
class MySQLNewsStorage(NewsStorage):
    def __init__(self):
        if pymysql is None:
            raise RuntimeError("pymysql 未安装")
        self.host = _env("MYSQL_HOST", "127.0.0.1")
        self.port = int(_env("MYSQL_PORT", "3306"))
        self.user = _env("MYSQL_USER", "root")
        self.password = _env("MYSQL_PASSWORD", "root")
        self.db = _env("MYSQL_DB", "aqquant")
        if not self.db:
            raise RuntimeError("未配置 MYSQL_DB")
        self.conn = pymysql.connect(host=self.host, port=self.port, user=self.user, password=self.password, database=self.db, autocommit=True, charset="utf8mb4")
        self.migrate()

    def _cursor(self):
        return self.conn.cursor()

    def migrate(self) -> None:
        ddl = _MYSQL_DDL
        with self._cursor() as c:
            for stmt in [s.strip() for s in ddl.split(";") if s.strip()]:
                try:
                    c.execute(stmt)
                except Exception:
                    logger.debug("忽略DDL错误", exc_info=True)

    # 工具
    def _upsert_stock(self, c, code: str, name: Optional[str]):
        c.execute(
            "INSERT INTO stocks(stock_code, stock_name) VALUES(%s,%s) ON DUPLICATE KEY UPDATE stock_name=VALUES(stock_name), updated_at=CURRENT_TIMESTAMP",
            (code, name),
        )

    # 接口
    def save_news(self, news_items: List[NewsItem]) -> bool:
        try:
            spot = get_spot_cached(ttl_sec=60, force_refresh=False)
            name_map: Dict[str, str] = {}
            if spot is not None and not spot.empty:
                try:
                    name_map = {str(r["代码"]).zfill(6): str(r["名称"]) for _, r in spot.iterrows() if "代码" in r and "名称" in r}
                except Exception:
                    name_map = {}
            with self._cursor() as c:
                for n in news_items:
                    c.execute(
                        """
                        INSERT INTO news(id, source, title, content, publish_time, url, keywords, sentiment, heat_score, updated_at)
                        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
                        ON DUPLICATE KEY UPDATE title=VALUES(title), content=VALUES(content), publish_time=VALUES(publish_time), url=VALUES(url), keywords=VALUES(keywords), sentiment=VALUES(sentiment), heat_score=VALUES(heat_score), updated_at=NOW()
                        """,
                        (
                            n.id,
                            n.source,
                            n.title,
                            n.content,
                            n.publish_time.strftime("%Y-%m-%d %H:%M:%S") if isinstance(n.publish_time, datetime) else str(n.publish_time),
                            n.url,
                            json.dumps(n.keywords, ensure_ascii=False),
                            n.sentiment,
                            n.heat_score,
                        ),
                    )
                    # keywords
                    for kw in set(n.keywords or []):
                        c.execute(
                            "INSERT INTO news_keywords(news_id, keyword, weight) VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE weight=VALUES(weight)",
                            (n.id, kw, 0.0),
                        )
                    # stocks mapping
                    for code in set(n.related_stocks or []):
                        code6 = str(code).zfill(6)
                        self._upsert_stock(c, code6, name_map.get(code6))
                        c.execute(
                            "INSERT INTO news_stocks(news_id, stock_code, mention_type) VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE mention_type=VALUES(mention_type)",
                            (n.id, code6, None),
                        )
                    # themes mapping（若主题不存在，先占位插入）
                    for tid in set(n.related_themes or []):
                        c.execute(
                            "INSERT INTO themes(theme_id, theme_name, category, description, heat_score, trend, mention_count, related_news_count, updated_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,NOW()) "
                            "ON DUPLICATE KEY UPDATE theme_name=VALUES(theme_name)",
                            (tid, tid, 'concept', '', 0.0, 'stable', 0, 0),
                        )
                        c.execute(
                            "INSERT INTO news_themes(news_id, theme_id, weight) VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE weight=VALUES(weight)",
                            (n.id, tid, 1.0),
                        )
            return True
        except Exception:
            logger.exception("保存新闻失败")
            return False

    def get_news(self, source: str = None, days: int = 7, limit: int = 100) -> List[NewsItem]:
        try:
            cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
            with self._cursor() as c:
                if source:
                    c.execute("SELECT id,source,title,content,publish_time,url,keywords,sentiment,heat_score FROM news WHERE source=%s AND publish_time>=%s ORDER BY publish_time DESC LIMIT %s", (source, cutoff, int(limit)))
                else:
                    c.execute("SELECT id,source,title,content,publish_time,url,keywords,sentiment,heat_score FROM news WHERE publish_time>=%s ORDER BY publish_time DESC LIMIT %s", (cutoff, int(limit)))
                rows = c.fetchall()
            out: List[NewsItem] = []
            for r in rows:
                nid = r[0]
                out.append(
                    NewsItem(
                        id=nid,
                        source=r[1],
                        title=r[2],
                        content=r[3] or "",
                        publish_time=r[4] or datetime.now(),
                        url=r[5] or "",
                        keywords=self._load_keywords(nid),
                        related_stocks=self._load_stocks(nid),
                        related_themes=self._load_themes(nid),
                        sentiment=r[7] or 0.0,
                        heat_score=r[8] or 0.0,
                    )
                )
            return out
        except Exception:
            logger.exception("获取新闻失败")
            return []

    def _load_keywords(self, news_id: str) -> List[str]:
        try:
            with self._cursor() as c:
                c.execute("SELECT keyword FROM news_keywords WHERE news_id=%s", (news_id,))
                return [x[0] for x in c.fetchall()]
        except Exception:
            return []

    def _load_stocks(self, news_id: str) -> List[str]:
        try:
            with self._cursor() as c:
                c.execute("SELECT stock_code FROM news_stocks WHERE news_id=%s", (news_id,))
                return [x[0] for x in c.fetchall()]
        except Exception:
            return []

    def _load_themes(self, news_id: str) -> List[str]:
        try:
            with self._cursor() as c:
                c.execute("SELECT theme_id FROM news_themes WHERE news_id=%s", (news_id,))
                return [x[0] for x in c.fetchall()]
        except Exception:
            return []

    def get_news_by_theme(self, theme_id: str, days: int = 7) -> List[NewsItem]:
        try:
            cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
            with self._cursor() as c:
                c.execute(
                    "SELECT n.id,n.source,n.title,n.content,n.publish_time,n.url,n.keywords,n.sentiment,n.heat_score FROM news n JOIN news_themes nt ON n.id=nt.news_id WHERE nt.theme_id=%s AND n.publish_time>=%s ORDER BY n.publish_time DESC",
                    (theme_id, cutoff),
                )
                rows = c.fetchall()
            out: List[NewsItem] = []
            for r in rows:
                nid = r[0]
                out.append(
                    NewsItem(
                        id=nid,
                        source=r[1],
                        title=r[2],
                        content=r[3] or "",
                        publish_time=r[4] or datetime.now(),
                        url=r[5] or "",
                        keywords=self._load_keywords(nid),
                        related_stocks=self._load_stocks(nid),
                        related_themes=self._load_themes(nid),
                        sentiment=r[7] or 0.0,
                        heat_score=r[8] or 0.0,
                    )
                )
            return out
        except Exception:
            logger.exception("获取题材新闻失败")
            return []

    def delete_old_news(self, days: int = 30) -> int:
        try:
            cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
            with self._cursor() as c:
                n = c.execute("DELETE FROM news WHERE publish_time < %s", (cutoff,))
                return n.rowcount if hasattr(n, 'rowcount') else 0
        except Exception:
            logger.exception("删除旧新闻失败")
            return 0

    def save_themes(self, themes: List[ThemeInfo]) -> bool:
        try:
            with self._cursor() as c:
                for t in themes:
                    c.execute(
                        """
                        INSERT INTO themes(theme_id, theme_name, category, description, heat_score, trend, first_mention_date, last_mention_date, mention_count, related_news_count, updated_at)
                        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
                        ON DUPLICATE KEY UPDATE theme_name=VALUES(theme_name), category=VALUES(category), description=VALUES(description), heat_score=VALUES(heat_score), trend=VALUES(trend), first_mention_date=VALUES(first_mention_date), last_mention_date=VALUES(last_mention_date), mention_count=VALUES(mention_count), related_news_count=VALUES(related_news_count), updated_at=NOW()
                        """,
                        (
                            t.theme_id,
                            t.theme_name,
                            t.category,
                            t.description,
                            t.heat_score,
                            t.trend,
                            t.first_mention_date.strftime("%Y-%m-%d %H:%M:%S") if t.first_mention_date else None,
                            t.last_mention_date.strftime("%Y-%m-%d %H:%M:%S") if t.last_mention_date else None,
                            t.mention_count,
                            t.related_news_count,
                        ),
                    )
                    for kw in set(t.keywords or []):
                        c.execute(
                            "INSERT INTO theme_keywords(theme_id, keyword) VALUES(%s,%s) ON DUPLICATE KEY UPDATE keyword=VALUES(keyword)",
                            (t.theme_id, kw),
                        )
            return True
        except Exception:
            logger.exception("保存题材失败")
            return False

    def get_themes(self) -> List[ThemeInfo]:
        try:
            with self._cursor() as c:
                c.execute("SELECT theme_id,theme_name,category,description,heat_score,trend,first_mention_date,last_mention_date,mention_count,related_news_count FROM themes ORDER BY heat_score DESC")
                rows = c.fetchall()
            out: List[ThemeInfo] = []
            for r in rows:
                tid = r[0]
                # keywords
                kws: List[str] = []
                try:
                    with self._cursor() as c2:
                        c2.execute("SELECT keyword FROM theme_keywords WHERE theme_id=%s", (tid,))
                        kws = [x[0] for x in c2.fetchall()]
                except Exception:
                    pass
                out.append(
                    ThemeInfo(
                        theme_id=tid,
                        theme_name=r[1],
                        category=r[2] or "concept",
                        description=r[3] or "",
                        keywords=kws,
                        related_industries=[],
                        heat_score=r[4] or 0.0,
                        trend=r[5] or "stable",
                        first_mention_date=r[6],
                        last_mention_date=r[7],
                        mention_count=r[8] or 0,
                        related_news_count=r[9] or 0,
                    )
                )
            return out
        except Exception:
            logger.exception("获取题材失败")
            return []

    def save_relations(self, relations: List[ThemeStockRelation]) -> bool:
        try:
            with self._cursor() as c:
                for r in relations:
                    self._upsert_stock(c, r.stock_code, r.stock_name or None)
                    c.execute(
                        """
                        INSERT INTO theme_stock_relations(theme_id, stock_code, stock_name, relation_strength, is_leader, leader_reason, mention_count, first_mention_date, last_mention_date, updated_at)
                        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
                        ON DUPLICATE KEY UPDATE stock_name=VALUES(stock_name), relation_strength=VALUES(relation_strength), is_leader=VALUES(is_leader), leader_reason=VALUES(leader_reason), mention_count=VALUES(mention_count), first_mention_date=VALUES(first_mention_date), last_mention_date=VALUES(last_mention_date), updated_at=NOW()
                        """,
                        (
                            r.theme_id,
                            r.stock_code,
                            r.stock_name,
                            r.relation_strength,
                            1 if r.is_leader else 0,
                            r.leader_reason,
                            r.mention_count,
                            r.first_mention_date.strftime("%Y-%m-%d %H:%M:%S") if r.first_mention_date else None,
                            r.last_mention_date.strftime("%Y-%m-%d %H:%M:%S") if r.last_mention_date else None,
                        ),
                    )
            return True
        except Exception:
            logger.exception("保存关联失败")
            return False

    def get_relations(self, theme_id: str = None) -> List[ThemeStockRelation]:
        try:
            with self._cursor() as c:
                if theme_id:
                    c.execute("SELECT theme_id,stock_code,stock_name,relation_strength,is_leader,leader_reason,mention_count,first_mention_date,last_mention_date FROM theme_stock_relations WHERE theme_id=%s ORDER BY relation_strength DESC", (theme_id,))
                else:
                    c.execute("SELECT theme_id,stock_code,stock_name,relation_strength,is_leader,leader_reason,mention_count,first_mention_date,last_mention_date FROM theme_stock_relations ORDER BY relation_strength DESC")
                rows = c.fetchall()
            out: List[ThemeStockRelation] = []
            for r in rows:
                out.append(
                    ThemeStockRelation(
                        relation_id=f"{r[0]}_{r[1]}",
                        theme_id=r[0],
                        stock_code=r[1],
                        stock_name=r[2] or "",
                        relation_strength=r[3] or 0.0,
                        is_leader=bool(r[4]),
                        leader_reason=r[5] or "",
                        mention_count=r[6] or 0,
                        first_mention_date=r[7],
                        last_mention_date=r[8],
                    )
                )
            return out
        except Exception:
            logger.exception("获取关联失败")
            return []


# ===================== MySQL DDL（幂等） =====================
_MYSQL_DDL = r"""
CREATE TABLE IF NOT EXISTS stocks (
  stock_code VARCHAR(16) PRIMARY KEY,
  stock_name VARCHAR(128),
  exchange VARCHAR(16),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS news (
  id VARCHAR(191) PRIMARY KEY,
  source VARCHAR(64) NOT NULL,
  title VARCHAR(512) NOT NULL,
  content MEDIUMTEXT,
  publish_time DATETIME,
  url VARCHAR(1024),
  keywords JSON,
  sentiment DOUBLE,
  heat_score DOUBLE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS themes (
  theme_id VARCHAR(64) PRIMARY KEY,
  theme_name VARCHAR(128) NOT NULL,
  category VARCHAR(32),
  description VARCHAR(1024),
  heat_score DOUBLE,
  trend VARCHAR(16),
  first_mention_date DATETIME,
  last_mention_date DATETIME,
  mention_count INT,
  related_news_count INT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS theme_keywords (
  theme_id VARCHAR(64) NOT NULL,
  keyword VARCHAR(191) NOT NULL,
  PRIMARY KEY (theme_id, keyword),
  CONSTRAINT fk_tk_theme FOREIGN KEY(theme_id) REFERENCES themes(theme_id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS news_themes (
  news_id VARCHAR(191) NOT NULL,
  theme_id VARCHAR(64) NOT NULL,
  weight DOUBLE DEFAULT 0,
  PRIMARY KEY (news_id, theme_id),
  CONSTRAINT fk_nt_news FOREIGN KEY(news_id) REFERENCES news(id) ON DELETE CASCADE,
  CONSTRAINT fk_nt_theme FOREIGN KEY(theme_id) REFERENCES themes(theme_id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS news_stocks (
  news_id VARCHAR(191) NOT NULL,
  stock_code VARCHAR(16) NOT NULL,
  mention_type VARCHAR(32),
  PRIMARY KEY (news_id, stock_code),
  CONSTRAINT fk_ns_news FOREIGN KEY(news_id) REFERENCES news(id) ON DELETE CASCADE,
  CONSTRAINT fk_ns_stock FOREIGN KEY(stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS news_keywords (
  news_id VARCHAR(191) NOT NULL,
  keyword VARCHAR(191) NOT NULL,
  weight DOUBLE DEFAULT 0,
  PRIMARY KEY (news_id, keyword),
  CONSTRAINT fk_nk_news FOREIGN KEY(news_id) REFERENCES news(id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS theme_stock_relations (
  theme_id VARCHAR(64) NOT NULL,
  stock_code VARCHAR(16) NOT NULL,
  stock_name VARCHAR(128),
  relation_strength DOUBLE,
  is_leader TINYINT,
  leader_reason VARCHAR(512),
  mention_count INT,
  first_mention_date DATETIME,
  last_mention_date DATETIME,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (theme_id, stock_code),
  CONSTRAINT fk_tsr_theme FOREIGN KEY(theme_id) REFERENCES themes(theme_id) ON DELETE CASCADE,
  CONSTRAINT fk_tsr_stock FOREIGN KEY(stock_code) REFERENCES stocks(stock_code) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS scheduler_config (
  id INT AUTO_INCREMENT PRIMARY KEY,
  update_interval_minutes INT NOT NULL DEFAULT 30,
  report_time VARCHAR(8) NOT NULL DEFAULT '15:30',
  sources JSON,
  is_active TINYINT NOT NULL DEFAULT 1,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS etl_runs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  started_at DATETIME,
  finished_at DATETIME,
  status VARCHAR(16),
  sources JSON,
  news_count INT,
  themes_updated INT,
  error TEXT
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS daily_reports (
  report_date DATE PRIMARY KEY,
  content MEDIUMTEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE INDEX IF NOT EXISTS idx_news_source ON news(source);
CREATE INDEX IF NOT EXISTS idx_news_publish_time ON news(publish_time);
CREATE INDEX IF NOT EXISTS idx_nt_theme ON news_themes(theme_id);
CREATE INDEX IF NOT EXISTS idx_ns_stock ON news_stocks(stock_code);
CREATE INDEX IF NOT EXISTS idx_tsr_theme ON theme_stock_relations(theme_id);
CREATE INDEX IF NOT EXISTS idx_tsr_stock ON theme_stock_relations(stock_code);
"""


# ===================== 工厂 =====================
_storage: Optional[NewsStorage] = None


def get_news_storage() -> NewsStorage:
    """获取全局新闻存储：优先 MySQL（通过环境变量），否则 SQLite"""
    global _storage
    if _storage is not None:
        return _storage
    use_mysql = bool(_env("MYSQL_DB")) and (pymysql is not None)
    if use_mysql:
        try:
            _storage = MySQLNewsStorage()
            logger.info("NewsStorage: 使用 MySQL 存储")
            return _storage
        except Exception:
            logger.exception("初始化 MySQLNewsStorage 失败，回退至 SQLite")
    _storage = SQLiteNewsStorage()
    logger.info("NewsStorage: 使用 SQLite 存储")
    return _storage
