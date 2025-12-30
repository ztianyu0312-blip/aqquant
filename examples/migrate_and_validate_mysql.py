"""
基于既有 get_store 链接方式的 MySQL 迁移与验证脚本
- 读取 aqquant.utils.db.get_store 的连接配置
- 用同一套配置执行新闻/题材规范化表的 MySQL DDL 迁移
- 写入一条测试新闻数据进行验证
- 输出各表行数与示例行

用法：
  python examples/migrate_and_validate_mysql.py

需要：已正确配置环境变量（或使用 get_store 的默认 root/root/aqquant）
"""
from __future__ import annotations
import os
from datetime import datetime

from aqquant.utils.db import get_store
from aqquant.news.storage import MySQLNewsStorage
from aqquant.news.models import NewsItem


def main():
    # 1) 读取既有 MySQL 连接（和 shenwan 相同风格）
    store = get_store()
    if not store.ok():
        print("[ERR] MySQL 连接失败：", store.last_error)
        return 1
    print("[OK] 已连接 MySQL:", store.cfg)

    # 2) 将该连接配置同步到环境变量，确保 MySQLNewsStorage 使用相同配置
    os.environ["MYSQL_HOST"] = str(store.cfg.get("host"))
    os.environ["MYSQL_PORT"] = str(store.cfg.get("port"))
    os.environ["MYSQL_USER"] = str(store.cfg.get("user"))
    os.environ["MYSQL_PASSWORD"] = str(store.cfg.get("password"))
    os.environ["MYSQL_DB"] = str(store.cfg.get("database"))

    # 3) 迁移（幂等）
    news_store = MySQLNewsStorage()
    news_store.migrate()
    print("[OK] 规范化表结构迁移完成")

    # 4) 验证：列出关键表、统计行数
    with store.conn.cursor() as cur:
        cur.execute("SHOW TABLES")
        tables = [r[0] for r in cur.fetchall()]
        print("现有表：", tables)
        check = [
            'stocks','news','themes','theme_keywords','news_themes','news_stocks','news_keywords','theme_stock_relations','scheduler_config','etl_runs','daily_reports'
        ]
        for t in check:
            if t in tables:
                cur.execute(f"SELECT COUNT(1) FROM {t}")
                print(f"{t}:", cur.fetchone()[0])
            else:
                print(f"{t}: (不存在)")

    # 5) 插入一条测试新闻（验证可写）
    nid = "manual_" + datetime.now().strftime("%Y%m%d%H%M%S")
    item = NewsItem(
        id=nid,
        source='manual',
        title='测试新闻：AI算力与芯片链共振',
        content='AI 大模型带动算力需求，芯片与服务器产业链受益。',
        publish_time=datetime.now(),
        url='https://example.com/manual',
        keywords=['AI','算力','芯片'],
        related_stocks=['688981','000001'],
        related_themes=['ai','chip'],
        sentiment=0.6,
        heat_score=78.0,
    )
    ok = news_store.save_news([item])
    print("save_news ok:", ok)

    # 6) 再次统计
    with store.conn.cursor() as cur:
        for t in ['news','news_themes','news_stocks','news_keywords','stocks']:
            cur.execute(f"SELECT COUNT(1) FROM {t}")
            print(f"{t}:", cur.fetchone()[0])
        cur.execute("SELECT id, source, title FROM news ORDER BY publish_time DESC LIMIT 1")
        print("最新新闻示例:", cur.fetchone())

    print("[DONE] MySQL 迁移 + 验证完成")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())





















