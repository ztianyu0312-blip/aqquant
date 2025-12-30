# 持仓分析系统完整指南

## 概述

这是一个**专业级持仓分析系统**，集成了14个核心交易指标，可以自动生成风险预警、趋势判断、调仓信号。

## 核心指标体系（14个）

### ① 个股趋势分类（强势/震荡/下跌）

**指标来源**: MA5、MA20、MA60 组合趋势

**计算逻辑**:
```
MA5 > MA20 > MA60  → 强趋势（多头）
MA20 > MA5 > MA60  → 震荡（弱多）
MA5 < MA20 < MA60  → 弱趋势（空头）
```

**作用**:
- ✔ 一眼看出哪些票要坚决持有
- ✔ 哪些票不要加仓
- ✔ 哪些票必须止损

### ② 资金净流入趋势（主力资金）

**API**: AkShare：stock_individual_fund_flow

**指标**:
- 当日主力净流入
- 5日资金趋势（上升/下降）

**作用**:
- ✔ 主力连续流出 → 不要补仓
- ✔ 主力连续3天流入 → 可以加仓

### ③ 相对大盘强弱（强于市场？弱于市场？）

**计算**:
```
强弱值 = 股票7日涨幅 - 上证7日涨幅

强弱值含义:
≥ +5%   → 强势股（可加仓/持有）
-5%~+5% → 平（不操作）
≤ -5%   → 明显弱势（换股/减仓）
```

**作用**: 决定你是否换股

### ④ 个股风险评分（0-100分）

基于6个因素的综合评分：

| 因素 | 来源 | 评分含义 |
|------|------|---------|
| 波动率（ATR） | K线 | 高波动降低仓位 |
| 换手率 | 行情 | 炒作高减分 |
| 主力资金 | AkShare | 连续流出减分 |
| 趋势强度 | MA系统 | 多头加分 |
| 盈亏情况 | 自算 | 深度亏损减分 |
| 行业热度 | 板块指数 | 冷门行业减分 |

**最终输出**:
```
风险R分 = 0~100
（≤40 风险高 → 减仓）
```

### ⑤ 板块归属 + 板块强度

显示：
- 行业名称（不是 BK0448）
- 板块今日涨幅
- 板块近5日资金净流入
- 板块热度排名（前20/后20）

**作用**:
- ✔ 判断你是不是拿在弱板块
- ✔ 哪些板块值得调仓上去

### ⑥ 持仓结构分析

| 指标 | 作用 |
|------|------|
| 单票权重（不能>25%） | 避免踩雷 |
| 单行业权重（不能>40%） | 避免行业杀估值 |
| 仓位热度结构（强势票、弱势票数量） | 一眼知道仓位质量 |

### ⑦ 自动止盈止损预警

每只票显示：
- 止损价（成本 - 8%）
- 止盈价（最近高点 - ATR*2）
- 当前价格距离止损的%
- 当前价格距离压力位的%

### ⑧-⑭ 其他指标

- 浮动盈亏与盈亏率
- 持仓权重
- 主力净流入占比
- 换手率
- 成交额
- 行业分布
- 自动调仓建议

## 使用方法

### 基础使用

```python
from aqquant.portfolio import PortfolioAnalyzer

# 方式1：从CSV文件加载
analyzer = PortfolioAnalyzer('my_holdings.csv')
result = analyzer.analyze()

# 方式2：从DataFrame加载
import pandas as pd
holdings_df = pd.DataFrame({
    '代码': ['600703', '300750'],
    '数量': [1000, 200],
    '成本价': [22.5, 148]
})
analyzer = PortfolioAnalyzer(holdings_df)
result = analyzer.analyze()
```

### CSV格式示例

```csv
代码,数量,成本价
600703,1000,22.5
300750,200,148
000858,500,120
```

### 获取分析结果

```python
result = analyzer.analyze()

# 获取持仓明细（DataFrame）
positions = result['positions']
print(positions)

# 获取持仓总结（Dict）
summary = result['summary']
print(f"总市值: {summary['总市值']}")
print(f"总盈亏率: {summary['总盈亏率']:.2%}")
print(f"强势个股: {summary['强势个股']}")
print(f"弱势个股: {summary['弱势个股']}")

# 获取调仓建议（Dict）
suggestions = result['suggestions']
for suggestion in suggestions['suggestions']:
    print(f"[{suggestion['type']}] {suggestion['message']}")
```

## 输出字段说明

### positions DataFrame 包含的字段

