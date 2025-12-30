"""
交易决策顾问 - 持仓与市场数据联动分析
整合行业、龙虎榜、标签、技术面等多维度数据，提供智能交易建议

功能：
1. 持仓与行业热度联动 - 判断是否处于强势行业
2. 龙虎榜资金追踪 - 识别游资/机构动向
3. 标签热度分析 - 题材炒作强度
4. 智能止盈止损 - 动态计算买卖点
5. 仓位管理建议 - 基于风险收益比
6. 回撤控制 - 预警和保护策略
"""
from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta

from aqquant.portfolio.holdings import analyze_holdings, _ensure_df
from aqquant.utils.net import fetch_spot_safe
from aqquant.utils.db import get_store


def _load_industry_data() -> pd.DataFrame:
    """加载行业数据"""
    try:
        store = get_store()
        if store.ok() and store.has_table("shenwan_details"):
            df = store.load_df("shenwan_details", limit=5000)
            if not df.empty:
                return df
    except Exception:
        pass
    return pd.DataFrame()


def _load_longhu_data(days: int = 3) -> pd.DataFrame:
    """加载最近N天龙虎榜数据"""
    try:
        store = get_store()
        if store.ok() and store.has_table("longhu_stocks"):
            df = store.load_df("longhu_stocks", limit=1000)
            if not df.empty and "上榜日" in df.columns:
                df["上榜日"] = pd.to_datetime(df["上榜日"], errors="coerce")
                cutoff = pd.Timestamp.now() - pd.Timedelta(days=days)
                df = df[df["上榜日"] >= cutoff]
                return df
    except Exception:
        pass
    return pd.DataFrame()


def _load_tag_data() -> pd.DataFrame:
    """加载标签数据"""
    try:
        store = get_store()
        if store.ok() and store.has_table("stock_tags_today"):
            df = store.load_df("stock_tags_today", limit=10000)
            if not df.empty:
                return df
    except Exception:
        pass
    return pd.DataFrame()


def _calculate_industry_strength(code: str, industry_df: pd.DataFrame) -> Dict[str, Any]:
    """计算个股所在行业强度"""
    if industry_df.empty or "代码" not in industry_df.columns:
        return {"行业强度": 0, "行业排名": "-", "行业": "-"}
    
    stock_row = industry_df[industry_df["代码"] == code]
    if stock_row.empty:
        return {"行业强度": 0, "行业排名": "-", "行业": "-"}
    
    industry_name = stock_row.iloc[0].get("行业", "-")
    industry_stocks = industry_df[industry_df["行业"] == industry_name]
    
    # 计算行业强度：平均涨跌幅 + 主力净流入占比
    avg_pct = pd.to_numeric(industry_stocks.get("涨跌幅", 0), errors="coerce").mean()
    total_inflow = pd.to_numeric(industry_stocks.get("主力净流入", 0), errors="coerce").sum()
    total_amt = pd.to_numeric(industry_stocks.get("成交额", 1), errors="coerce").sum()
    inflow_ratio = total_inflow / max(total_amt, 1)
    
    # 综合评分
    strength = avg_pct * 0.5 + inflow_ratio * 100 * 0.5
    
    # 个股在行业内排名
    industry_stocks = industry_stocks.copy()
    industry_stocks["综合分"] = (
        pd.to_numeric(industry_stocks.get("涨跌幅", 0), errors="coerce") * 0.6 +
        pd.to_numeric(industry_stocks.get("主力净流入", 0), errors="coerce") / 1e8 * 0.4
    )
    industry_stocks = industry_stocks.sort_values("综合分", ascending=False).reset_index(drop=True)
    rank = industry_stocks[industry_stocks["代码"] == code].index
    rank_str = f"{rank[0]+1}/{len(industry_stocks)}" if len(rank) > 0 else "-"
    
    return {
        "行业": industry_name,
        "行业强度": round(float(strength), 2),
        "行业排名": rank_str,
        "行业平均涨幅": round(float(avg_pct), 2),
    }


