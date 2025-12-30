"""
初始化/迁移 新闻-题材-关联-调度 表结构
- 支持 SQLite（默认 ~/.aqquant/news.db）
- 支持 MySQL（设置环境变量 MYSQL_HOST/MYSQL_PORT/MYSQL_USER/MYSQL_PASSWORD/MYSQL_DB 或 AQ_ 前缀）

运行：
  python examples/migrate_news_schema.py
"""
from __future__ import annotations
import os
import sys
import json
from datetime import datetime

from aqquant.news.storage import get_news_storage


def main():
    storage = get_news_storage()
    # 调用 migrate 幂等执行
    storage.migrate()

    # 初始化一条默认调度配置（若不存在）
    try:
        # 仅对 SQLite 提供一个简单初始化；MySQL 在表中可手动维护或后续页面配置
        import sqlite3
        if hasattr(storage, 'db_path'):
            conn = sqlite3.connect(storage.db_path)
            cur = conn.cursor()
            cur.execute("SELECT COUNT(1) FROM scheduler_config")
            n = cur.fetchone()[0]
            if n == 0:
                cur.execute(
                    "INSERT INTO scheduler_config(update_interval_minutes, report_time, sources, is_active) VALUES(?,?,?,1)",
                    (30, '15:30', json.dumps(['cninfo','cailianpress','eastmoney','sina'], ensure_ascii=False)),
                )
                conn.commit()
            conn.close()
    except Exception:
        pass

    print("Schema migration OK at:", datetime.now().isoformat())


if __name__ == "__main__":
    sys.exit(main())





















