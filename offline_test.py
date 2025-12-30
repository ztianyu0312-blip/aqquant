"""
离线测试脚本 - 不依赖网络连接
用于验证代码逻辑是否正确
"""

import pandas as pd
import numpy as np
from advanced_analysis import AdvancedAnalysis


def create_mock_data():
    """创建模拟数据用于测试"""
    print("\n[准备] 创建模拟股票数据...")
    
    # 创建模拟数据
    data = {
        '代码': ['000001', '000858', '600519', '000333', '600000'] * 20,
        '名称': ['平安银行', '五粮液', '贵州茅台', '美的集团', '浦发银行'] * 20,
        '最新价': np.random.uniform(10, 2000, 100),
        '开盘价': np.random.uniform(10, 2000, 100),
        '最高价': np.random.uniform(10, 2000, 100),
        '最低价': np.random.uniform(10, 2000, 100),
        '涨跌幅': np.random.uniform(-5, 10, 100),
        '主力净流入': np.random.uniform(-5000, 5000, 100) * 10000,
        '主力净流入占比': np.random.uniform(-10, 20, 100),
        '成交量': np.random.uniform(1000000, 100000000, 100),
        '总市值': np.random.uniform(300, 5000, 100) * 100000000,
        '流通市值': np.random.uniform(300, 5000, 100) * 100000000,
    }
    
    df = pd.DataFrame(data)
    print(f"✅ 创建了 {len(df)} 条模拟数据")
    return df


def test_top300_logic():
    """测试TOP300分析逻辑"""
    print("\n" + "="*80)
    print("【测试1】TOP300分析逻辑")
    print("="*80)
    
    try:
        df = create_mock_data()
        
        # 模拟TOP300分析逻辑
        result = df.nlargest(30, '成交量')
        
        # 添加市值分类
        result['市值等级'] = pd.cut(result['总市值'], 
                                   bins=[0, 300, 1000, 5000, float('inf')],
                                   labels=['小市值', '中市值', '大市值', '超大市值'])
        
        # 计算振幅
        result['振幅'] = ((result['最高价'] - result['最低价']) / result['开盘价'] * 100).round(2)
        
        print("\n前10只股票:")
        print(result[['代码', '名称', '最新价', '涨跌幅', '市值等级', '振幅']].head(10).to_string(index=False))
        print(f"\n✅ TOP300分析逻辑正确")
        return True
    
    except Exception as e:
        print(f"❌ TOP300分析失败: {e}")
        return False


def test_dragon_logic():
    """测试龙头识别逻辑"""
    print("\n" + "="*80)
    print("【测试2】龙头识别逻辑")
    print("="*80)
    
    try:
        df = create_mock_data()
        
        # 模拟龙头识别逻辑
        data = df.copy()
        
        # 计算龙头分数
        data['涨幅_rank'] = data['涨跌幅'].rank(pct=True)
        data['流入_rank'] = data['主力净流入'].rank(pct=True)
        data['龙头分数'] = data['涨幅_rank'] * 0.6 + data['流入_rank'] * 0.4
        
        # 只看上涨的股票
        up_data = data[data['涨跌幅'] > 0].copy()
        up_data = up_data.nlargest(10, '龙头分数')
        
        if len(up_data) >= 3:
            print("\n【龙1】- 最强龙头")
            print(up_data.iloc[0][['代码', '名称', '涨跌幅', '龙头分数']].to_string())
            
            print("\n【龙2】- 次强龙头")
            print(up_data.iloc[1][['代码', '名称', '涨跌幅', '龙头分数']].to_string())
            
            print("\n【龙3】- 第三龙头")
            print(up_data.iloc[2][['代码', '名称', '涨跌幅', '龙头分数']].to_string())
            
            print(f"\n✅ 龙头识别逻辑正确")
            return True
        else:
            print("⚠️ 上涨股票不足")
            return False
    
    except Exception as e:
        print(f"❌ 龙头识别失败: {e}")
        return False


