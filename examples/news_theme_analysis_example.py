"""
新闻-题材-股票关联分析系统 - 完整使用示例
"""

import sys
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def example_1_basic_usage():
    """示例1：基础使用"""
    print("\n" + "="*60)
    print("示例1：基础使用")
    print("="*60)
    
    from aqquant.news import (
        update_news_data,
        get_hot_themes,
        analyze_theme,
        analyze_stock,
    )
    
    # 1. 更新新闻数据
    print("\n[1] 更新新闻数据...")
    result = update_news_data(days=7)
    print(f"✓ 采集到 {result['news_count']} 条新闻")
    print(f"✓ 更新了 {result['themes_updated']} 个题材")
    
    # 2. 获取热门题材
    print("\n[2] 获取热门题材...")
    themes = get_hot_themes(top_n=5)
    for i, theme in enumerate(themes, 1):
        print(f"  {i}. {theme['theme_name']}")
        print(f"     热度: {theme['heat_score']:.1f}")
        print(f"     趋势: {theme['trend']}")
        print(f"     新闻数: {theme['news_count_7d']}")
    
    # 3. 分析特定题材
    print("\n[3] 分析特定题材（芯片）...")
    theme_analysis = analyze_theme('chip')
    if theme_analysis['status'] == 'success':
        theme = theme_analysis['theme']
        print(f"  题材: {theme['theme_name']}")
        print(f"  热度: {theme['heat_score']:.1f}")
        print(f"  趋势: {theme['trend']}")
        print(f"  龙头股票:")
        for leader in theme['leaders'][:3]:
            print(f"    - {leader['name']}({leader['code']}): {leader['score']:.2f}")
    
    # 4. 分析股票
    print("\n[4] 分析股票（000001）...")
    stock_analysis = analyze_stock('000001')
    if stock_analysis['status'] == 'success':
        print(f"  股票: {stock_analysis['stock_code']}")
        print(f"  相关题材: {stock_analysis['themes']}")
        print(f"  新闻数: {stock_analysis['news_count']}")


def example_2_theme_analysis():
    """示例2：深度题材分析"""
    print("\n" + "="*60)
    print("示例2：深度题材分析")
    print("="*60)
    
    from aqquant.news.integrated_analysis import get_integrator
    
    integrator = get_integrator()
    
    # 分析所有题材
    print("\n[1] 分析所有题材...")
    themes = integrator.analyze_hot_themes(top_n=10)
    
    print(f"\n找到 {len(themes)} 个热门题材：\n")
    print(f"{'排名':<4} {'题材':<12} {'热度':<8} {'趋势':<8} {'新闻数':<8} {'股票数':<8}")
    print("-" * 60)
    
    for i, theme in enumerate(themes, 1):
        print(f"{i:<4} {theme['theme_name']:<12} {theme['heat_score']:<8.1f} {theme['trend']:<8} {theme['news_count_7d']:<8} {len(theme['related_stocks']):<8}")
    
    # 详细分析第一个题材
    if themes:
        print(f"\n[2] 详细分析：{themes[0]['theme_name']}")
        theme_id = themes[0]['theme_id']
        analysis = integrator.analyze_theme(theme_id)
        
        print(f"\n  龙头股票：")
        for leader in analysis.leaders[:5]:
            print(f"    - {leader['code']}: {leader['name']} (评分: {leader['score']:.2f})")
        
        print(f"\n  相关股票（前10）：")
        for stock in analysis.related_stocks[:10]:
            print(f"    - {stock['code']}: {stock['name']} (涨幅: {stock['pct_change']:.2f}%)")


def example_3_industry_analysis():
    """示例3：行业分析（关联新闻和题材）"""
    print("\n" + "="*60)
    print("示例3：行业分析（关联新闻和题材）")
    print("="*60)
    
    from aqquant.industry.shenwan_news_integration import analyze_industry_with_news
    
    # 分析电子行业
    print("\n[1] 分析电子行业...")
    analysis = analyze_industry_with_news('电子')
    
    if analysis.get('status') != 'error':
        industry = analysis['industry']
        print(f"\n  行业: {industry['name']}")
        print(f"  热度: {industry['heat_score']:.1f}")
        print(f"  评级: {industry['rating']}")
        print(f"  平均涨幅: {industry['pct_change']:.2f}%")
        print(f"  净流入: {industry['inflow']/1e8:.2f}亿元")
        print(f"  涨停家数: {industry['limit_up_count']}")
        
        print(f"\n  龙头股票：")
        for leader in analysis['leaders'][:3]:
            print(f"    - {leader['name']}({leader['code']}): 涨幅 {leader['pct_change']:.2f}%")
        
        print(f"\n  相关题材：")
        for theme in analysis['themes'][:5]:
            print(f"    - {theme['theme_name']} (提及 {theme['count']} 次)")
        
        print(f"\n  最新新闻：")
        for news in analysis['news']['recent'][:3]:
            print(f"    - {news['title'][:40]}...")
            print(f"      来源: {news['source']} | 情感: {news['sentiment']:.2f}")
        
        print(f"\n  分析建议: {analysis['analysis']['recommendation']}")


