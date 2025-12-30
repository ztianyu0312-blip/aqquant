# 持仓分析系统 v2.0 - 文档索引

## 🎯 快速导航

### 我是新用户，想快速上手

👉 **[快速开始 (QUICKSTART.md)](QUICKSTART.md)** (5分钟)

包含：
- 30秒快速上手
- 完整使用指南
- 常见操作
- 实战案例

---

### 我想了解系统的所有功能

👉 **[完整指南 (ANALYZER_GUIDE.md)](ANALYZER_GUIDE.md)** (30分钟)

包含：
- 14个核心指标详解
- 使用方法
- 输出字段说明
- 风险评分详解
- 常见问题
- API参考

---

### 我想了解系统的架构和设计

👉 **[系统总结 (SYSTEM_SUMMARY.md)](SYSTEM_SUMMARY.md)** (1小时)

包含：
- 项目完成情况
- 14个指标实现
- 数据流程
- API设计
- 输出示例
- 文件结构

---

### 我想了解每个字段的详细定义

👉 **[字段规范 (FIELD_SPECIFICATION.md)](FIELD_SPECIFICATION.md)** (1小时)

包含：
- 完整字段规范
- 6部分字段体系
- 每个字段的详细说明
- 计算逻辑
- 数据来源
- 应用场景
- 数据模型示例

---

### 我想看完整的示例代码

👉 **[示例脚本 (example_analysis.py)](example_analysis.py)** (可直接运行)

包含：
- 7个完整示例
- 基础分析
- 风险分析
- 趋势分析
- 强弱分析
- 调仓建议
- 持仓结构
- 结果导出

---

### 我想了解交付物清单

👉 **[交付总结 (DELIVERY_SUMMARY.md)](DELIVERY_SUMMARY.md)** (10分钟)

包含：
- 交付物清单
- 功能清单
- 使用指南
- 质量指标
- 项目统计

---

### 我想了解系统概述

👉 **[系统概述 (README.md)](README.md)** (10分钟)

包含：
- 系统概述
- 核心特性
- 14个指标详解
- 快速开始
- 使用场景
- 常见问题

---

## 📚 按用户类型分类

### 初级用户（15分钟）

1. 📖 [快速开始](QUICKSTART.md) - 30秒上手
2. 🔍 [示例脚本](example_analysis.py) - 运行示例
3. 💻 分析自己的持仓

**学习路径**:
```
快速开始 (5分钟)
    ↓
运行示例 (5分钟)
    ↓
分析自己的持仓 (5分钟)
```

---

### 中级用户（1小时）

1. 📖 [完整指南](ANALYZER_GUIDE.md) - 详细功能说明
2. 📋 [字段规范](FIELD_SPECIFICATION.md) - 字段定义
3. 🔍 [示例脚本](example_analysis.py) - 学习示例
4. 💻 自定义分析和筛选

**学习路径**:
```
完整指南 (30分钟)
    ↓
字段规范 (20分钟)
    ↓
示例脚本 (5分钟)
    ↓
自定义分析 (5分钟)
```

---

### 高级用户（3小时）

1. 📋 [字段规范](FIELD_SPECIFICATION.md) - 完整字段定义
2. 📊 [系统总结](SYSTEM_SUMMARY.md) - 系统架构
3. 💻 [analyzer.py](analyzer.py) - 源代码
4. 🔧 自定义风险评分权重
5. 🔗 集成到自己的系统

**学习路径**:
```
字段规范 (1小时)
    ↓
系统总结 (1小时)
    ↓
源代码分析 (30分钟)
    ↓
自定义开发 (30分钟)
```

---

## 🎯 按功能分类

### 基础功能

| 功能 | 文档 | 代码 |
|------|------|------|
| 加载持仓数据 | [快速开始](QUICKSTART.md) | [analyzer.py](analyzer.py) |
| 执行分析 | [快速开始](QUICKSTART.md) | [analyzer.py](analyzer.py) |
| 查看结果 | [快速开始](QUICKSTART.md) | [example_analysis.py](example_analysis.py) |

### 指标功能

| 指标 | 文档 | 代码 |
|------|------|------|
| 趋势分析 | [完整指南](ANALYZER_GUIDE.md) | [TrendAnalyzer](analyzer.py) |
| 强弱分析 | [完整指南](ANALYZER_GUIDE.md) | [StrengthAnalyzer](analyzer.py) |
| 风险评分 | [完整指南](ANALYZER_GUIDE.md) | [RiskScorer](analyzer.py) |
| 行业映射 | [完整指南](ANALYZER_GUIDE.md) | [IndustryMapper](analyzer.py) |

### 高级功能

