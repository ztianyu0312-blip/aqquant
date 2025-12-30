"""
龙虎榜增强功能测试脚本
"""

import pandas as pd
from datetime import datetime
from longhu_enhanced import (
    analyze_longhu_board_enhanced,
    get_seat_statistics,
)


def test_analyze_longhu_board():
    """测试龙虎榜分析功能"""
    print("=" * 80)
    print("测试：龙虎榜增强分析")
    print("=" * 80)
    
    # 获取今日龙虎榜数据
    result = analyze_longhu_board_enhanced(
        date_str=None,  # 使用今日日期
        top_n=50,
        force_refresh=False,
        ttl=30.0,
    )
    
    # 打印元数据
    meta = result.get("meta", {})
    print(f"\n📊 元数据信息：")
    print(f"  日期：{meta.get('date')}")
    print(f"  数据源：{meta.get('source')}")
    print(f"  时间戳：{meta.get('timestamp')}")
    if meta.get('errors'):
        print(f"  错误信息：")
        for err in meta['errors']:
            print(f"    - {err}")
    
    # 打印统计摘要
    summary = result.get("summary", {})
    print(f"\n📈 统计摘要：")
    print(f"  龙虎榜股票总数：{summary.get('total_stocks', 0)}")
    print(f"  买入主导股票：{summary.get('buy_dominant', 0)}")
    print(f"  卖出主导股票：{summary.get('sell_dominant', 0)}")
    print(f"  平均净买入：{summary.get('avg_net_buy', 0)}")
    
    # 打印龙虎榜股票
    stocks_df = result.get("stocks")
    if isinstance(stocks_df, pd.DataFrame) and not stocks_df.empty:
        print(f"\n🏆 龙虎榜股票 (前5条)：")
        print(stocks_df[["代码", "名称", "上榜原因", "行业", "涨跌幅"]].head(5).to_string())
    else:
        print("\n⚠️ 暂无龙虎榜股票数据")
    
    # 打印席位信息
    seats_df = result.get("seats")
    if isinstance(seats_df, pd.DataFrame) and not seats_df.empty:
        print(f"\n🏢 席位详细信息 (前10条)：")
        print(seats_df[["代码", "名称", "席位", "席位类型", "方向", "金额"]].head(10).to_string())
    else:
        print("\n⚠️ 暂无席位信息")
    
    # 获取席位统计
    if isinstance(seats_df, pd.DataFrame) and not seats_df.empty:
        seat_stats = get_seat_statistics(seats_df)
        
        print(f"\n📊 席位统计分析：")
        
        # 按类型统计
        by_type = seat_stats.get("by_type", {})
        if by_type:
            print(f"\n  按席位类型统计：")
            for seat_type, stats in by_type.items():
                print(f"    {seat_type}:")
                print(f"      - 席位数：{stats.get('count', 0)}")
                print(f"      - 总买入：{stats.get('total_buy', 0)}")
                print(f"      - 总卖出：{stats.get('total_sell', 0)}")
                print(f"      - 净买入：{stats.get('net', 0)}")
        
        # Top席位
        top_seats = seat_stats.get("top_seats", [])
        if top_seats:
            print(f"\n  Top 席位（按净买入排序）：")
            for i, seat in enumerate(top_seats[:5], 1):
                print(f"    {i}. {seat['席位']}")
                print(f"       类型：{seat['类型']}")
                print(f"       买入：{seat['买入']}")
                print(f"       卖出：{seat['卖出']}")
                print(f"       净买入：{seat['净买入']}")
    
    print("\n" + "=" * 80)
    print("测试完成")
    print("=" * 80)


def test_seat_statistics():
    """测试席位统计功能"""
    print("\n" + "=" * 80)
    print("测试：席位统计功能")
    print("=" * 80)
    
    # 创建示例数据
    sample_data = {
        "代码": ["600000", "600000", "600000", "000858", "000858"],
        "名称": ["浦发银行", "浦发银行", "浦发银行", "五粮液", "五粮液"],
        "席位": ["机构专用席位", "中信证券营业部", "机构专用席位", "中信证券营业部", "机构专用席位"],
        "席位类型": ["机构", "游资", "机构", "游资", "机构"],
        "方向": ["买入", "买入", "卖出", "买入", "卖出"],
        "金额": [5000, 3000, 2000, 2500, 1500],
    }
    
    seats_df = pd.DataFrame(sample_data)
    
    print("\n示例席位数据：")
    print(seats_df.to_string())
    
    # 获取统计
    seat_stats = get_seat_statistics(seats_df)
    
    print("\n📊 席位统计结果：")
    
    # 按类型统计
    by_type = seat_stats.get("by_type", {})
    print("\n按席位类型统计：")
    for seat_type, stats in by_type.items():
        print(f"  {seat_type}:")
        print(f"    - 席位数：{stats.get('count', 0)}")
        print(f"    - 总买入：{stats.get('total_buy', 0)}")
        print(f"    - 总卖出：{stats.get('total_sell', 0)}")
        print(f"    - 净买入：{stats.get('net', 0)}")
    
    # Top席位
    top_seats = seat_stats.get("top_seats", [])
    print("\nTop 席位：")
    for i, seat in enumerate(top_seats, 1):
        print(f"  {i}. {seat['席位']}")
        print(f"     类型：{seat['类型']}")
        print(f"     买入：{seat['买入']}")
        print(f"     卖出：{seat['卖出']}")
        print(f"     净买入：{seat['净买入']}")
    
    print("\n" + "=" * 80)
    print("测试完成")
    print("=" * 80)


if __name__ == "__main__":
    # 运行测试
    try:
        test_analyze_longhu_board()
    except Exception as e:
        print(f"❌ 龙虎榜分析测试失败：{e}")
    
    try:
        test_seat_statistics()
    except Exception as e:
        print(f"❌ 席位统计测试失败：{e}")