| 字段 | 含义 | 示例 |
|------|------|------|
| 代码 | 股票代码 | 600703 |
| 名称 | 股票名称 | 三安光电 |
| 数量 | 持仓数量 | 1000 |
| 成本价 | 建仓成本 | 22.5 |
| 最新价 | 最新价格 | 24.1 |
| 盈亏率 | 盈亏百分比 | 7% |
| 浮动盈亏 | 浮动盈亏金额 | 1600 |
| 权重 | 在总市值的占比 | 5.2% |
| 涨跌幅 | 今日涨跌幅 | 2.1% |
| 趋势 | 强趋势/震荡/弱趋势 | 强趋势 |
| 强弱 | 强势/平/弱势 | 强势 |
| 主力净流入 | 主力资金净流入 | 3亿 |
| 行业 | 所属行业 | 半导体 |
| 行业热度 | 行业热度排名 | 3/32 |
| ATR | 波动率 | 0.8 |
| 风险评分 | 0-100分 | 72 |
| 建议 | 持仓建议 | 继续持有 |

### summary Dict 包含的字段

```python
{
    '总市值': 500000,           # 总持仓市值
    '总成本': 450000,           # 总建仓成本
    '总盈亏': 50000,            # 总浮动盈亏
    '总盈亏率': 0.111,          # 总盈亏率
    '持仓数量': 36,             # 持仓只数
    '强势个股': 12,             # 强趋势个股数
    '弱势个股': 14,             # 弱趋势个股数
    '高风险个股': 8,            # 风险评分≤40的个股
    '最大单票权重': 0.08,       # 最大单票权重
    '最大单票': '宁德时代(300750)',
    '行业分布': {               # 行业分布
        '半导体': 5,
        '新能源': 8,
        ...
    }
}
```

### suggestions Dict 包含的字段

```python
{
    'suggestions': [
        {
            'type': '风险预警',      # 类型：风险预警/调仓建议/机会提示/持仓评价
            'level': 'high',         # 等级：high/medium/low
            'message': '单票权重过高...'
        },
        ...
    ],
    'rebalance_needed': True         # 是否需要调仓
}
```

## 实战示例

### 示例1：完整持仓分析

```python
from aqquant.portfolio import analyze_holdings

# 快速分析
result = analyze_holdings('holdings.csv')

# 查看持仓明细
print("=== 持仓明细 ===")
print(result['positions'].to_string())

# 查看总结
print("\n=== 持仓总结 ===")
summary = result['summary']
print(f"总市值: ¥{summary['总市值']:,.0f}")
print(f"总盈亏: ¥{summary['总盈亏']:,.0f} ({summary['总盈亏率']:.2%})")
print(f"持仓数量: {summary['持仓数量']}只")
print(f"强势个股: {summary['强势个股']}只")
print(f"弱势个股: {summary['弱势个股']}只")
print(f"高风险个股: {summary['高风险个股']}只")

# 查看调仓建议
print("\n=== 调仓建议 ===")
for suggestion in result['suggestions']['suggestions']:
    print(f"[{suggestion['type']}] {suggestion['message']}")
```

### 示例2：筛选高风险持仓

```python
from aqquant.portfolio import PortfolioAnalyzer

analyzer = PortfolioAnalyzer('holdings.csv')
result = analyzer.analyze()

positions = result['positions']

# 筛选高风险个股
high_risk = positions[positions['风险评分'] <= 40]
print("高风险个股:")
print(high_risk[['代码', '名称', '风险评分', '建议']])

# 筛选弱势个股
weak = positions[positions['趋势'] == '弱趋势']
print("\n弱势个股:")
print(weak[['代码', '名称', '趋势', '强弱', '建议']])
```

### 示例3：行业分布分析

```python
from aqquant.portfolio import PortfolioAnalyzer

analyzer = PortfolioAnalyzer('holdings.csv')
result = analyzer.analyze()

summary = result['summary']

print("行业分布:")
for industry, count in summary['行业分布'].items():
    print(f"  {industry}: {count}只")
```

## 风险评分详解

### 评分规则

风险评分基于6个因素的加权计算：

