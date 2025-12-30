"""
异常预警历史记录管理
轻量级 JSON 文件存储，用于回溯分析
"""
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import pandas as pd


HISTORY_DIR = os.path.expanduser("~/.aqquant/alert_history")


def ensure_history_dir():
    """确保历史目录存在"""
    os.makedirs(HISTORY_DIR, exist_ok=True)


def save_daily_alerts(alerts_df: pd.DataFrame, date: Optional[str] = None) -> str:
    """
    保存每日异常池到 JSON 文件
    
    参数:
        alerts_df: 异常股票 DataFrame
        date: 日期字符串 (YYYY-MM-DD)，默认今天
    
    返回:
        保存的文件路径
    """
    ensure_history_dir()
    
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    
    # 只保存关键字段
    if alerts_df is None or alerts_df.empty:
        data = {
            "date": date,
            "count": 0,
            "alerts": []
        }
    else:
        alerts_list = []
        # Use a copy to avoid SettingWithCopyWarning
        df_copy = alerts_df.copy()
        df_copy['rank'] = range(1, len(df_copy) + 1)
        for _, row in df_copy.iterrows():
            alerts_list.append({
                "rank": int(row.get('rank', 0)),
                "code": str(row.get('代码', '')),
                "name": str(row.get('名称', '')),
                "score": float(row.get('score', 0)) if pd.notna(row.get('score')) else 0,
                "price": float(row.get('最新价', 0)) if pd.notna(row.get('最新价')) else 0,
                "change_pct": float(row.get('涨跌幅', 0)) if pd.notna(row.get('涨跌幅')) else 0,
                "industry": str(row.get('行业', '未知')),
                "tags": str(row.get('tags', '')),
                "meta": row.get('meta', {}) if isinstance(row.get('meta', {}), dict) else {},
            })
        
        data = {
            "date": date,
            "count": len(alerts_list),
            "alerts": alerts_list
        }
    
    # 保存文件
    file_path = os.path.join(HISTORY_DIR, f"{date}.json")
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    # print(f"✓ 已保存异常池历史: {file_path} ({data['count']} 只)")
    return file_path


def load_history(date: str) -> Dict[str, Any]:
    """加载指定日期的历史记录"""
    file_path = os.path.join(HISTORY_DIR, f"{date}.json")
    if not os.path.exists(file_path):
        return {"date": date, "count": 0, "alerts": []}
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"date": date, "count": 0, "alerts": []}


def check_stock_history(code: str, days: int = 7) -> List[Dict[str, Any]]:
    """
    查询指定股票在过去 N 天是否出现在异常池
    
    参数:
        code: 股票代码
        days: 回溯天数
    
    返回:
        出现记录列表
    """
    code = str(code).zfill(6)
    results = []
    
    for i in range(days):
        date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        history = load_history(date)
        
        for alert in history.get('alerts', []):
            if alert.get('code') == code:
                alert_info = alert.copy()
                alert_info['date'] = date
                results.append(alert_info)
                break
    
    return results



def get_batch_history(codes: List[str], days: int = 30) -> Dict[str, List[Dict[str, Any]]]:
    """
    批量获取一组股票在过去 N 天的异常池历史

    返回: 
        一个字典，key是股票代码，value是该股票的历史记录列表 (按日期降序)
    """
    if not codes:
        return {}

    codes_set = set([str(c).zfill(6) for c in codes])
    batch_results = {code: [] for code in codes_set}

    for i in range(days):
        date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        history = load_history(date)

        if not history.get('alerts'):
            continue

        for alert in history['alerts']:
            code = alert.get('code')
            if code in batch_results:
                alert_info = alert.copy()
                alert_info['date'] = date
                batch_results[code].append(alert_info)
    
    return batch_results


def get_recent_alerts(days: int = 7) -> Dict[str, List[Dict]]:
    """获取最近 N 天的所有异常池记录"""
    results = {}
    
    for i in range(days):
        date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        history = load_history(date)
        if history['count'] > 0:
            results[date] = history['alerts']
    
    return results


def cleanup_old_history(keep_days: int = 30):
    """清理超过指定天数的历史文件"""
    ensure_history_dir()
    cutoff_date = datetime.now() - timedelta(days=keep_days)
    
    for filename in os.listdir(HISTORY_DIR):
        if not filename.endswith('.json'):
            continue
        
        try:
            file_date = datetime.strptime(filename.replace('.json', ''), "%Y-%m-%d")
            if file_date < cutoff_date:
                file_path = os.path.join(HISTORY_DIR, filename)
                os.remove(file_path)
                # print(f"✓ 已清理旧历史: {filename}")
        except Exception:
            continue
