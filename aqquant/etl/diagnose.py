"""
AQQuant ETL 诊断工具
用于检查数据库连接、表状态和数据导入情况

Usage:
  python -m aqquant.etl.diagnose
"""
from __future__ import annotations

import sys
from typing import Dict, Any, List
import pandas as pd

from aqquant.utils.db import get_store


def diagnose_db_connection() -> Dict[str, Any]:
    """诊断数据库连接状态"""
    store = get_store()
    
    result = {
        "connected": store.ok(),
        "host": store.cfg.get("host"),
        "port": store.cfg.get("port"),
        "user": store.cfg.get("user"),
        "database": store.cfg.get("database"),
        "error": store.last_error,
    }
    
    return result


def diagnose_tables() -> Dict[str, Any]:
    """诊断所有关键表的状态"""
    store = get_store()
    
    tables_to_check = [
        "market_top300",
        "market_top300_industry",
        "shenwan_top10",
        "shenwan_leaders",
        "shenwan_details",
        "announcements_cninfo",
        "portfolio_positions",
        "portfolio_summary",
        "portfolio_suggestions",
        "cache_kv",
    ]
    
    result = {}
    
    for table_name in tables_to_check:
        exists = store.has_table(table_name)
        row_count = 0
        columns = []
        
        if exists:
            try:
                df = store.load_df(table_name, limit=1)
                row_count = len(df)
                columns = list(df.columns) if not df.empty else []
                # 获取实际行数
                if store.ok():
                    with store.conn.cursor() as cur:
                        cur.execute(f"SELECT COUNT(*) FROM `{table_name}`")
                        row_count = cur.fetchone()[0]
            except Exception as e:
                columns = [f"Error: {e}"]
        
        result[table_name] = {
            "exists": exists,
            "row_count": row_count,
            "columns": columns,
        }
    
    return result


def diagnose_data_quality() -> Dict[str, Any]:
    """诊断数据质量"""
    store = get_store()
    
    result = {
        "market_top300": {
            "status": "❌ 无数据",
            "count": 0,
            "latest_update": None,
        },
        "shenwan_top10": {
            "status": "❌ 无数据",
            "count": 0,
            "latest_update": None,
        },
        "announcements_cninfo": {
            "status": "❌ 无数据",
            "count": 0,
            "latest_update": None,
        },
    }
    
    # 检查 market_top300
    try:
        df = store.load_df("market_top300")
        if not df.empty:
            result["market_top300"]["status"] = "✅ 有数据"
            result["market_top300"]["count"] = len(df)
    except Exception:
        pass
    
    # 检查 shenwan_top10
    try:
        df = store.load_df("shenwan_top10")
        if not df.empty:
            result["shenwan_top10"]["status"] = "✅ 有数据"
            result["shenwan_top10"]["count"] = len(df)
    except Exception:
        pass
    
    # 检查 announcements_cninfo
    try:
        df = store.load_df("announcements_cninfo")
        if not df.empty:
            result["announcements_cninfo"]["status"] = "✅ 有数据"
            result["announcements_cninfo"]["count"] = len(df)
    except Exception:
        pass
    
    return result


def print_diagnosis() -> None:
    """打印诊断报告"""
    print("\n" + "="*60)
    print("AQQuant ETL 诊断报告")
    print("="*60 + "\n")
    
    # 1. 数据库连接
    print("【1】数据库连接状态")
    print("-" * 60)
    conn_result = diagnose_db_connection()
    if conn_result["connected"]:
        print(f"✅ 已连接")
        print(f"   Host: {conn_result['host']}:{conn_result['port']}")
        print(f"   User: {conn_result['user']}")
        print(f"   Database: {conn_result['database']}")
    else:
        print(f"❌ 连接失败")
        print(f"   Error: {conn_result['error']}")
    print()
    
    # 2. 表状态
    print("【2】数据库表状态")
    print("-" * 60)
    tables_result = diagnose_tables()
    
    # 关键表
    key_tables = ["market_top300", "shenwan_top10", "announcements_cninfo"]
    for table in key_tables:
        info = tables_result.get(table, {})
        status = "✅ 存在" if info.get("exists") else "❌ 不存在"
        count = info.get("row_count", 0)
        print(f"{table:30s} {status:10s} ({count:5d} 行)")
    
    print("\n其他表:")
    for table, info in tables_result.items():
        if table not in key_tables:
            status = "✅ 存在" if info.get("exists") else "❌ 不存在"
            count = info.get("row_count", 0)
            print(f"  {table:28s} {status:10s} ({count:5d} 行)")
    print()
    
    # 3. 数据质量
    print("【3】数据质量检查")
    print("-" * 60)
    quality_result = diagnose_data_quality()
    for table, info in quality_result.items():
        status = info["status"]
        count = info["count"]
        print(f"{table:30s} {status:15s} ({count:5d} 行)")
    print()
    
    # 4. 问题诊断
    print("【4】问题诊断与建议")
    print("-" * 60)
    
    issues = []
    
    # 检查连接
    if not conn_result["connected"]:
        issues.append({
            "level": "🔴 严重",
            "issue": "数据库连接失败",
            "solution": f"检查MySQL连接配置。错误: {conn_result['error']}",
        })
    
    # 检查表
    if not tables_result.get("market_top300", {}).get("exists"):
        issues.append({
            "level": "🟡 警告",
            "issue": "market_top300 表不存在",
            "solution": "运行 collector --once 来创建表并导入数据",
        })
    elif quality_result.get("market_top300", {}).get("count", 0) == 0:
        issues.append({
            "level": "🟡 警告",
            "issue": "market_top300 表无数据",
            "solution": "检查网络连接和 akshare 库是否正常。运行 collector --once",
        })
    
    if not tables_result.get("shenwan_top10", {}).get("exists"):
        issues.append({
            "level": "🟡 警告",
            "issue": "shenwan_top10 表不存在",
            "solution": "运行 collector --once 来创建表并导入数据",
        })
    elif quality_result.get("shenwan_top10", {}).get("count", 0) == 0:
        issues.append({
            "level": "🟡 警告",
            "issue": "shenwan_top10 表无数据",
            "solution": "检查网络连接和 akshare 库是否正常。运行 collector --once",
        })
    
    if quality_result.get("announcements_cninfo", {}).get("count", 0) > 0:
        issues.append({
            "level": "✅ 正常",
            "issue": "announcements_cninfo 表有数据",
            "solution": "官方公告数据导入正常",
        })
    
    if not issues:
        print("✅ 未发现问题")
    else:
        for i, issue in enumerate(issues, 1):
            print(f"\n{i}. {issue['level']} {issue['issue']}")
            print(f"   💡 建议: {issue['solution']}")
    
    print("\n" + "="*60 + "\n")


def cli() -> int:
    """命令行入口"""
    try:
        print_diagnosis()
        return 0
    except Exception as e:
        print(f"诊断失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(cli())

