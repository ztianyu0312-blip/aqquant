"""
量化工具使用示例
包含多个实用场景的代码示例
"""

from quant_tool import QuantTool
from advanced_analysis import AdvancedAnalysis
import pandas as pd


def example_1_basic_analysis():
    """示例1: 基础分析 - 全市场概览"""
    print("\n" + "="*80)
    print("【示例1】基础分析 - 全市场概览")
    print("="*80 + "\n")
    
    tool = QuantTool()
    
    # 获取全市场汇总
    tool.get_market_summary()
    
    # 获取尾盘抢筹Top 10
    tool.get_top_inflow(top_n=10)
    
    # 获取主力出逃Top 10
    tool.get_top_outflow(top_n=10)


def example_2_sector_analysis():
    """示例2: 板块分析 - 多板块对比"""
    print("\n" + "="*80)
    print("【示例2】板块分析 - 多板块对比")
    print("="*80 + "\n")
    
    tool = QuantTool()
    
    # 分析多个板块
    sectors = ['电子', '医药', '金融', '房地产', '消费']
    
    for sector in sectors:
        tool.get_sector_analysis(sector)


def example_3_smart_filtering():
    """示例3: 智能筛选 - 多条件组合"""
    print("\n" + "="*80)
    print("【示例3】智能筛选 - 多条件组合")
    print("="*80 + "\n")
    
    tool = QuantTool()
    
    # 场景A: 强势股 - 净流入>1亿且涨幅>2%
    print("\n场景A: 强势股（净流入>1亿且涨幅>2%）")
    strong_stocks = tool.filter_by_criteria(min_inflow=1, min_increase=2)
    
    # 场景B: 温和上升 - 净流入>0.2亿且涨幅在0-3%
    print("\n场景B: 温和上升（净流入>0.2亿且涨幅0-3%）")
    moderate_stocks = tool.filter_by_criteria(min_inflow=0.2, min_increase=0, max_increase=3)
    
    # 场景C: 低吸机会 - 净流入>0.5亿且跌幅>-2%
    print("\n场景C: 低吸机会（净流入>0.5亿且跌幅>-2%）")
    dip_buy = tool.filter_by_criteria(min_inflow=0.5, max_increase=-2)


def example_4_advanced_momentum():
    """示例4: 高级分析 - 动量和热度"""
    print("\n" + "="*80)
    print("【示例4】高级分析 - 动量和热度")
    print("="*80 + "\n")
    
    analyzer = AdvancedAnalysis()
    
    # 动量分析
    print("\n--- 动量分析 ---")
    momentum = analyzer.momentum_analysis(top_n=15)
    
    # 热门股票
    print("\n--- 热门股票排行 ---")
    hot = analyzer.get_hot_stocks(top_n=20)


def example_5_contrarian_trading():
    """示例5: 反向交易 - 抄底机会"""
    print("\n" + "="*80)
    print("【示例5】反向交易 - 抄底机会")
    print("="*80 + "\n")
    
    analyzer = AdvancedAnalysis()
    
    # 反向分析 - 找跌幅大但有资金流入的股票
    contrarian = analyzer.contrarian_analysis(top_n=20)
    
    # 波动性分析 - 找波动大但资金流入的股票
    volatility = analyzer.volatility_analysis(top_n=15)


def example_6_sector_rotation():
    """示例6: 板块轮动 - 资金流向对比"""
    print("\n" + "="*80)
    print("【示例6】板块轮动 - 资金流向对比")
    print("="*80 + "\n")
    
    analyzer = AdvancedAnalysis()
    
    # 分析多个板块的资金流向
    sectors = ['电子', '医药', '金融', '房地产', '消费', '化工']
    sector_flows = analyzer.correlation_analysis(sectors)


def example_7_statistical_analysis():
    """示例7: 统计分析 - 分布特征"""
    print("\n" + "="*80)
    print("【示例7】统计分析 - 分布特征")
    print("="*80 + "\n")
    
    analyzer = AdvancedAnalysis()
    
    # 分布分析
    distribution = analyzer.distribution_analysis()


