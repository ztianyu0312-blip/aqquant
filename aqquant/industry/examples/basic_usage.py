"""
基础使用示例
演示如何使用工具库进行数据获取、指标计算、评分和信号生成
"""

from aqquant.industry.utils import (
    DataFetcher,
    Indicators,
    ScoringSystem,
    SignalGenerator
)


def example_data_fetcher():
    """数据获取示例"""
    print("=" * 60)
    print("示例1: 数据获取")
    print("=" * 60)
    
    # 初始化数据获取器
    fetcher = DataFetcher(cache_ttl=300)
    
    # 获取板块快照
    print("\n1. 获取板块快照...")
    try:
        industry_spot = fetcher.get_industry_spot()
        if not industry_spot.empty:
            print(f"   成功获取 {len(industry_spot)} 个板块")
            print(industry_spot.head(3))
        else:
            print("   (需要安装 akshare 库)")
    except Exception as e:
        print(f"   错误: {e}")
    
    # 获取个股快照
    print("\n2. 获取个股快照...")
    try:
        stock_spot = fetcher.get_stock_spot()
        if not stock_spot.empty:
            print(f"   成功获取 {len(stock_spot)} 只个股")
            print(stock_spot.head(3))
        else:
            print("   (需要安装 akshare 库)")
    except Exception as e:
        print(f"   错误: {e}")
    
    # 获取缓存统计
    print("\n3. 缓存统计...")
    stats = fetcher.get_cache_stats()
    print(f"   内存缓存: {stats['memory_items']} 项")
    print(f"   磁盘缓存: {stats['disk_items']} 项")
    print(f"   总计: {stats['total_items']} 项")


def example_indicators():
    """指标计算示例"""
    print("\n" + "=" * 60)
    print("示例2: 指标计算")
    print("=" * 60)
    
    # 龙头强度计算
    print("\n1. 龙头强度计算...")
    strength = Indicators.calculate_leader_strength(
        board_height=3,
        return_3d=0.255,
        inflow=1.2e8
    )
    print(f"   连板3天，3日涨幅25.5%，资金流入1.2亿")
    print(f"   龙头强度: {strength:.1f}/10")
    
    # 板块强势度计算
    print("\n2. 板块强势度计算...")
    theme_strength = Indicators.calculate_theme_strength(
        return_3d=0.153,
        inflow=5.2e8,
        limit_up_rate=0.08,
        heat_score=8.5
    )
    print(f"   3日涨幅15.3%，资金流入5.2亿，涨停率8%，热度8.5")
    print(f"   板块强势度: {theme_strength:.1f}/10")
    
    # 热度评分计算
    print("\n3. 热度评分计算...")
    heat = Indicators.calculate_heat_score(
        turnover_rate=0.032,
        volume=8.5e8,
        volatility=0.15,
        inflow=1.2e8
    )
    print(f"   换手率3.2%，成交额8.5亿，波动率15%，资金流入1.2亿")
    print(f"   热度评分: {heat:.1f}/10")
    
    # 成交额倍数计算
    print("\n4. 成交额倍数计算...")
    multiple = Indicators.calculate_volume_multiple(
        today_volume=8.5e8,
        avg_5d_volume=5.2e8
    )
    print(f"   当日成交额8.5亿，5日均量5.2亿")
    print(f"   成交额倍数: {multiple:.2f}x")
    
    # 炸板率计算
    print("\n5. 炸板率计算...")
    blast_rate = Indicators.calculate_blast_rate(
        blast_count=3,
        limit_up_count=10
    )
    print(f"   涨停家数10，炸板家数3")
    print(f"   炸板率: {blast_rate*100:.1f}%")
    
    # 顶背离检测
    print("\n6. 顶背离检测...")
    divergence = Indicators.detect_divergence(
        volume_today=8.5e8,
        volume_prev=8.0e8,
        return_today=0.05,
        return_prev=0.10,
        inflow_today=1e7,
        inflow_prev=5e7
    )
    print(f"   成交额创新高，涨幅下降，资金流入下降")
    print(f"   存在顶背离: {divergence}")


