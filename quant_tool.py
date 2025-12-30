"""
量化分析工具 - 实时资金流向分析
功能：获取A股市场资金流向、板块分析、个股筛选
"""

import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')


class QuantTool:
    """量化分析工具类"""
    
    def __init__(self, date=None):
        """
        初始化工具
        Args:
            date: 查询日期，格式'YYYYMMDD'，默认为今天
        """
        if date is None:
            self.date = datetime.now().strftime('%Y%m%d')
        else:
            self.date = date
        
        self.spot_data = None
        self.flow_data = None
        print(f"[初始化] 量化工具已启动，查询日期: {self.date}")
    
    def fetch_spot_data(self):
        """获取所有A股实时行情数据"""
        try:
            print("[获取] 正在获取全市场行情数据...")
            self.spot_data = ak.stock_zh_a_spot_em()
            print(f"[成功] 获取 {len(self.spot_data)} 只股票数据")
            return self.spot_data
        except Exception as e:
            print(f"[错误] 获取行情数据失败: {e}")
            return None
    
    def fetch_fund_flow(self, market='all'):
        """
        获取资金流向数据
        Args:
            market: 'all'全市场, 'sh'沪深, 'sz'深市
        """
        try:
            print(f"[获取] 正在获取{market}市场资金流向...")
            self.flow_data = ak.stock_individual_fund_flow(stock='sh', market=market)
            print(f"[成功] 获取资金流向数据")
            return self.flow_data
        except Exception as e:
            print(f"[错误] 获取资金流向失败: {e}")
            return None
    
    def get_top_inflow(self, top_n=10):
        """
        获取净流入Top N的股票（尾盘抢筹）
        Args:
            top_n: 返回前N条
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            # 筛选主力净流入为正的股票
            positive_flow = self.spot_data[self.spot_data['主力净流入'] > 0].copy()
            top_inflow = positive_flow.sort_values('主力净流入', ascending=False).head(top_n)
            
            # 格式化输出
            result = top_inflow[['代码', '名称', '最新价', '涨跌幅', '主力净流入', '主力净流入占比']].copy()
            result['主力净流入'] = result['主力净流入'].apply(lambda x: f"{x/1e8:.2f}亿")
            
            print(f"\n{'='*80}")
            print(f"【尾盘抢筹Top {top_n}】- 主力净流入排名")
            print(f"{'='*80}")
            print(result.to_string(index=False))
            print(f"{'='*80}\n")
            
            return top_inflow
        except Exception as e:
            print(f"[错误] 获取净流入数据失败: {e}")
            return None
    
    def get_top_outflow(self, top_n=10):
        """
        获取净流出Top N的股票（主力出逃）
        Args:
            top_n: 返回前N条
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            # 筛选主力净流出为负的股票
            negative_flow = self.spot_data[self.spot_data['主力净流入'] < 0].copy()
            top_outflow = negative_flow.sort_values('主力净流入', ascending=True).head(top_n)
            
            # 格式化输出
            result = top_outflow[['代码', '名称', '最新价', '涨跌幅', '主力净流入', '主力净流入占比']].copy()
            result['主力净流入'] = result['主力净流入'].apply(lambda x: f"{x/1e8:.2f}亿")
            
            print(f"\n{'='*80}")
            print(f"【主力出逃Top {top_n}】- 主力净流出排名")
            print(f"{'='*80}")
            print(result.to_string(index=False))
            print(f"{'='*80}\n")
            
            return top_outflow
        except Exception as e:
            print(f"[错误] 获取净流出数据失败: {e}")
            return None
    
    def get_sector_analysis(self, sector_name):
        """
        分析特定板块的资金流向
        Args:
            sector_name: 板块名称，如'电子', '医药', '金融'
        """
        try:
            print(f"[获取] 正在获取{sector_name}板块成分...")
            sector_stocks = ak.stock_board_industry_name_cons(symbol=sector_name)
            
            if sector_stocks is None or len(sector_stocks) == 0:
                print(f"[警告] 未找到{sector_name}板块数据")
                return None
            
            # 与行情数据合并
            if self.spot_data is None:
                self.fetch_spot_data()
            
            # 获取板块内股票的资金流向
            sector_codes = sector_stocks['代码'].tolist()
            sector_flow = self.spot_data[self.spot_data['代码'].isin(sector_codes)].copy()
            
            # 统计分析
            total_inflow = sector_flow['主力净流入'].sum()
            avg_inflow = sector_flow['主力净流入'].mean()
            inflow_count = len(sector_flow[sector_flow['主力净流入'] > 0])
            outflow_count = len(sector_flow[sector_flow['主力净流入'] < 0])
            
            print(f"\n{'='*80}")
            print(f"【{sector_name}板块分析】")
            print(f"{'='*80}")
            print(f"板块股票数: {len(sector_flow)}")
            print(f"主力净流入(总): {total_inflow/1e8:.2f}亿元")
            print(f"主力净流入(平均): {avg_inflow/1e8:.2f}亿元")
            print(f"净流入股票数: {inflow_count} | 净流出股票数: {outflow_count}")
            
            # 显示板块内Top 5
            print(f"\n{sector_name}板块资金流入Top 5:")
            top_sector = sector_flow.nlargest(5, '主力净流入')[['代码', '名称', '最新价', '涨跌幅', '主力净流入']]
            top_sector['主力净流入'] = top_sector['主力净流入'].apply(lambda x: f"{x/1e8:.2f}亿")
            print(top_sector.to_string(index=False))
            print(f"{'='*80}\n")
            
            return sector_flow
        except Exception as e:
            print(f"[错误] 板块分析失败: {e}")
            return None
    
    def get_market_summary(self):
        """获取全市场资金流向汇总"""
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            total_inflow = self.spot_data['主力净流入'].sum()
            inflow_count = len(self.spot_data[self.spot_data['主力净流入'] > 0])
            outflow_count = len(self.spot_data[self.spot_data['主力净流入'] < 0])
            avg_increase = self.spot_data['涨跌幅'].mean()
            
            print(f"\n{'='*80}")
            print(f"【全市场资金流向汇总】- {self.date}")
            print(f"{'='*80}")
            print(f"总股票数: {len(self.spot_data)}")
            print(f"主力总净流入: {total_inflow/1e8:.2f}亿元")
            print(f"净流入股票数: {inflow_count} ({inflow_count/len(self.spot_data)*100:.1f}%)")
            print(f"净流出股票数: {outflow_count} ({outflow_count/len(self.spot_data)*100:.1f}%)")
            print(f"平均涨跌幅: {avg_increase:.2f}%")
            print(f"{'='*80}\n")
            
            return {
                'total_inflow': total_inflow,
                'inflow_count': inflow_count,
                'outflow_count': outflow_count,
                'avg_increase': avg_increase
            }
        except Exception as e:
            print(f"[错误] 市场汇总失败: {e}")
            return None
    
    def filter_by_criteria(self, min_inflow=0, max_increase=None, min_increase=None):
        """
        按条件筛选股票
        Args:
            min_inflow: 最小净流入(亿元)
            max_increase: 最大涨跌幅(%)
            min_increase: 最小涨跌幅(%)
        """
        if self.spot_data is None:
            self.fetch_spot_data()
        
        try:
            result = self.spot_data.copy()
            
            # 转换单位
            min_inflow_value = min_inflow * 1e8
            
            # 应用筛选条件
            result = result[result['主力净流入'] >= min_inflow_value]
            
            if max_increase is not None:
                result = result[result['涨跌幅'] <= max_increase]
            
            if min_increase is not None:
                result = result[result['涨跌幅'] >= min_increase]
            
            result = result.sort_values('主力净流入', ascending=False)
            
            print(f"\n{'='*80}")
            print(f"【筛选结果】")
            print(f"条件: 净流入≥{min_inflow}亿", end="")
            if max_increase: print(f" | 涨跌幅≤{max_increase}%", end="")
            if min_increase: print(f" | 涨跌幅≥{min_increase}%", end="")
            print()
            print(f"{'='*80}")
            print(f"符合条件的股票数: {len(result)}")
            
            if len(result) > 0:
                display = result[['代码', '名称', '最新价', '涨跌幅', '主力净流入']].head(20).copy()
                display['主力净流入'] = display['主力净流入'].apply(lambda x: f"{x/1e8:.2f}亿")
                print(display.to_string(index=False))
            
            print(f"{'='*80}\n")
            return result
        except Exception as e:
            print(f"[错误] 筛选失败: {e}")
            return None
    
    def export_to_csv(self, data, filename=None):
        """导出数据到CSV"""
        if filename is None:
            filename = f"quant_analysis_{self.date}.csv"
        
        try:
            data.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"[成功] 数据已导出到: {filename}")
        except Exception as e:
            print(f"[错误] 导出失败: {e}")


def main():
    """主函数 - 使用示例"""
    
    # 初始化工具
    tool = QuantTool()
    
    # 1. 获取全市场汇总
    tool.get_market_summary()
    
    # 2. 获取尾盘抢筹Top 10
    tool.get_top_inflow(top_n=10)
    
    # 3. 获取主力出逃Top 10
    tool.get_top_outflow(top_n=10)
    
    # 4. 分析特定板块
    sectors = ['电子', '医药', '金融']
    for sector in sectors:
        tool.get_sector_analysis(sector)
    
    # 5. 按条件筛选 - 找净流入>1亿且涨幅在-5%~5%的股票
    filtered = tool.filter_by_criteria(min_inflow=1, min_increase=-5, max_increase=5)
    
    # 6. 导出数据
    if filtered is not None and len(filtered) > 0:
        tool.export_to_csv(filtered)


if __name__ == "__main__":
    main()


