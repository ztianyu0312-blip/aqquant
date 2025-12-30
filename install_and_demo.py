#!/usr/bin/env python3
"""
一键安装和演示脚本
包含所有功能的完整示例
"""

import subprocess
import sys
import os
from datetime import datetime, timedelta


def print_header(title):
    """打印标题"""
    print(f"\n{'='*80}")
    print(f"【{title}】")
    print(f"{'='*80}\n")


def install_dependencies():
    """安装依赖包"""
    print_header("安装依赖包")
    
    packages = [
        'akshare',
        'pandas',
        'numpy',
        'backtrader',
        'quantstats',
        'matplotlib',
        'seaborn',
        'plotly',
        'requests',
        'schedule'
    ]
    
    print("正在安装依赖包...")
    for package in packages:
        print(f"  安装 {package}...", end=" ")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", package])
            print("✅")
        except:
            print("⚠️ (可能已安装)")
    
    print("\n✅ 依赖包安装完成\n")


def demo_basic_analysis():
    """演示基础分析"""
    print_header("演示1: 基础市场分析")
    
    try:
        from quant_tool import QuantTool
        
        tool = QuantTool()
        
        # 获取市场汇总
        print("1️⃣ 获取全市场汇总...")
        tool.get_market_summary()
        
        # 获取尾盘抢筹
        print("\n2️⃣ 获取尾盘抢筹Top10...")
        tool.get_top_inflow(top_n=10)
        
        # 获取主力出逃
        print("\n3️⃣ 获取主力出逃Top10...")
        tool.get_top_outflow(top_n=10)
        
        print("\n✅ 基础分析演示完成\n")
        
    except Exception as e:
        print(f"❌ 演示失败: {e}\n")


def demo_advanced_analysis():
    """演示高级分析"""
    print_header("演示2: 高级分析功能")
    
    try:
        from advanced_analysis import AdvancedAnalysis
        
        analyzer = AdvancedAnalysis()
        
        # 热门股票
        print("1️⃣ 获取热门股票排行...")
        analyzer.get_hot_stocks(top_n=10)
        
        # 动量分析
        print("\n2️⃣ 动量分析...")
        analyzer.momentum_analysis(top_n=10)
        
        # 反向分析
        print("\n3️⃣ 反向分析（抄底机会）...")
        analyzer.contrarian_analysis(top_n=10)
        
        print("\n✅ 高级分析演示完成\n")
        
    except Exception as e:
        print(f"❌ 演示失败: {e}\n")


def demo_backtest():
    """演示回测功能"""
    print_header("演示3: 策略回测")
    
    try:
        from backtest_engine import StrategyBacktester
        
        print("正在回测浦发银行（600000）的资金流策略...")
        print("时间范围: 2024-01-01 到 2024-12-31\n")
        
        backtester = StrategyBacktester(
            stock_code='600000',
            start_date='20240101',
            end_date='20241231',
            cash=100000
        )
        
        # 获取数据
        print("1️⃣ 获取历史数据...")
        backtester.fetch_data()
        
        # 回测资金流策略
        print("\n2️⃣ 回测资金流策略...")
        result = backtester.backtest_fund_flow()
        
        if result:
            print(f"\n📊 回测结果:")
            print(f"   初始资金: {result['initial_cash']:,.0f}元")
            print(f"   最终资金: {result['final_value']:,.0f}元")
            print(f"   收益率: {result['return_rate']:.2f}%")
        
        print("\n✅ 回测演示完成\n")
        
    except Exception as e:
        print(f"❌ 演示失败: {e}\n")


def demo_report():
    """演示报告生成"""
    print_header("演示4: 性能报告生成")
    
    try:
        import pandas as pd
        import numpy as np
        from report_generator import ReportGenerator
        
        print("生成模拟策略的性能报告...\n")
        
        # 生成模拟收益数据
        dates = pd.date_range('2024-01-01', periods=252, freq='D')
        returns = pd.Series(
            np.random.normal(0.0005, 0.01, 252),
            index=dates,
            name='Strategy Returns'
        )
        
        # 创建报告生成器
        reporter = ReportGenerator(strategy_name='双均线策略', output_dir='demo_reports')
        reporter.set_returns(returns)
        
        # 打印指标
        print("1️⃣ 计算性能指标...")
        metrics = reporter.print_metrics()
        
        # 生成图表
        print("2️⃣ 生成性能图表...")
        reporter.plot_cumulative_return()
        reporter.plot_drawdown()
        reporter.plot_monthly_returns()
        reporter.plot_distribution()
        
        # 导出指标
        print("\n3️⃣ 导出指标数据...")
        reporter.export_metrics_json()
        
        print("\n✅ 报告生成演示完成")
        print(f"📁 输出目录: demo_reports/\n")
        
    except Exception as e:
        print(f"❌ 演示失败: {e}\n")