def _check_longhu_signal(code: str, longhu_df: pd.DataFrame) -> Dict[str, Any]:
    """检查龙虎榜信号"""
    if longhu_df.empty or "代码" not in longhu_df.columns:
        return {"龙虎榜": "否", "游资关注": "否", "机构参与": "否"}
    
    stock_lh = longhu_df[longhu_df["代码"] == code]
    if stock_lh.empty:
        return {"龙虎榜": "否", "游资关注": "否", "机构参与": "否"}
    
    # 统计游资和机构席位
    has_youzzi = False
    has_jigou = False
    
    if "上榜原因" in stock_lh.columns:
        reasons = stock_lh["上榜原因"].astype(str).str.cat(sep=",")
        has_youzzi = "游资" in reasons or "营业部" in reasons
        has_jigou = "机构" in reasons
    
    # 净买入金额
    net_buy = pd.to_numeric(stock_lh.get("净买额", 0), errors="coerce").sum()
    
    signal = "强势" if net_buy > 5e7 else ("关注" if net_buy > 0 else "弱势")
    
    return {
        "龙虎榜": f"是({len(stock_lh)}次)",
        "游资关注": "是" if has_youzzi else "否",
        "机构参与": "是" if has_jigou else "否",
        "龙虎榜信号": signal,
        "净买额": round(float(net_buy / 1e8), 2) if net_buy else 0,
    }


def _check_tag_heat(code: str, tag_df: pd.DataFrame) -> Dict[str, Any]:
    """检查标签热度"""
    if tag_df.empty or "代码" not in tag_df.columns:
        return {"热门标签": "-", "标签数": 0, "标签热度": 0}
    
    stock_tags = tag_df[tag_df["代码"] == code]
    if stock_tags.empty:
        return {"热门标签": "-", "标签数": 0, "标签热度": 0}
    
    # 获取热度最高的标签
    if "热度评分" in stock_tags.columns:
        stock_tags = stock_tags.sort_values("热度评分", ascending=False)
        top_tag = stock_tags.iloc[0].get("标签", "-")
        heat = stock_tags["热度评分"].max()
    else:
        top_tag = stock_tags.iloc[0].get("标签", "-")
        heat = 0
    
    tag_count = len(stock_tags)
    
    return {
        "热门标签": top_tag,
        "标签数": tag_count,
        "标签热度": round(float(heat), 2),
    }


