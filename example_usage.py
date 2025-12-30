"""
高级分析系统 - 实战示例脚本
演示如何在实际交易中使用各个分析功能
"""

from advanced_analysis import AdvancedAnalysis
import pandas as pd


def example_1_find_dragons():
    """
    示例1：找龙头股票
    场景：早盘9:30开盘后，快速找到龙1/龙2/龙3
    """
    print("\n" + "="*80)
    print("【示例1】早盘找龙头 - 龙头接力策略")
    print("="*80)
    
    analyzer = AdvancedAnalysis()
    
    # 识别龙头
    dragons = analyzer.identify_dragon_stocks(top_n=30)
    
    if dragons is not None and len(dragons) >= 3:
        # 获取龙1、龙2、龙3
        dragon1 = dragons.iloc[0]
        dragon2 = dragons.iloc[1]
        dragon3 = dragons.iloc[2]
        
        print("\n【龙头接力策略】")
        print(f"龙1: {dragon1['名称']} ({dragon1['代码']}) - 涨幅{dragon1['涨跌幅']:.2f}%")
        print(f"  → 最强龙头，可考虑快速介入")
        print(f"  → 设置止损：-3%")
        print(f"  → 目标：跟随龙1上升")
        
        print(f"\n龙2: {dragon2['名称']} ({dragon2['代码']}) - 涨幅{dragon2['涨跌幅']:.2f}%")
        print(f"  → 次强龙头，可能跟随龙1")
        print(f"  → 等待龙1稳定后介入")
        print(f"  → 风险：可能被龙1压制")
        
        print(f"\n龙3: {dragon3['名称']} ({dragon3['代码']}) - 涨幅{dragon3['涨跌幅']:.2f}%")
        print(f"  → 第三龙头，可能接力龙2")
        print(f"  → 等待龙1/龙2见顶后介入")
        print(f"  → 风险：最后接力，可能被套")


def example_2_find_opportunities():
    """
    示例2：发现机会股票
    场景：午盘11:30-14:00，找有明确信号的股票
    """
    print("\n" + "="*80)
    print("【示例2】午盘找机会 - 机会确认策略")
    print("="*80)
    
    analyzer = AdvancedAnalysis()
    
    # 获取机会标识
    opportunities = analyzer.get_opportunity_signals(top_n=15)
    
    if opportunities is not None and len(opportunities) > 0:
        print("\n【机会确认策略】")
        print("优先级排序：")
        print("1. 强势上升 + 资金关注 = 最高概率 ⭐⭐⭐")
        print("2. 强势上升 + 量价配合 = 高概率 ⭐⭐")
        print("3. 抄底机会 + 资金关注 = 中概率 ⭐")
        
        # 分析前5个机会
        print("\n【前5个机会详解】")
        for idx, opp in opportunities.head(5).iterrows():
            print(f"\n{idx+1}. {opp['名称']} ({opp['代码']})")
            print(f"   涨跌幅: {opp['涨跌幅']:.2f}%")
            print(f"   信号: {opp['信号']}")
            print(f"   机会分数: {opp['机会分数']}")
            
            # 根据信号给出建议
            if '强势上升' in opp['信号'] and '资金关注' in opp['信号']:
                print(f"   建议: 🟢 强烈关注，可考虑介入")
            elif '强势上升' in opp['信号']:
                print(f"   建议: 🟡 中等关注，等待确认")
            elif '抄底机会' in opp['信号']:
                print(f"   建议: 🔵 低位布局，分批介入")


def example_3_industry_analysis():
    """
    示例3：行业轮动分析
    场景：收盘后分析，为明天的交易做准备
    """
    print("\n" + "="*80)
    print("【示例3】行业轮动 - 行业龙头策略")
    print("="*80)
    
    analyzer = AdvancedAnalysis()
    
    # 获取行业分析
    industries = analyzer.get_industry_analysis()
    
    if industries is not None and len(industries) > 0:
        print("\n【行业轮动策略】")
        print("步骤1: 找表现最好的行业")
        print("步骤2: 在该行业中找龙头")
        print("步骤3: 龙头 + 行业强势 = 最高概率")
        
        print("\n【明天的交易计划】")
        top_industry = industries.iloc[0]
        print(f"表现最好的行业: {top_industry['行业名称']}")
        print(f"平均涨幅: {top_industry['平均涨幅']:.2f}%")
        print(f"股票数: {top_industry['股票数']}")
        
        print(f"\n建议:")
        print(f"1. 明天重点关注 {top_industry['行业名称']} 行业")
        print(f"2. 在该行业中找龙头股票")
        print(f"3. 优先选择龙头 + 行业强势的组合")


