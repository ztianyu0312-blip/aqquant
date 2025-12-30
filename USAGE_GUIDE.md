# 量化分析工具 - 使用指南

## 📋 目录结构

```
.
├── quant_tool.py              # 核心工具类
├── advanced_analysis.py       # 高级分析模块
├── quick_start.py            # 交互式启动脚本
├── examples.py               # 10个完整示例
├── config.py                 # 配置文件
├── requirements.txt          # 依赖包列表
├── README.md                 # 项目说明
└── USAGE_GUIDE.md           # 本文件
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行交互式菜单

```bash
python quick_start.py
```

### 3. 或直接运行示例

```bash
python examples.py
```

## 💡 核心概念

### QuantTool 类 - 基础工具

提供基础的数据获取和分析功能：

```python
from quant_tool import QuantTool

tool = QuantTool()  # 初始化，默认查询今天的数据

# 或指定日期
tool = QuantTool(date='20251202')
```

**主要方法：**
- `fetch_spot_data()` - 获取行情数据
- `get_market_summary()` - 市场汇总
- `get_top_inflow()` - 净流入排名
- `get_top_outflow()` - 净流出排名
- `get_sector_analysis()` - 板块分析
- `filter_by_criteria()` - 条件筛选
- `export_to_csv()` - 导出数据

### AdvancedAnalysis 类 - 高级分析

继承QuantTool，提供更深入的分析：

```python
from advanced_analysis import AdvancedAnalysis

analyzer = AdvancedAnalysis()
```

**主要方法：**
- `momentum_analysis()` - 动量分析
- `contrarian_analysis()` - 反向分析
- `volatility_analysis()` - 波动性分析
- `get_hot_stocks()` - 热门股票
- `distribution_analysis()` - 分布分析
- `correlation_analysis()` - 板块相关性

## 📊 使用场景

### 场景1: 日常市场监控

```python
from quant_tool import QuantTool

tool = QuantTool()

# 获取市场概览
tool.get_market_summary()

# 查看今日热点
tool.get_top_inflow(10)
tool.get_top_outflow(10)
```

### 场景2: 板块轮动分析

```python
from advanced_analysis import AdvancedAnalysis

analyzer = AdvancedAnalysis()

# 分析多个板块的资金流向
sectors = ['电子', '医药', '金融', '房地产']
sector_flows = analyzer.correlation_analysis(sectors)
```

### 场景3: 寻找投资机会

```python
from quant_tool import QuantTool

tool = QuantTool()

# 强势股：净流入>1亿且涨幅>2%
strong = tool.filter_by_criteria(min_inflow=1, min_increase=2)

# 低吸机会：净流入>0.5亿且跌幅>-2%
dip = tool.filter_by_criteria(min_inflow=0.5, max_increase=-2)

# 温和上升：净流入>0.2亿且涨幅0-3%
moderate = tool.filter_by_criteria(min_inflow=0.2, min_increase=0, max_increase=3)
```

### 场景4: 反向交易

```python
from advanced_analysis import AdvancedAnalysis

analyzer = AdvancedAnalysis()

# 找抄底机会：跌幅大但有资金流入
contrarian = analyzer.contrarian_analysis(top_n=20)

# 找波动机会：波动大但有资金流入
volatility = analyzer.volatility_analysis(top_n=20)
```

### 场景5: 热点追踪

```python
from advanced_analysis import AdvancedAnalysis

analyzer = AdvancedAnalysis()

# 获取当日热门股票
hot = analyzer.get_hot_stocks(top_n=20)

# 动量分析
momentum = analyzer.momentum_analysis(top_n=20)
```

## 🔧 高级用法

### 自定义分析

```python
from quant_tool import QuantTool

tool = QuantTool()
tool.fetch_spot_data()

# 直接操作数据框
data = tool.spot_data.copy()

# 自定义筛选条件
custom = data[
    (data['涨跌幅'] > 0) &  # 上涨
    (data['主力净流入'] > 1e8) &  # 净流入>1亿
    (data['成交量'] > 1e7)  # 成交量>1000万
].sort_values('主力净流入', ascending=False)

print(custom.head(10))
```

### 批量导出

```python
from quant_tool import QuantTool

tool = QuantTool()

# 获取多个分析结果
top_inflow = tool.get_top_inflow(20)
top_outflow = tool.get_top_outflow(20)

# 分别导出
tool.export_to_csv(top_inflow, 'top_inflow.csv')
tool.export_to_csv(top_outflow, 'top_outflow.csv')
```

### 定时任务

```python
import schedule
import time
from quant_tool import QuantTool

def daily_report():
    tool = QuantTool()
    tool.get_market_summary()
    tool.get_top_inflow(10)
    
    # 导出结果
    top = tool.get_top_inflow(20)
    tool.export_to_csv(top, f'daily_report_{tool.date}.csv')

