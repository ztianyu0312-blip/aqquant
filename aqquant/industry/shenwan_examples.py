"""
涨停/炸板/龙虎榜 使用示例

包含以下功能的完整使用案例：
1. 涨停板深度分析
2. 炸板风险检测
3. 龙虎榜数据分析
4. 综合分析（三合一）
"""

from aqquant.industry.shenwan import (
    analyze_limit_up_details,
    detect_board_break,
    analyze_longhu_board,
    analyze_limit_up_comprehensive,
)
import pandas as pd


def example_1_limit_up_analysis():
    """
    示例1：涨停板深度分析
    
    分析所有涨停股的：
    - 涨停原因（题材驱动/资金驱动/技术面）
    - 涨停强度（极强/强/中等/弱）
    - 涨停类型（开盘即涨停/盘中涨停/尾盘涨停）
    """
    print("=" * 60)
    print("示例1：涨停板深度分析")
    print("=" * 60)
    
    # 分析全市场涨停股
    result = analyze_limit_up_details(
        industry_name=None,  # 不限制行业
        stock_codes=None,    # 不限制股票
        force_refresh=False,
        ttl=30.0,
    )
    
    # 涨停股详情
    limit_up_stocks = result["limit_up_stocks"]
    print(f"\n📊 涨停股总数：{result['summary']['total_count']}")
    print(f"📈 平均涨停强度：{result['summary']['avg_strength']}")
    print(f"🎯 主要涨停原因：{result['summary']['strongest_reason']}")
    print(f"📋 涨停原因分布：{result['summary']['reason_distribution']}")
    
    if not limit_up_stocks.empty:
        print("\n涨停股Top5（按强度排序）：")
        print(limit_up_stocks[["代码", "名称", "涨跌幅", "涨停原因", "涨停强度", "详情"]].head(5).to_string())
    
    # 按原因分类
    print("\n涨停原因分类：")
    for reason in result["summary"]["reason_distribution"].keys():
        reason_stocks = limit_up_stocks[limit_up_stocks["涨停原因"] == reason]
        print(f"\n{reason}（{len(reason_stocks)}只）：")
        if not reason_stocks.empty:
            print(reason_stocks[["代码", "名称", "原因置信度"]].head(3).to_string())


def example_2_board_break_detection():
    """
    示例2：炸板风险检测
    
    检测涨停股的炸板风险：
    - 风险等级（极高/高/中/低/极低）
    - 风险因素分析
    - 投资建议
    """
    print("\n" + "=" * 60)
    print("示例2：炸板风险检测")
    print("=" * 60)
    
    # 检测全市场炸板风险
    result = detect_board_break(
        stock_codes=None,
        industry_name=None,
        force_refresh=False,
        ttl=30.0,
    )
    
    print(f"\n⚠️ 高风险炸板股：{result['summary']['high_risk_count']}只")
    print(f"✅ 安全涨停股：{result['summary']['safe_count']}只")
    print(f"📊 平均风险评分：{result['summary']['avg_risk_score']}/100")
    
    # 高风险股票
    if not result["at_risk"].empty:
        print("\n🔴 高风险炸板股（需要警惕）：")
        print(result["at_risk"][["代码", "名称", "风险等级", "风险评分", "预测"]].head(5).to_string())
    
    # 安全股票
    if not result["safe"].empty:
        print("\n🟢 安全涨停股（相对稳定）：")
        print(result["safe"][["代码", "名称", "风险等级", "风险评分", "预测"]].head(5).to_string())


def example_3_longhu_board_analysis():
    """
    示例3：龙虎榜数据分析
    
    分析龙虎榜的：
    - 买入主导/卖出主导/平衡股票
    - 机构/游资/自营席位分布
    - 成交额排名
    """
    print("\n" + "=" * 60)
    print("示例3：龙虎榜数据分析")
    print("=" * 60)
    
    # 分析龙虎榜
    result = analyze_longhu_board(
        date=None,  # 默认今日
        top_n=20,   # 前20条
        force_refresh=False,
        ttl=30.0,
    )
    
    print(f"\n📊 龙虎榜股票数：{result['summary']['total_stocks']}")
    print(f"📈 平均换手率：{result['summary']['avg_turnover']}%")
    print(f"🟢 买入主导：{result['summary']['buy_dominant_count']}只")
    print(f"🔴 卖出主导：{result['summary']['sell_dominant_count']}只")
    print(f"⚪ 买卖平衡：{result['summary']['balanced_count']}只")
    
    # 买入主导的股票
    if result["direction_analysis"]["buy_dominant"]:
        print("\n🟢 买入主导的股票（机构看好）：")
        for stock in result["direction_analysis"]["buy_dominant"][:5]:
            print(f"  • {stock}")
    
    # 卖出主导的股票
    if result["direction_analysis"]["sell_dominant"]:
        print("\n🔴 卖出主导的股票（需要警惕）：")
        for stock in result["direction_analysis"]["sell_dominant"][:5]:
            print(f"  • {stock}")
    
    # 席位分析
    if not result["seat_analysis"].empty:
        print("\n席位类型分布：")
        seat_type_dist = result["seat_analysis"]["席位类型"].value_counts()
        for seat_type, count in seat_type_dist.items():
            print(f"  {seat_type}：{count}个")