def example_8_data_export():
    """示例8: 数据导出 - 保存结果"""
    print("\n" + "="*80)
    print("【示例8】数据导出 - 保存结果")
    print("="*80 + "\n")
    
    tool = QuantTool()
    
    # 获取数据
    tool.fetch_spot_data()
    
    # 筛选强势股
    strong_stocks = tool.filter_by_criteria(min_inflow=0.5, min_increase=1)
    
    # 导出到CSV
    if strong_stocks is not None and len(strong_stocks) > 0:
        tool.export_to_csv(strong_stocks, 'strong_stocks.csv')
        
        # 也可以导出其他格式
        tool.export_to_csv(strong_stocks, 'strong_stocks_backup.csv')


def example_9_custom_analysis():
    """示例9: 自定义分析 - 组合策略"""
    print("\n" + "="*80)
    print("【示例9】自定义分析 - 组合策略")
    print("="*80 + "\n")
    
    tool = QuantTool()
    tool.fetch_spot_data()
    
    # 自定义策略：找"双底反弹"机会
    # 条件：1) 跌幅>-3% 2) 有资金流入 3) 成交量正常
    data = tool.spot_data.copy()
    
    # 应用条件
    strategy = data[
        (data['涨跌幅'] > -3) & 
        (data['涨跌幅'] < 0) &  # 小幅下跌
        (data['主力净流入'] > 0) &  # 有资金流入
        (data['主力净流入占比'] > 0)  # 流入占比为正
    ].copy()
    
    strategy = strategy.sort_values('主力净流入', ascending=False).head(15)
    
    print(f"\n双底反弹机会（小幅下跌但有资金流入）:")
    print(f"{'='*80}")
    result = strategy[['代码', '名称', '最新价', '涨跌幅', '主力净流入', '主力净流入占比']]
    result['主力净流入'] = result['主力净流入'].apply(lambda x: f"{x/1e8:.2f}亿")
    print(result.to_string(index=False))
    print(f"{'='*80}\n")


def example_10_real_time_monitoring():
    """示例10: 实时监控 - 持续追踪"""
    print("\n" + "="*80)
    print("【示例10】实时监控 - 持续追踪")
    print("="*80 + "\n")
    
    print("这个示例展示如何持续监控市场")
    print("\n代码示例:")
    print("""
import schedule
import time
from quant_tool import QuantTool

def monitor_market():
    tool = QuantTool()
    
    # 每次执行的分析
    tool.get_market_summary()
    tool.get_top_inflow(10)
    
    # 导出热点
    top_inflow = tool.get_top_inflow(10)
    tool.export_to_csv(top_inflow, f'market_snapshot_{tool.date}.csv')

# 每5分钟执行一次
schedule.every(5).minutes.do(monitor_market)

while True:
    schedule.run_pending()
    time.sleep(60)
    """)


def run_all_examples():
    """运行所有示例"""
    examples = [
        ("基础分析", example_1_basic_analysis),
        ("板块分析", example_2_sector_analysis),
        ("智能筛选", example_3_smart_filtering),
        ("动量热度", example_4_advanced_momentum),
        ("反向交易", example_5_contrarian_trading),
        ("板块轮动", example_6_sector_rotation),
        ("统计分析", example_7_statistical_analysis),
        ("数据导出", example_8_data_export),
        ("自定义策略", example_9_custom_analysis),
        ("实时监控", example_10_real_time_monitoring),
    ]
    
    print("\n" + "="*80)
    print("量化工具 - 完整示例集")
    print("="*80)
    print("\n可用示例:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"  {i}. {name}")
    
    print("\n" + "="*80)
    print("开始执行示例...")
    print("="*80)
    
    for name, example_func in examples:
        try:
            example_func()
        except Exception as e:
            print(f"\n[错误] {name}执行失败: {e}")
            print("继续执行下一个示例...\n")


if __name__ == "__main__":
    # 可以选择运行单个示例或全部示例
    
    # 运行所有示例
    run_all_examples()
    
    # 或者运行单个示例
    # example_1_basic_analysis()
    # example_3_smart_filtering()
    # example_5_contrarian_trading()