def example_4_comprehensive_analysis():
    """示例4：综合市场分析"""
    print("\n" + "="*60)
    print("示例4：综合市场分析")
    print("="*60)
    
    from aqquant.industry.shenwan_news_integration import get_comprehensive_market_analysis
    
    print("\n[1] 获取综合市场分析...")
    analysis = get_comprehensive_market_analysis()
    
    # 市场摘要
    print("\n  市场摘要：")
    market = analysis['market_summary']
    print(f"    - 总股票数: {market['total_stocks']}")
    print(f"    - 涨停股数: {market['limit_up_count']}")
    print(f"    - 跌停股数: {market['limit_down_count']}")
    print(f"    - 平均涨幅: {market['avg_pct_change']:.2f}%")
    print(f"    - 上涨股数: {market['up_count']}")
    print(f"    - 下跌股数: {market['down_count']}")
    
    # 热门行业
    print("\n  热门行业（Top5）：")
    for i, ind in enumerate(analysis['hot_industries'][:5], 1):
        print(f"    {i}. {ind['industry']}")
        print(f"       热度: {ind['heat_score']:.1f} | 涨幅: {ind['pct_change']:.2f}% | 评级: {ind['rating']}")
    
    # 热门题材
    print("\n  热门题材（Top5）：")
    for i, theme in enumerate(analysis['hot_themes'][:5], 1):
        print(f"    {i}. {theme['theme_name']}")
        print(f"       热度: {theme['heat_score']:.1f} | 趋势: {theme['trend']}")
    
    # 投资机会
    print("\n  投资机会（Top5）：")
    for i, opp in enumerate(analysis['top_opportunities'][:5], 1):
        print(f"    {i}. {opp['name']}({opp['code']})")
        print(f"       题材: {opp['theme']} | 题材热度: {opp['theme_heat']:.1f}")
    
    # 风险预警
    if analysis['risk_warnings']:
        print("\n  风险预警：")
        for warning in analysis['risk_warnings'][:5]:
            print(f"    - {warning['name']}: {warning['reason']}")


def example_5_daily_report():
    """示例5：每日报告"""
    print("\n" + "="*60)
    print("示例5：每日报告")
    print("="*60)
    
    from aqquant.news import get_daily_report
    
    print("\n[1] 生成每日报告...")
    report = get_daily_report()
    
    if report['status'] == 'success':
        print(f"\n  日期: {report['date']} {report['time']}")
        
        print(f"\n  市场摘要：")
        market = report['market_summary']
        print(f"    - 涨停股数: {market['limit_up_count']}")
        print(f"    - 平均涨幅: {market['avg_pct_change']:.2f}%")
        
        print(f"\n  热门题材（Top5）：")
        for i, theme in enumerate(report['hot_themes'][:5], 1):
            print(f"    {i}. {theme['theme_name']} (热度: {theme['heat_score']:.1f})")
        
        print(f"\n  最新新闻（Top5）：")
        for i, news in enumerate(report['latest_news'][:5], 1):
            print(f"    {i}. {news['title'][:50]}...")
            print(f"       来源: {news['source']} | 相关题材: {news['themes']}")


def example_6_stock_analysis():
    """示例6：股票深度分析"""
    print("\n" + "="*60)
    print("示例6：股票深度分析")
    print("="*60)
    
    from aqquant.news.integrated_analysis import get_integrator
    
    integrator = get_integrator()
    
    # 分析几个知名股票
    stocks = ['000001', '000858', '600519', '688981']
    
    print("\n[1] 分析多只股票的题材关联...")
    print(f"\n{'股票':<10} {'名称':<12} {'相关题材':<30} {'龙头题材':<20}")
    print("-" * 80)
    
    for stock_code in stocks:
        profile = integrator.get_stock_theme_profile(stock_code)
        themes = ', '.join(profile.current_themes[:3]) if profile.current_themes else '无'
        leaders = ', '.join(profile.is_leader_of[:2]) if profile.is_leader_of else '无'
        print(f"{stock_code:<10} {profile.stock_name:<12} {themes:<30} {leaders:<20}")


def main():
    """主函数"""
    print("\n" + "="*60)
    print("新闻-题材-股票关联分析系统 - 完整示例")
    print("="*60)
    
    try:
        # 运行所有示例
        example_1_basic_usage()
        example_2_theme_analysis()
        example_3_industry_analysis()
        example_4_comprehensive_analysis()
        example_5_daily_report()
        example_6_stock_analysis()
        
        print("\n" + "="*60)
        print("✓ 所有示例执行完成！")
        print("="*60 + "\n")
        
    except Exception as e:
        logger.error(f"执行示例失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()





















