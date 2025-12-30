"""
综合分析模块 - 将各个小模块打通
整合行业分析、热门题材、涨停分析、龙虎榜等功能

主要功能：
1. 完整的市场分析（行业 + 题材 + 涨停 + 龙虎榜）
2. 新闻驱动的分析（新闻 + 题材 + 行业）
3. 持仓关联分析（持仓 + 行业 + 风险）
4. 统一的数据存储和缓存
"""

from __future__ import annotations
import pandas as pd
from typing import Dict, Any, List, Optional
import time
from datetime import datetime

from aqquant.industry.shenwan import (
    analyze_shenwan_top10,
    get_hot_themes_top3,
    analyze_limit_up_comprehensive,
    analyze_longhu_board,
)
from aqquant.market.heat300 import analyze_market_top300
from aqquant.portfolio import analyze_holdings
from aqquant.utils.db import get_store


def comprehensive_market_analysis(
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    完整的市场分析 - 整合所有数据源
    
    返回：
    {
        "industries": {
            "top10": DataFrame,  # 申万行业 Top10
            "summary": dict,     # 汇总统计
        },
        "themes": {
            "top3": DataFrame,   # 热门题材 Top3
            "all": DataFrame,    # 全部题材
        },
        "limit_up": {
            "stocks": DataFrame,  # 涨停股详情
            "summary": dict,      # 汇总统计
        },
        "longhu": {
            "stocks": DataFrame,  # 龙虎榜数据
            "summary": dict,      # 汇总统计
        },
        "market": {
            "top300": DataFrame,  # 市场 Top300
            "summary": dict,      # 汇总统计
        },
        "correlations": {
            "theme_to_industry": dict,  # 题材 -> 行业映射
            "limit_up_to_theme": dict,  # 涨停股 -> 题材映射
            "industry_leaders": dict,   # 行业龙头
        },
        "recommendations": [str],  # 投资建议
        "meta": {
            "timestamp": float,
            "duration": float,
            "sources": [str],
            "errors": [str],
        }
    }
    """
    start_time = time.time()
    meta: Dict[str, Any] = {
        "timestamp": start_time,
        "duration": 0,
        "sources": [],
        "errors": [],
    }
    
    result = {
        "industries": {},
        "themes": {},
        "limit_up": {},
        "longhu": {},
        "market": {},
        "correlations": {},
        "recommendations": [],
        "meta": meta,
    }
    
    try:
        # 1. 获取行业数据
        print("📊 采集行业数据...")
        ind_result = analyze_shenwan_top10(force_refresh=force_refresh, ttl=ttl)
        result["industries"] = {
            "top10": ind_result.get("industries"),
            "leaders": ind_result.get("leaders"),
            "details": ind_result.get("details"),
            "summary": ind_result.get("meta", {}),
        }
        meta["sources"].append(ind_result.get("meta", {}).get("source", "unknown"))
        meta["errors"].extend(ind_result.get("meta", {}).get("errors", []))
        
        # 2. 获取热门题材
        print("🔥 采集热门题材...")
        theme_result = get_hot_themes_top3(force_refresh=force_refresh, ttl=ttl)
        result["themes"] = {
            "top3": theme_result.get("top3"),
            "all": theme_result.get("all_themes"),
            "summary": theme_result.get("meta", {}),
        }
        meta["sources"].append(theme_result.get("meta", {}).get("source", "unknown"))
        meta["errors"].extend(theme_result.get("meta", {}).get("errors", []))
        
        # 3. 获取涨停分析
        print("📈 采集涨停分析...")
        limit_up_result = analyze_limit_up_comprehensive(force_refresh=force_refresh, ttl=ttl)
        result["limit_up"] = {
            "stocks": limit_up_result.get("limit_up", {}).get("stocks"),
            "board_break": limit_up_result.get("board_break_risk", {}),
            "summary": limit_up_result.get("limit_up", {}).get("summary", {}),
            "recommendations": limit_up_result.get("recommendations", []),
        }
        meta["errors"].extend(limit_up_result.get("meta", {}).get("errors", []))
        
        # 4. 获取龙虎榜
        print("🐉 采集龙虎榜...")
        longhu_result = analyze_longhu_board(force_refresh=force_refresh, ttl=ttl)
        result["longhu"] = {
            "stocks": longhu_result.get("longhu_board"),
            "seats": longhu_result.get("seat_analysis"),
            "direction": longhu_result.get("direction_analysis"),
            "summary": longhu_result.get("summary", {}),
        }
        meta["errors"].extend(longhu_result.get("meta", {}).get("errors", []))
        
        # 5. 获取市场 Top300
        print("📊 采集市场 Top300...")
        market_result = analyze_market_top300()
        result["market"] = {
            "top300": market_result.get("top300"),
            "industry_summary": market_result.get("industry_summary"),
            "summary": market_result.get("meta", {}),
        }
        
        # 6. 计算关联关系
        print("🔗 计算关联关系...")
        correlations = _calculate_correlations(result)
        result["correlations"] = correlations
        
        # 7. 生成投资建议
        print("💡 生成投资建议...")
        recommendations = _generate_recommendations(result)
        result["recommendations"] = recommendations
        
    except Exception as e:
        meta["errors"].append(f"综合分析异常: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        meta["duration"] = time.time() - start_time
        meta["sources"] = list(set(meta["sources"]))  # 去重
    
    # 保存到数据库
    _save_comprehensive_analysis(result)
    
    return result


def _calculate_correlations(result: Dict[str, Any]) -> Dict[str, Any]:
    """计算各数据之间的关联关系"""
    correlations = {
        "theme_to_industry": {},      # 题材 -> 行业
        "limit_up_to_theme": {},      # 涨停股 -> 题材
        "industry_leaders": {},       # 行业龙头
        "hot_stocks": [],             # 热门股票
    }
    
    try:
        # 1. 题材 -> 行业映射
        themes_df = result.get("themes", {}).get("top3")
        industries_df = result.get("industries", {}).get("top10")
        
        if themes_df is not None and not themes_df.empty and industries_df is not None and not industries_df.empty:
            for _, theme_row in themes_df.iterrows():
                theme_name = theme_row.get("题材", "")
                # 简单匹配：如果行业名称包含题材关键词
                related_industries = []
                for _, ind_row in industries_df.iterrows():
                    ind_name = ind_row.get("行业", "")
                    if theme_name in ind_name or ind_name in theme_name:
                        related_industries.append(ind_name)
                
                if related_industries:
                    correlations["theme_to_industry"][theme_name] = related_industries
        
        # 2. 行业龙头
        leaders_df = result.get("industries", {}).get("leaders")
        if leaders_df is not None and not leaders_df.empty:
            for _, row in leaders_df.iterrows():
                ind_name = row.get("行业", "")
                leader_inflow = row.get("龙头-流入", "")
                leader_pct = row.get("龙头-涨幅", "")
                
                correlations["industry_leaders"][ind_name] = {
                    "流入龙头": leader_inflow,
                    "涨幅龙头": leader_pct,
                }
        
        # 3. 涨停股 -> 题材映射
        limit_up_df = result.get("limit_up", {}).get("stocks")
        if limit_up_df is not None and not limit_up_df.empty:
            for _, row in limit_up_df.head(10).iterrows():
                code = row.get("代码", "")
                name = row.get("名称", "")
                reason = row.get("涨停原因", "")
                
                correlations["limit_up_to_theme"][f"{name}({code})"] = reason
        
        # 4. 热门股票（综合评分）
        if limit_up_df is not None and not limit_up_df.empty:
            hot_stocks = limit_up_df.nlargest(5, "强度评分")[["代码", "名称", "涨跌幅", "强度评分"]]
            correlations["hot_stocks"] = hot_stocks.to_dict(orient="records")
    
    except Exception as e:
        print(f"⚠️  关联关系计算异常: {e}")
    
    return correlations


def _generate_recommendations(result: Dict[str, Any]) -> List[str]:
    """生成投资建议"""
    recommendations = []
    
    try:
        # 从各个模块收集建议
        limit_up_recs = result.get("limit_up", {}).get("recommendations", [])
        recommendations.extend(limit_up_recs)
        
        # 行业建议
        industries_df = result.get("industries", {}).get("top10")
        if industries_df is not None and not industries_df.empty:
            top_ind = industries_df.iloc[0]
            ind_name = top_ind.get("行业", "")
            rating = top_ind.get("评级", "")
            
            if rating and "A" in rating:
                recommendations.append(f"🟢 {ind_name} 处于强势阶段，可重点关注")
            elif rating and "B" in rating:
                recommendations.append(f"🟡 {ind_name} 呈现转强迹象，可适度参与")
        
        # 题材建议
        themes_df = result.get("themes", {}).get("top3")
        if themes_df is not None and not themes_df.empty:
            top_theme = themes_df.iloc[0]
            theme_name = top_theme.get("题材", "")
            heat = top_theme.get("热度", 0)
            
            if heat > 70:
                recommendations.append(f"🔥 {theme_name} 热度极高，关注风险释放")
            elif heat > 50:
                recommendations.append(f"⚡ {theme_name} 热度上升，可跟踪")
        
        # 龙虎榜建议
        longhu_summary = result.get("longhu", {}).get("summary", {})
        buy_count = longhu_summary.get("buy_dominant_count", 0)
        if buy_count > 5:
            recommendations.append(f"📊 龙虎榜显示 {buy_count} 只股票呈买入主导，机构看好")
        
        # 风险提示
        limit_up_summary = result.get("limit_up", {}).get("board_break", {}).get("summary", {})
        high_risk = limit_up_summary.get("high_risk_count", 0)
        if high_risk > 3:
            recommendations.append(f"⚠️  检测到 {high_risk} 只高风险炸板股，谨慎追高")
        
        # 去重
        recommendations = list(set(recommendations))
    
    except Exception as e:
        print(f"⚠️  建议生成异常: {e}")
    
    return recommendations


def _save_comprehensive_analysis(result: Dict[str, Any]) -> bool:
    """保存综合分析结果到数据库"""
    try:
        store = get_store()
        if not store.ok():
            return False
        
        # 保存关联关系
        correlations = result.get("correlations", {})
        
        # 保存题材-行业映射
        theme_ind_rows = []
        for theme, industries in correlations.get("theme_to_industry", {}).items():
            for ind in industries:
                theme_ind_rows.append({
                    "题材": theme,
                    "行业": ind,
                    "timestamp": datetime.now().isoformat(),
                })
        
        if theme_ind_rows:
            df = pd.DataFrame(theme_ind_rows)
            store.save_df("theme_industry_mapping", df, mode="replace")
        
        # 保存行业龙头
        leader_rows = []
        for ind, leaders in correlations.get("industry_leaders", {}).items():
            leader_rows.append({
                "行业": ind,
                "流入龙头": leaders.get("流入龙头", ""),
                "涨幅龙头": leaders.get("涨幅龙头", ""),
                "timestamp": datetime.now().isoformat(),
            })
        
        if leader_rows:
            df = pd.DataFrame(leader_rows)
            store.save_df("industry_leaders", df, mode="replace")
        
        return True
    except Exception as e:
        print(f"⚠️  保存综合分析异常: {e}")
        return False


def portfolio_industry_analysis(
    holdings_df: pd.DataFrame,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    持仓与行业的关联分析
    
    Args:
        holdings_df: 持仓 DataFrame，包含 "代码", "数量", "成本价" 等列
        force_refresh: 是否强制刷新
        ttl: 缓存有效期
    
    Returns:
        {
            "portfolio": dict,           # 持仓分析结果
            "industry_exposure": dict,   # 行业敞口
            "industry_risks": dict,      # 行业风险
            "recommendations": [str],    # 调仓建议
            "meta": dict,
        }
    """
    result = {
        "portfolio": {},
        "industry_exposure": {},
        "industry_risks": {},
        "recommendations": [],
        "meta": {
            "timestamp": time.time(),
            "errors": [],
        }
    }
    
    try:
        # 1. 分析持仓
        print("💼 分析持仓...")
        portfolio = analyze_holdings(holdings_df)
        result["portfolio"] = portfolio
        
        # 2. 获取行业数据
        print("📊 获取行业数据...")
        ind_result = analyze_shenwan_top10(force_refresh=force_refresh, ttl=ttl)
        industries_df = ind_result.get("industries")
        
        # 3. 映射持仓到行业
        print("🔗 映射持仓到行业...")
        if industries_df is not None and not industries_df.empty:
            # 简化版本：按持仓股票代码查找所属行业
            # 实际应用中需要维护股票-行业映射表
            
            industry_exposure = {}
            for _, ind_row in industries_df.iterrows():
                ind_name = ind_row.get("行业", "")
                rating = ind_row.get("评级", "C 观察")
                
                industry_exposure[ind_name] = {
                    "评级": rating,
                    "净流入": ind_row.get("净流入", 0),
                    "涨幅": ind_row.get("平均涨跌幅", 0),
                    "热度": ind_row.get("热度评分", 0),
                }
            
            result["industry_exposure"] = industry_exposure
        
        # 4. 风险评估
        print("⚠️  评估行业风险...")
        if industries_df is not None and not industries_df.empty:
            industry_risks = {}
            for _, ind_row in industries_df.iterrows():
                ind_name = ind_row.get("行业", "")
                rating = ind_row.get("评级", "")
                
                # 简单风险评分
                if "D" in rating:
                    risk_level = "高风险"
                    risk_score = 80
                elif "C" in rating:
                    risk_level = "中风险"
                    risk_score = 50
                elif "B" in rating:
                    risk_level = "低风险"
                    risk_score = 30
                else:
                    risk_level = "极低风险"
                    risk_score = 10
                
                industry_risks[ind_name] = {
                    "风险等级": risk_level,
                    "风险评分": risk_score,
                    "建议": _get_risk_advice(risk_level),
                }
            
            result["industry_risks"] = industry_risks
        
        # 5. 生成调仓建议
        recommendations = []
        if industry_risks:
            high_risk_inds = [k for k, v in industry_risks.items() if v["风险评分"] > 60]
            if high_risk_inds:
                recommendations.append(f"⚠️  {', '.join(high_risk_inds[:3])} 风险较高，建议减仓")
        
        result["recommendations"] = recommendations
    
    except Exception as e:
        result["meta"]["errors"].append(f"持仓分析异常: {e}")
        import traceback
        traceback.print_exc()
    
    return result


def _get_risk_advice(risk_level: str) -> str:
    """根据风险等级给出建议"""
    advice_map = {
        "极低风险": "可增仓或持仓",
        "低风险": "可持仓或适度增仓",
        "中风险": "建议持仓，谨慎操作",
        "高风险": "建议减仓或观望",
    }
    return advice_map.get(risk_level, "建议观望")


if __name__ == "__main__":
    # 测试综合分析
    print("🚀 开始综合分析...")
    result = comprehensive_market_analysis(force_refresh=True)
    
    print("\n✅ 综合分析完成")
    print(f"   耗时: {result['meta']['duration']:.2f} 秒")
    print(f"   数据源: {', '.join(result['meta']['sources'])}")
    print(f"   错误数: {len(result['meta']['errors'])}")
    
    if result["recommendations"]:
        print("\n💡 投资建议:")
        for rec in result["recommendations"][:5]:
            print(f"   {rec}")

