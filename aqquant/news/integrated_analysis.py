"""
新闻-题材-股票综合分析模块
集成所有功能，提供完整的分析流程
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import pandas as pd
import logging

from aqquant.news.collector import get_collector_manager
from aqquant.news.nlp_processor import get_news_processor
from aqquant.news.theme_analyzer import get_theme_analyzer
from aqquant.news.storage import get_news_storage
from aqquant.news.models import NewsItem, ThemeAnalysisResult
from aqquant.utils.net import get_spot_cached

logger = logging.getLogger(__name__)


class NewsThemeIntegrator:
    """新闻-题材-股票集成分析器"""

    def __init__(self):
        self.collector_manager = get_collector_manager()
        self.news_processor = get_news_processor()
        self.theme_analyzer = get_theme_analyzer()
        self.storage = get_news_storage()

    def update_news_and_themes(
        self,
        keywords: List[str] = None,
        days: int = 7,
        sources: List[str] = None,
    ) -> Dict[str, Any]:
        """
        更新新闻和题材数据
        
        Args:
            keywords: 关键词列表
            days: 获取最近N天的新闻
            sources: 数据源列表
        
        Returns:
            {
                "news_count": int,
                "themes_updated": int,
                "relations_created": int,
                "timestamp": datetime,
            }
        """
        logger.info("开始更新新闻和题材...")

        # 1. 采集新闻
        logger.info("采集新闻...")
        news_items = self.collector_manager.fetch_all_news(
            keywords=keywords,
            days=days,
            sources=sources,
        )
        logger.info(f"采集到 {len(news_items)} 条新闻")

        # 2. 处理新闻（NLP）
        logger.info("处理新闻...")
        self.news_processor.batch_process_news(news_items)

        # 3. 保存新闻
        logger.info("保存新闻...")
        self.storage.save_news(news_items)

        # 4. 更新题材
        logger.info("更新题材...")
        themes_updated = 0
        for theme_id in self.theme_analyzer.themes.keys():
            # 获取该题材相关的新闻
            theme_news = [
                n for n in news_items if theme_id in n.related_themes
            ]
            if theme_news:
                self.theme_analyzer.update_theme_from_news(theme_id, theme_news)
                themes_updated += 1

        # 5. 保存题材
        logger.info("保存题材...")
        themes_to_save = list(self.theme_analyzer.themes.values())
        self.storage.save_themes(themes_to_save)

        # 6. 保存关联关系
        logger.info("保存关联关系...")
        relations = list(self.theme_analyzer.mapper.relation_map.values())
        self.storage.save_relations(relations)

        result = {
            "news_count": len(news_items),
            "themes_updated": themes_updated,
            "relations_created": len(relations),
            "timestamp": datetime.now(),
        }

        logger.info(f"更新完成: {result}")
        return result

    def analyze_hot_themes(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """
        分析热门题材
        
        Returns:
            热门题材列表，按热度排序
        """
        results = []

        for theme_id in self.theme_analyzer.themes.keys():
            analysis = self.theme_analyzer.analyze_theme(theme_id)
            results.append(analysis.to_dict())

        # 按热度排序
        results.sort(key=lambda x: x['heat_score'], reverse=True)

        return results[:top_n]

    def analyze_theme_detail(self, theme_id: str) -> Dict[str, Any]:
        """
        分析特定题材的详细信息
        
        Args:
            theme_id: 题材ID
        
        Returns:
            详细分析结果
        """
        # 获取题材分析
        analysis = self.theme_analyzer.analyze_theme(theme_id)

        # 获取相关新闻
        news_items = self.storage.get_news_by_theme(theme_id, days=7)

        # 获取相关股票的详细数据
        spot = get_spot_cached(ttl_sec=0, force_refresh=False)

        result = {
            "theme": analysis.to_dict(),
            "news_count": len(news_items),
            "recent_news": [
                {
                    "title": n.title,
                    "source": n.source,
                    "publish_time": n.publish_time.isoformat(),
                    "url": n.url,
                    "sentiment": n.sentiment,
                }
                for n in news_items[:5]
            ],
            "stocks": analysis.related_stocks,
            "leaders": analysis.leaders,
            "timestamp": datetime.now().isoformat(),
        }

        return result

    def analyze_stock_themes(self, stock_code: str) -> Dict[str, Any]:
        """
        分析股票相关的题材
        
        Args:
            stock_code: 股票代码
        
        Returns:
            股票题材分析结果
        """
        # 获取股票题材档案
        profile = self.theme_analyzer.get_stock_theme_profile(stock_code)

        # 获取股票数据
        spot = get_spot_cached(ttl_sec=0, force_refresh=False)
        stock_data = {}
        if spot is not None and not spot.empty:
            stock_row = spot[spot['代码'] == stock_code]
            if not stock_row.empty:
                row = stock_row.iloc[0]
                stock_data = {
                    'name': row.get('名称', ''),
                    'pct_change': float(row.get('涨跌幅', 0)),
                    'inflow': float(row.get('主力净流入', 0)),
                    'volume': float(row.get('成交量', 0)),
                }

        # 获取相关新闻
        all_news = self.storage.get_news(days=7)
        stock_news = [
            n for n in all_news if stock_code in n.related_stocks
        ]

        result = {
            "stock_code": stock_code,
            "stock_data": stock_data,
            "themes": profile.current_themes,
            "theme_strength": profile.theme_strength,
            "is_leader_of": profile.is_leader_of,
            "news_count": len(stock_news),
            "recent_news": [
                {
                    "title": n.title,
                    "source": n.source,
                    "publish_time": n.publish_time.isoformat(),
                    "related_themes": n.related_themes,
                }
                for n in stock_news[:5]
            ],
            "timestamp": datetime.now().isoformat(),
        }

        return result

    def get_theme_leaders(self, theme_id: str) -> List[Dict[str, Any]]:
        """获取题材龙头股票"""
        analysis = self.theme_analyzer.analyze_theme(theme_id)
        return analysis.leaders

    def get_theme_stocks(self, theme_id: str) -> List[Dict[str, Any]]:
        """获取题材相关股票"""
        analysis = self.theme_analyzer.analyze_theme(theme_id)
        return analysis.related_stocks

    def predict_next_movers(
        self,
        theme_id: str,
        exclude_leaders: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        预测可能跟风的股票
        
        Args:
            theme_id: 题材ID
            exclude_leaders: 是否排除龙头股
        
        Returns:
            可能跟风的股票列表
        """
        analysis = self.theme_analyzer.analyze_theme(theme_id)

        # 获取所有相关股票
        all_stocks = analysis.related_stocks

        # 排除龙头
        if exclude_leaders:
            leader_codes = [l['code'] for l in analysis.leaders]
            stocks = [s for s in all_stocks if s['code'] not in leader_codes]
        else:
            stocks = all_stocks

        # 按涨幅排序
        stocks.sort(key=lambda x: x['pct_change'], reverse=True)

        return stocks[:10]

    def get_daily_report(self) -> Dict[str, Any]:
        """
        生成每日报告
        
        Returns:
            包含热门题材、龙头股票、风险预警等信息的报告
        """
        # 获取热门题材
        hot_themes = self.analyze_hot_themes(top_n=5)

        # 获取全市场数据
        spot = get_spot_cached(ttl_sec=0, force_refresh=True)

        # 统计涨停股
        if spot is not None and not spot.empty:
            spot['涨跌幅'] = pd.to_numeric(spot.get('涨跌幅', 0), errors='coerce')
            limit_up_count = (spot['涨跌幅'] >= 9.7).sum()
            avg_pct = spot['涨跌幅'].mean()
        else:
            limit_up_count = 0
            avg_pct = 0

        # 获取最新新闻
        latest_news = self.storage.get_news(days=1, limit=10)

        report = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "time": datetime.now().strftime("%H:%M:%S"),
            "market_summary": {
                "limit_up_count": int(limit_up_count),
                "avg_pct_change": round(avg_pct, 2),
            },
            "hot_themes": hot_themes,
            "latest_news": [
                {
                    "title": n.title,
                    "source": n.source,
                    "publish_time": n.publish_time.isoformat(),
                    "themes": n.related_themes,
                    "stocks": n.related_stocks,
                }
                for n in latest_news
            ],
            "timestamp": datetime.now().isoformat(),
        }

        return report