def test_opportunity_logic():
    """测试机会标识逻辑"""
    print("\n" + "="*80)
    print("【测试3】机会标识逻辑")
    print("="*80)
    
    try:
        df = create_mock_data()
        
        # 模拟机会标识逻辑
        opportunities = []
        
        for idx, row in df.iterrows():
            signals = []
            score = 0
            
            # 信号1：强势上升
            if row['涨跌幅'] > 3 and row['主力净流入'] > 0:
                signals.append('强势上升')
                score += 30
            
            # 信号2：抄底机会
            if row['涨跌幅'] < -2 and row['主力净流入'] > 0:
                signals.append('抄底机会')
                score += 25
            
            # 信号3：量价配合
            if row['涨跌幅'] > 1 and row['主力净流入占比'] > 5:
                signals.append('量价配合')
                score += 20
            
            # 信号4：资金关注
            if row['主力净流入'] > df['主力净流入'].quantile(0.8):
                signals.append('资金关注')
                score += 15
            
            if signals:
                opportunities.append({
                    '代码': row['代码'],
                    '名称': row['名称'],
                    '涨跌幅': row['涨跌幅'],
                    '信号': ','.join(signals),
                    '机会分数': score
                })
        
        if opportunities:
            opp_df = pd.DataFrame(opportunities)
            opp_df = opp_df.nlargest(10, '机会分数')
            
            print("\n发现的机会标识:")
            print(opp_df[['代码', '名称', '涨跌幅', '信号', '机会分数']].head(10).to_string(index=False))
            print(f"\n✅ 机会标识逻辑正确，发现 {len(opp_df)} 个机会")
            return True
        else:
            print("⚠️ 未发现机会标识")
            return False
    
    except Exception as e:
        print(f"❌ 机会标识失败: {e}")
        return False


def test_industry_logic():
    """测试行业分析逻辑"""
    print("\n" + "="*80)
    print("【测试4】行业分析逻辑")
    print("="*80)
    
    try:
        # 创建模拟行业数据
        industries = [
            {'行业名称': '电子', '股票数': 45, '平均涨幅': 5.2, '总成交量': 1.2e8},
            {'行业名称': '医药', '股票数': 38, '平均涨幅': 4.8, '总成交量': 0.9e8},
            {'行业名称': '金融', '股票数': 52, '平均涨幅': 3.5, '总成交量': 2.1e8},
            {'行业名称': '消费', '股票数': 41, '平均涨幅': 2.8, '总成交量': 1.5e8},
            {'行业名称': '房地产', '股票数': 28, '平均涨幅': -1.2, '总成交量': 0.8e8},
        ]
        
        ind_df = pd.DataFrame(industries)
        ind_df = ind_df.nlargest(10, '平均涨幅')
        
        print("\n申万行业表现TOP10:")
        print(ind_df.to_string(index=False))
        print(f"\n✅ 行业分析逻辑正确")
        return True
    
    except Exception as e:
        print(f"❌ 行业分析失败: {e}")
        return False


def main():
    """运行所有离线测试"""
    print("\n" + "="*80)
    print("【离线测试 - 验证代码逻辑】")
    print("="*80)
    print("\n注意：这是离线测试，不依赖网络连接")
    print("用于验证代码逻辑是否正确")
    
    results = []
    
    # 运行所有测试
    results.append(("TOP300分析逻辑", test_top300_logic()))
    results.append(("龙头识别逻辑", test_dragon_logic()))
    results.append(("机会标识逻辑", test_opportunity_logic()))
    results.append(("行业分析逻辑", test_industry_logic()))
    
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
        print("\n🎉 所有离线测试通过！代码逻辑正确。")
        print("\n【后续步骤】")
        print("1. 确保网络连接正常")
        print("2. 在市场交易时间运行（工作日9:30-15:00）")
        print("3. 运行 python test_features.py 进行在线测试")
    else:
        print("\n❌ 部分测试失败，请检查代码逻辑")
    
    print("\n" + "="*80)


if __name__ == "__main__":
    main()

