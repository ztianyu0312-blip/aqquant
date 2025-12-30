"""
题材分析模块
功能：题材-股票关联、热度计算、龙头识别、趋势分析
"""
from __future__ import annotations
from typing import List, Dict, Any, Tuple, Optional, Set
from datetime import datetime, timedelta
import pandas as pd
import logging
from collections import defaultdict

from aqquant.news.models import (
    NewsItem, ThemeInfo, ThemeStockRelation, ThemeAnalysisResult, StockThemeProfile
)
from aqquant.news.nlp_processor import ThemeKeywordExtractor
from aqquant.utils.net import get_spot_cached

logger = logging.getLogger(__name__)


class ThemeStockMapper:
    """题材-股票映射器"""

    def __init__(self):
        self.theme_stock_map: Dict[str, Set[str]] = defaultdict(set)  # theme -> stocks
        self.stock_theme_map: Dict[str, Set[str]] = defaultdict(set)  # stock -> themes
        self.relation_map: Dict[str, ThemeStockRelation] = {}  # relation_id -> relation

    def add_relation(
        self,
        theme_id: str,
        stock_code: str,
        stock_name: str = "",
        strength: float = 0.5,
        is_leader: bool = False,
        reason: str = "",
    ) -> ThemeStockRelation:
        """添加题材-股票关联"""
        relation_id = f"{theme_id}_{stock_code}"

        relation = ThemeStockRelation(
            relation_id=relation_id,
            theme_id=theme_id,
            stock_code=stock_code,
            stock_name=stock_name,
            relation_strength=strength,
            is_leader=is_leader,
            leader_reason=reason,
        )

        self.theme_stock_map[theme_id].add(stock_code)
        self.stock_theme_map[stock_code].add(theme_id)
        self.relation_map[relation_id] = relation

        return relation

    def update_relation_strength(
        self, theme_id: str, stock_code: str, strength: float
    ) -> None:
        """更新关联强度"""
        relation_id = f"{theme_id}_{stock_code}"
        if relation_id in self.relation_map:
            self.relation_map[relation_id].relation_strength = strength
            self.relation_map[relation_id].updated_at = datetime.now()

    def get_theme_stocks(self, theme_id: str) -> List[str]:
        """获取题材相关的所有股票"""
        return list(self.theme_stock_map.get(theme_id, set()))

    def get_stock_themes(self, stock_code: str) -> List[str]:
        """获取股票相关的所有题材"""
        return list(self.stock_theme_map.get(stock_code, set()))

    def get_relation(self, theme_id: str, stock_code: str) -> Optional[ThemeStockRelation]:
        """获取特定的关联关系"""
        relation_id = f"{theme_id}_{stock_code}"
        return self.relation_map.get(relation_id)