```
基础分: 50

波动率(ATR) - 25%权重:
  - ATR > 2: -15分
  - ATR > 1: -10分
  - ATR ≤ 1: -5分

换手率 - 20%权重:
  - 换手率 > 20%: -15分
  - 换手率 > 10%: -10分
  - 换手率 < 2%: -5分

主力资金 - 25%权重:
  - 净流出 < -1亿: -20分
  - 净流出: -10分
  - 净流入 > 1亿: +10分

趋势强度 - 15%权重:
  - 强趋势: +15分
  - 震荡: +5分
  - 弱趋势: -15分

盈亏情况 - 10%权重:
  - 亏损 > 20%: -15分
  - 亏损 > 10%: -10分
  - 盈利 > 20%: +5分

行业热度 - 5%权重:
  - 热度 > 80%: +5分
  - 热度 < 20%: -5分

最终分数: 0-100分
```

### 风险等级

| 分数 | 等级 | 建议 |
|------|------|------|
| 0-40 | 高风险 | 建议减仓 |
| 40-60 | 中风险 | 观望 |
| 60-80 | 低风险 | 可持有 |
| 80-100 | 很低风险 | 可加仓 |

## 常见问题

### Q1: 为什么有些指标显示"无数据"？

A: 这通常是因为：
- 股票上市时间太短（少于60天）
- 网络连接问题
- 数据源暂时不可用

建议等待几分钟后重试。

### Q2: 如何更新行业映射？

A: 系统会自动从东方财富更新行业映射。如需手动更新：

```python
from aqquant.portfolio import IndustryMapper

mapper = IndustryMapper()
# 自动加载最新映射
```

### Q3: 如何导出分析结果？

A: 可以导出为CSV或JSON：

```python
result = analyzer.analyze()

# 导出为CSV
result['positions'].to_csv('analysis_result.csv', index=False)

# 导出为JSON
import json
with open('analysis_result.json', 'w') as f:
    json.dump({
        'summary': result['summary'],
        'suggestions': result['suggestions']
    }, f, indent=2, ensure_ascii=False)
```

### Q4: 如何自定义风险评分权重？

A: 可以继承RiskScorer类并重写score_risk方法：

```python
from aqquant.portfolio import RiskScorer

class CustomRiskScorer(RiskScorer):
    @staticmethod
    def score_risk(volatility, turnover, main_inflow, trend, pnl_ratio, industry_heat=None):
        # 自定义评分逻辑
        score = 50
        # ... 自定义计算
        return score
```

## 性能优化建议

1. **缓存行情数据**: 使用 `ttl_sec` 参数控制缓存时间
   ```python
   analyzer = PortfolioAnalyzer('holdings.csv', ttl_sec=60)
   ```

2. **只计算权重前30的技术指标**: 系统默认只对权重前30的股票计算技术指标，以节省时间

3. **批量分析**: 如需分析多个持仓组合，建议复用spot数据
   ```python
   from aqquant.utils.net import get_spot_cached
   
   spot = get_spot_cached(ttl_sec=60)
   # 多次使用同一份spot数据
   ```

## API参考

### PortfolioAnalyzer

```python
class PortfolioAnalyzer:
    def __init__(self, input_data: Union[str, pd.DataFrame], ttl_sec: float = 30.0)
    def analyze(self) -> Dict[str, Any]
```

### IndustryMapper

```python
class IndustryMapper:
    def get_name(self, bk_code: str) -> str
    def get_code(self, industry_name: str) -> str
```

### TrendAnalyzer

```python
class TrendAnalyzer:
    @staticmethod
    def get_ma_trend(ma5: float, ma20: float, ma60: float) -> str
    
    @staticmethod
    def fetch_ma(code: str) -> Dict[str, float]
```

### StrengthAnalyzer

```python
class StrengthAnalyzer:
    @staticmethod
    def fetch_strength(code: str, index_code: str = '000001') -> Dict[str, float]
```

### RiskScorer

```python
class RiskScorer:
    @staticmethod
    def calculate_atr(code: str, period: int = 14) -> Optional[float]
    
    @staticmethod
    def score_risk(
        volatility: Optional[float],
        turnover: Optional[float],
        main_inflow: Optional[float],
        trend: str,
        pnl_ratio: float,
        industry_heat: Optional[float] = None
    ) -> int
```

### 便捷函数

```python
def analyze_holdings(input_data: Union[str, pd.DataFrame]) -> Dict[str, Any]
```

## 更新日志

### v2.0 (2025-12)
- ✨ 新增14个核心交易指标
- ✨ 新增风险评分系统（0-100分）
- ✨ 新增自动调仓建议
- ✨ 新增持仓结构分析
- ✨ 新增行业映射功能
- 🚀 性能优化：只计算权重前30的技术指标
- 📊 完整的数据模型和输出格式

## 联系与反馈

如有问题或建议，欢迎反馈！

