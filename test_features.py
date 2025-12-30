"""
功能测试脚本 - 验证所有新增功能是否正常工作
"""

import sys
from advanced_analysis import AdvancedAnalysis


def test_imports():
    """测试导入"""
    print("\n[测试1] 检查导入...")
    try:
        from advanced_analysis import AdvancedAnalysis
        import akshare as ak
        import pandas as pd
        import numpy as np
        print("✅ 所有导入成功")
        return True
    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        return False


def test_analyzer_init():
    """测试分析器初始化"""
    print("\n[测试2] 初始化分析器...")
    try:
        analyzer = AdvancedAnalysis()
        print("✅ 分析器初始化成功")
        return analyzer
    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        return None


def test_top300_analysis(analyzer):
    """测试TOP300分析"""
    print("\n[测试3] TOP300分析...")
    try:
        result = analyzer.get_top300_analysis()
        if result is not None and len(result) > 0:
            print(f"✅ TOP300分析成功，获取 {len(result)} 只股票")
            return True
        else:
            print("⚠️ TOP300分析返回空数据")
            return False
    except Exception as e:
        print(f"❌ TOP300分析失败: {str(e)[:100]}")
        return False


def test_dragon_identification(analyzer):
    """测试龙头识别"""
    print("\n[测试4] 龙头识别...")
    try:
        result = analyzer.identify_dragon_stocks(top_n=30)
        if result is not None and len(result) >= 3:
            print(f"✅ 龙头识别成功，找到 {len(result)} 只龙头股票")
            return True
        else:
            print("⚠️ 龙头识别返回数据不足")
            return False
    except Exception as e:
        print(f"❌ 龙头识别失败: {str(e)[:100]}")
        return False


def test_opportunity_signals(analyzer):
    """测试机会标识"""
    print("\n[测试5] 机会标识识别...")
    try:
        result = analyzer.get_opportunity_signals(top_n=20)
        if result is not None and len(result) > 0:
            print(f"✅ 机会标识识别成功，找到 {len(result)} 个机会")
            return True
        else:
            print("⚠️ 机会标识识别返回空数据")
            return False
    except Exception as e:
        print(f"❌ 机会标识识别失败: {str(e)[:100]}")
        return False


def test_industry_analysis(analyzer):
    """测试行业分析"""
    print("\n[测试6] 申万行业分析...")
    try:
        result = analyzer.get_industry_analysis()
        if result is not None and len(result) > 0:
            print(f"✅ 行业分析成功，获取 {len(result)} 个行业")
            return True
        else:
            print("⚠️ 行业分析返回空数据")
            return False
    except Exception as e:
        print(f"❌ 行业分析失败: {str(e)[:100]}")
        return False


def test_existing_features(analyzer):
    """测试现有功能"""
    print("\n[测试7] 现有功能（板块/动量/热度）...")
    try:
        # 测试板块分析
        sectors = ['电子', '医药']
        analyzer.correlation_analysis(sectors)
        
        # 测试动量分析
        analyzer.momentum_analysis(top_n=10)
        
        # 测试热门股票
        analyzer.get_hot_stocks(top_n=10)
        
        print("✅ 现有功能正常")
        return True
    except Exception as e:
        print(f"❌ 现有功能失败: {str(e)[:100]}")
        return False


def main():
    """运行所有测试"""
    print("\n" + "="*80)
    print("【高级分析系统 - 功能测试】")
    print("="*80)
    
    results = []
    
    # 测试1：导入
    results.append(("导入检查", test_imports()))
    
    # 测试2：初始化
    analyzer = test_analyzer_init()
    results.append(("分析器初始化", analyzer is not None))
    
    if analyzer is None:
        print("\n❌ 初始化失败，无法继续测试")
        return
    
    # 测试3-7：功能测试
    results.append(("TOP300分析", test_top300_analysis(analyzer)))
    results.append(("龙头识别", test_dragon_identification(analyzer)))
    results.append(("机会标识", test_opportunity_signals(analyzer)))
    results.append(("行业分析", test_industry_analysis(analyzer)))
    results.append(("现有功能", test_existing_features(analyzer)))
    
    # 总结
    print("\n" + "="*80)
    print("【测试总结】")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name:20} {status}")
    
    print(f"\n总体: {passed}/{total} 测试通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！系统正常运行。")
    elif passed >= total - 1:
        print("\n⚠️ 大部分测试通过，可能存在网络或数据问题。")
    else:
        print("\n❌ 多个测试失败，请检查环境配置。")
    
    print("\n" + "="*80)
    print("【建议】")
    print("="*80)
    print("1. 确保 akshare 已安装: pip install akshare")
    print("2. 确保网络连接正常")
    print("3. 确保在市场交易时间运行")
    print("4. 查看详细错误信息进行排查")
    print("5. 参考 ADVANCED_ANALYSIS_GUIDE.md 了解更多")


if __name__ == "__main__":
    main()

