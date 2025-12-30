"""
增强版异常检测器
集成历史记录和状态跟踪
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
import time
import sqlite3
import json

from aqquant.market.dragon_finder_alert import find_anomaly_stocks as find_anomalies
from .anomaly_history import AnomalyHistoryStore

class EnhancedAnomalyDetector:
    def __init__(self, db_path: str = "anomaly_history.db"):
        self.history_store = AnomalyHistoryStore(db_path)
        self.state_descriptions = {
            'A1': '试探阶段 - 首次发现异常',
            'A2': '吸筹阶段 - 异常复现',
            'A3': '结构完成 - 低点抬高',
            'AB': '启动前夜 - 放量异动',
            'B': '启动阶段 - 放量上涨'
        }
    
    def detect_and_update(self) -> Tuple[pd.DataFrame, Dict]:
        """检测异常并更新历史记录"""
        start_time = time.time()
        
        # 1. 获取当前异常股票
        result = find_anomalies()
        alerts = result.get('alerts', pd.DataFrame())
        
        if alerts.empty:
            return pd.DataFrame(), {"error": "No anomalies detected", "elapsed": 0}
        
        # 2. 更新历史记录
        updated_codes = []
        for _, row in alerts.iterrows():
            try:
                self.history_store.update_anomaly_record(row.to_dict())
                updated_codes.append(row['代码'])
            except Exception as e:
                print(f"Error updating record for {row.get('代码')}: {str(e)}")
        
        # 3. 获取更新后的记录
        min_anomaly_count = 1  # 可以调整这个值来过滤掉异常次数过少的记录
        records = self.history_store.get_anomaly_records(min_count=min_anomaly_count)
        
        # 4. 转换为DataFrame并添加状态描述
        if not records:
            return pd.DataFrame(), {"message": "No anomaly records found", "elapsed": time.time() - start_time}
        
        df = pd.DataFrame(records)
        df['状态描述'] = df['current_state'].map(self.state_descriptions)
        
        # 5. 计算一些有用的指标
        if 'first_detected' in df.columns:
            df['first_detected'] = pd.to_datetime(df['first_detected'])
            df['days_since_first'] = (datetime.now() - df['first_detected']).dt.days
        
        # 6. 清理旧记录（每天执行一次）
        if datetime.now().hour == 0:  # 每天凌晨执行一次清理
            self.history_store.cleanup_old_records(days=90)
        
        # 7. 准备返回结果
        stats = {
            "total": len(df),
            "by_state": df['current_state'].value_counts().to_dict(),
            "elapsed": round(time.time() - start_time, 2),
            "updated": len(updated_codes)
        }
        
        return df, stats
    
    def get_anomaly_history(self, code: str, days: int = 30) -> Dict:
        """获取单只股票的异常历史"""
        history = self.history_store.get_stock_history(code, days)
        
        # 获取当前记录
        conn = sqlite3.connect(self.history_store.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM anomaly_records WHERE code = ?", (code,))
        row = cursor.fetchone()
        
        if row:
            columns = [description[0] for description in cursor.description]
            record = dict(zip(columns, row))
            if record.get('history'):
                try:
                    record['history'] = json.loads(record['history'])
                except:
                    record['history'] = []
        else:
            record = None
        
        conn.close()
        
        return {
            'code': code,
            'current': record,
            'history': history,
            'state_descriptions': self.state_descriptions
        }
    
    def get_state_stats(self) -> Dict:
        """获取状态统计"""
        stats = self.history_store.get_state_statistics()
        return {
            'stats': stats,
            'total': sum(stats.values()),
            'state_descriptions': self.state_descriptions
        }

# 单例模式
anomaly_detector = EnhancedAnomalyDetector()

def detect_anomalies() -> Tuple[pd.DataFrame, Dict]:
    """检测异常（兼容旧接口）"""
    return anomaly_detector.detect_and_update()
