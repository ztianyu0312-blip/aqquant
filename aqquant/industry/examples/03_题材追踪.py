"""
热门题材 Top3 使用示例
"""
from aqquant.industry.shenwan import (
    get_hot_themes_top3,
    clear_hot_themes_cache,
    analyze_shenwan_top10,
)
import pandas as pd


def example_hot_themes_top3():
    """获取热门题材 Top3"""
    print("=" * 60)
    print("热门题材 Top3（当日）")
    print("=" * 60)
    
    # 获取热门题材 Top3（使用缓存，TTL=30秒）
    result = get_hot_themes_top3(force_refresh=False, ttl=30.0)
    
    top3 = result["top3"]
    all_themes = result["all_themes"]
    meta = result["meta"]
    
    # 打印诊断信息
    print(f"\n📊 数据源: {meta['source']}")
    print(f"💾 缓存命中: {meta['cache_hit']}")
    print(f"⏰ 更新时间: {meta['timestamp']}")
    if meta["errors"]:
        print(f"⚠️  错误信息:")
        for err in meta["errors"]:
            print(f"   - {err}")
    
    # 打印 Top3
    print(f"\n🔥 热门题材 Top3:")
    print("-" * 60)
    if not top3.empty:
        for idx, row in top3.iterrows():
            print(f"\n#{idx+1} {row['题材']}")
            print(f"   热度评分: {row['热度']:.2f}")
            print(f"   平均涨幅: {row['涨幅']:.2f}%")
            print(f"   主力净流入: {row['净流入']:.2f}亿元")
            print(f"   涨停率: {row['涨停率']:.2f}%")
            print(f"   成分数: {row['成分数']}只")
    else:
        print("暂无数据")
    
    # 打印全部题材（用于对比）
    print(f"\n📈 全部题材排行（前10）:")
    print("-" * 60)
    if not all_themes.empty:
        print(all_themes.head(10).to_string(index=False))
    else:
        print("暂无数据")
    
    return result


def example_hot_themes_refresh():
    """强制刷新热门题材"""
    print("\n" + "=" * 60)
    print("强制刷新热门题材（忽略缓存）")
    print("=" * 60)
    
    # 强制刷新
    result = get_hot_themes_top3(force_refresh=True, ttl=30.0)
    
    top3 = result["top3"]
    meta = result["meta"]
    
    print(f"\n✅ 刷新完成")
    print(f"📊 数据源: {meta['source']}")
    print(f"💾 缓存命中: {meta['cache_hit']}")
    
    if not top3.empty:
        print(f"\n🔥 最新 Top3:")
        for idx, row in top3.iterrows():
            print(f"  #{idx+1} {row['题材']} (热度: {row['热度']:.2f})")
    
    return result


def example_hot_themes_clear_cache():
    """清空缓存"""
    print("\n" + "=" * 60)
    print("清空热门题材缓存")
    print("=" * 60)
    
    clear_hot_themes_cache()
    print("✅ 缓存已清空")
    
    # 再次获取，应该是新数据
    result = get_hot_themes_top3(force_refresh=False, ttl=30.0)
    print(f"💾 缓存命中: {result['meta']['cache_hit']}")


def example_compare_with_shenwan_top10():
    """对比热门题材 Top3 与申万 Top10"""
    print("\n" + "=" * 60)
    print("对比：热门题材 Top3 vs 申万行业 Top10")
    print("=" * 60)
    
    # 获取热门题材 Top3
    hot_result = get_hot_themes_top3(force_refresh=False, ttl=30.0)
    hot_top3 = hot_result["top3"]
    
    # 获取申万行业 Top10
    sw_result = analyze_shenwan_top10(method="heat", force_refresh=False, ttl=30.0)
    sw_top10 = sw_result["industries"]
    
    print("\n📊 热门题材 Top3:")
    if not hot_top3.empty:
        print(hot_top3[["题材", "热度", "涨幅", "净流入"]].to_string(index=False))
    else:
        print("暂无数据")
    
    print("\n📊 申万行业 Top10:")
    if not sw_top10.empty:
        print(sw_top10[["行业", "热度评分", "平均涨跌幅", "净流入"]].head(10).to_string(index=False))
    else:
        print("暂无数据")


if __name__ == "__main__":
    # 示例 1: 获取热门题材 Top3
    example_hot_themes_top3()
    
    # 示例 2: 强制刷新
    # example_hot_themes_refresh()
    
    # 示例 3: 清空缓存
    # example_hot_themes_clear_cache()
    
    # 示例 4: 对比
    # example_compare_with_shenwan_top10()

