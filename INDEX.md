# 量化分析工具 - 完整索引

## 📚 文档导航

### 🎯 快速入门
1. **[INSTALLATION.md](INSTALLATION.md)** - 安装和运行指南
   - 系统要求
   - 安装步骤
   - 常见问题
   - 故障排除

2. **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** - 快速参考卡
   - 30秒快速开始
   - 常用代码片段
   - 常见任务速查表
   - 一行代码示例

### 📖 详细文档
3. **[README.md](README.md)** - 项目说明
   - 功能特性
   - API文档
   - 使用场景
   - 常见问题

4. **[USAGE_GUIDE.md](USAGE_GUIDE.md)** - 使用指南
   - 核心概念
   - 使用场景详解
   - 高级用法
   - 进阶主题

5. **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)** - 项目总结
   - 项目概览
   - 核心功能
   - 应用场景
   - 扩展方向

## 💻 代码文件

### 核心模块
- **[quant_tool.py](quant_tool.py)** - 基础工具类 (300+ 行)
  - QuantTool 类
  - 基础数据获取和分析
  - 7个核心方法

- **[advanced_analysis.py](advanced_analysis.py)** - 高级分析模块 (400+ 行)
  - AdvancedAnalysis 类
  - 深入的量化分析
  - 6个高级方法

### 工具脚本
- **[quick_start.py](quick_start.py)** - 交互式启动脚本 (300+ 行)
  - 14个快速功能
  - 4个预设策略
  - 完整分析报告

- **[examples.py](examples.py)** - 10个完整示例 (400+ 行)
  - 基础分析
  - 板块分析
  - 智能筛选
  - 高级分析
  - 自定义策略

### 配置文件
- **[config.py](config.py)** - 配置参数
  - 板块列表
  - 筛选预设
  - 显示设置
  - 导出设置

- **[requirements.txt](requirements.txt)** - 依赖包列表
  - akshare
  - pandas
  - numpy
  - schedule
  - openpyxl

## 🚀 快速开始路径

### 路径1: 新手（推荐）
```
1. 阅读 INSTALLATION.md
   ↓
2. 运行 python quick_start.py
   ↓
3. 查看 QUICK_REFERENCE.md
   ↓
4. 尝试基础功能
```

### 路径2: 开发者
```
1. 阅读 README.md
   ↓
2. 查看 examples.py
   ↓
3. 研究 quant_tool.py
   ↓
4. 自定义和扩展
```

### 路径3: 学生
```
1. 阅读 PROJECT_SUMMARY.md
   ↓
2. 运行 examples.py
   ↓
3. 学习 USAGE_GUIDE.md
   ↓
4. 完成练习
```

## 📊 功能速查表

### 基础功能
| 功能 | 文件 | 方法 | 文档 |
|------|------|------|------|
| 市场汇总 | quant_tool.py | get_market_summary() | README.md |
| 净流入排名 | quant_tool.py | get_top_inflow() | README.md |
| 净流出排名 | quant_tool.py | get_top_outflow() | README.md |
| 板块分析 | quant_tool.py | get_sector_analysis() | README.md |
| 条件筛选 | quant_tool.py | filter_by_criteria() | README.md |
| 数据导出 | quant_tool.py | export_to_csv() | README.md |

### 高级功能
| 功能 | 文件 | 方法 | 文档 |
|------|------|------|------|
| 动量分析 | advanced_analysis.py | momentum_analysis() | USAGE_GUIDE.md |
| 反向分析 | advanced_analysis.py | contrarian_analysis() | USAGE_GUIDE.md |
| 波动性分析 | advanced_analysis.py | volatility_analysis() | USAGE_GUIDE.md |
| 热门股票 | advanced_analysis.py | get_hot_stocks() | USAGE_GUIDE.md |
| 分布分析 | advanced_analysis.py | distribution_analysis() | USAGE_GUIDE.md |
| 板块相关性 | advanced_analysis.py | correlation_analysis() | USAGE_GUIDE.md |

## 🎯 常见任务导航

### 我想...