def example_4_top300_analysis():
    """
    示例4：TOP300分析
    场景：了解市场全貌，找大市值龙头
    """
    print("\n" + "="*80)
    print("【示例4】TOP300分析 - 市值龙头策略")
    print("="*80)
    
    analyzer = AdvancedAnalysis()
    
    # 获取TOP300
    top300 = analyzer.get_top300_analysis()
    
    if top300 is not None and len(top300) > 0:
        print("\n【市值龙头策略】")
        
        # 按市值等级分析
        print("\n市值分布:")
        market_cap_dist = top300['市值等级'].value_counts()
        for cap_type, count in market_cap_dist.items():
            print(f"  {cap_type}: {count}只")
        
        # 找超大市值龙头
        mega_cap = top300[top300['市值等级'] == '超大市值'].nlargest(5, '涨跌幅')
        if len(mega_cap) > 0:
            print("\n【超大市值龙头】(最稳定)")
            print(mega_cap[['代码', '名称', '涨跌幅', '振幅']].head(3).to_string(index=False))
        
        # 找大市值龙头
        large_cap = top300[top300['市值等级'] == '大市值'].nlargest(5, '涨跌幅')
        if len(large_cap) > 0:
            print("\n【大市值龙头】(平衡)")
            print(large_cap[['代码', '名称', '涨跌幅', '振幅']].head(3).to_string(index=False))
        
        # 找中市值龙头
        mid_cap = top300[top300['市值等级'] == '中市值'].nlargest(5, '涨跌幅')
        if len(mid_cap) > 0:
            print("\n【中市值龙头】(波动大)")
            print(mid_cap[['代码', '名称', '涨跌幅', '振幅']].head(3).to_string(index=False))


def example_5_combined_analysis():
    """
    示例5：综合分析
    场景：结合多个分析工具，做出最终决策
    """
    print("\n" + "="*80)
    print("【示例5】综合分析 - 完整交易决策流程")
    print("="*80)
    
    analyzer = AdvancedAnalysis()
    
    print("\n【完整交易决策流程】")
    print("\n第1步: 了解市场全貌")
    print("  → 运行 get_top300_analysis()")
    print("  → 了解市场整体走势")
    
    print("\n第2步: 找行业龙头")
    print("  → 运行 get_industry_analysis()")
    print("  → 找表现最好的行业")
    
    print("\n第3步: 找股票龙头")
    print("  → 运行 identify_dragon_stocks()")
    print("  → 找龙1/龙2/龙3")
    
    print("\n第4步: 确认机会")
    print("  → 运行 get_opportunity_signals()")
    print("  → 找有明确信号的股票")
    
    print("\n第5步: 做出决策")
    print("  条件1: 龙头股票")
    print("  条件2: 所在行业强势")
    print("  条件3: 有明确机会信号")
    print("  条件4: 资金流入明显")
    print("  → 满足3个以上 = 高概率机会")
    
    print("\n第6步: 风险控制")
    print("  → 设置止损: -3%")
    print("  → 控制仓位: < 5%")
    print("  → 设置目标: +5-10%")


def example_6_daily_routine():
    """
    示例6：每日例行分析
    场景：建立每日分析流程
    """
    print("\n" + "="*80)
    print("【示例6】每日例行分析 - 建立交易纪律")
    print("="*80)
    
    print("\n【每日分析时间表】")
    print("\n9:20 - 9:30 (开盘前)")
    print("  [ ] 检查昨日龙头表现")
    print("  [ ] 准备交易计划")
    
    print("\n9:30 - 10:00 (开盘后)")
    print("  [ ] 运行 identify_dragon_stocks()")
    print("  [ ] 找龙1，快速介入")
    print("  [ ] 设置止损")
    
    print("\n11:30 - 12:00 (午盘前)")
    print("  [ ] 运行 get_opportunity_signals()")
    print("  [ ] 找龙2/龙3接力机会")
    print("  [ ] 观察龙1表现")
    
    print("\n14:00 - 14:30 (午盘后)")
    print("  [ ] 运行 get_industry_analysis()")
    print("  [ ] 分析行业轮动")
    print("  [ ] 为明天做准备")
    
    print("\n15:00 - 15:30 (收盘后)")
    print("  [ ] 总结今日交易")
    print("  [ ] 分析龙头表现")
    print("  [ ] 记录机会")
    
    print("\n晚上 (收盘后)")
    print("  [ ] 运行完整分析")
    print("  [ ] 为明天制定计划")
    print("  [ ] 复盘今日交易")


def main():
    """运行所有示例"""
    
    print("\n" + "="*80)
    print("【高级分析系统 - 实战示例】")
    print("="*80)
    
    # 运行示例
    try:
        example_1_find_dragons()
        example_2_find_opportunities()
        example_3_industry_analysis()
        example_4_top300_analysis()
        example_5_combined_analysis()
        example_6_daily_routine()
        
        print("\n" + "="*80)
        print("【所有示例完成】")
        print("="*80)
        print("\n💡 提示:")
        print("1. 根据你的交易风格选择合适的策略")
        print("2. 建立每日分析流程，保持纪律")
        print("3. 始终记住：风险控制第一")
        print("4. 不要追高，等待确认后再介入")
        print("5. 设置止损，保护本金")
        
    except Exception as e:
        print(f"\n[错误] 示例运行失败: {e}")
        print("请检查:")
        print("1. akshare 是否已安装")
        print("2. 网络连接是否正常")
        print("3. 市场是否开盘")


if __name__ == "__main__":
    main()

