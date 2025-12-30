"""
持仓分析系统 - 完整示例脚本

演示如何使用新的持仓分析系统进行专业级投研分析。

运行方式:
    python -m aqquant.portfolio.example_analysis
"""

import pandas as pd
from aqquant.portfolio import PortfolioAnalyzer, analyze_holdings
import json


def example_1_basic_analysis():
    """示例1: 基础持仓分析"""
    print("\n" + "="*80)
    print("示例1: 基础持仓分析")
    print("="*80)
    
    # 创建示例持仓数据
    holdings_data = pd.DataFrame({
        '代码': ['600703', '300750', '000858', '600519', '000651'],
        '数量': [1000, 200, 500, 100, 800],
        '成本价': [22.5, 148, 120, 1800, 35]
    })
    
    print("\n输入持仓数据:")
    print(holdings_data.to_string(index=False))
    
    # 执行分析
    analyzer = PortfolioAnalyzer(holdings_data)
    result = analyzer.analyze()
    
    # 显示持仓明细
    print("\n持仓明细分析:")
    positions = result['positions']
    display_cols = ['代码', '名称', '数量', '成本价', '最新价', '盈亏率', '权重', '趋势', '强弱', '风险评分', '建议']
    print(positions[[c for c in display_cols if c in positions.columns]].to_string())
    
    # 显示持仓总结
    print("\n持仓总结:")
    summary = result['summary']
    print(f"  总市值: ¥{summary['总市值']:,.0f}")
    print(f"  总成本: ¥{summary['总成本']:,.0f}")
    print(f"  总盈亏: ¥{summary['总盈亏']:,.0f}")
    print(f"  总盈亏率: {summary['总盈亏率']:.2%}")
    print(f"  持仓数量: {summary['持仓数量']}只")
    print(f"  强势个股: {summary['强势个股']}只")
    print(f"  弱势个股: {summary['弱势个股']}只")
    print(f"  高风险个股: {summary['高风险个股']}只")
    print(f"  最大单票: {summary['最大单票']} ({summary['最大单票权重']:.2%})")


def example_2_risk_analysis():
    """示例2: 风险分析"""
    print("\n" + "="*80)
    print("示例2: 风险分析")
    print("="*80)
    
    holdings_data = pd.DataFrame({
        '代码': ['600703', '300750', '000858', '600519', '000651'],
        '数量': [1000, 200, 500, 100, 800],
        '成本价': [22.5, 148, 120, 1800, 35]
    })
    
    analyzer = PortfolioAnalyzer(holdings_data)
    result = analyzer.analyze()
    
    positions = result['positions']
    
    # 筛选高风险个股
    print("\n高风险个股（风险评分 ≤ 40）:")
    high_risk = positions[positions['风险评分'] <= 40]
    if not high_risk.empty:
        print(high_risk[['代码', '名称', '风险评分', '趋势', '强弱', '建议']].to_string())
    else:
        print("  无高风险个股")
    
    # 筛选中风险个股
    print("\n中风险个股（40 < 风险评分 < 60）:")
    mid_risk = positions[(positions['风险评分'] > 40) & (positions['风险评分'] < 60)]
    if not mid_risk.empty:
        print(mid_risk[['代码', '名称', '风险评分', '趋势', '强弱', '建议']].to_string())
    else:
        print("  无中风险个股")
    
    # 筛选低风险个股
    print("\n低风险个股（风险评分 ≥ 60）:")
    low_risk = positions[positions['风险评分'] >= 60]
    if not low_risk.empty:
        print(low_risk[['代码', '名称', '风险评分', '趋势', '强弱', '建议']].to_string())
    else:
        print("  无低风险个股")


def example_3_trend_analysis():
    """示例3: 趋势分析"""
    print("\n" + "="*80)
    print("示例3: 趋势分析")
    print("="*80)
    
    holdings_data = pd.DataFrame({
        '代码': ['600703', '300750', '000858', '600519', '000651'],
        '数量': [1000, 200, 500, 100, 800],
        '成本价': [22.5, 148, 120, 1800, 35]
    })
    
    analyzer = PortfolioAnalyzer(holdings_data)
    result = analyzer.analyze()
    
    positions = result['positions']
    
    # 按趋势分类
    print("\n强趋势个股:")
    strong = positions[positions['趋势'] == '强趋势']
    if not strong.empty:
        print(strong[['代码', '名称', '趋势', '强弱', '盈亏率', '建议']].to_string())
    else:
        print("  无强趋势个股")
    
    print("\n震荡个股:")
    shake = positions[positions['趋势'] == '震荡']
    if not shake.empty:
        print(shake[['代码', '名称', '趋势', '强弱', '盈亏率', '建议']].to_string())
    else:
        print("  无震荡个股")
    
    print("\n弱趋势个股:")
    weak = positions[positions['趋势'] == '弱趋势']
    if not weak.empty:
        print(weak[['代码', '名称', '趋势', '强弱', '盈亏率', '建议']].to_string())
    else:
        print("  无弱趋势个股")