# 全局集成分析器实例
_integrator = None


def get_integrator() -> NewsThemeIntegrator:
    """获取全局集成分析器"""
    global _integrator
    if _integrator is None:
        _integrator = NewsThemeIntegrator()
    return _integrator


def update_all_data(
    keywords: List[str] = None,
    days: int = 7,
    sources: List[str] = None,
) -> Dict[str, Any]:
    """
    更新所有数据（新闻、题材、关联）
    
    这是主要的数据更新入口
    """
    integrator = get_integrator()
    return integrator.update_news_and_themes(keywords=keywords, days=days, sources=sources)


def get_hot_themes(top_n: int = 10) -> List[Dict[str, Any]]:
    """获取热门题材"""
    integrator = get_integrator()
    return integrator.analyze_hot_themes(top_n=top_n)


def analyze_theme(theme_id: str) -> Dict[str, Any]:
    """分析特定题材"""
    integrator = get_integrator()
    return integrator.analyze_theme_detail(theme_id)


def analyze_stock(stock_code: str) -> Dict[str, Any]:
    """分析股票相关题材"""
    integrator = get_integrator()
    return integrator.analyze_stock_themes(stock_code)


def get_daily_report() -> Dict[str, Any]:
    """获取每日报告"""
    integrator = get_integrator()
    return integrator.get_daily_report()