def example_4_comprehensive_analysis():
    """
    示例4：综合分析（涨停 + 炸板 + 龙虎榜）
    
    一次性获取三个维度的分析：
    - 涨停板分析
    - 炸板风险
    - 龙虎榜数据
    - 自动生成投资建议
    """
    print("\n" + "=" * 60)
    print("示例4：综合分析（涨停 + 炸板 + 龙虎榜）")
    print("=" * 60)
    
    # 综合分析
    result = analyze_limit_up_comprehensive(
        industry_name=None,      # 不限制行业
        stock_codes=None,        # 不限制股票
        include_longhu=True,     # 包含龙虎榜
        force_refresh=False,
        ttl=30.0,
    )
    
    # 涨停分析
    print("\n【涨停板分析】")
    print(f"涨停股数：{result['limit_up']['summary'].get('total_count', 0)}只")
    print(f"平均强度：{result['limit_up']['summary'].get('avg_strength', 0)}")
    print(f"主要原因：{result['limit_up']['summary'].get('strongest_reason', '无')}")
    
    # 炸板风险
    print("\n【炸板风险检测】")
    print(f"高风险股：{result['board_break_risk']['summary'].get('high_risk_count', 0)}只")
    print(f"安全股：{result['board_break_risk']['summary'].get('safe_count', 0)}只")
    print(f"平均风险：{result['board_break_risk']['summary'].get('avg_risk_score', 0)}/100")
    
    # 龙虎榜
    print("\n【龙虎榜分析】")
    print(f"龙虎榜股票：{result['longhu_board']['summary'].get('total_stocks', 0)}只")
    print(f"买入主导：{result['longhu_board']['summary'].get('buy_dominant_count', 0)}只")
    print(f"卖出主导：{result['longhu_board']['summary'].get('sell_dominant_count', 0)}只")
    
    # 投资建议
    print("\n【投资建议】")
    if result["recommendations"]:
        for i, rec in enumerate(result["recommendations"], 1):
            print(f"{i}. {rec}")
    else:
        print("暂无建议")


def example_5_industry_analysis():
    """
    示例5：特定行业的涨停分析
    
    分析某个行业的涨停情况
    """
    print("\n" + "=" * 60)
    print("示例5：特定行业的涨停分析")
    print("=" * 60)
    
    industry_name = "电子"  # 修改为实际行业名称
    
    # 分析特定行业的涨停股
    result = analyze_limit_up_details(
        industry_name=industry_name,
        stock_codes=None,
        force_refresh=False,
        ttl=30.0,
    )
    
    print(f"\n【{industry_name}行业涨停分析】")
    print(f"涨停股数：{result['summary']['total_count']}只")
    
    if not result["limit_up_stocks"].empty:
        print(f"\n涨停股详情：")
        print(result["limit_up_stocks"][["代码", "名称", "涨跌幅", "涨停原因", "涨停强度"]].to_string())


def example_6_specific_stocks_analysis():
    """
    示例6：特定股票的炸板风险分析
    
    分析某些特定股票的炸板风险
    """
    print("\n" + "=" * 60)
    print("示例6：特定股票的炸板风险分析")
    print("=" * 60)
    
    stock_codes = ["000001", "000002", "600000"]  # 修改为实际股票代码
    
    # 分析特定股票的炸板风险
    result = detect_board_break(
        stock_codes=stock_codes,
        industry_name=None,
        force_refresh=False,
        ttl=30.0,
    )
    
    print(f"\n【特定股票炸板风险分析】")
    print(f"高风险股：{result['summary']['high_risk_count']}只")
    print(f"安全股：{result['summary']['safe_count']}只")
    
    if not result["at_risk"].empty:
        print(f"\n高风险股详情：")
        print(result["at_risk"][["代码", "名称", "风险等级", "风险评分", "风险因素"]].to_string())
    
    if not result["safe"].empty:
        print(f"\n安全股详情：")
        print(result["safe"][["代码", "名称", "风险等级", "风险评分"]].to_string())


if __name__ == "__main__":
    # 运行所有示例
    try:
        example_1_limit_up_analysis()
    except Exception as e:
        print(f"示例1错误：{e}")
    
    try:
        example_2_board_break_detection()
    except Exception as e:
        print(f"示例2错误：{e}")
    
    try:
        example_3_longhu_board_analysis()
    except Exception as e:
        print(f"示例3错误：{e}")
    
    try:
        example_4_comprehensive_analysis()
    except Exception as e:
        print(f"示例4错误：{e}")
    
    try:
        example_5_industry_analysis()
    except Exception as e:
        print(f"示例5错误：{e}")
    
    try:
        example_6_specific_stocks_analysis()
    except Exception as e:
        print(f"示例6错误：{e}")

