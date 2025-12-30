"""
Top300 评分系统 - 示例 01: 基础评分
================================================================
这个示例展示如何对持仓进行基础评分
"""

import pandas as pd
from aqquant.scoring.top300_integration import Top300DataIntegrator, Top300ReportGenerator


def example_basic_scoring():
    """
    示例: 基础评分 - 对持仓进行三维评分
    场景: 你有一个小型投资组合，想了解每只股票的价值
    """
    print("\n" + "="*80)
    print("示例: 基础评分 - 对持仓进行三维评分")
    print("="*80)
    
    # 你的持仓数据
    holdings = pd.DataFrame({
        "code": ["000001", "000002", "000858", "600000", "600036"],
        "name": ["平安银行", "万科A", "五粮液", "浦发银行", "招商银行"],
        "holding_pct": [0.08, 0.10, 0.06, 0.05, 0.07],
        "holding_days": [45, 30, 60, 15, 90],
    })
    
    # 市场快照数据
    market_data = pd.DataFrame({
        "代码": ["000001", "000002", "000858", "600000", "600036"],
        "名称": ["平安银行", "万科A", "五粮液", "浦发银行", "招商银行"],
        "涨跌幅": [2.5, -1.2, 3.8, 1.5, 2.2],
        "主力净流入": [1.2e8, -5e7, 2.5e8, 8e7, 1.5e8],
        "换手率": [0.025, 0.015, 0.035, 0.012, 0.020],
        "成交额": [5.2e8, 3.1e8, 8.5e8, 2.3e8, 4.8e8],
    })
    
    # 题材映射
    themes_map = {
        "000001": ["金融", "大金融", "银行"],
        "000002": ["房地产", "大消费"],
        "000858": ["白酒", "消费", "大消费"],
        "600000": ["金融", "大金融", "银行"],
        "600036": ["金融", "大金融", "银行"],
    }
    
    # 集成数据
    integrator = Top300DataIntegrator()
    result = integrator.integrate(
        holdings=holdings,
        market_data=market_data,
        themes_map=themes_map,
        use_shenwan=False,  # 示例中不使用申万数据
    )
    
    # 输出结果
    print("\n【评分摘要】")
    summary = result["summary"]
    print(f"总持仓数: {summary['total_holdings']}")
    print(f"平均综合评分: {summary['avg_composite_score']:.1f}")
    print(f"强势持仓: {summary['strong_count']} 只")
    print(f"转强/观察: {summary['watch_count']} 只")
    print(f"回避: {summary['avoid_count']} 只")
    
    print("\n【持仓评分排行 Top 5】")
    stock_scores = result["dataframes"]["stock_scores"]
    print(stock_scores[["code", "name", "holding_pct", "holding_days", "composite_score", "signal"]].head())
    
    print("\n【行业机会分析】")
    industry_opps = result["dataframes"]["industry_opps"]
    if not industry_opps.empty:
        print(industry_opps[["industry", "opportunity_score", "holding_count", "recommendation"]].head())
    
    print("\n【题材热点分析】")
    theme_opps = result["dataframes"]["theme_opps"]
    if not theme_opps.empty:
        print(theme_opps[["theme", "opportunity_score", "holding_count", "recommendation"]].head())
    
    return result


if __name__ == "__main__":
    result = example_basic_scoring()
    
    # 生成文本报告
    print("\n" + "="*80)
    print("生成文本报告")
    print("="*80)
    report = Top300ReportGenerator.generate_text_report(result)
    print(report)

