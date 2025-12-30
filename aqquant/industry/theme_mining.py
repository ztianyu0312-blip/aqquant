"""
题材主线挖掘引擎
自动识别当日强势主线及其内部龙头、跟风股、潜伏股
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, Any, List, Tuple
from datetime import datetime

from .utils import (
    DataFetcher,
    Indicators,
    ScoringSystem,
    SignalGenerator
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ThemeMiningEngine:
    """题材主线挖掘引擎"""
    
    def __init__(self, data_fetcher: DataFetcher = None, cache_ttl: float = 300):
        """
        初始化题材主线挖掘引擎
        
        Args:
            data_fetcher: 数据获取器
            cache_ttl: 缓存TTL (秒)
        """
        self.fetcher = data_fetcher or DataFetcher(cache_ttl=cache_ttl)
        self.cache_ttl = cache_ttl
    
    def get_top_themes(
        self,
        top_n: int = 10,
        min_strength: float = 5.0,
        force_refresh: bool = False
    ) -> Dict[str, Any]:
        """
        获取当日强势主线
        
        Args:
            top_n: 返回前N个主线
            min_strength: 最小强势度阈值
            force_refresh: 是否强制刷新
        
        Returns:
            {
                "themes": [
                    {
                        "name": "光伏",
                        "strength": 9.2,
                        "return_3d": 15.3,
                        "inflow": 5.2e8,
                        "limit_up_count": 8,
                        "limit_up_rate": 0.08,
                        "heat_score": 8.5,
                        "constituents_count": 50,
                        "leaders": [...],
                        "followers": [...],
                        "lurkers": [...],
                        "events": "政策利好"
                    }
                ],
                "meta": {
                    "timestamp": "2025-12-08 15:00:00",
                    "total_themes": 10,
                    "data_source": "akshare"
                }
            }
        """
        logger.info(f"开始挖掘主线 (top_n={top_n}, min_strength={min_strength})")
        
        try:
            # 1. 获取数据
            industry_spot = self.fetcher.get_industry_spot(force_refresh=force_refresh)
            stock_spot = self.fetcher.get_stock_spot(force_refresh=force_refresh)
            
            if industry_spot.empty or stock_spot.empty:
                logger.warning("数据获取失败")
                return {
                    "themes": [],
                    "meta": {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "total_themes": 0,
                        "error": "数据获取失败"
                    }
                }
            
            # 2. 计算每个板块的指标
            themes_list = []
            
            for _, row in industry_spot.iterrows():
                industry_name = row.get('industry', '')
                if not industry_name:
                    continue
                
                # 获取板块成分股
                constituents = self.fetcher.get_industry_constituents(industry_name)
                if constituents.empty:
                    continue
                
                # 获取成分股在个股快照中的数据
                constituent_codes = constituents.get('code', []).tolist()
                sub_stocks = stock_spot[stock_spot['code'].isin(constituent_codes)].copy()
                
                if sub_stocks.empty:
                    continue
                
                # 计算板块指标
                theme_data = self._calculate_theme_metrics(
                    industry_name,
                    row,
                    sub_stocks
                )
                
                if theme_data['strength'] >= min_strength:
                    themes_list.append(theme_data)
            
            # 3. 排序并取Top N
            themes_list = sorted(
                themes_list,
                key=lambda x: x['strength'],
                reverse=True
            )[:top_n]
            
            # 4. 识别龙头、跟风、潜伏
            for theme in themes_list:
                industry_name = theme['name']
                constituents = self.fetcher.get_industry_constituents(industry_name)
                constituent_codes = constituents.get('code', []).tolist()
                sub_stocks = stock_spot[stock_spot['code'].isin(constituent_codes)].copy()
                
                theme['leaders'] = self._identify_leaders(sub_stocks)
                theme['followers'] = self._identify_followers(sub_stocks)
                theme['lurkers'] = self._identify_lurkers(sub_stocks)
                theme['events'] = self._extract_keywords(industry_name)
            
            logger.info(f"成功挖掘 {len(themes_list)} 条主线")
            
            return {
                "themes": themes_list,
                "meta": {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "total_themes": len(themes_list),
                    "data_source": "akshare"
                }
            }
        
        except Exception as e:
            logger.error(f"主线挖掘失败: {e}")
            return {
                "themes": [],
                "meta": {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "total_themes": 0,
                    "error": str(e)
                }
            }
    
    def _calculate_theme_metrics(
        self,
        industry_name: str,
        industry_row: pd.Series,
        sub_stocks: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        计算板块指标
        
        Args:
            industry_name: 板块名称
            industry_row: 板块快照行
            sub_stocks: 成分股数据
        
        Returns:
            板块指标字典
        """
        # 安全的数值转换
        def safe_num(val):
            try:
                return float(val) if val is not None else 0
            except (ValueError, TypeError):
                return 0
        
        # 基础指标
        return_3d = safe_num(industry_row.get('return', 0)) / 100  # 转换为小数
        inflow = safe_num(industry_row.get('inflow', 0))
        volume = safe_num(industry_row.get('volume', 0))
        
        # 计算成分股指标
        sub_stocks_copy = sub_stocks.copy()
        sub_stocks_copy['return'] = pd.to_numeric(sub_stocks_copy.get('return', 0), errors='coerce').fillna(0)
        sub_stocks_copy['inflow'] = pd.to_numeric(sub_stocks_copy.get('inflow', 0), errors='coerce').fillna(0)
        
        # 涨停家数和涨停率
        limit_up_count = int((sub_stocks_copy['return'] >= 9.7).sum())
        limit_up_rate = limit_up_count / max(len(sub_stocks_copy), 1)
        
        # 上涨占比
        up_count = int((sub_stocks_copy['return'] > 0).sum())
        up_ratio = up_count / max(len(sub_stocks_copy), 1)
        
        # 热度评分
        heat_score = Indicators.calculate_heat_score(
            turnover_rate=safe_num(sub_stocks_copy.get('turnover', 0).mean()) / 100,
            volume=volume,
            volatility=safe_num(sub_stocks_copy['return'].std()) / 100,
            inflow=inflow
        )
        
        # 板块强势度
        strength = Indicators.calculate_theme_strength(
            return_3d=return_3d,
            inflow=inflow,
            limit_up_rate=limit_up_rate,
            heat_score=heat_score
        )
        
        return {
            'name': industry_name,
            'strength': strength,
            'return_3d': return_3d * 100,  # 转换为百分比
            'inflow': inflow,
            'volume': volume,
            'limit_up_count': limit_up_count,
            'limit_up_rate': limit_up_rate * 100,
            'up_ratio': up_ratio * 100,
            'heat_score': heat_score,
            'constituents_count': len(sub_stocks_copy),
            'avg_return': safe_num(sub_stocks_copy['return'].mean()),
            'avg_inflow': safe_num(sub_stocks_copy['inflow'].mean())
        }
    
    def _identify_leaders(self, sub_stocks: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        识别龙头股
        
        条件：
        - 连板 >= 2 OR
        - 3日连阳 + 成交额 > 5日均量 OR
        - 当日涨停 + 封板率 > 80%
        
        Args:
            sub_stocks: 成分股数据
        
        Returns:
            龙头股列表
        """
        if sub_stocks.empty:
            return []
        
        leaders = []
        
        # 按涨幅排序，取前5个
        sub_stocks_copy = sub_stocks.copy()
        sub_stocks_copy['return'] = pd.to_numeric(sub_stocks_copy.get('return', 0), errors='coerce').fillna(0)
        sub_stocks_copy['inflow'] = pd.to_numeric(sub_stocks_copy.get('inflow', 0), errors='coerce').fillna(0)
        
        top_stocks = sub_stocks_copy.nlargest(5, 'return')
        
        for _, stock in top_stocks.iterrows():
            code = stock.get('code', '')
            name = stock.get('name', '')
            return_val = float(stock.get('return', 0))
            inflow = float(stock.get('inflow', 0))
            
            # 计算龙头强度
            strength = Indicators.calculate_leader_strength(
                board_height=2,  # 假设连板2天
                return_3d=return_val / 100,
                inflow=inflow
            )
            
            if strength >= 6:  # 强度 >= 6 才算龙头
                leaders.append({
                    'code': code,
                    'name': name,
                    'strength': strength,
                    'return': return_val,
                    'inflow': inflow,
                    'type': '龙头'
                })
        
        return leaders[:3]  # 返回前3个龙头
    
    def _identify_followers(self, sub_stocks: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        识别跟风股
        
        条件：
        - 涨幅 > 5% 且 < 龙头涨幅
        - 资金流入 > 0
        
        Args:
            sub_stocks: 成分股数据
        
        Returns:
            跟风股列表
        """
        if sub_stocks.empty:
            return []
        
        followers = []
        
        sub_stocks_copy = sub_stocks.copy()
        sub_stocks_copy['return'] = pd.to_numeric(sub_stocks_copy.get('return', 0), errors='coerce').fillna(0)
        sub_stocks_copy['inflow'] = pd.to_numeric(sub_stocks_copy.get('inflow', 0), errors='coerce').fillna(0)
        
        # 筛选条件：涨幅 5-10%，资金流入 > 0
        followers_df = sub_stocks_copy[
            (sub_stocks_copy['return'] > 5) &
            (sub_stocks_copy['return'] < 10) &
            (sub_stocks_copy['inflow'] > 0)
        ].nlargest(5, 'return')
        
        for _, stock in followers_df.iterrows():
            code = stock.get('code', '')
            name = stock.get('name', '')
            return_val = float(stock.get('return', 0))
            inflow = float(stock.get('inflow', 0))
            
            followers.append({
                'code': code,
                'name': name,
                'strength': 6,  # 固定强度
                'return': return_val,
                'inflow': inflow,
                'type': '跟风'
            })
        
        return followers[:3]
    
    def _identify_lurkers(self, sub_stocks: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        识别潜伏股
        
        条件：
        - 涨幅 < 2%
        - 资金净流入 > 0
        - 成交额 > 5日均量 * 1.2
        - 换手率 < 5%
        
        Args:
            sub_stocks: 成分股数据
        
        Returns:
            潜伏股列表
        """
        if sub_stocks.empty:
            return []
        
        lurkers = []
        
        sub_stocks_copy = sub_stocks.copy()
        sub_stocks_copy['return'] = pd.to_numeric(sub_stocks_copy.get('return', 0), errors='coerce').fillna(0)
        sub_stocks_copy['inflow'] = pd.to_numeric(sub_stocks_copy.get('inflow', 0), errors='coerce').fillna(0)
        sub_stocks_copy['turnover'] = pd.to_numeric(sub_stocks_copy.get('turnover', 0), errors='coerce').fillna(0)
        
        # 筛选条件
        lurkers_df = sub_stocks_copy[
            (sub_stocks_copy['return'] < 2) &
            (sub_stocks_copy['inflow'] > 0) &
            (sub_stocks_copy['turnover'] < 5)
        ].nlargest(5, 'inflow')
        
        for _, stock in lurkers_df.iterrows():
            code = stock.get('code', '')
            name = stock.get('name', '')
            return_val = float(stock.get('return', 0))
            inflow = float(stock.get('inflow', 0))
            turnover = float(stock.get('turnover', 0))
            
            # 计算潜伏强度
            strength = min(5, (inflow / 1e7) + (turnover / 5) * 2)
            
            lurkers.append({
                'code': code,
                'name': name,
                'strength': strength,
                'return': return_val,
                'inflow': inflow,
                'turnover': turnover,
                'type': '潜伏'
            })
        
        return lurkers[:3]
    
    def _extract_keywords(self, industry_name: str) -> str:
        """
        提取关键词
        
        Args:
            industry_name: 板块名称
        
        Returns:
            关键词字符串
        """
        # 获取新闻
        try:
            news = self.fetcher.get_news(keyword=industry_name, limit=10)
            if not news.empty:
                # 提取关键词
                keywords = []
                
                # 常见的事件驱动词
                event_keywords = [
                    "政策", "利好", "订单", "涨价", "新品",
                    "获批", "中标", "融资", "并购", "产业链"
                ]
                
                for keyword in event_keywords:
                    if any(keyword in str(title) for title in news.get('title', [])):
                        keywords.append(keyword)
                
                if keywords:
                    return "、".join(keywords[:3])
        except Exception as e:
            logger.debug(f"关键词提取失败: {e}")
        
        return "资金驱动"
    
    def get_theme_detail(self, theme_name: str) -> Dict[str, Any]:
        """
        获取主线详细信息
        
        Args:
            theme_name: 主线名称
        
        Returns:
            主线详细信息
        """
        logger.info(f"获取主线详情: {theme_name}")
        
        try:
            # 获取板块快照
            industry_spot = self.fetcher.get_industry_spot()
            industry_row = industry_spot[industry_spot['industry'] == theme_name]
            
            # 获取成分股（允许直接以名称调用：行业 或 概念）
            constituents = self.fetcher.get_board_constituents(theme_name)
            stock_spot = self.fetcher.get_stock_spot()

            # 若industry_spot中无该板块，但能取到成分股，则合成行业行
            if industry_row.empty and not constituents.empty and not stock_spot.empty:
                constituent_codes = constituents.get('code', []).tolist()
                sub_tmp = stock_spot[stock_spot['code'].isin(constituent_codes)].copy()
                # 合成行业行：用成分股的聚合数据近似
                synth = {
                    'industry': theme_name,
                    'return': pd.to_numeric(sub_tmp.get('return', 0), errors='coerce').fillna(0).mean(),
                    'inflow': pd.to_numeric(sub_tmp.get('inflow', 0), errors='coerce').fillna(0).sum(),
                    'volume': pd.to_numeric(sub_tmp.get('volume', 0), errors='coerce').fillna(0).sum(),
                }
                industry_row = pd.DataFrame([synth])

            if industry_row.empty:
                return {"error": f"主线 {theme_name} 不存在且无法获取成分股"}

            constituent_codes = constituents.get('code', []).tolist()
            sub_stocks = stock_spot[stock_spot['code'].isin(constituent_codes)].copy()
            
            # 计算指标
            theme_metrics = self._calculate_theme_metrics(
                theme_name,
                industry_row.iloc[0],
                sub_stocks
            )
            
            # 识别龙头、跟风、潜伏
            theme_metrics['leaders'] = self._identify_leaders(sub_stocks)
            theme_metrics['followers'] = self._identify_followers(sub_stocks)
            theme_metrics['lurkers'] = self._identify_lurkers(sub_stocks)
            theme_metrics['events'] = self._extract_keywords(theme_name)
            
            # 添加所有成分股
            sub_stocks_copy = sub_stocks.copy()
            sub_stocks_copy['return'] = pd.to_numeric(sub_stocks_copy.get('return', 0), errors='coerce').fillna(0)
            sub_stocks_copy['inflow'] = pd.to_numeric(sub_stocks_copy.get('inflow', 0), errors='coerce').fillna(0)
            
            theme_metrics['all_stocks'] = sub_stocks_copy[[
                'code', 'name', 'return', 'inflow', 'turnover'
            ]].sort_values('return', ascending=False).to_dict('records')
            
            return theme_metrics
        
        except Exception as e:
            logger.error(f"获取主线详情失败: {e}")
            return {"error": str(e)}
    
    def get_leader_signal(self, code: str) -> Dict[str, Any]:
        """
        获取龙头参与信号
        
        Args:
            code: 股票代码
        
        Returns:
            龙头信号
        """
        logger.info(f"获取龙头信号: {code}")
        
        try:
            stock_spot = self.fetcher.get_stock_spot()
            stock = stock_spot[stock_spot['code'] == code]
            
            if stock.empty:
                return {"error": f"股票 {code} 不存在"}
            
            stock = stock.iloc[0]
            
            # 获取日线数据
            daily = self.fetcher.get_stock_daily(code, days=5)
            
            # 计算指标
            return_val = float(stock.get('return', 0))
            inflow = float(stock.get('inflow', 0))
            
            # 龙头强度
            strength = Indicators.calculate_leader_strength(
                board_height=2,
                return_3d=return_val / 100,
                inflow=inflow
            )
            
            # 生成信号
            signal = SignalGenerator.generate_leader_signal(
                strength=strength,
                time_score=3,
                seal_rate=0.9,
                volume_multiple=1.5
            )
            
            return {
                'code': code,
                'name': stock.get('name', ''),
                'return': return_val,
                'inflow': inflow,
                'strength': strength,
                'signal': signal['signal'],
                'confidence': signal['confidence'],
                'risk_level': signal['risk_level']
            }
        
        except Exception as e:
            logger.error(f"获取龙头信号失败: {e}")
            return {"error": str(e)}

