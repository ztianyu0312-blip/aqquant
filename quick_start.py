#!/usr/bin/env python3
"""
快速启动脚本 - 一键运行量化分析
"""

import sys
from quant_tool import QuantTool
from advanced_analysis import AdvancedAnalysis


def print_menu():
    """打印菜单"""
    print("\n" + "="*80)
    print("【量化分析工具 - 快速启动】")
    print("="*80)
    print("\n请选择功能:")
    print("\n【基础功能】")
    print("  1. 全市场汇总")
    print("  2. 尾盘抢筹Top10")
    print("  3. 主力出逃Top10")
    print("  4. 板块分析")
    print("  5. 条件筛选")
    
    print("\n【高级功能】")
    print("  6. 动量分析")
    print("  7. 反向分析（抄底机会）")
    print("  8. 热门股票排行")
    print("  9. 板块相关性分析")
    print("  10. 分布统计分析")
    
    print("\n【组合策略】")
    print("  11. 强势股策略")
    print("  12. 低吸策略")
    print("  13. 温和上升策略")
    print("  14. 完整分析报告")
    
    print("\n【其他】")
    print("  0. 退出")
    print("="*80)


def run_market_summary():
    """全市场汇总"""
    tool = QuantTool()
    tool.get_market_summary()


def run_top_inflow():
    """尾盘抢筹"""
    tool = QuantTool()
    tool.get_top_inflow(top_n=10)


def run_top_outflow():
    """主力出逃"""
    tool = QuantTool()
    tool.get_top_outflow(top_n=10)


def run_sector_analysis():
    """板块分析"""
    print("\n请输入板块名称 (如: 电子, 医药, 金融, 房地产, 消费):")
    sector = input("板块名称: ").strip()
    
    if sector:
        tool = QuantTool()
        tool.get_sector_analysis(sector)
    else:
        print("[警告] 未输入板块名称")


def run_filter():
    """条件筛选"""
    print("\n请输入筛选条件:")
    try:
        min_inflow = float(input("最小净流入(亿元，默认0): ") or "0")
        min_increase = float(input("最小涨幅(%)，默认无限制: ") or "-999")
        max_increase = float(input("最大涨幅(%)，默认无限制: ") or "999")
        
        tool = QuantTool()
        tool.filter_by_criteria(
            min_inflow=min_inflow,
            min_increase=min_increase if min_increase > -999 else None,
            max_increase=max_increase if max_increase < 999 else None
        )
    except ValueError:
        print("[错误] 输入格式错误")


def run_momentum():
    """动量分析"""
    analyzer = AdvancedAnalysis()
    analyzer.momentum_analysis(top_n=20)


def run_contrarian():
    """反向分析"""
    analyzer = AdvancedAnalysis()
    analyzer.contrarian_analysis(top_n=20)


def run_hot_stocks():
    """热门股票"""
    analyzer = AdvancedAnalysis()
    analyzer.get_hot_stocks(top_n=20)


def run_sector_correlation():
    """板块相关性"""
    print("\n请输入板块名称 (用逗号分隔，如: 电子,医药,金融):")
    sectors_input = input("板块列表: ").strip()
    
    if sectors_input:
        sectors = [s.strip() for s in sectors_input.split(',')]
        analyzer = AdvancedAnalysis()
        analyzer.correlation_analysis(sectors)
    else:
        print("[警告] 未输入板块名称")


def run_distribution():
    """分布分析"""
    analyzer = AdvancedAnalysis()
    analyzer.distribution_analysis()


def run_strong_stock_strategy():
    """强势股策略"""
    print("\n【强势股策略】- 净流入>1亿且涨幅>2%")
    tool = QuantTool()
    strong = tool.filter_by_criteria(min_inflow=1, min_increase=2)
    
    if strong is not None and len(strong) > 0:
        filename = f"strong_stocks_{tool.date}.csv"
        tool.export_to_csv(strong, filename)


def run_dip_buy_strategy():
    """低吸策略"""
    print("\n【低吸策略】- 净流入>0.5亿且跌幅>-2%")
    tool = QuantTool()
    dip = tool.filter_by_criteria(min_inflow=0.5, max_increase=-2)
    
    if dip is not None and len(dip) > 0:
        filename = f"dip_buy_{tool.date}.csv"
        tool.export_to_csv(dip, filename)


def run_moderate_strategy():
    """温和上升策略"""
    print("\n【温和上升策略】- 净流入>0.2亿且涨幅0-3%")
    tool = QuantTool()
    moderate = tool.filter_by_criteria(min_inflow=0.2, min_increase=0, max_increase=3)
    
    if moderate is not None and len(moderate) > 0:
        filename = f"moderate_stocks_{tool.date}.csv"
        tool.export_to_csv(moderate, filename)


def run_full_report():
    """完整分析报告"""
    print("\n生成完整分析报告...")
    
    tool = QuantTool()
    analyzer = AdvancedAnalysis()
    
    # 1. 市场汇总
    print("\n[1/8] 市场汇总...")
    tool.get_market_summary()
    
    # 2. 尾盘抢筹
    print("\n[2/8] 尾盘抢筹...")
    tool.get_top_inflow(top_n=10)
    
    # 3. 主力出逃
    print("\n[3/8] 主力出逃...")
    tool.get_top_outflow(top_n=10)
    
    # 4. 热门股票
    print("\n[4/8] 热门股票...")
    analyzer.get_hot_stocks(top_n=15)
    
    # 5. 动量分析
    print("\n[5/8] 动量分析...")
    analyzer.momentum_analysis(top_n=15)
    
    # 6. 反向分析
    print("\n[6/8] 反向分析...")
    analyzer.contrarian_analysis(top_n=15)
    
    # 7. 板块分析
    print("\n[7/8] 板块分析...")
    sectors = ['电子', '医药', '金融']
    for sector in sectors:
        tool.get_sector_analysis(sector)
    
    # 8. 统计分析
    print("\n[8/8] 统计分析...")
    analyzer.distribution_analysis()
    
    print("\n✅ 完整分析报告生成完毕！")


def main():
    """主函数"""
    while True:
        print_menu()
        choice = input("\n请输入选项 (0-14): ").strip()
        
        try:
            choice_num = int(choice)
            
            if choice_num == 0:
                print("\n感谢使用，再见！")
                break
            elif choice_num == 1:
                run_market_summary()
            elif choice_num == 2:
                run_top_inflow()
            elif choice_num == 3:
                run_top_outflow()
            elif choice_num == 4:
                run_sector_analysis()
            elif choice_num == 5:
                run_filter()
            elif choice_num == 6:
                run_momentum()
            elif choice_num == 7:
                run_contrarian()
            elif choice_num == 8:
                run_hot_stocks()
            elif choice_num == 9:
                run_sector_correlation()
            elif choice_num == 10:
                run_distribution()
            elif choice_num == 11:
                run_strong_stock_strategy()
            elif choice_num == 12:
                run_dip_buy_strategy()
            elif choice_num == 13:
                run_moderate_strategy()
            elif choice_num == 14:
                run_full_report()
            else:
                print("[错误] 无效的选项")
        
        except ValueError:
            print("[错误] 请输入有效的数字")
        except KeyboardInterrupt:
            print("\n\n程序已中断")
            break
        except Exception as e:
            print(f"\n[错误] 执行失败: {e}")
        
        input("\n按Enter键继续...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序已退出")
        sys.exit(0)


