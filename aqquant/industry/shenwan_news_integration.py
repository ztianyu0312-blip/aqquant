"""
申万行业分析与新闻题材集成模块
将新闻-题材-股票分析与申万行业分析结合
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional
from datetime import datetime
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def analyze_industry_with_news(
    industry_name: str = None,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    分析行业，并关联新闻和题材信息
    """
    try:
        from aqquant.industry.shenwan import analyze_shenwan_top10
        from aqquant.news.integrated_analysis import get_integrator
        from aqquant.utils.net import get_spot_cached
    except ImportError as e:
        logger.error(f"导入失败: {e}")
        return {"error": "模块导入失败"}
    
    integrator = get_integrator()
    
    # 获取行业数据
    shenwan_result = analyze_shenwan_top10(force_refresh=force_refresh, ttl=ttl)
    industries_df = shenwan_result.get('industries', pd.DataFrame())
    details = shenwan_result.get('details', [])
    
    if industries_df.empty:
        return {
            "error": "无法获取行业数据",
            "timestamp": datetime.now().isoformat(),
        }
    
    # 如果指定了行业，获取该行业的数据
    if industry_name:
        ind_data = industries_df[industries_df['行业'] == industry_name]
        if ind_data.empty:
            return {
                "error": f"未找到行业: {industry_name}",
                "timestamp": datetime.now().isoformat(),
            }
        ind_row = ind_data.iloc[0]
    else:
        # 否则使用热度最高的行业
        ind_row = industries_df.iloc[0]
        industry_name = ind_row['行业']
    
    # 获取该行业的详细数据
    ind_detail = None
    for detail in details:
        if detail['行业'] == industry_name:
            ind_detail = detail
            break
    
    # 获取该行业的股票代码
    stock_codes = []
    if ind_detail:
        stocks_df = ind_detail.get('明细', pd.DataFrame())
        stock_codes = stocks_df['代码'].tolist() if not stocks_df.empty else []
    
    # 获取新闻
    storage = integrator.storage
    all_news = storage.get_news(days=7)
    industry_news = [
        n for n in all_news
        if any(code in n.related_stocks for code in stock_codes)
    ]
    
    # 获取相关题材
    industry_themes = {}
    for news in industry_news:
        for theme_id in news.related_themes:
            if theme_id not in industry_themes:
                industry_themes[theme_id] = {
                    'theme_id': theme_id,
                    'theme_name': integrator.theme_analyzer.themes.get(theme_id, {}).theme_name if hasattr(integrator.theme_analyzer.themes.get(theme_id, {}), 'theme_name') else theme_id,
                    'count': 0,
                }
            industry_themes[theme_id]['count'] += 1
    
    # 按提及次数排序
    themes_list = sorted(
        industry_themes.values(),
        key=lambda x: x['count'],
        reverse=True
    )[:5]
    
    # 计算情感倾向
    sentiment = 0.0
    if industry_news:
        sentiment = sum(n.sentiment for n in industry_news) / len(industry_news)
    
    # 确定趋势
    heat_score = float(ind_row.get('热度评分', 0))
    if heat_score > 50:
        trend = "上升"
    elif heat_score > 30:
        trend = "平稳"
    else:
        trend = "下降"
    
    # 生成建议
    recommendation = ""
    if heat_score > 70 and sentiment > 0.3:
        recommendation = "强烈看好，建议关注龙头股"
    elif heat_score > 50 and sentiment > 0:
        recommendation = "看好，可逢低布局"
    elif heat_score > 30:
        recommendation = "中性，观望为主"
    else:
        recommendation = "谨慎，建议规避"
    
    result = {
        "industry": {
            "name": industry_name,
            "heat_score": heat_score,
            "rating": ind_row.get('评级', ''),
            "stocks_count": len(stock_codes),
            "pct_change": float(ind_row.get('平均涨跌幅', 0)),
            "inflow": float(ind_row.get('净流入', 0)),
            "limit_up_count": int(ind_row.get('涨停家数', 0)),
        },
        "leaders": [
            {
                'code': row['代码'],
                'name': row['名称'],
                'pct_change': float(row['涨跌幅']),
                'inflow': float(row['主力净流入']),
            }
            for _, row in ind_detail['明细'].head(3).iterrows()
        ] if ind_detail else [],
        "news": {
            "count": len(industry_news),
            "recent": [
                {
                    'title': n.title,
                    'source': n.source,
                    'publish_time': n.publish_time.isoformat(),
                    'sentiment': n.sentiment,
                }
                for n in industry_news[:5]
            ],
        },
        "themes": themes_list,
        "analysis": {
            "sentiment": round(sentiment, 2),
            "trend": trend,
            "recommendation": recommendation,
        },
        "timestamp": datetime.now().isoformat(),
    }
    
    return result


def get_comprehensive_market_analysis(
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    获取综合市场分析
    结合申万行业、新闻题材、热门概念
    """
    try:
        from aqquant.industry.shenwan import analyze_shenwan_top10
        from aqquant.news.integrated_analysis import get_integrator
        from aqquant.utils.net import get_spot_cached
    except ImportError as e:
        logger.error(f"导入失败: {e}")
        return {"error": "模块导入失败"}
    
    integrator = get_integrator()
    
    # 获取申万Top10行业
    shenwan_result = analyze_shenwan_top10(force_refresh=force_refresh, ttl=ttl)
    industries_df = shenwan_result.get('industries', pd.DataFrame())
    
    # 获取热门题材
    hot_themes = integrator.analyze_hot_themes(top_n=5)
    
    # 获取全市场数据
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    
    market_summary = {}
    if spot is not None and not spot.empty:
        spot['涨跌幅'] = pd.to_numeric(spot.get('涨跌幅', 0), errors='coerce')
        market_summary = {
            'total_stocks': len(spot),
            'limit_up_count': int((spot['涨跌幅'] >= 9.7).sum()),
            'limit_down_count': int((spot['涨跌幅'] <= -9.7).sum()),
            'avg_pct_change': round(spot['涨跌幅'].mean(), 2),
            'up_count': int((spot['涨跌幅'] > 0).sum()),
            'down_count': int((spot['涨跌幅'] < 0).sum()),
        }
    
    # 热门行业
    hot_industries = []
    if not industries_df.empty:
        for _, row in industries_df.head(5).iterrows():
            hot_industries.append({
                'industry': row['行业'],
                'heat_score': float(row.get('热度评分', 0)),
                'pct_change': float(row.get('平均涨跌幅', 0)),
                'inflow': float(row.get('净流入', 0)),
                'rating': row.get('评级', ''),
            })
    
    # 机会股票：龙头题材 + 龙头行业的交集
    opportunities = []
    for theme in hot_themes[:3]:
        theme_leaders = theme.get('leaders', [])
        for leader in theme_leaders[:2]:
            opportunities.append({
                'code': leader['code'],
                'name': leader['name'],
                'theme': theme['theme_name'],
                'theme_heat': theme['heat_score'],
                'leader_score': leader['score'],
            })
    
    # 风险预警：热度下降的题材、行业
    risk_warnings = []
    for theme in hot_themes:
        if theme['trend'] == 'falling':
            risk_warnings.append({
                'type': 'theme',
                'name': theme['theme_name'],
                'reason': '热度下降',
                'heat_score': theme['heat_score'],
            })
    
    result = {
        "market_summary": market_summary,
        "hot_industries": hot_industries,
        "hot_themes": hot_themes,
        "top_opportunities": opportunities[:10],
        "risk_warnings": risk_warnings,
        "timestamp": datetime.now().isoformat(),
    }
    
    return result