| 功能 | 文档 | 代码 |
|------|------|------|
| 自定义筛选 | [快速开始](QUICKSTART.md) | [example_analysis.py](example_analysis.py) |
| 结果导出 | [快速开始](QUICKSTART.md) | [example_analysis.py](example_analysis.py) |
| 自定义风险评分 | [完整指南](ANALYZER_GUIDE.md) | [RiskScorer](analyzer.py) |
| 系统集成 | [系统总结](SYSTEM_SUMMARY.md) | [analyzer.py](analyzer.py) |

---

## 📖 按主题分类

### 14个核心指标

| 指标 | 文档位置 | 说明 |
|------|---------|------|
| MA5/MA20/MA60 | [字段规范](FIELD_SPECIFICATION.md#31-ma5) | 趋势指标 |
| 趋势状态 | [字段规范](FIELD_SPECIFICATION.md#34-趋势状态) | 强趋势/震荡/弱趋势 |
| Alpha_7d | [字段规范](FIELD_SPECIFICATION.md#42-alpha) | 相对大盘强弱 |
| 强弱状态 | [字段规范](FIELD_SPECIFICATION.md#41-强弱评分) | 强势/平/弱势 |
| 主力净流入 | [字段规范](FIELD_SPECIFICATION.md#64-主力净流入) | 资金流向 |
| 主力占比 | [字段规范](FIELD_SPECIFICATION.md#65-主力净流入占比) | 主力参与度 |
| ATR14 | [字段规范](FIELD_SPECIFICATION.md#51-atr14) | 波动率 |
| 风险评分 | [字段规范](FIELD_SPECIFICATION.md#54-风险评分) | 0-100分 |
| 止损价 | [字段规范](FIELD_SPECIFICATION.md#52-止损价) | 自动止损 |
| 止盈价 | [字段规范](FIELD_SPECIFICATION.md#53-止盈价) | 自动止盈 |
| 行业名称 | [字段规范](FIELD_SPECIFICATION.md#62-行业名称) | 行业分类 |
| 行业强度 | [字段规范](FIELD_SPECIFICATION.md#63-行业强度) | 行业趋势 |
| 行业热度 | [字段规范](FIELD_SPECIFICATION.md#67-行业热度) | 题材轮动 |
| 权重分布 | [字段规范](FIELD_SPECIFICATION.md#71-单票权重) | 持仓结构 |

---

### 常见问题

| 问题 | 答案位置 |
|------|---------|
| 如何快速上手？ | [快速开始](QUICKSTART.md) |
| 如何加载持仓数据？ | [快速开始](QUICKSTART.md#准备持仓数据) |
| 如何查看分析结果？ | [快速开始](QUICKSTART.md#查看结果) |
| 如何筛选高风险个股？ | [快速开始](QUICKSTART.md#常见操作) |
| 如何导出分析结果？ | [快速开始](QUICKSTART.md#常见操作) |
| 为什么有些指标显示"无数据"？ | [完整指南](ANALYZER_GUIDE.md#常见问题) |
| 如何自定义风险评分？ | [完整指南](ANALYZER_GUIDE.md#常见问题) |
| 如何处理缺失的行业信息？ | [完整指南](ANALYZER_GUIDE.md#常见问题) |
| 风险评分是如何计算的？ | [字段规范](FIELD_SPECIFICATION.md#54-风险评分) |
| 如何集成到自己的系统？ | [系统总结](SYSTEM_SUMMARY.md#与现有系统的集成) |

---

## 🔍 快速查询

### 我想...

#### ...快速上手
→ [快速开始](QUICKSTART.md)

#### ...了解所有功能
→ [完整指南](ANALYZER_GUIDE.md)

#### ...了解系统架构
→ [系统总结](SYSTEM_SUMMARY.md)

#### ...查看字段定义
→ [字段规范](FIELD_SPECIFICATION.md)

#### ...运行示例代码
→ [示例脚本](example_analysis.py)

#### ...了解交付物
→ [交付总结](DELIVERY_SUMMARY.md)

#### ...查看系统概述
→ [系统概述](README.md)

#### ...学习趋势分析
→ [完整指南 - 趋势指标](ANALYZER_GUIDE.md#①-个股趋势分类)

#### ...学习强弱分析
→ [完整指南 - 强弱指标](ANALYZER_GUIDE.md#③-相对大盘强弱)

#### ...学习风险评分
→ [完整指南 - 风险指标](ANALYZER_GUIDE.md#④-个股风险评分)

#### ...学习行业分析
→ [完整指南 - 行业指标](ANALYZER_GUIDE.md#⑤-板块归属)

#### ...学习持仓结构
→ [完整指南 - 持仓结构](ANALYZER_GUIDE.md#⑥-持仓结构分析)

#### ...查看API参考
→ [完整指南 - API参考](ANALYZER_GUIDE.md#api参考)

#### ...了解性能优化
→ [完整指南 - 性能优化](ANALYZER_GUIDE.md#性能优化建议)

---

## 📊 文档统计

| 文档 | 字数 | 阅读时间 |
|------|------|---------|
| README.md | 2000+ | 10分钟 |
| QUICKSTART.md | 3000+ | 15分钟 |
| ANALYZER_GUIDE.md | 5000+ | 30分钟 |
| FIELD_SPECIFICATION.md | 8000+ | 1小时 |
| SYSTEM_SUMMARY.md | 3000+ | 30分钟 |
| DELIVERY_SUMMARY.md | 3000+ | 20分钟 |
| **总计** | **21000+** | **2.5小时** |

---

## 🎓 学习路线图

### 路线1：快速上手（30分钟）

```
快速开始 (15分钟)
    ↓
运行示例 (10分钟)
    ↓
分析自己的持仓 (5分钟)
```

### 路线2：深入学习（2小时）

```
快速开始 (15分钟)
    ↓
完整指南 (30分钟)
    ↓
字段规范 (30分钟)
    ↓
示例脚本 (15分钟)
    ↓
自定义分析 (30分钟)
```

### 路线3：专业开发（4小时）

```
系统概述 (10分钟)
    ↓
快速开始 (15分钟)
    ↓
完整指南 (30分钟)
    ↓
字段规范 (1小时)
    ↓
系统总结 (1小时)
    ↓
源代码分析 (30分钟)
    ↓
自定义开发 (30分钟)
```

---

## 🔗 文件导航

### 核心文件

- [analyzer.py](analyzer.py) - 核心分析器（1000+行）
- [__init__.py](__init__.py) - 模块导出
- [example_analysis.py](example_analysis.py) - 示例脚本

### 文档文件

- [README.md](README.md) - 系统概述
- [QUICKSTART.md](QUICKSTART.md) - 快速开始
- [ANALYZER_GUIDE.md](ANALYZER_GUIDE.md) - 完整指南
- [FIELD_SPECIFICATION.md](FIELD_SPECIFICATION.md) - 字段规范
- [SYSTEM_SUMMARY.md](SYSTEM_SUMMARY.md) - 系统总结
- [DELIVERY_SUMMARY.md](DELIVERY_SUMMARY.md) - 交付总结
- [INDEX.md](INDEX.md) - 文档索引（本文档）

---

## 💡 使用建议

### 对于初学者

1. 先读 [快速开始](QUICKSTART.md)
2. 再运行 [示例脚本](example_analysis.py)
3. 最后分析自己的持仓

### 对于中级用户

1. 读 [完整指南](ANALYZER_GUIDE.md) 了解所有功能
2. 读 [字段规范](FIELD_SPECIFICATION.md) 了解字段定义
3. 自定义分析和筛选

### 对于高级用户

1. 读 [系统总结](SYSTEM_SUMMARY.md) 了解架构
2. 研究 [analyzer.py](analyzer.py) 源代码
3. 自定义风险评分权重
4. 集成到自己的系统

---

## 🎯 快速问题解答

**Q: 我只有5分钟，怎么快速了解这个系统？**

A: 阅读 [快速开始](QUICKSTART.md) 的前两部分。

**Q: 我想立即使用，怎么做？**

A: 按照 [快速开始](QUICKSTART.md) 的"30秒快速上手"部分操作。

**Q: 我想深入学习，怎么做？**

A: 按照"学习路线图"中的"路线2"或"路线3"学习。

**Q: 我想自定义系统，怎么做？**

A: 先读 [字段规范](FIELD_SPECIFICATION.md)，再读 [系统总结](SYSTEM_SUMMARY.md)。

**Q: 我想集成到自己的系统，怎么做？**

A: 读 [系统总结](SYSTEM_SUMMARY.md) 的"与现有系统的集成"部分。

---

## 📞 技术支持

### 文档问题

- 查看 [完整指南](ANALYZER_GUIDE.md#常见问题)
- 查看 [快速开始](QUICKSTART.md#常见问题)

### 功能问题

- 查看 [字段规范](FIELD_SPECIFICATION.md)
- 查看 [系统总结](SYSTEM_SUMMARY.md)

### 代码问题

- 查看 [示例脚本](example_analysis.py)
- 查看 [analyzer.py](analyzer.py) 源代码

---

## 🎉 开始使用

现在就开始吧！

👉 **[快速开始 (5分钟)](QUICKSTART.md)**

或者

👉 **[完整指南 (30分钟)](ANALYZER_GUIDE.md)**

---

**最后更新**: 2025-12-08  
**版本**: 2.0  
**作者**: AQQuant Team

---

**祝你投资顺利！[object Object]

