"""
回测引擎 - 基于Backtrader框架
支持资金流信号、技术指标、策略回测
"""

import backtrader as bt
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import akshare as ak
from quant_tool import QuantTool


class FundFlowStrategy(bt.Strategy):
    """
    资金流策略 - 基于主力资金流向的交易策略
    """
    
    params = (
        ('inflow_threshold', 1e8),      # 净流入阈值（1亿）
        ('outflow_threshold', -5e7),    # 净流出阈值（-5000万）
        ('risk_percent', 0.02),         # 单笔风险占账户2%
    )
    
    def __init__(self):
        """初始化策略"""
        self.order = None
        self.buyprice = None
        self.buycomm = None
        
        # 添加技术指标
        self.ma20 = bt.indicators.SimpleMovingAverage(self.data.close, period=20)
        self.ma50 = bt.indicators.SimpleMovingAverage(self.data.close, period=50)
        self.rsi = bt.indicators.RSI(self.data.close, period=14)
        
        print("[策略] 资金流策略已初始化")
    
    def notify_order(self, order):
        """订单通知"""
        if order.status in [order.Submitted, order.Accepted]:
            return
        
        if order.status in [order.Completed]:
            if order.isbuy():
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
                print(f"[买入] 价格: {order.executed.price:.2f}, 数量: {order.executed.size}")
            
            elif order.issell():
                print(f"[卖出] 价格: {order.executed.price:.2f}, 利润: {order.executed.pnl:.2f}")
            
            self.order = None
        
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            print(f"[订单取消] 原因: {order.status}")
            self.order = None
    
    def notify_trade(self, trade):
        """交易通知"""
        if trade.isclosed:
            print(f"[交易完成] 利润: {trade.pnl:.2f}, 利润率: {trade.pnlpercent:.2f}%")
    
    def next(self):
        """每个交易日执行"""
        if self.order:
            return
        
        # 如果没有持仓
        if not self.position:
            # 买入信号：价格在20日均线上方 + RSI < 70
            if (self.data.close[0] > self.ma20[0] and 
                self.rsi[0] < 70 and 
                self.data.volume[0] > 0):
                
                # 计算买入数量
                size = int(self.broker.getcash() * self.params.risk_percent / self.data.close[0])
                self.order = self.buy(size=size)
        
        else:
            # 卖出信号：价格跌破20日均线 或 RSI > 80
            if (self.data.close[0] < self.ma20[0] or self.rsi[0] > 80):
                self.order = self.sell(size=self.position.size)


class MomentumStrategy(bt.Strategy):
    """
    动量策略 - 基于涨幅和资金流的组合策略
    """
    
    params = (
        ('momentum_period', 5),         # 动量周期
        ('min_volume', 1e7),            # 最小成交量
    )
    
    def __init__(self):
        """初始化策略"""
        self.order = None
        
        # 计算动量
        self.momentum = self.data.close / self.data.close(-self.params.momentum_period) - 1
        
        # 成交量均线
        self.vol_ma = bt.indicators.SimpleMovingAverage(self.data.volume, period=20)
        
        print("[策略] 动量策略已初始化")
    
    def next(self):
        """每个交易日执行"""
        if self.order:
            return
        
        if not self.position:
            # 买入信号：动量 > 2% + 成交量 > 均线
            if (self.momentum[0] > 0.02 and 
                self.data.volume[0] > self.vol_ma[0]):
                
                size = int(self.broker.getcash() * 0.1 / self.data.close[0])
                self.order = self.buy(size=size)
        
        else:
            # 卖出信号：动量 < -1%
            if self.momentum[0] < -0.01:
                self.order = self.sell(size=self.position.size)


