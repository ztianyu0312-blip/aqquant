"""
新闻-题材-股票分析 API 接口
提供 REST API 和 Python 函数接口
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


# ============ 数据更新接口 ============

def update_news_data(
    keywords: List[str] = None,
    days: int = 7,
    sources: List[str] = None,
) -> Dict[str, Any]:
    """
    更新新闻数据
    
    Args:
        keywords: 关键词列表（可选）
        days: 获取最近N天的新闻
        sources: 数据源列表（cninfo|cailianpress|eastmoney|sina）
    
    Returns:
        {
            "status": "success" | "error",
            "news_count": int,
            "themes_updated": int,
            "timestamp": str,
        }
    """
    try:
        from aqquant.news.integrated_analysis import update_all_data
        
        result = update_all_data(keywords=keywords, days=days, sources=sources)
        return {
            "status": "success",
            "news_count": result.get('news_count', 0),
            "themes_updated": result.get('themes_updated', 0),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"更新新闻数据失败: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


# ============ 题材分析接口 ============

def get_hot_themes(top_n: int = 10) -> Dict[str, Any]:
    """
    获取热门题材
    
    Args:
        top_n: 返回前N个题材
    
    Returns:
        {
            "status": "success" | "error",
            "themes": [
                {
                    "theme_id": str,
                    "theme_name": str,
                    "heat_score": float,
                    "trend": str,
                    "leaders": [...],
                }
            ],
            "timestamp": str,
        }
    """
    try:
        from aqquant.news.integrated_analysis import get_hot_themes as _get_hot_themes
        
        themes = _get_hot_themes(top_n=top_n)
        return {
            "status": "success",
            "themes": themes,
            "count": len(themes),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"获取热门题材失败: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


def analyze_theme(theme_id: str) -> Dict[str, Any]:
    """
    分析特定题材
    
    Args:
        theme_id: 题材ID
    
    Returns:
        {
            "status": "success" | "error",
            "theme": {...},
            "news": [...],
            "stocks": [...],
            "leaders": [...],
            "timestamp": str,
        }
    """
    try:
        from aqquant.news.integrated_analysis import analyze_theme as _analyze_theme
        
        result = _analyze_theme(theme_id)
        return {
            "status": "success",
            **result,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"分析题材失败: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


# ============ 股票分析接口 ============

def analyze_stock(stock_code: str) -> Dict[str, Any]:
    """
    分析股票相关的题材和新闻
    
    Args:
        stock_code: 股票代码
    
    Returns:
        {
            "status": "success" | "error",
            "stock_code": str,
            "themes": [...],
            "news": [...],
            "timestamp": str,
        }
    """
    try:
        from aqquant.news.integrated_analysis import analyze_stock as _analyze_stock
        
        result = _analyze_stock(stock_code)
        return {
            "status": "success",
            **result,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"分析股票失败: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


# ============ 综合分析接口 ============

def get_daily_report() -> Dict[str, Any]:
    """
    获取每日分析报告
    
    Returns:
        {
            "status": "success" | "error",
            "date": str,
            "market_summary": {...},
            "hot_themes": [...],
            "latest_news": [...],
            "timestamp": str,
        }
    """
    try:
        from aqquant.news.integrated_analysis import get_daily_report as _get_daily_report
        
        result = _get_daily_report()
        return {
            "status": "success",
            **result,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"生成每日报告失败: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


def get_comprehensive_analysis() -> Dict[str, Any]:
    """
    获取综合市场分析（包括行业和题材）
    
    Returns:
        {
            "status": "success" | "error",
            "market_summary": {...},
            "hot_industries": [...],
            "hot_themes": [...],
            "opportunities": [...],
            "risks": [...],
            "timestamp": str,
        }
    """
    try:
        from aqquant.industry.shenwan_news_integration import get_comprehensive_market_analysis
        
        result = get_comprehensive_market_analysis()
        return {
            "status": "success",
            **result,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"获取综合分析失败: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


# ============ 行业分析接口 ============

def analyze_industry_with_news(industry_name: str = None) -> Dict[str, Any]:
    """
    分析行业，并关联新闻和题材
    
    Args:
        industry_name: 行业名称（可选）
    
    Returns:
        {
            "status": "success" | "error",
            "industry": {...},
            "themes": [...],
            "news": [...],
            "leaders": [...],
            "timestamp": str,
        }
    """
    try:
        from aqquant.industry.shenwan_news_integration import analyze_industry_with_news as _analyze_industry
        
        result = _analyze_industry(industry_name)
        return {
            "status": "success",
            **result,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"分析行业失败: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


# ============ 便利函数 ============

def quick_update() -> Dict[str, Any]:
    """快速更新所有数据"""
    return update_news_data(days=7)


def quick_analysis() -> Dict[str, Any]:
    """快速获取综合分析"""
    return get_comprehensive_analysis()


def search_theme_by_keyword(keyword: str) -> List[Dict[str, Any]]:
    """按关键词搜索题材"""
    try:
        from aqquant.news.integrated_analysis import get_integrator
        
        integrator = get_integrator()
        results = []
        
        for theme_id, theme in integrator.theme_analyzer.themes.items():
            if keyword in theme.theme_name or any(keyword in kw for kw in theme.keywords):
                results.append({
                    'theme_id': theme_id,
                    'theme_name': theme.theme_name,
                    'keywords': theme.keywords,
                })
        
        return results
    except Exception as e:
        logger.error(f"搜索题材失败: {e}")
        return []


def get_theme_keywords(theme_id: str) -> List[str]:
    """获取题材的关键词"""
    try:
        from aqquant.news.integrated_analysis import get_integrator
        
        integrator = get_integrator()
        theme = integrator.theme_analyzer.themes.get(theme_id)
        
        if theme:
            return theme.keywords
        return []
    except Exception as e:
        logger.error(f"获取题材关键词失败: {e}")
        return []


