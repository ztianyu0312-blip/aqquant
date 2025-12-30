"""
灵活异常检测器
支持多组不同的过滤条件，同时展示多组数据
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any
from datetime import datetime
import time

from aqquant.market.data_utils import get_spot_cached
from aqquant.config.anomaly_filters import get_all_configs, get_filter_config
from .anomaly_history import AnomalyHistoryStore

class FlexibleAnomalyDetector:
    def __init__(self):
        self.history_store = AnomalyHistoryStore()
        self.state_descriptions = {
            'A1': '试探阶段 - 首次发现异常',
            'A2': '吸筹阶段 - 异常复现',
            'A3': '结构完成 - 低点抬高',
            'AB': '启动前夜 - 放量异动',
            'B': '启动阶段 - 放量上涨'
        }
    
    def apply_filters(self, df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
        """应用过滤器"""
        result = df.copy()
        
        # 价格过滤
        if 'min_price' in filters:
            result = result[result['最新价'] >= filters['min_price']]
        
        # ST股过滤
        if 'max_st_percent' in filters and filters['max_st_percent'] == 0:
            result = result[~result['名称'].str.contains('ST', na=False)]
        
        # 涨跌幅过滤
        if 'min_change_pct' in filters and 'max_change_pct' in filters:
            result = result[
                (result['涨跌幅'] >= filters['min_change_pct']) & 
                (result['涨跌幅'] <= filters['max_change_pct'])
            ]
        
        # 振幅过滤
        if 'max_amplitude' in filters:
            result = result[result['振幅'] <= filters['max_amplitude']]
        
        # 排除涨停/跌停
        if 'exclude_limit_up' in filters and filters['exclude_limit_up']:
            result = result[result['涨跌幅'] < 9.8]
        
        if 'exclude_limit_down' in filters and filters['exclude_limit_down']:
            result = result[result['涨跌幅'] > -9.8]
        
        # 换手率过滤
        if 'min_turnover' in filters:
            result = result[result['换手率'] >= filters['min_turnover']]
        
        if 'max_turnover' in filters:
            result = result[result['换手率'] <= filters['max_turnover']]
        
        # 量比过滤（如果没有“量比”列，则视为 1.0）
        if '量比' not in result.columns:
            result['量比'] = 1.0

        if 'min_volume_ratio' in filters:
            result = result[result['量比'] >= filters['min_volume_ratio']]
        
        if 'max_volume_ratio' in filters:
            result = result[result['量比'] <= filters['max_volume_ratio']]
        
        # 成交额过滤
        if 'min_trade_amount' in filters:
            result = result[result['成交额'] >= filters['min_trade_amount']]
        
        # 行业过滤
        if 'sectors' in filters and filters['sectors']:
            result = result[result['行业'].isin(filters['sectors'])]
        
        if 'exclude_sectors' in filters and filters['exclude_sectors']:
            result = result[~result['行业'].isin(filters['exclude_sectors'])]
        
        # 限制结果数量
        if 'limit' in filters:
            result = result.head(filters['limit'])
        
        return result
    
    def calculate_anomaly_score(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算异常分数"""
        if df.empty:
            return df
        
        result = df.copy()
        
        # 基础分数
        result['基础分'] = 0
        
        # 资金效率分
        result['资金效率'] = abs(result['涨跌幅']) / (result['主力净流入'].abs() + 1e8)
        result['资金效率排名'] = result['资金效率'].rank(method='min', ascending=True)
        total_stocks = len(result)
        result['资金效率分'] = result['资金效率排名'].apply(
            lambda r: 15 if r <= total_stocks * 0.15 else (10 if r <= total_stocks * 0.30 else 0)
        )
        
        # 振幅分
        percentile_30 = result['振幅'].quantile(0.30)
        median_amplitude = result['振幅'].median()
        result['振幅分'] = result['振幅'].apply(
            lambda a: 10 if a < percentile_30 else (5 if a < median_amplitude else 0)
        )
        
        # 均线偏离分
        result['均价'] = (result['最高'] + result['最低'] + result['最新价']) / 3
        result['VWAP偏离'] = abs(result['最新价'] - result['均价']) / result['均价'] * 100
        result['VWAP分'] = result['VWAP偏离'].apply(
            lambda d: 15 if d < 0.15 else (10 if d < 0.30 else 0)
        )
        
        # 尾盘分
        result['尾盘分'] = 5
        
        # 板块修正分
        sector_avg = result.groupby('行业')['涨跌幅'].mean().to_dict()
        market_avg = result['涨跌幅'].mean()
        result['板块修正分'] = result.apply(
            lambda r: 5 if sector_avg.get(r['行业'], 0) < market_avg else 0, axis=1
        )
        
        # 计算总分
        result['异常总分'] = (
            result['资金效率分'] + 
            result['振幅分'] + 
            result['VWAP分'] + 
            result['尾盘分'] + 
            result['板块修正分']
        )
        
        # 异常等级
        result['异常等级'] = result['异常总分'].apply(
            lambda s: 'high' if s >= 70 else ('medium' if s >= 55 else ('low' if s >= 45 else 'ignore'))
        )
        
        # 生成特征标签
        def gen_tags(r):
            tags = []
            if r['资金效率分'] >= 10: tags.append('资金异动')
            if r['振幅分'] >= 5: tags.append('横盘控盘')
            if r['VWAP分'] >= 10: tags.append('精准收盘')
            if r['板块修正分'] > 0: tags.append('板块冷门')
            return '、'.join(tags) if tags else '观察'
        
        result['特征标签'] = result.apply(gen_tags, axis=1)
        
        return result
    
    def detect_with_multiple_filters(self) -> Dict[str, Any]:
        """使用多组过滤器检测异常"""
        start_time = time.time()
        
        # 获取市场快照
        spot = get_spot_cached(ttl_sec=600)
        
        if spot.empty:
            return {"error": "Market snapshot not available.", "elapsed": 0}
        
        # 确保必要列存在
        required_cols = ['代码', '名称', '最新价', '涨跌幅', '成交额', '主力净流入', '换手率', '最高', '最低', '昨收']
        for col in required_cols:
            if col not in spot.columns:
                spot[col] = 0
        
        # 计算振幅
        spot['振幅'] = ((spot['最高'] - spot['最低']) / spot['昨收'] * 100).fillna(0)
        
        # 获取所有过滤器配置
        configs = get_all_configs()
        
        results = {}
        for config in configs:
            name = config['name']
            desc = config['desc']
            filters = config['filters']
            
            # 应用过滤器
            filtered_df = self.apply_filters(spot, filters)
            
            # 计算异常分数
            scored_df = self.calculate_anomaly_score(filtered_df)
            
            # 只保留分数 >= 45 的记录
            final_df = scored_df[scored_df['异常总分'] >= 45].sort_values('异常总分', ascending=False)
            
            # 选择要返回的列
            output_cols = [
                '代码', '名称', '行业', '最新价', '涨跌幅', '换手率',
                '异常总分', '异常等级', '特征标签',
                '资金效率分', '振幅分', 'VWAP分', '尾盘分', '板块修正分',
                '主力净流入', '成交额', '振幅'
            ]
            
            final_df = final_df[[col for col in output_cols if col in final_df.columns]]
            
            results[name] = {
                'desc': desc,
                'count': len(final_df),
                'filters': filters,
                'data': final_df.to_dict('records') if not final_df.empty else []
            }
        
        elapsed = time.time() - start_time
        
        return {
            'results': results,
            'total_configs': len(configs),
            'timestamp': datetime.now().isoformat(),
            'elapsed': round(elapsed, 2)
        }

# 创建全局实例
flexible_detector = FlexibleAnomalyDetector()