def _calculate_position_advice(row: pd.Series, market_context: Dict) -> Dict[str, Any]:
    """
    计算仓位建议和交易决策
    
    综合考虑：
    1. 盈亏情况
    2. 技术面（MA、RSI）
    3. 资金面（主力流入）
    4. 行业强度
    5. 龙虎榜信号
    6. 标签热度
    """
    # 基础数据
    pnl_ratio = pd.to_numeric(row.get("盈亏率", 0), errors="coerce")
    latest_price = pd.to_numeric(row.get("最新价", 0), errors="coerce")
    cost_price = pd.to_numeric(row.get("成本价", 0), errors="coerce")
    weight = pd.to_numeric(row.get("权重", 0), errors="coerce")
    
    # 技术面
    ma5 = pd.to_numeric(row.get("MA5", np.nan), errors="coerce")
    ma20 = pd.to_numeric(row.get("MA20", np.nan), errors="coerce")
    rsi = pd.to_numeric(row.get("RSI14", np.nan), errors="coerce")
    trend = row.get("趋势", "未知")
    
    # 资金面
    inflow = pd.to_numeric(row.get("主力净流入", 0), errors="coerce")
    amt = pd.to_numeric(row.get("成交额", 1), errors="coerce")
    inflow_ratio = inflow / max(amt, 1)
    
    # 市场环境
    industry_strength = market_context.get("行业强度", 0)
    longhu_signal = market_context.get("龙虎榜信号", "")
    tag_heat = market_context.get("标签热度", 0)
    
    # === 止盈止损计算 ===
    stop_loss = cost_price * 0.92  # 基础止损 -8%
    take_profit_1 = latest_price * 1.08  # 第一目标 +8%
    take_profit_2 = latest_price * 1.15  # 第二目标 +15%
    
    # 根据趋势调整止损
    if pd.notna(ma20) and latest_price > ma20:
        stop_loss = max(stop_loss, ma20 * 0.98)  # 趋势止损
    
    # 根据盈利调整止盈
    if pnl_ratio > 0.2:  # 已盈利20%以上
        take_profit_1 = latest_price * 1.05  # 降低目标，锁定利润
        stop_loss = max(stop_loss, cost_price * 1.1)  # 提高止损，保护利润
    
    # === 综合评分 ===
    score = 0
    reasons = []
    
    # 1. 趋势评分 (30%)
    if pd.notna(ma5) and pd.notna(ma20):
        if ma5 > ma20:
            score += 30
            reasons.append("均线多头")
        elif ma5 < ma20 * 0.98:
            score -= 20
            reasons.append("均线空头")
    
    # 2. RSI评分 (15%)
    if pd.notna(rsi):
        if 40 <= rsi <= 60:
            score += 15
            reasons.append("RSI健康")
        elif rsi > 70:
            score -= 10
            reasons.append("RSI超买")
        elif rsi < 30:
            score += 10
            reasons.append("RSI超卖")
    
    # 3. 资金面评分 (25%)
    if inflow_ratio > 0.2:
        score += 25
        reasons.append("主力大幅流入")
    elif inflow_ratio > 0.1:
        score += 15
        reasons.append("主力流入")
    elif inflow_ratio < -0.2:
        score -= 20
        reasons.append("主力大幅流出")
    
    # 4. 行业强度评分 (15%)
    if industry_strength > 2:
        score += 15
        reasons.append("强势行业")
    elif industry_strength > 0:
        score += 8
        reasons.append("行业向好")
    elif industry_strength < -2:
        score -= 10
        reasons.append("弱势行业")
    
    # 5. 龙虎榜评分 (10%)
    if longhu_signal == "强势":
        score += 10
        reasons.append("龙虎榜强势")
    elif longhu_signal == "弱势":
        score -= 5
    
    # 6. 标签热度评分 (5%)
    if tag_heat > 80:
        score += 5
        reasons.append("题材火热")
    elif tag_heat > 60:
        score += 3
    
    # === 决策建议 ===
    action = "持有"
    position_target = "维持"
    urgency = "正常"
    
    if score >= 70:
        if pnl_ratio < 0.1:
            action = "加仓"
            position_target = f"可增至{min(weight * 1.5, 0.15):.1%}"
            urgency = "积极"
        else:
            action = "持有"
            position_target = "维持当前"
            urgency = "观察"
    elif score >= 40:
        action = "持有"
        position_target = "维持当前"
        urgency = "正常"
    elif score >= 20:
        if pnl_ratio > 0.15:
            action = "减仓"
            position_target = f"减至{weight * 0.7:.1%}"
            urgency = "建议"
        else:
            action = "观望"
            position_target = "维持当前"
            urgency = "谨慎"
    else:
        if pnl_ratio < -0.08:
            action = "止损"
            position_target = "清仓"
            urgency = "立即"
        elif pnl_ratio > 0.2:
            action = "止盈"
            position_target = f"减至{weight * 0.5:.1%}"
            urgency = "建议"
        else:
            action = "减仓"
            position_target = f"减至{weight * 0.6:.1%}"
            urgency = "尽快"
    
    # 特殊情况处理
    if pnl_ratio < -0.15:  # 亏损超过15%
        action = "止损"
        urgency = "立即"
        reasons.insert(0, "亏损过大")
    elif pnl_ratio > 0.3 and score < 50:  # 盈利30%但信号转弱
        action = "止盈"
        urgency = "建议"
        reasons.insert(0, "高位获利了结")
    
    return {
        "综合评分": round(score, 1),
        "操作建议": action,
        "仓位目标": position_target,
        "紧急程度": urgency,
        "止损价": round(stop_loss, 2),
        "止盈目标1": round(take_profit_1, 2),
        "止盈目标2": round(take_profit_2, 2),
        "决策依据": "、".join(reasons[:3]) if reasons else "综合判断",
    }