# 每天9:30执行
schedule.every().day.at("09:30").do(daily_report)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## 📈 数据字段说明

| 字段 | 说明 | 单位 |
|------|------|------|
| 代码 | 股票代码 | - |
| 名称 | 股票名称 | - |
| 最新价 | 最新成交价 | 元 |
| 涨跌幅 | 涨跌幅度 | % |
| 主力净流入 | 主力资金净流入 | 元 |
| 主力净流入占比 | 主力净流入占比 | % |
| 成交量 | 成交量 | 股 |
| 成交额 | 成交额 | 元 |

## ⚙️ 配置说明

编辑 `config.py` 可以自定义：

```python
# 常用板块
SECTORS = {
    '电子': '电子',
    '医药': '医药生物',
    # ... 更多板块
}

# 筛选条件预设
FILTER_PRESETS = {
    '强势股': {'min_inflow': 1, 'min_increase': 2},
    '低吸机会': {'min_inflow': 0.5, 'max_increase': -2},
    # ... 更多预设
}

# 显示设置
DISPLAY_SETTINGS = {
    'top_n': 10,
    'decimal_places': 2,
    'use_emoji': True,
}
```

## 🎯 常见任务

### 任务1: 找今日强势股

```python
from quant_tool import QuantTool

tool = QuantTool()
strong = tool.filter_by_criteria(min_inflow=1, min_increase=2)
```

### 任务2: 分析电子板块

```python
from quant_tool import QuantTool

tool = QuantTool()
tool.get_sector_analysis('电子')
```

### 任务3: 找抄底机会

```python
from advanced_analysis import AdvancedAnalysis

analyzer = AdvancedAnalysis()
contrarian = analyzer.contrarian_analysis(top_n=20)
```

### 任务4: 获取热门股票

```python
from advanced_analysis import AdvancedAnalysis

analyzer = AdvancedAnalysis()
hot = analyzer.get_hot_stocks(top_n=20)
```

### 任务5: 导出分析结果

```python
from quant_tool import QuantTool

tool = QuantTool()
data = tool.get_top_inflow(20)
tool.export_to_csv(data, 'result.csv')
```

## 🐛 故障排除

### 问题1: 导入错误

**症状：** `ModuleNotFoundError: No module named 'akshare'`

**解决：**
```bash
pip install akshare
```

### 问题2: 网络错误

**症状：** 获取数据时超时

**解决：**
- 检查网络连接
- 尝试重新运行
- 检查akshare服务是否可用

### 问题3: 数据为空

**症状：** 获取的数据为None或空

**解决：**
- 确保在交易时间内
- 检查日期格式是否正确
- 尝试更新akshare库

### 问题4: 导出失败

**症状：** `PermissionError: [Errno 13] Permission denied`

**解决：**
- 确保有写入权限
- 关闭已打开的CSV文件
- 检查文件路径是否正确

## 📚 进阶主题

### 自定义指标

```python
from quant_tool import QuantTool

tool = QuantTool()
tool.fetch_spot_data()

data = tool.spot_data.copy()

# 自定义指标：资金流入强度
data['流入强度'] = data['主力净流入'] / (data['成交额'] + 1)

# 自定义指标：涨幅-流入比
data['涨幅流入比'] = data['涨跌幅'] / (data['主力净流入占比'] + 0.01)

# 排序并显示
result = data.nlargest(10, '流入强度')
print(result[['代码', '名称', '流入强度']])
```

### 多条件综合评分

```python
from advanced_analysis import AdvancedAnalysis
import pandas as pd

analyzer = AdvancedAnalysis()
analyzer.fetch_spot_data()

data = analyzer.spot_data.copy()

# 标准化各指标
from sklearn.preprocessing import MinMaxScaler

scaler = MinMaxScaler()
data['涨幅_norm'] = scaler.fit_transform(data[['涨跌幅']])
data['流入_norm'] = scaler.fit_transform(data[['主力净流入']])

# 综合评分 (自定义权重)
data['综合评分'] = (
    data['涨幅_norm'] * 0.3 +
    data['流入_norm'] * 0.5 +
    (data['主力净流入占比'] / 100) * 0.2
)

result = data.nlargest(20, '综合评分')
print(result[['代码', '名称', '综合评分']])
```

## 📞 支持

如有问题或建议，请：
1. 检查README.md文档
2. 查看examples.py中的示例
3. 运行quick_start.py进行交互式测试

## 📝 更新日志

### v1.0 (2025-12-02)
- ✨ 初始版本发布
- 📊 核心功能完成
- 🚀 高级分析模块上线
- 📚 完整文档和示例

---

**祝您使用愉快！** 🎉