class ThemeHeatCalculator:
    """题材热度计算器"""

    @staticmethod
    def calculate_theme_heat(
        news_count: int = 0,
        news_sentiment: float = 0.0,
        stock_pct_change: float = 0.0,
        stock_inflow: float = 0.0,
        stock_count: int = 1,
        limit_up_count: int = 0,
    ) -> float:
        """
        计算题材热度
        
        热度 = 新闻热度(30%) + 股票表现(40%) + 资金流向(20%) + 涨停强度(10%)
        
        Args:
            news_count: 相关新闻数量
            news_sentiment: 新闻情感平均值 (-1 到 +1)
            stock_pct_change: 相关股票平均涨幅 (%)
            stock_inflow: 相关股票净流入总额 (元)
            stock_count: 相关股票数量
            limit_up_count: 涨停股票数量
        
        Returns:
            热度评分 (0-100)
        """
        # 1. 新闻热度分量 (0-1)
        # 假设10条新闻为饱和
        news_heat = min(1.0, news_count / 10)
        # 加入情感因素
        sentiment_factor = (news_sentiment + 1) / 2  # 转换为 0-1
        news_score = news_heat * 0.7 + sentiment_factor * 0.3

        # 2. 股票表现分量 (0-1)
        # 平均涨幅，假设 5% 为基准
        pct_score = max(0, min(1.0, (stock_pct_change + 5) / 10))

        # 3. 资金流向分量 (0-1)
        # 假设 1 亿元净流入为基准
        inflow_score = max(0, min(1.0, stock_inflow / 1e8 / 2))

        # 4. 涨停强度分量 (0-1)
        # 涨停率
        limit_up_rate = limit_up_count / max(stock_count, 1)
        limit_up_score = min(1.0, limit_up_rate * 5)

        # 综合热度
        heat_score = (
            news_score * 0.3 +
            pct_score * 0.4 +
            inflow_score * 0.2 +
            limit_up_score * 0.1
        )

        # 稳定性加权（股票数越多越稳定）
        stability_weight = min(1.0, stock_count / 20)
        final_heat = heat_score * stability_weight * 100

        return round(final_heat, 2)

    @staticmethod
    def calculate_trend(
        heat_7d: float,
        heat_30d: float,
        news_count_7d: int,
        news_count_30d: int,
    ) -> str:
        """
        计算题材趋势
        
        Args:
            heat_7d: 近7天热度
            heat_30d: 近30天热度
            news_count_7d: 近7天新闻数
            news_count_30d: 近30天新闻数
        
        Returns:
            趋势：rising|stable|falling
        """
        # 热度趋势
        heat_trend = heat_7d - heat_30d
        # 新闻趋势
        news_trend = news_count_7d - (news_count_30d - news_count_7d)

        if heat_trend > 5 or news_trend > 3:
            return "rising"
        elif heat_trend < -5 or news_trend < -3:
            return "falling"
        else:
            return "stable"


class ThemeLeaderIdentifier:
    """题材龙头识别器"""

    @staticmethod
    def identify_leaders(
        theme_id: str,
        stocks_data: pd.DataFrame,
        news_mentions: Dict[str, int],
        top_n: int = 3,
    ) -> List[Tuple[str, str, float]]:
        """
        识别题材龙头
        
        龙头标准：
        1. 涨幅最大（权重30%）
        2. 净流入最多（权重30%）
        3. 在新闻中提及频率最高（权重20%）
        4. 涨停率最高（权重20%）
        
        Args:
            theme_id: 题材ID
            stocks_data: 股票数据DataFrame（包含代码、名称、涨幅、净流入等）
            news_mentions: 股票在新闻中的提及次数
            top_n: 返回前N个龙头
        
        Returns:
            [(stock_code, stock_name, leader_score), ...]
        """
        if stocks_data.empty:
            return []

        df = stocks_data.copy()

        # 标准化各项指标
        def normalize(series):
            s = pd.to_numeric(series, errors='coerce').fillna(0)
            vmin, vmax = float(s.min()), float(s.max())
            if vmax - vmin < 1e-12:
                return pd.Series(0.0, index=s.index)
            return (s - vmin) / (vmax - vmin)

        # 1. 涨幅评分
        pct_score = normalize(df.get('涨跌幅', 0)) * 0.3

        # 2. 净流入评分
        inflow_score = normalize(df.get('主力净流入', 0)) * 0.3

        # 3. 新闻提及评分
        mention_scores = []
        for code in df.get('代码', []):
            mention_count = news_mentions.get(code, 0)
            mention_scores.append(mention_count)
        mention_series = pd.Series(mention_scores, index=df.index)
        mention_score = normalize(mention_series) * 0.2

        # 4. 涨停率评分
        limit_up_count = (pd.to_numeric(df.get('涨跌幅', 0), errors='coerce') >= 9.7).astype(int)
        limit_up_score = normalize(limit_up_count) * 0.2

        # 综合评分
        df['leader_score'] = pct_score + inflow_score + mention_score + limit_up_score

        # 排序并返回前N个
        leaders = df.nlargest(top_n, 'leader_score')
        result = [
            (row['代码'], row.get('名称', ''), row['leader_score'])
            for _, row in leaders.iterrows()
        ]

        return result