def _calculate_risk_metrics(positions_df: pd.DataFrame) -> Dict[str, Any]:
    """计算风险指标"""
    if positions_df.empty:
        return {}
    
    total_value = pd.to_numeric(positions_df["市值"], errors="coerce").sum()
    total_cost = pd.to_numeric(positions_df["持仓成本"], errors="coerce").sum()
    
    # 最大单仓
    max_weight = pd.to_numeric(positions_df["权重"], errors="coerce").max()
    
    # 盈亏分布
    profit_stocks = positions_df[pd.to_numeric(positions_df["盈亏率"], errors="coerce") > 0]
    loss_stocks = positions_df[pd.to_numeric(positions_df["盈亏率"], errors="coerce") < 0]
    
    profit_count = len(profit_stocks)
    loss_count = len(loss_stocks)
    win_rate = profit_count / max(len(positions_df), 1)
    
    # 平均盈亏
    avg_profit = pd.to_numeric(profit_stocks["盈亏率"], errors="coerce").mean() if profit_count > 0 else 0
    avg_loss = pd.to_numeric(loss_stocks["盈亏率"], errors="coerce").mean() if loss_count > 0 else 0
    
    # 最大回撤风险
    max_loss_ratio = pd.to_numeric(positions_df["盈亏率"], errors="coerce").min()
    
    # 集中度风险
    top3_weight = pd.to_numeric(positions_df.nlargest(3, "权重")["权重"], errors="coerce").sum()
    
    # 风险评级
    risk_score = 0
    risk_factors = []
    
    if max_weight > 0.2:
        risk_score += 20
        risk_factors.append("单仓过重")
    if top3_weight > 0.6:
        risk_score += 15
        risk_factors.append("持仓集中")
    if win_rate < 0.4:
        risk_score += 20
        risk_factors.append("胜率偏低")
    if max_loss_ratio < -0.15:
        risk_score += 25
        risk_factors.append("存在深套")
    if avg_loss < -0.1 and abs(avg_loss) > avg_profit:
        risk_score += 20
        risk_factors.append("盈亏比不佳")
    
    if risk_score >= 60:
        risk_level = "高风险"
    elif risk_score >= 30:
        risk_level = "中风险"
    else:
        risk_level = "低风险"
    
    return {
        "风险等级": risk_level,
        "风险评分": risk_score,
        "风险因素": "、".join(risk_factors) if risk_factors else "无明显风险",
        "最大单仓": f"{max_weight:.1%}",
        "前三集中度": f"{top3_weight:.1%}",
        "胜率": f"{win_rate:.1%}",
        "盈利股数": profit_count,
        "亏损股数": loss_count,
        "平均盈利": f"{avg_profit:.1%}",
        "平均亏损": f"{avg_loss:.1%}",
        "最大亏损": f"{max_loss_ratio:.1%}",
    }