def example_4_strength_analysis():
    """示例4: 强弱分析"""
    print("\n" + "="*80)
    print("示例4: 强弱分析（相对大盘）")
    print("="*80)
    
    holdings_data = pd.DataFrame({
        '代码': ['600703', '300750', '000858', '600519', '000651'],
        '数量': [1000, 200, 500, 100, 800],
        '成本价': [22.5, 148, 120, 1800, 35]
    })
    
    analyzer = PortfolioAnalyzer(holdings_data)
    result = analyzer.analyze()
    
    positions = result['positions']
    
    # 按强弱分类
    print("\n强势个股（相对大盘）:")
    strong = positions[positions['强弱'] == '强势']
    if not strong.empty:
        print(strong[['代码', '名称', '强弱', '趋势', 'Alpha_7d', '建议']].to_string())
    else:
        print("  无强势个股")
    
    print("\n平势个股:")
    flat = positions[positions['强弱'] == '平']
    if not flat.empty:
        print(flat[['代码', '名称', '强弱', '趋势', 'Alpha_7d', '建议']].to_string())
    else:
        print("  无平势个股")
    
    print("\n弱势个股:")
    weak = positions[positions['强弱'] == '弱势']
    if not weak.empty:
        print(weak[['代码', '名称', '强弱', '趋势', 'Alpha_7d', '建议']].to_string())
    else:
        print("  无弱势个股")


def example_5_rebalance_suggestions():
    """示例5: 调仓建议"""
    print("\n" + "="*80)
    print("示例5: 自动调仓建议")
    print("="*80)
    
    holdings_data = pd.DataFrame({
        '代码': ['600703', '300750', '000858', '600519', '000651'],
        '数量': [1000, 200, 500, 100, 800],
        '成本价': [22.5, 148, 120, 1800, 35]
    })
    
    analyzer = PortfolioAnalyzer(holdings_data)
    result = analyzer.analyze()
    
    suggestions = result['suggestions']
    
    print(f"\n是否需要调仓: {'是' if suggestions['rebalance_needed'] else '否'}")
    
    if suggestions['suggestions']:
        print("\n调仓建议:")
        for i, suggestion in enumerate(suggestions['suggestions'], 1):
            level_text = {
                'high': '⚠️  高',
                'medium': '⚠️  中',
                'low': 'ℹ️  低'
            }.get(suggestion['level'], suggestion['level'])
            
            print(f"\n  {i}. [{suggestion['type']}] (优先级: {level_text})")
            print(f"     {suggestion['message']}")
    else:
        print("\n暂无调仓建议")


def example_6_portfolio_structure():
    """示例6: 持仓结构分析"""
    print("\n" + "="*80)
    print("示例6: 持仓结构分析")
    print("="*80)
    
    holdings_data = pd.DataFrame({
        '代码': ['600703', '300750', '000858', '600519', '000651'],
        '数量': [1000, 200, 500, 100, 800],
        '成本价': [22.5, 148, 120, 1800, 35]
    })
    
    analyzer = PortfolioAnalyzer(holdings_data)
    result = analyzer.analyze()
    
    summary = result['summary']
    positions = result['positions']
    
    # 权重分布
    print("\n单票权重分布:")
    for _, row in positions.iterrows():
        code = row['代码']
        name = row['名称']
        weight = row['权重']
        print(f"  {name}({code}): {weight:.2%}")
    
    print(f"\n最大单票权重: {summary['最大单票权重']:.2%} (建议不超过25%)")
    
    # 行业分布
    print("\n行业分布:")
    if summary['行业分布']:
        for industry, count in summary['行业分布'].items():
            pct = count / summary['持仓数量']
            print(f"  {industry}: {count}只 ({pct:.1%})")
    else:
        print("  无行业分布数据")
    
    # 趋势分布
    print("\n趋势分布:")
    print(f"  强趋势: {summary['强势个股']}只 ({summary['强势个股']/summary['持仓数量']:.1%})")
    print(f"  弱趋势: {summary['弱势个股']}只 ({summary['弱势个股']/summary['持仓数量']:.1%})")
    print(f"  高风险: {summary['高风险个股']}只 ({summary['高风险个股']/summary['持仓数量']:.1%})")


def example_7_export_results():
    """示例7: 导出分析结果"""
    print("\n" + "="*80)
    print("示例7: 导出分析结果")
    print("="*80)
    
    holdings_data = pd.DataFrame({
        '代码': ['600703', '300750', '000858', '600519', '000651'],
        '数量': [1000, 200, 500, 100, 800],
        '成本价': [22.5, 148, 120, 1800, 35]
    })
    
    analyzer = PortfolioAnalyzer(holdings_data)
    result = analyzer.analyze()
    
    # 导出为CSV
    print("\n导出持仓明细为CSV:")
    csv_file = '/tmp/portfolio_analysis.csv'
    result['positions'].to_csv(csv_file, index=False)
    print(f"  已保存到: {csv_file}")
    
    # 导出为JSON
    print("\n导出分析结果为JSON:")
    json_file = '/tmp/portfolio_analysis.json'
    export_data = {
        'summary': result['summary'],
        'suggestions': result['suggestions'],
        'meta': result['meta']
    }
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)
    print(f"  已保存到: {json_file}")


def main():
    """运行所有示例"""
    print("\n" + "="*80)
    print("持仓分析系统 - 完整示例")
    print("="*80)
    
    try:
        example_1_basic_analysis()
    except Exception as e:
        print(f"示例1执行失败: {e}")
    
    try:
        example_2_risk_analysis()
    except Exception as e:
        print(f"示例2执行失败: {e}")
    
    try:
        example_3_trend_analysis()
    except Exception as e:
        print(f"示例3执行失败: {e}")
    
    try:
        example_4_strength_analysis()
    except Exception as e:
        print(f"示例4执行失败: {e}")
    
    try:
        example_5_rebalance_suggestions()
    except Exception as e:
        print(f"示例5执行失败: {e}")
    
    try:
        example_6_portfolio_structure()
    except Exception as e:
        print(f"示例6执行失败: {e}")
    
    try:
        example_7_export_results()
    except Exception as e:
        print(f"示例7执行失败: {e}")
    
    print("\n" + "="*80)
    print("所有示例执行完成！")
    print("="*80 + "\n")


if __name__ == '__main__':
    main()

