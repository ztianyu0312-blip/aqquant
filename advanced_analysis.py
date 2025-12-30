"""
高级分析模块 - 提供更深入的量化分析功能
包含：TOP300分析、龙头识别、申万行业分析
"""

import pandas as pd
import numpy as np
import akshare as ak
from quant_tool import QuantTool
import warnings
warnings.filterwarnings('ignore')


class AdvancedAnalysis(QuantTool):
    """高级分析类 - 继承QuantTool"""
    
    def correlation_analysis(self, sector_list):
        """
        分析多个板块间的资金流向相关性
        Args:
            sector_list: 板块名称列表
        """
        print(f"\n{'='*80}")
        print(f"【板块间资金流向相关性分析】")
        print(f"{'='*80}")
        
        sector_flows = {}
        
        for sector in sector_list:
            try:
                sector_data = self.get_sector_analysis(sector)
                if sector_data is not None:
                    sector_flows[sector] = sector_data['主力净流入'].sum()
            except:
                pass
        
        # 显示结果
        sorted_flows = sorted(sector_flows.items(), key=lambda x: x[1], reverse=True)
        for sector, flow in sorted_flows:
            print(f"{sector:15} | 总净流入: {flow/1e8:>8.2f}亿元")
        
        print(f"{'='*80}\n")
        return sector_flows
    
    def momentum_analysis(self, top_n=20):
        """
        动量分析 - 找涨幅大且有资金流入的股票
        Args:
            top_n: 返回前N条
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            # 计算动量分数: 涨幅 * 资金流入占比
            data = self.spot_data.copy()
            data['动量分数'] = data['涨跌幅'] * (data['主力净流入占比'] + 1)
            
            momentum = data.nlargest(top_n, '动量分数')
            
            print(f"\n{'='*80}")
            print(f"【动量分析】- 涨幅×资金流入强度")
            print(f"{'='*80}")
            
            result = momentum[['代码', '名称', '最新价', '涨跌幅', '主力净流入占比', '动量分数']].copy()
            result['主力净流入占比'] = result['主力净流入占比'].apply(lambda x: f"{x:.2f}%")
            result['动量分数'] = result['动量分数'].apply(lambda x: f"{x:.2f}")
            
            print(result.to_string(index=False))
            print(f"{'='*80}\n")
            
            return momentum
        except Exception as e:
            print(f"[错误] 动量分析失败: {e}")
            return None
    
    def volatility_analysis(self, top_n=20):
        """
        波动性分析 - 找波动大但资金流入的股票
        Args:
            top_n: 返回前N条
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            data = self.spot_data.copy()
            
            # 波动性指标：涨跌幅的绝对值
            data['波动性'] = abs(data['涨跌幅'])
            
            # 筛选有资金流入的股票
            positive_flow = data[data['主力净流入'] > 0].copy()
            volatility = positive_flow.nlargest(top_n, '波动性')
            
            print(f"\n{'='*80}")
            print(f"【波动性分析】- 波动大且有资金流入")
            print(f"{'='*80}")
            
            result = volatility[['代码', '名称', '最新价', '涨跌幅', '波动性', '主力净流入']].copy()
            result['主力净流入'] = result['主力净流入'].apply(lambda x: f"{x/1e8:.2f}亿")
            result['波动性'] = result['波动性'].apply(lambda x: f"{x:.2f}%")
            
            print(result.to_string(index=False))
            print(f"{'='*80}\n")
            
            return volatility
        except Exception as e:
            print(f"[错误] 波动性分析失败: {e}")
            return None
    
    def contrarian_analysis(self, top_n=20):
        """
        反向分析 - 找跌幅大但有资金流入的股票（抄底机会）
        Args:
            top_n: 返回前N条
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            data = self.spot_data.copy()
            
            # 筛选下跌但有资金流入的股票
            contrarian = data[(data['涨跌幅'] < 0) & (data['主力净流入'] > 0)].copy()
            contrarian = contrarian.nlargest(top_n, '主力净流入')
            
            print(f"\n{'='*80}")
            print(f"【反向分析】- 抄底机会（跌幅大但资金流入）")
            print(f"{'='*80}")
            
            result = contrarian[['代码', '名称', '最新价', '涨跌幅', '主力净流入']].copy()
            result['主力净流入'] = result['主力净流入'].apply(lambda x: f"{x/1e8:.2f}亿")
            result['涨跌幅'] = result['涨跌幅'].apply(lambda x: f"{x:.2f}%")
            
            print(result.to_string(index=False))
            print(f"{'='*80}\n")
            
            return contrarian
        except Exception as e:
            print(f"[错误] 反向分析失败: {e}")
            return None
    
    def distribution_analysis(self):
        """
        分布分析 - 分析资金流向的分布特征
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            data = self.spot_data.copy()
            flows = data['主力净流入']
            
            print(f"\n{'='*80}")
            print(f"【资金流向分布分析】")
            print(f"{'='*80}")
            print(f"总体统计:")
            print(f"  平均值: {flows.mean()/1e8:.2f}亿元")
            print(f"  中位数: {flows.median()/1e8:.2f}亿元")
            print(f"  标准差: {flows.std()/1e8:.2f}亿元")
            print(f"  最大值: {flows.max()/1e8:.2f}亿元")
            print(f"  最小值: {flows.min()/1e8:.2f}亿元")
            
            # 分位数分析
            print(f"\n分位数分析:")
            for q in [0.25, 0.5, 0.75, 0.9, 0.95]:
                print(f"  {q*100:.0f}分位: {flows.quantile(q)/1e8:.2f}亿元")
            
            print(f"{'='*80}\n")
            
            return {
                'mean': flows.mean(),
                'median': flows.median(),
                'std': flows.std(),
                'max': flows.max(),
                'min': flows.min()
            }
        except Exception as e:
            print(f"[错误] 分布分析失败: {e}")
            return None
    
    def get_hot_stocks(self, top_n=15):
        """
        获取热门股票 - 综合评分
        综合考虑：涨幅、资金流入、成交量
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            data = self.spot_data.copy()
            
            # 标准化各指标
            data['涨幅_norm'] = (data['涨跌幅'] - data['涨跌幅'].min()) / (data['涨跌幅'].max() - data['涨跌幅'].min())
            data['流入_norm'] = (data['主力净流入'] - data['主力净流入'].min()) / (data['主力净流入'].max() - data['主力净流入'].min())
            
            # 综合评分 (权重: 涨幅40%, 资金流入60%)
            data['热度分数'] = data['涨幅_norm'] * 0.4 + data['流入_norm'] * 0.6
            
            hot = data.nlargest(top_n, '热度分数')
            
            print(f"\n{'='*80}")
            print(f"【热门股票排行】- 综合热度评分")
            print(f"{'='*80}")
            
            result = hot[['代码', '名称', '最新价', '涨跌幅', '主力净流入', '热度分数']].copy()
            result['主力净流入'] = result['主力净流入'].apply(lambda x: f"{x/1e8:.2f}亿")
            result['热度分数'] = result['热度分数'].apply(lambda x: f"{x:.2f}")
            
            print(result.to_string(index=False))
            print(f"{'='*80}\n")
            
            return hot
        except Exception as e:
            print(f"[错误] 热门股票分析失败: {e}")
            return None
    
    def get_top300_analysis(self):
        """
        TOP300股票分析 - 获取开/高/低、总/流通市值、行业板块
        """
        print(f"\n{'='*80}")
        print(f"【TOP300股票分析】- 开/高/低、市值、行业")
        print(f"{'='*80}")
        
        try:
            # 获取沪深京A股票列表
            stock_list = ak.stock_zh_a_spot()
            
            # 检查可用的列
            available_cols = stock_list.columns.tolist()
            print(f"\n[信息] 可用列: {available_cols[:10]}...")
            
            # 按成交量排序，取前300
            if '成交量' in available_cols:
                stock_list = stock_list.nlargest(300, '成交量')
            else:
                stock_list = stock_list.head(300)
            
            # 选择可用的列
            select_cols = []
            for col in ['代码', '名称', '最新价', '开盘价', '最高价', '最低价',
                       '成交量', '成交额', '涨跌幅', '总市值', '流通市值']:
                if col in available_cols:
                    select_cols.append(col)
            
            if not select_cols:
                print("[警告] 无法找到所需列，使用原始数据")
                result = stock_list.head(300)
            else:
                result = stock_list[select_cols].copy()
            
            # 如果有市值列，进行分类
            if '总市值' in result.columns:
                result['市值等级'] = pd.cut(result['总市值'], 
                                           bins=[0, 300, 1000, 5000, float('inf')],
                                           labels=['小市值', '中市值', '大市值', '超大市值'])
            
            # 如果有价格列，计算振幅
            if '最高价' in result.columns and '最低价' in result.columns and '开盘价' in result.columns:
                result['振幅'] = ((result['最高价'] - result['最低价']) / result['开盘价'] * 100).round(2)
            
            # 格式化显示
            print("\n前30只TOP300股票:")
            print(result.head(30).to_string(index=False))
            print(f"\n总计: {len(result)}只股票")
            print(f"{'='*80}\n")
            
            return result
        
        except Exception as e:
            print(f"[错误] TOP300分析失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def identify_dragon_stocks(self, top_n=30):
        """
        龙头股识别 - 识别龙1、龙2、龙3
        龙1: 涨幅最大且资金流入最多
        龙2: 涨幅次大且资金流入次多
        龙3: 涨幅第三且资金流入第三
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        print(f"\n{'='*80}")
        print(f"【龙头股识别】- 异动龙头分析")
        print(f"{'='*80}")
        
        try:
            data = self.spot_data.copy()
            
            # 计算龙头分数：涨幅权重60% + 资金流入权重40%
            data['涨幅_rank'] = data['涨跌幅'].rank(pct=True)
            data['流入_rank'] = data['主力净流入'].rank(pct=True)
            data['龙头分数'] = data['涨幅_rank'] * 0.6 + data['流入_rank'] * 0.4
            
            # 只看上涨的股票
            up_data = data[data['涨跌幅'] > 0].copy()
            up_data = up_data.nlargest(top_n, '龙头分数')
            
            if len(up_data) >= 3:
                # 龙1：第一名
                dragon1 = up_data.iloc[0:1]
                print(f"\n【龙1】- 最强龙头")
                print(dragon1[['代码', '名称', '最新价', '涨跌幅', '主力净流入', '龙头分数']].to_string(index=False))
                
                # 龙2：第二名
                dragon2 = up_data.iloc[1:2]
                print(f"\n【龙2】- 次强龙头")
                print(dragon2[['代码', '名称', '最新价', '涨跌幅', '主力净流入', '龙头分数']].to_string(index=False))
                
                # 龙3：第三名
                dragon3 = up_data.iloc[2:3]
                print(f"\n【龙3】- 第三龙头")
                print(dragon3[['代码', '名称', '最新价', '涨跌幅', '主力净流入', '龙头分数']].to_string(index=False))
                
                # 其他关注
                print(f"\n【其他关注】- Top4-10龙头")
                others = up_data.iloc[3:10]
                print(others[['代码', '名称', '最新价', '涨跌幅', '主力净流入', '龙头分数']].to_string(index=False))
            
            print(f"{'='*80}\n")
            return up_data
        
        except Exception as e:
            print(f"[错误] 龙头识别失败: {e}")
            return None
    
    def get_industry_analysis(self):
        """
        申万行业分析 - 获取申万行业TOP10
        修复 sw_index_spot 错误，使用替代方案
        """
        print(f"\n{'='*80}")
        print(f"【申万行业分析】- 行业TOP10")
        print(f"{'='*80}")
        
        try:
            # 方案1：尝试使用 sw_index_spot (如果可用)
            try:
                industry_data = ak.sw_index_spot()
                print("\n申万一级行业指数表现:")
                result = industry_data.nlargest(10, '涨跌幅')[
                    ['行业代码', '行业名称', '最新价', '涨跌幅', '成交额']
                ]
                print(result.to_string(index=False))
                return industry_data
            except AttributeError:
                print("[提示] sw_index_spot 不可用，使用替代方案...")
                # 方案2：使用 stock_board_industry_name_em 获取行业列表
                try:
                    industry_list = ak.stock_board_industry_name_em()
                    print(f"\n获取到 {len(industry_list)} 个行业")
                    
                    # 对每个行业进行分析
                    industry_performance = []
                    for idx, industry in enumerate(industry_list.head(10).iterrows()):
                        industry_name = industry[1]['行业名称']
                        try:
                            # 获取该行业的股票
                            industry_stocks = ak.stock_board_industry_cons_em(symbol=industry_name)
                            if industry_stocks is not None and len(industry_stocks) > 0:
                                avg_change = industry_stocks['涨跌幅'].astype(float).mean()
                                total_volume = industry_stocks['成交量'].astype(float).sum()
                                
                                industry_performance.append({
                                    '行业名称': industry_name,
                                    '股票数': len(industry_stocks),
                                    '平均涨幅': avg_change,
                                    '总成交量': total_volume
                                })
                        except Exception as e:
                            print(f"  [跳过] {industry_name}: {str(e)[:50]}")
                            continue
                    
                    if industry_performance:
                        perf_df = pd.DataFrame(industry_performance)
                        perf_df = perf_df.nlargest(10, '平均涨幅')
                        print("\n申万行业表现TOP10（按平均涨幅）:")
                        print(perf_df.to_string(index=False))
                        return perf_df
                    else:
                        print("[警告] 无法获取行业数据")
                        return None
                
                except Exception as e2:
                    print(f"[错误] 替代方案也失败: {str(e2)[:100]}")
                    return None
        
        except Exception as e:
            print(f"[错误] 行业分析失败: {e}")
            return None
    
    def get_opportunity_signals(self, top_n=20):
        """
        获取机会标识 - 综合识别有潜力的股票
        标识：
        1. 涨幅大 + 资金流入多 = 强势上升
        2. 跌幅大 + 资金流入多 = 抄底机会
        3. 成交量突增 + 涨幅正 = 量价配合
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        print(f"\n{'='*80}")
        print(f"【机会标识识别】- 综合评分")
        print(f"{'='*80}")
        
        try:
            data = self.spot_data.copy()
            
            # 计算各类机会分数
            opportunities = []
            
            for idx, row in data.iterrows():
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
                if row['主力净流入'] > data['主力净流入'].quantile(0.8):
                    signals.append('资金关注')
                    score += 15
                
                if signals:
                    opportunities.append({
                        '代码': row['代码'],
                        '名称': row['名称'],
                        '最新价': row['最新价'],
                        '涨跌幅': row['涨跌幅'],
                        '主力净流入': row['主力净流入'],
                        '信号': ','.join(signals),
                        '机会分数': score
                    })
            
            if opportunities:
                opp_df = pd.DataFrame(opportunities)
                opp_df = opp_df.nlargest(top_n, '机会分数')
                
                print(f"\n发现 {len(opp_df)} 个机会标识:")
                print(opp_df[['代码', '名称', '最新价', '涨跌幅', '信号', '机会分数']].to_string(index=False))
                print(f"{'='*80}\n")
                
                return opp_df
            else:
                print("暂无机会标识")
                return None
        
        except Exception as e:
            print(f"[错误] 机会识别失败: {e}")
            return None


def main():
    """高级分析使用示例"""
    
    analyzer = AdvancedAnalysis()
    
    print("\n" + "="*80)
    print("【高级量化分析系统】")
    print("="*80)
    
    # 1. TOP300分析
    print("\n[1/7] 执行TOP300分析...")
    analyzer.get_top300_analysis()
    
    # 2. 龙头股识别
    print("\n[2/7] 执行龙头股识别...")
    analyzer.identify_dragon_stocks()
    
    # 3. 机会标识识别
    print("\n[3/7] 执行机会标识识别...")
    analyzer.get_opportunity_signals(top_n=15)
    
    # 4. 申万行业分析
    print("\n[4/7] 执行申万行业分析...")
    analyzer.get_industry_analysis()
    
    # 5. 板块相关性分析
    print("\n[5/7] 执行板块相关性分析...")
    sectors = ['电子', '医药', '金融', '房地产']
    analyzer.correlation_analysis(sectors)
    
    # 6. 动量分析
    print("\n[6/7] 执行动量分析...")
    analyzer.momentum_analysis(top_n=15)
    
    # 7. 热门股票
    print("\n[7/7] 执行热门股票分析...")
    analyzer.get_hot_stocks(top_n=20)
    
    print("\n" + "="*80)
    print("【分析完成】")
    print("="*80)


if __name__ == "__main__":
    main()


