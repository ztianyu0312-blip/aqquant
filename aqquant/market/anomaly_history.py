"""
异常行为历史记录系统
实现"异常是一个过程"的理念
"""
import pandas as pd
import numpy as np
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import os

class AnomalyHistoryStore:
    def __init__(self, db_path: str = "anomaly_history.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建异常记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS anomaly_records (
                code TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                first_detected DATE NOT NULL,
                last_updated TIMESTAMP NOT NULL,
                anomaly_count INTEGER DEFAULT 0,
                current_state TEXT DEFAULT 'A1',
                score REAL DEFAULT 0,
                tags TEXT DEFAULT '',
                history JSON DEFAULT '[]',
                price REAL DEFAULT 0,
                pct_change REAL DEFAULT 0,
                volume REAL DEFAULT 0,
                industry TEXT DEFAULT ''
            )
        ''')
        
        # 创建每日快照表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL,
                date DATE NOT NULL,
                price REAL,
                pct_change REAL,
                volume REAL,
                score REAL,
                state TEXT,
                tags TEXT,
                UNIQUE(code, date)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def update_anomaly_record(self, stock_data: Dict[str, Any]) -> bool:
        """更新异常记录"""
        code = stock_data['代码']
        name = stock_data['名称']
        score = stock_data.get('异常总分', 0)
        tags = stock_data.get('特征标签', '')
        price = stock_data.get('最新价', 0)
        pct_change = stock_data.get('涨跌幅', 0)
        volume = stock_data.get('成交额', 0)
        industry = stock_data.get('行业', '')
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 检查记录是否存在
        cursor.execute("SELECT code, anomaly_count, current_state, history FROM anomaly_records WHERE code = ?", (code,))
        existing = cursor.fetchone()
        
        now = datetime.now()
        
        if existing:
            # 更新现有记录
            anomaly_count = existing[1] + 1
            history = json.loads(existing[3]) if existing[3] else []
            
            # 添加历史记录
            history.append({
                'date': now.isoformat(),
                'score': score,
                'tags': tags,
                'price': price,
                'pct_change': pct_change,
                'anomaly_count': anomaly_count
            })
            
            # 计算新状态
            new_state = self._calculate_state(anomaly_count, score, price, pct_change, history)
            
            cursor.execute('''
                UPDATE anomaly_records 
                SET last_updated = ?, anomaly_count = ?, current_state = ?, score = ?, 
                    tags = ?, price = ?, pct_change = ?, volume = ?, industry = ?, history = ?
                WHERE code = ?
            ''', (now, anomaly_count, new_state, score, tags, price, pct_change, volume, industry, 
                  json.dumps(history, ensure_ascii=False), code))
        else:
            # 创建新记录
            first_detected = now.date()
            new_state = 'A1'
            history = [{
                'date': now.isoformat(),
                'score': score,
                'tags': tags,
                'price': price,
                'pct_change': pct_change,
                'anomaly_count': 1
            }]
            
            cursor.execute('''
                INSERT INTO anomaly_records 
                (code, name, first_detected, last_updated, anomaly_count, current_state, 
                 score, tags, history, price, pct_change, volume, industry)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (code, name, first_detected, now, 1, new_state, score, tags, 
                  json.dumps(history, ensure_ascii=False), price, pct_change, volume, industry))
        
        # 保存每日快照
        cursor.execute('''
            INSERT OR REPLACE INTO daily_snapshots 
            (code, date, price, pct_change, volume, score, state, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (code, now.date(), price, pct_change, volume, score, 
              stock_data.get('current_state', 'A1'), tags))
        
        conn.commit()
        conn.close()
        return True
    
    def _calculate_state(self, anomaly_count: int, score: float, price: float, 
                        pct_change: float, history: List[Dict]) -> str:
        """计算当前状态"""
        if anomaly_count < 2:
            return 'A1'  # 首次异常
        
        if anomaly_count < 4:
            return 'A2'  # 异常复现
        
        # 分析历史趋势
        if len(history) >= 3:
            recent_scores = [h['score'] for h in history[-3:]]
            recent_changes = [h['pct_change'] for h in history[-3:]]
            
            # 检查是否结构完成（价格不再创新低）
            prices = [h['price'] for h in history[-5:]]
            if len(prices) >= 3:
                min_price = min(prices)
                if price > min_price * 0.98:  # 价格未创新低
                    if anomaly_count >= 4:
                        return 'A3'  # 结构完成
            
            # 检查是否进入启动前夜
            if pct_change > 2 and anomaly_count >= 3:
                return 'AB'  # 启动前夜
        
        return 'A2'
    
    def get_anomaly_records(self, min_count: int = 1, state: Optional[str] = None) -> List[Dict]:
        """获取异常记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "SELECT * FROM anomaly_records WHERE anomaly_count >= ?"
        params = [min_count]
        
        if state:
            query += " AND current_state = ?"
            params.append(state)
        
        query += " ORDER BY anomaly_count DESC, score DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        columns = [description[0] for description in cursor.description]
        records = []
        
        for row in rows:
            record = dict(zip(columns, row))
            if record['history']:
                try:
                    record['history'] = json.loads(record['history'])
                except:
                    record['history'] = []
            records.append(record)
        
        conn.close()
        return records
    
    def get_stock_history(self, code: str, days: int = 30) -> List[Dict]:
        """获取单只股票的历史记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        since_date = (datetime.now() - timedelta(days=days)).date()
        
        cursor.execute('''
            SELECT * FROM daily_snapshots 
            WHERE code = ? AND date >= ?
            ORDER BY date DESC
        ''', (code, since_date))
        
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        history = [dict(zip(columns, row)) for row in rows]
        
        conn.close()
        return history
    
    def get_state_statistics(self) -> Dict[str, int]:
        """获取状态统计"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT current_state, COUNT(*) as count 
            FROM anomaly_records 
            GROUP BY current_state
        ''')
        
        stats = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        return stats
    
    def cleanup_old_records(self, days: int = 90):
        """清理旧记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days)).date()
        
        cursor.execute("DELETE FROM daily_snapshots WHERE date < ?", (cutoff_date,))
        deleted_snapshots = cursor.rowcount
        
        cursor.execute("DELETE FROM anomaly_records WHERE last_updated < ?", (cutoff_date,))
        deleted_records = cursor.rowcount
        
        conn.commit()
        conn.close()
        
        return deleted_snapshots, deleted_records