class ThemeAnalyzer:
    """题材分析器（综合）"""

    def __init__(self):
        self.mapper = ThemeStockMapper()
        self.heat_calculator = ThemeHeatCalculator()
        self.leader_identifier = ThemeLeaderIdentifier()
        self.themes: Dict[str, ThemeInfo] = {}

    def register_theme(
        self,
        theme_id: str,
        theme_name: str,
        category: str = "concept",
        description: str = "",
        keywords: List[str] = None,
    ) -> ThemeInfo:
        """注册题材"""
        theme = ThemeInfo(
            theme_id=theme_id,
            theme_name=theme_name,
            category=category,
            description=description,
            keywords=keywords or [],
        )
        self.themes[theme_id] = theme
        return theme

    def update_theme_from_news(
        self,
        theme_id: str,
        news_items: List[NewsItem],
    ) -> None:
        """根据新闻更新题材信息"""
        if theme_id not in self.themes:
            return

        theme = self.themes[theme_id]

        # 统计新闻
        theme.mention_count = len(news_items)
        theme.related_news_count = len(news_items)

        # 更新时间
        if news_items:
            times = [n.publish_time for n in news_items if n.publish_time]
            if times:
                theme.first_mention_date = min(times)
                theme.last_mention_date = max(times)

        # 收集相关股票
        all_stocks = set()
        for news in news_items:
            all_stocks.update(news.related_stocks)

        # 添加关联关系
        for stock_code in all_stocks:
            if not self.mapper.get_relation(theme_id, stock_code):
                self.mapper.add_relation(theme_id, stock_code)

        theme.updated_at = datetime.now()

    def analyze_theme(
        self,
        theme_id: str,
        days: int = 7,
    ) -> ThemeAnalysisResult:
        """
        分析题材
        
        Args:
            theme_id: 题材ID
            days: 分析时间范围（天数）
        
        Returns:
            分析结果
        """
        if theme_id not in self.themes:
            logger.warning(f"未知的题材: {theme_id}")
            return ThemeAnalysisResult(
                theme_id=theme_id,
                theme_name="未知",
                heat_score=0,
                trend="stable",
                sentiment=0,
                news_count_7d=0,
                news_count_30d=0,
            )

        theme = self.themes[theme_id]

        # 获取相关股票
        stock_codes = self.mapper.get_theme_stocks(theme_id)
        if not stock_codes:
            return ThemeAnalysisResult(
                theme_id=theme_id,
                theme_name=theme.theme_name,
                heat_score=0,
                trend="stable",
                sentiment=0,
                news_count_7d=0,
                news_count_30d=0,
            )

        # 获取股票数据
        spot = get_spot_cached(ttl_sec=0, force_refresh=True)
        if spot is None or spot.empty:
            logger.warning("无法获取股票数据")
            return ThemeAnalysisResult(
                theme_id=theme_id,
                theme_name=theme.theme_name,
                heat_score=0,
                trend="stable",
                sentiment=0,
                news_count_7d=0,
                news_count_30d=0,
            )

        # 筛选相关股票数据
        stocks_data = spot[spot['代码'].isin(stock_codes)].copy()
        if stocks_data.empty:
            return ThemeAnalysisResult(
                theme_id=theme_id,
                theme_name=theme.theme_name,
                heat_score=0,
                trend="stable",
                sentiment=0,
                news_count_7d=0,
                news_count_30d=0,
            )

        # 计算各项指标
        pct_change = pd.to_numeric(stocks_data.get('涨跌幅', 0), errors='coerce').mean()
        inflow = pd.to_numeric(stocks_data.get('主力净流入', 0), errors='coerce').sum()
        limit_up_count = (pd.to_numeric(stocks_data.get('涨跌幅', 0), errors='coerce') >= 9.7).sum()

        # 计算热度
        heat_score = self.heat_calculator.calculate_theme_heat(
            news_count=theme.mention_count,
            news_sentiment=0.0,  # 这里简化处理
            stock_pct_change=pct_change,
            stock_inflow=inflow,
            stock_count=len(stocks_data),
            limit_up_count=limit_up_count,
        )

        # 识别龙头
        news_mentions = {}  # 简化处理，实际应从新闻中统计
        leaders = self.leader_identifier.identify_leaders(
            theme_id,
            stocks_data,
            news_mentions,
            top_n=3,
        )

        # 构建结果
        related_stocks = [
            {
                'code': row['代码'],
                'name': row.get('名称', ''),
                'pct_change': float(row.get('涨跌幅', 0)),
                'inflow': float(row.get('主力净流入', 0)),
            }
            for _, row in stocks_data.iterrows()
        ]

        leaders_info = [
            {
                'code': code,
                'name': name,
                'score': score,
            }
            for code, name, score in leaders
        ]

        # 计算趋势（简化）
        trend = "rising" if heat_score > 50 else ("falling" if heat_score < 30 else "stable")

        result = ThemeAnalysisResult(
            theme_id=theme_id,
            theme_name=theme.theme_name,
            heat_score=heat_score,
            trend=trend,
            sentiment=0.0,  # 简化处理
            news_count_7d=theme.mention_count,
            news_count_30d=theme.mention_count,
            related_stocks=related_stocks,
            leaders=leaders_info,
            potential_movers=[],  # 可选实现
            catalysts=[],  # 可选实现
            risk_level="medium",  # 简化处理
        )

        return result

    def get_stock_theme_profile(self, stock_code: str) -> StockThemeProfile:
        """获取股票的题材档案"""
        themes = self.mapper.get_stock_themes(stock_code)

        # 获取股票数据
        spot = get_spot_cached(ttl_sec=0, force_refresh=False)
        stock_name = ""
        if spot is not None and not spot.empty:
            stock_row = spot[spot['代码'] == stock_code]
            if not stock_row.empty:
                stock_name = stock_row.iloc[0].get('名称', '')

        # 计算关联强度
        theme_strength = {}
        for theme_id in themes:
            relation = self.mapper.get_relation(theme_id, stock_code)
            if relation:
                theme_strength[theme_id] = relation.relation_strength

        # 识别龙头题材
        is_leader_of = [
            theme_id for theme_id in themes
            if self.mapper.get_relation(theme_id, stock_code).is_leader
        ]

        profile = StockThemeProfile(
            stock_code=stock_code,
            stock_name=stock_name,
            current_themes=themes,
            theme_strength=theme_strength,
            is_leader_of=is_leader_of,
        )

        return profile


