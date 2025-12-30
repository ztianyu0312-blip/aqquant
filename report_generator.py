"""
报告生成器 - 基于QuantStats框架
生成策略性能报告、风险分析、可视化图表
"""

import pandas as pd
import numpy as np
from datetime import datetime
import json
import os

try:
    import quantstats as qs
except ImportError:
    print("[警告] quantstats未安装，部分功能不可用")
    qs = None

import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib import rcParams

# 设置中文字体
rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False


class ReportGenerator:
    """报告生成器"""
    
    def __init__(self, strategy_name='Strategy', output_dir='reports'):
        """
        初始化报告生成器
        Args:
            strategy_name: 策略名称
            output_dir: 输出目录
        """
        self.strategy_name = strategy_name
        self.output_dir = output_dir
        self.returns = None
        self.benchmark = None
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        print(f"[报告] 初始化报告生成器: {strategy_name}")
    
    def set_returns(self, returns):
        """
        设置策略收益率
        Args:
            returns: 日收益率Series (index为日期, values为收益率)
        """
        self.returns = returns
        print(f"[报告] 已设置收益数据, 长度: {len(returns)}")
    
    def set_benchmark(self, benchmark):
        """
        设置基准收益率
        Args:
            benchmark: 基准收益率Series
        """
        self.benchmark = benchmark
        print(f"[报告] 已设置基准数据")
    
    def calculate_metrics(self):
        """计算性能指标"""
        if self.returns is None:
            print("[错误] 未设置收益数据")
            return None
        
        returns = self.returns
        
        # 基础指标
        total_return = (1 + returns).prod() - 1
        annual_return = (1 + total_return) ** (252 / len(returns)) - 1
        annual_vol = returns.std() * np.sqrt(252)
        sharpe_ratio = annual_return / annual_vol if annual_vol > 0 else 0
        
        # 最大回撤
        cumulative = (1 + returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # 胜率
        win_rate = (returns > 0).sum() / len(returns)
        
        # 盈亏比
        avg_win = returns[returns > 0].mean() if (returns > 0).any() else 0
        avg_loss = returns[returns < 0].mean() if (returns < 0).any() else 0
        profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        
        # 索提诺比率
        downside_vol = returns[returns < 0].std() * np.sqrt(252)
        sortino_ratio = annual_return / downside_vol if downside_vol > 0 else 0
        
        metrics = {
            '总收益率': total_return,
            '年化收益率': annual_return,
            '年化波动率': annual_vol,
            '夏普比率': sharpe_ratio,
            '索提诺比率': sortino_ratio,
            '最大回撤': max_drawdown,
            '胜率': win_rate,
            '盈亏比': profit_factor,
            '交易天数': len(returns),
        }
        
        return metrics
    
    def print_metrics(self):
        """打印性能指标"""
        metrics = self.calculate_metrics()
        
        if metrics is None:
            return
        
        print(f"\n{'='*80}")
        print(f"【{self.strategy_name} - 性能指标】")
        print(f"{'='*80}")
        print(f"总收益率:        {metrics['总收益率']:>10.2%}")
        print(f"年化收益率:      {metrics['年化收益率']:>10.2%}")
        print(f"年化波动率:      {metrics['年化波动率']:>10.2%}")
        print(f"夏普比率:        {metrics['夏普比率']:>10.2f}")
        print(f"索提诺比率:      {metrics['索提诺比率']:>10.2f}")
        print(f"最大回撤:        {metrics['最大回撤']:>10.2%}")
        print(f"胜率:            {metrics['胜率']:>10.2%}")
        print(f"盈亏比:          {metrics['盈亏比']:>10.2f}")
        print(f"交易天数:        {metrics['交易天数']:>10.0f}")
        print(f"{'='*80}\n")
        
        return metrics
    
    def generate_html_report(self, filename=None):
        """
        生成HTML报告
        Args:
            filename: 输出文件名
        """
        if self.returns is None:
            print("[错误] 未设置收益数据")
            return
        
        if filename is None:
            filename = f"{self.strategy_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        
        filepath = os.path.join(self.output_dir, filename)
        
        if qs is not None:
            try:
                print(f"[报告] 正在生成HTML报告: {filename}")
                qs.reports.html(
                    self.returns,
                    benchmark=self.benchmark,
                    output=filepath,
                    title=self.strategy_name
                )
                print(f"[成功] 报告已生成: {filepath}")
            except Exception as e:
                print(f"[错误] 生成HTML报告失败: {e}")
        else:
            print("[警告] quantstats未安装，无法生成HTML报告")
    
    def plot_cumulative_return(self, figsize=(12, 6)):
        """绘制累计收益率"""
        if self.returns is None:
            print("[错误] 未设置收益数据")
            return
        
        cumulative = (1 + self.returns).cumprod()
        
        plt.figure(figsize=figsize)
        plt.plot(cumulative.index, cumulative.values, label=self.strategy_name, linewidth=2)
        
        if self.benchmark is not None:
            benchmark_cum = (1 + self.benchmark).cumprod()
            plt.plot(benchmark_cum.index, benchmark_cum.values, label='基准', linewidth=2, alpha=0.7)
        
        plt.xlabel('日期')
        plt.ylabel('累计收益率')
        plt.title(f'{self.strategy_name} - 累计收益率')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        filepath = os.path.join(self.output_dir, 'cumulative_return.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        print(f"[图表] 已保存: {filepath}")
        plt.close()
    
    def plot_drawdown(self, figsize=(12, 6)):
        """绘制回撤曲线"""
        if self.returns is None:
            print("[错误] 未设置收益数据")
            return
        
        cumulative = (1 + self.returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        
        plt.figure(figsize=figsize)
        plt.fill_between(drawdown.index, drawdown.values, 0, alpha=0.3, color='red')
        plt.plot(drawdown.index, drawdown.values, color='red', linewidth=1)
        
        plt.xlabel('日期')
        plt.ylabel('回撤率')
        plt.title(f'{self.strategy_name} - 回撤曲线')
        plt.grid(True, alpha=0.3)
        
        filepath = os.path.join(self.output_dir, 'drawdown.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        print(f"[图表] 已保存: {filepath}")
        plt.close()
    
    def plot_monthly_returns(self, figsize=(12, 6)):
        """绘制月度收益率热力图"""
        if self.returns is None:
            print("[错误] 未设置收益数据")
            return
        
        # 计算月度收益率
        monthly_returns = self.returns.resample('M').apply(lambda x: (1 + x).prod() - 1)
        
        # 转换为矩阵格式
        monthly_returns.index = pd.to_datetime(monthly_returns.index)
        monthly_matrix = monthly_returns.values.reshape(-1, 12)
        
        plt.figure(figsize=figsize)
        sns.heatmap(monthly_matrix, annot=True, fmt='.2%', cmap='RdYlGn', center=0)
        plt.title(f'{self.strategy_name} - 月度收益率')
        plt.xlabel('月份')
        plt.ylabel('年份')
        
        filepath = os.path.join(self.output_dir, 'monthly_returns.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        print(f"[图表] 已保存: {filepath}")
        plt.close()
    
    def plot_distribution(self, figsize=(12, 6)):
        """绘制收益率分布"""
        if self.returns is None:
            print("[错误] 未设置收益数据")
            return
        
        fig, axes = plt.subplots(1, 2, figsize=figsize)
        
        # 直方图
        axes[0].hist(self.returns, bins=50, edgecolor='black', alpha=0.7)
        axes[0].set_xlabel('日收益率')
        axes[0].set_ylabel('频数')
        axes[0].set_title('收益率分布')
        axes[0].grid(True, alpha=0.3)
        
        # Q-Q图
        from scipy import stats
        stats.probplot(self.returns, dist="norm", plot=axes[1])
        axes[1].set_title('Q-Q图')
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        filepath = os.path.join(self.output_dir, 'distribution.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        print(f"[图表] 已保存: {filepath}")
        plt.close()
    
    def generate_all_reports(self):
        """生成所有报告和图表"""
        print(f"\n{'='*80}")
        print(f"【生成完整报告】")
        print(f"{'='*80}\n")
        
        # 打印指标
        self.print_metrics()
        
        # 生成图表
        print("[图表] 生成累计收益率图表...")
        self.plot_cumulative_return()
        
        print("[图表] 生成回撤曲线图表...")
        self.plot_drawdown()
        
        print("[图表] 生成月度收益率热力图...")
        self.plot_monthly_returns()
        
        print("[图表] 生成收益率分布图表...")
        self.plot_distribution()
        
        # 生成HTML报告
        print("[报告] 生成HTML报告...")
        self.generate_html_report()
        
        print(f"\n{'='*80}")
        print(f"【报告生成完成】")
        print(f"输出目录: {os.path.abspath(self.output_dir)}")
        print(f"{'='*80}\n")
    
    def export_metrics_json(self, filename=None):
        """导出指标为JSON"""
        if filename is None:
            filename = f"{self.strategy_name}_metrics.json"
        
        metrics = self.calculate_metrics()
        
        filepath = os.path.join(self.output_dir, filename)
        
        # 转换为可序列化的格式
        metrics_json = {k: float(v) if isinstance(v, (np.floating, np.integer)) else v 
                       for k, v in metrics.items()}
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(metrics_json, f, indent=2, ensure_ascii=False)
        
        print(f"[导出] 指标已导出: {filepath}")


class PortfolioAnalyzer:
    """投资组合分析器"""
    
    def __init__(self, portfolio_name='Portfolio'):
        """
        初始化投资组合分析器
        Args:
            portfolio_name: 投资组合名称
        """
        self.portfolio_name = portfolio_name
        self.positions = {}  # {股票代码: 持仓数量}
        self.prices = {}     # {股票代码: 当前价格}
        
        print(f"[组合] 初始化投资组合: {portfolio_name}")
    
    def add_position(self, stock_code, quantity, price):
        """
        添加持仓
        Args:
            stock_code: 股票代码
            quantity: 持仓数量
            price: 当前价格
        """
        self.positions[stock_code] = quantity
        self.prices[stock_code] = price
        print(f"[持仓] 已添加 {stock_code}: {quantity}股 @ {price}元")
    
    def get_portfolio_value(self):
        """获取投资组合总价值"""
        total_value = sum(self.positions[code] * self.prices[code] 
                         for code in self.positions)
        return total_value
    
    def get_position_weights(self):
        """获取持仓权重"""
        total_value = self.get_portfolio_value()
        weights = {code: (self.positions[code] * self.prices[code]) / total_value 
                  for code in self.positions}
        return weights
    
    def print_portfolio_summary(self):
        """打印投资组合汇总"""
        total_value = self.get_portfolio_value()
        weights = self.get_position_weights()
        
        print(f"\n{'='*80}")
        print(f"【{self.portfolio_name} - 投资组合汇总】")
        print(f"{'='*80}")
        print(f"总价值: {total_value:,.0f}元\n")
        
        print(f"{'代码':<10} {'数量':<10} {'价格':<10} {'价值':<15} {'权重':<10}")
        print("-" * 60)
        
        for code in self.positions:
            qty = self.positions[code]
            price = self.prices[code]
            value = qty * price
            weight = weights[code]
            
            print(f"{code:<10} {qty:<10} {price:<10.2f} {value:<15,.0f} {weight:<10.2%}")
        
        print("-" * 60)
        print(f"{'总计':<10} {'':<10} {'':<10} {total_value:<15,.0f} {'100.00%':<10}")
        print(f"{'='*80}\n")


def main():
    """使用示例"""
    
    # 示例1: 生成策略报告
    print("\n" + "="*80)
    print("【示例1】生成策略性能报告")
    print("="*80 + "\n")
    
    # 生成模拟收益数据
    dates = pd.date_range('2024-01-01', periods=252, freq='D')
    returns = pd.Series(
        np.random.normal(0.0005, 0.01, 252),
        index=dates,
        name='Strategy Returns'
    )
    
    # 创建报告生成器
    reporter = ReportGenerator(strategy_name='双均线策略', output_dir='reports')
    reporter.set_returns(returns)
    
    # 打印指标
    reporter.print_metrics()
    
    # 生成所有报告
    reporter.generate_all_reports()
    
    # 示例2: 投资组合分析
    print("\n" + "="*80)
    print("【示例2】投资组合分析")
    print("="*80 + "\n")
    
    portfolio = PortfolioAnalyzer('我的投资组合')
    portfolio.add_position('600000', 1000, 12.5)  # 浦发银行
    portfolio.add_position('000858', 500, 25.3)   # 五粮液
    portfolio.add_position('000651', 2000, 8.7)   # 格力电器
    
    portfolio.print_portfolio_summary()


if __name__ == "__main__":
    main()