class BacktestEngine:
    """回测引擎"""
    
    def __init__(self, cash=100000, commission=0.001):
        """
        初始化回测引擎
        Args:
            cash: 初始资金
            commission: 手续费率
        """
        self.cash = cash
        self.commission = commission
        self.cerebro = None
        self.results = None
        
        print(f"[回测] 初始资金: {cash:,.0f}元, 手续费: {commission*100:.2f}%")
    
    def add_data(self, df, name='stock'):
        """
        添加数据
        Args:
            df: 包含OHLCV的DataFrame
            name: 数据名称
        """
        if self.cerebro is None:
            self.cerebro = bt.Cerebro()
        
        # 转换为backtrader格式
        data = bt.feeds.PandasData(
            dataname=df,
            fromdate=df.index[0],
            todate=df.index[-1]
        )
        
        self.cerebro.adddata(data, name=name)
        print(f"[数据] 已添加 {name}, 数据量: {len(df)}")
    
    def add_strategy(self, strategy_class, **kwargs):
        """
        添加策略
        Args:
            strategy_class: 策略类
            **kwargs: 策略参数
        """
        if self.cerebro is None:
            self.cerebro = bt.Cerebro()
        
        self.cerebro.addstrategy(strategy_class, **kwargs)
        print(f"[策略] 已添加 {strategy_class.__name__}")
    
    def run(self):
        """运行回测"""
        if self.cerebro is None:
            print("[错误] 未添加数据或策略")
            return None
        
        # 设置初始资金
        self.cerebro.broker.setcash(self.cash)
        
        # 设置手续费
        self.cerebro.broker.setcommission(commission=self.commission)
        
        print("[回测] 开始运行...")
        self.results = self.cerebro.run()
        print("[回测] 完成")
        
        return self.results
    
    def get_performance(self):
        """获取性能指标"""
        if self.results is None:
            print("[错误] 未运行回测")
            return None
        
        strat = self.results[0]
        
        # 获取最终价值
        final_value = self.cerebro.broker.getvalue()
        total_return = (final_value - self.cash) / self.cash * 100
        
        print(f"\n{'='*80}")
        print(f"【回测结果】")
        print(f"{'='*80}")
        print(f"初始资金: {self.cash:,.0f}元")
        print(f"最终资金: {final_value:,.0f}元")
        print(f"总收益: {final_value - self.cash:,.0f}元")
        print(f"收益率: {total_return:.2f}%")
        print(f"{'='*80}\n")
        
        return {
            'initial_cash': self.cash,
            'final_value': final_value,
            'total_return': final_value - self.cash,
            'return_rate': total_return
        }
    
    def plot(self, style='candlestick'):
        """
        绘制回测结果
        Args:
            style: 绘图风格
        """
        if self.cerebro is None:
            print("[错误] 未运行回测")
            return
        
        try:
            self.cerebro.plot(style=style)
            print("[绘图] 已生成回测图表")
        except Exception as e:
            print(f"[错误] 绘图失败: {e}")


class StrategyBacktester:
    """策略回测器 - 高级接口"""
    
    def __init__(self, stock_code, start_date, end_date, cash=100000):
        """
        初始化回测器
        Args:
            stock_code: 股票代码
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            cash: 初始资金
        """
        self.stock_code = stock_code
        self.start_date = start_date
        self.end_date = end_date
        self.cash = cash
        self.data = None
        
        print(f"[回测器] 初始化: {stock_code}, {start_date}-{end_date}")
    
    def fetch_data(self):
        """获取历史数据"""
        try:
            print(f"[数据] 正在获取 {self.stock_code} 的历史数据...")
            
            # 使用akshare获取数据
            df = ak.stock_zh_a_hist(
                symbol=self.stock_code,
                start_date=self.start_date,
                end_date=self.end_date,
                adjust='qfq'
            )
            
            # 转换列名
            df.columns = ['date', 'open', 'close', 'high', 'low', 'volume', 'amount', 'amplitude', 'change', 'change_rate', 'turnover']
            
            # 设置日期为索引
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            # 转换为backtrader需要的格式
            df = df[['open', 'high', 'low', 'close', 'volume']]
            df.columns = ['open', 'high', 'low', 'close', 'volume']
            
            self.data = df
            print(f"[数据] 已获取 {len(df)} 条数据")
            
            return df
        except Exception as e:
            print(f"[错误] 获取数据失败: {e}")
            return None
    
    def backtest_fund_flow(self):
        """回测资金流策略"""
        if self.data is None:
            self.fetch_data()
        
        engine = BacktestEngine(cash=self.cash)
        engine.add_data(self.data, name=self.stock_code)
        engine.add_strategy(FundFlowStrategy)
        engine.run()
        
        return engine.get_performance()
    
    def backtest_momentum(self):
        """回测动量策略"""
        if self.data is None:
            self.fetch_data()
        
        engine = BacktestEngine(cash=self.cash)
        engine.add_data(self.data, name=self.stock_code)
        engine.add_strategy(MomentumStrategy)
        engine.run()
        
        return engine.get_performance()
    
    def backtest_combined(self):
        """回测组合策略"""
        if self.data is None:
            self.fetch_data()
        
        print("\n[回测] 测试资金流策略...")
        result1 = self.backtest_fund_flow()
        
        print("\n[回测] 测试动量策略...")
        result2 = self.backtest_momentum()
        
        return {
            'fund_flow': result1,
            'momentum': result2
        }


def main():
    """使用示例"""
    
    # 示例1: 回测单只股票
    print("\n" + "="*80)
    print("【示例1】回测浦发银行（600000）")
    print("="*80 + "\n")
    
    backtester = StrategyBacktester(
        stock_code='600000',
        start_date='20240101',
        end_date='20241231',
        cash=100000
    )
    
    # 获取数据
    backtester.fetch_data()
    
    # 回测资金流策略
    print("\n【资金流策略回测】")
    result = backtester.backtest_fund_flow()
    
    # 示例2: 回测多个策略
    print("\n" + "="*80)
    print("【示例2】对比多个策略")
    print("="*80 + "\n")
    
    results = backtester.backtest_combined()


if __name__ == "__main__":
    main()