def example_scoring():
    """评分系统示例"""
    print("\n" + "=" * 60)
    print("示例3: 评分系统")
    print("=" * 60)
    
    # 龙头评分
    print("\n1. 龙头评分...")
    leader_score = ScoringSystem.score_leader(
        board_height=3,
        first_limit_time=10.25,
        seal_rate=0.95,
        volume_multiple=1.63,
        inflow=1.2e8
    )
    print(f"   龙头强度: {leader_score['strength']:.1f}")
    print(f"   总分: {leader_score['total_score']:.1f}/10")
    print(f"   涨停时间评分: {leader_score['time_score']}")
    print(f"   封板成功率评分: {leader_score['seal_score']:.1f}")
    print(f"   成交额倍数评分: {leader_score['volume_score']}")
    
    # 板块评分
    print("\n2. 板块评分...")
    theme_score = ScoringSystem.score_theme(
        return_3d=0.153,
        inflow=5.2e8,
        limit_up_rate=0.08,
        heat_score=8.5,
        constituents_count=50
    )
    print(f"   板块强势度: {theme_score['strength']:.1f}/10")
    print(f"   当前阶段: {theme_score['stage']}")
    print(f"   阶段评分: {theme_score['stage_score']}")
    
    # 行业轮动评分
    print("\n3. 行业轮动评分...")
    industry_score = ScoringSystem.score_industry_rotation(
        return_5d=0.153,
        volume_change=0.452,
        north_inflow=12.5e8,
        leader_volume=True,
        news_heat=12
    )
    print(f"   强势评分: {industry_score['strength_score']}/15")
    print(f"   评级: {industry_score['rating']}")
    print(f"   5日涨幅: {industry_score['return_5d']*100:.1f}%")
    print(f"   北向资金: {industry_score['north_inflow']/1e8:.1f}亿")
    
    # 持仓风险评分
    print("\n4. 持仓风险评分...")
    risk_score = ScoringSystem.score_holding_risk(
        code="600536",
        name="中国软件",
        theme="计算机",
        outflow_days=2,
        blast_rate_up=True,
        etf_weak=False,
        leader_blast=False
    )
    print(f"   股票: {risk_score['name']} ({risk_score['code']})")
    print(f"   风险等级: {risk_score['risk_level']}")
    print(f"   信号数量: {risk_score['signal_count']}")
    print(f"   建议: {risk_score['suggestion']}")


def example_signals():
    """信号生成示例"""
    print("\n" + "=" * 60)
    print("示例4: 信号生成")
    print("=" * 60)
    
    # 龙头信号
    print("\n1. 龙头参与信号...")
    leader_signal = SignalGenerator.generate_leader_signal(
        strength=9.0,
        time_score=3,
        seal_rate=0.95,
        volume_multiple=1.63
    )
    print(f"   信号: {leader_signal['signal']}")
    print(f"   置信度: {leader_signal['confidence']*100:.0f}%")
    print(f"   风险等级: {leader_signal['risk_level']}")
    
    # 减仓信号
    print("\n2. 减仓信号...")
    reduce_signal = SignalGenerator.generate_reduce_signal(
        signal_count=3,
        stage="高位"
    )
    print(f"   信号: {reduce_signal['signal']}")
    print(f"   概率: {reduce_signal['probability']}")
    print(f"   减仓比例: {reduce_signal['reduce_ratio']*100:.0f}%")
    
    # 调仓信号
    print("\n3. 调仓触发信号...")
    rebalance_signal = SignalGenerator.generate_rebalance_signal(
        risk_level="中等",
        signal_count=2,
        outflow_days=2
    )
    print(f"   触发: {rebalance_signal['trigger']}")
    print(f"   操作: {rebalance_signal['action']}")
    print(f"   原因: {rebalance_signal['reason']}")
    
    # 主线信号
    print("\n4. 主线参与信号...")
    theme_signal = SignalGenerator.generate_theme_signal(
        strength=9.0,
        stage="主升",
        signal_count=1
    )
    print(f"   信号: {theme_signal['signal']}")
    print(f"   操作: {theme_signal['action']}")
    print(f"   置信度: {theme_signal['confidence']*100:.0f}%")
    
    # ETF信号
    print("\n5. ETF轮动信号...")
    etf_signal = SignalGenerator.generate_etf_signal(
        strength_score=12.5,
        rating="强势"
    )
    print(f"   信号: {etf_signal['signal']}")
    print(f"   操作: {etf_signal['action']}")
    print(f"   置信度: {etf_signal['confidence']*100:.0f}%")


def main():
    """主函数"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 58 + "║")
    print("║" + "  A股量化选股系统 - 工具库基础使用示例".center(58) + "║")
    print("║" + " " * 58 + "║")
    print("╚" + "=" * 58 + "╝")
    
    # 运行示例
    example_data_fetcher()
    example_indicators()
    example_scoring()
    example_signals()
    
    print("\n" + "=" * 60)
    print("所有示例运行完成！")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()