def analyze_holdings_enhanced(input_data, force_refresh: bool = False) -> Dict[str, Any]:
    """
    增强版持仓分析 - 整合市场多维度数据
    
    Args:
        input_data: CSV路径或DataFrame
        force_refresh: 是否强制刷新数据
        
    Returns:
        {
            'positions': 持仓明细DataFrame（含增强字段）,
            'summary': 概览指标,
            'risk_metrics': 风险指标,
            'recommendations': 操作建议列表,
            'meta': 元数据
        }
    """
    # 1. 基础持仓分析
    basic_result = analyze_holdings(input_data)
    positions_df = basic_result["positions"]
    summary = basic_result["summary"]
    
    if positions_df.empty:
        return {
            "positions": positions_df,
            "summary": summary,
            "risk_metrics": {},
            "recommendations": [],
            "meta": {"error": "持仓数据为空"}
        }
    
    # 2. 加载市场数据
    industry_df = _load_industry_data()
    longhu_df = _load_longhu_data(days=3)
    tag_df = _load_tag_data()
    
    # 3. 为每个持仓添加市场环境数据
    enhanced_data = []
    for idx, row in positions_df.iterrows():
        code = row["代码"]
        
        # 行业分析
        industry_info = _calculate_industry_strength(code, industry_df)
        
        # 龙虎榜分析
        longhu_info = _check_longhu_signal(code, longhu_df)
        
        # 标签分析
        tag_info = _check_tag_heat(code, tag_df)
        
        # 综合市场环境
        market_context = {
            **industry_info,
            **longhu_info,
            **tag_info,
        }
        
        # 计算交易建议
        advice = _calculate_position_advice(row, market_context)
        
        enhanced_data.append({
            **row.to_dict(),
            **market_context,
            **advice,
        })
    
    enhanced_df = pd.DataFrame(enhanced_data)
    
    # 4. 风险评估
    risk_metrics = _calculate_risk_metrics(enhanced_df)
    
    # 5. 生成优先操作建议
    recommendations = []
    
    # 立即止损
    urgent_stop = enhanced_df[
        (enhanced_df["紧急程度"] == "立即") & 
        (enhanced_df["操作建议"].isin(["止损", "止盈"]))
    ].sort_values("综合评分")
    
    for _, row in urgent_stop.iterrows():
        recommendations.append({
            "优先级": "🔴 紧急",
            "代码": row["代码"],
            "名称": row["名称"],
            "操作": row["操作建议"],
            "原因": row["决策依据"],
            "目标价": row.get("止损价") if row["操作建议"] == "止损" else row.get("止盈目标1"),
            "当前价": row["最新价"],
            "盈亏": f"{row['盈亏率']:.1%}",
        })
    
    # 建议加仓
    good_buy = enhanced_df[
        (enhanced_df["操作建议"] == "加仓") & 
        (enhanced_df["综合评分"] >= 70)
    ].sort_values("综合评分", ascending=False).head(3)
    
    for _, row in good_buy.iterrows():
        recommendations.append({
            "优先级": "🟢 机会",
            "代码": row["代码"],
            "名称": row["名称"],
            "操作": "加仓",
            "原因": row["决策依据"],
            "目标价": f"当前价附近",
            "当前价": row["最新价"],
            "评分": row["综合评分"],
        })
    
    # 建议减仓
    should_reduce = enhanced_df[
        (enhanced_df["操作建议"].isin(["减仓", "止盈"])) & 
        (enhanced_df["紧急程度"] == "建议")
    ].sort_values("综合评分").head(3)
    
    for _, row in should_reduce.iterrows():
        recommendations.append({
            "优先级": "🟡 建议",
            "代码": row["代码"],
            "名称": row["名称"],
            "操作": row["操作建议"],
            "原因": row["决策依据"],
            "目标价": row.get("止盈目标1", "-"),
            "当前价": row["最新价"],
            "盈亏": f"{row['盈亏率']:.1%}",
        })
    
    # 6. 更新汇总信息
    summary.update({
        "风险等级": risk_metrics.get("风险等级", "-"),
        "待处理操作": len(recommendations),
        "数据来源": {
            "行业数据": not industry_df.empty,
            "龙虎榜数据": not longhu_df.empty,
            "标签数据": not tag_df.empty,
        }
    })
    
    return {
        "positions": enhanced_df,
        "summary": summary,
        "risk_metrics": risk_metrics,
        "recommendations": recommendations,
        "meta": {
            "timestamp": datetime.now().isoformat(),
            "total_stocks": len(enhanced_df),
            "data_sources": {
                "industry": len(industry_df),
                "longhu": len(longhu_df),
                "tags": len(tag_df),
            }
        }
    }


if __name__ == "__main__":
    # 测试示例
    import io
    csv_data = """代码,数量,成本价
600000,1000,10.50
000858,500,120.00
600519,100,1800.00"""
    
    result = analyze_holdings_enhanced(pd.read_csv(io.StringIO(csv_data)))
    
    print("=== 持仓概览 ===")
    for k, v in result["summary"].items():
        print(f"{k}: {v}")
    
    print("\n=== 风险指标 ===")
    for k, v in result["risk_metrics"].items():
        print(f"{k}: {v}")
    
    print("\n=== 操作建议 ===")
    for rec in result["recommendations"]:
        print(f"{rec['优先级']} {rec['代码']} {rec['名称']}: {rec['操作']} - {rec['原因']}")
