def demo_portfolio():
    """演示投资组合分析"""
    print_header("演示5: 投资组合分析")
    
    try:
        from report_generator import PortfolioAnalyzer
        
        print("创建示例投资组合...\n")
        
        portfolio = PortfolioAnalyzer('示例投资组合')
        
        # 添加持仓
        print("1️⃣ 添加持仓...")
        portfolio.add_position('600000', 1000, 12.5)   # 浦发银行
        portfolio.add_position('000858', 500, 25.3)    # 五粮液
        portfolio.add_position('000651', 2000, 8.7)    # 格力电器
        
        # 打印汇总
        print("\n2️⃣ 投资组合汇总...")
        portfolio.print_portfolio_summary()
        
        print("✅ 投资组合分析演示完成\n")
        
    except Exception as e:
        print(f"❌ 演示失败: {e}\n")


def demo_quick_start():
    """演示快速启动菜单"""
    print_header("演示6: 交互式菜单")
    
    print("可以运行以下命令启动交互式菜单:")
    print("\n  python quick_start.py\n")
    print("菜单包含:")
    print("  • 14个快速功能选项")
    print("  • 4个预设投资策略")
    print("  • 完整分析报告生成\n")


def show_code_examples():
    """展示代码示例"""
    print_header("代码示例")
    
    examples = {
        "基础使用": """
from quant_tool import QuantTool

tool = QuantTool()
tool.get_market_summary()           # 市场汇总
tool.get_top_inflow(10)             # 净流入Top10
tool.filter_by_criteria(min_inflow=1, min_increase=2)  # 强势股筛选
""",
        
        "高级分析": """
from advanced_analysis import AdvancedAnalysis

analyzer = AdvancedAnalysis()
analyzer.get_hot_stocks(20)         # 热门股票
analyzer.contrarian_analysis(20)    # 抄底机会
analyzer.momentum_analysis(20)      # 动量分析
""",
        
        "策略回测": """
from backtest_engine import StrategyBacktester

backtester = StrategyBacktester('600000', '20240101', '20241231')
backtester.fetch_data()
result = backtester.backtest_fund_flow()
""",
        
        "性能报告": """
from report_generator import ReportGenerator
import pandas as pd

reporter = ReportGenerator('我的策略')
reporter.set_returns(returns_series)
reporter.print_metrics()
reporter.generate_all_reports()
"""
    }
    
    for title, code in examples.items():
        print(f"\n📝 {title}:")
        print(code)


def main():
    """主函数"""
    
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║              🚀 量化分析工具 - 一键安装和演示脚本                          ║
║                                                                            ║
║  基于开源项目: AKShare, Backtrader, QuantStats                            ║
║  功能: 实时资金流分析 + 策略回测 + 性能报告                               ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)
    
    # 菜单选项
    menu_items = [
        ("1", "安装依赖包", install_dependencies),
        ("2", "演示基础分析", demo_basic_analysis),
        ("3", "演示高级分析", demo_advanced_analysis),
        ("4", "演示策略回测", demo_backtest),
        ("5", "演示性能报告", demo_report),
        ("6", "演示投资组合分析", demo_portfolio),
        ("7", "查看代码示例", show_code_examples),
        ("8", "启动交互式菜单", demo_quick_start),
        ("9", "运行所有演示", None),
        ("0", "退出", None),
    ]
    
    while True:
        print("\n" + "="*80)
        print("【菜单】")
        print("="*80)
        
        for code, desc, _ in menu_items:
            print(f"  {code}. {desc}")
        
        choice = input("\n请选择 (0-9): ").strip()
        
        if choice == "0":
            print("\n👋 感谢使用，再见！\n")
            break
        
        elif choice == "9":
            # 运行所有演示
            try:
                install_dependencies()
                demo_basic_analysis()
                demo_advanced_analysis()
                demo_report()
                demo_portfolio()
                show_code_examples()
                print_header("所有演示完成")
                print("✅ 所有功能演示已完成！\n")
            except Exception as e:
                print(f"❌ 演示出错: {e}\n")
        
        else:
            # 查找对应的菜单项
            for code, desc, func in menu_items:
                if choice == code and func is not None:
                    try:
                        func()
                    except KeyboardInterrupt:
                        print("\n⚠️ 已取消\n")
                    except Exception as e:
                        print(f"\n❌ 执行出错: {e}\n")
                    break
            else:
                if choice not in ["0", "9"]:
                    print("❌ 无效的选择\n")
        
        input("按Enter键继续...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 程序已退出\n")
        sys.exit(0)