# 全局题材分析器实例
_theme_analyzer = None


def get_theme_analyzer() -> ThemeAnalyzer:
    """获取全局题材分析器"""
    global _theme_analyzer
    if _theme_analyzer is None:
        _theme_analyzer = ThemeAnalyzer()
        # 初始化内置题材
        _init_builtin_themes(_theme_analyzer)
    return _theme_analyzer


def _init_builtin_themes(analyzer: ThemeAnalyzer) -> None:
    """初始化内置题材"""
    themes = [
        ('chip', '芯片', 'concept', '芯片设计、制造、设备等'),
        ('new_energy', '新能源', 'industry', '新能源汽车、光伏、风电等'),
        ('biotech', '生物医药', 'industry', '生物医药、疫苗、创新药等'),
        ('ai', '人工智能', 'concept', 'AI大模型、算力、深度学习等'),
        ('cloud', '云计算', 'concept', '云服务、SaaS、IaaS等'),
        ('security', '网络安全', 'concept', '网络安全、信息安全等'),
        ('finance', '金融科技', 'concept', '区块链、数字货币等'),
        ('industrial', '工业互联网', 'concept', '工业4.0、智能制造等'),
        ('metaverse', '元宇宙', 'concept', 'VR、AR、虚拟世界等'),
        ('green', '绿色能源', 'concept', '碳中和、环保、清洁能源等'),
    ]

    for theme_id, theme_name, category, description in themes:
        analyzer.register_theme(theme_id, theme_name, category, description)