**了解项目**
- 查看 [README.md](README.md) - 项目说明
- 查看 [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 项目总结

**快速开始**
- 查看 [INSTALLATION.md](INSTALLATION.md) - 安装指南
- 查看 [QUICK_REFERENCE.md](QUICK_REFERENCE.md) - 快速参考

**学习使用**
- 查看 [USAGE_GUIDE.md](USAGE_GUIDE.md) - 详细指南
- 运行 [examples.py](examples.py) - 10个示例
- 运行 [quick_start.py](quick_start.py) - 交互式菜单

**获取数据**
- 使用 `QuantTool().fetch_spot_data()` - 获取行情
- 使用 `QuantTool().get_market_summary()` - 市场汇总

**分析数据**
- 使用 `QuantTool().get_top_inflow()` - 净流入排名
- 使用 `AdvancedAnalysis().get_hot_stocks()` - 热门股票
- 使用 `AdvancedAnalysis().contrarian_analysis()` - 抄底机会

**筛选股票**
- 使用 `QuantTool().filter_by_criteria()` - 条件筛选
- 查看 [USAGE_GUIDE.md](USAGE_GUIDE.md) 的场景3

**导出结果**
- 使用 `QuantTool().export_to_csv()` - 导出CSV
- 查看 [examples.py](examples.py) 的示例8

**自定义分析**
- 查看 [examples.py](examples.py) 的示例9
- 查看 [USAGE_GUIDE.md](USAGE_GUIDE.md) 的高级用法

**定时运行**
- 查看 [INSTALLATION.md](INSTALLATION.md) 的定时运行
- 查看 [examples.py](examples.py) 的示例10

## 📋 学习清单

### 初级（1-2天）
- [ ] 阅读 INSTALLATION.md
- [ ] 安装依赖
- [ ] 运行 quick_start.py
- [ ] 查看 QUICK_REFERENCE.md
- [ ] 尝试基础功能

### 中级（3-5天）
- [ ] 阅读 README.md
- [ ] 运行 examples.py
- [ ] 学习 USAGE_GUIDE.md
- [ ] 尝试条件筛选
- [ ] 导出和保存结果

### 高级（1-2周）
- [ ] 阅读 PROJECT_SUMMARY.md
- [ ] 研究源代码
- [ ] 自定义指标
- [ ] 构建自己的策略
- [ ] 集成到自动化系统

## 🔧 技术参考

### 类和方法
- **QuantTool** - 基础工具类
  - `__init__(date=None)`
  - `fetch_spot_data()`
  - `fetch_fund_flow(market='all')`
  - `get_market_summary()`
  - `get_top_inflow(top_n=10)`
  - `get_top_outflow(top_n=10)`
  - `get_sector_analysis(sector_name)`
  - `filter_by_criteria(...)`
  - `export_to_csv(data, filename=None)`

- **AdvancedAnalysis** - 高级分析类
  - `momentum_analysis(top_n=20)`
  - `contrarian_analysis(top_n=20)`
  - `volatility_analysis(top_n=20)`
  - `get_hot_stocks(top_n=15)`
  - `distribution_analysis()`
  - `correlation_analysis(sector_list)`

### 数据字段
- 代码, 名称, 最新价, 涨跌幅
- 主力净流入, 主力净流入占比
- 成交量, 成交额

### 配置参数
- SECTORS - 板块列表
- FILTER_PRESETS - 筛选预设
- DISPLAY_SETTINGS - 显示设置
- EXPORT_SETTINGS - 导出设置

## 🎓 学习资源

### 官方文档
- [akshare文档](https://akshare.akfamily.xyz/)
- [pandas文档](https://pandas.pydata.org/)
- [numpy文档](https://numpy.org/)

### 本项目文档
- [README.md](README.md) - 项目说明
- [USAGE_GUIDE.md](USAGE_GUIDE.md) - 使用指南
- [QUICK_REFERENCE.md](QUICK_REFERENCE.md) - 快速参考
- [INSTALLATION.md](INSTALLATION.md) - 安装指南
- [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 项目总结

### 代码示例
- [examples.py](examples.py) - 10个完整示例
- [quick_start.py](quick_start.py) - 交互式菜单

## 💡 常见问题

### 安装问题
→ 查看 [INSTALLATION.md](INSTALLATION.md) 的常见问题

### 使用问题
→ 查看 [README.md](README.md) 的常见问题

### 代码问题
→ 查看 [USAGE_GUIDE.md](USAGE_GUIDE.md) 的故障排除

### 功能问题
→ 查看 [QUICK_REFERENCE.md](QUICK_REFERENCE.md) 的常见任务

## 📞 获取帮助

1. **查看文档** - 大多数问题都能在文档中找到答案
2. **运行示例** - examples.py 包含10个完整示例
3. **交互式菜单** - quick_start.py 提供友好的界面
4. **查看源码** - quant_tool.py 和 advanced_analysis.py 有详细注释

## 🎉 开始使用

### 最快方式（3步）
```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行菜单
python quick_start.py

# 3. 选择功能并使用
```

### 最灵活方式
```python
# 1. 导入工具
from quant_tool import QuantTool
from advanced_analysis import AdvancedAnalysis

# 2. 创建实例
tool = QuantTool()
analyzer = AdvancedAnalysis()

# 3. 调用方法
tool.get_market_summary()
analyzer.get_hot_stocks(20)
```

---

## 📊 项目统计

| 指标 | 数值 |
|------|------|
| 总代码行数 | 1500+ |
| 核心类数 | 2 |
| 核心方法数 | 13 |
| 示例数 | 10 |
| 文档文件 | 6 |
| 支持板块 | 10+ |
| 支持策略 | 4+ |

## 🚀 下一步

1. **安装** - 按照 [INSTALLATION.md](INSTALLATION.md) 安装
2. **快速开始** - 运行 `python quick_start.py`
3. **学习** - 查看 [examples.py](examples.py)
4. **使用** - 按照 [USAGE_GUIDE.md](USAGE_GUIDE.md) 使用
5. **扩展** - 参考 [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) 扩展

---

**祝您使用愉快！** 🎉

最后更新: 2025-12-02


