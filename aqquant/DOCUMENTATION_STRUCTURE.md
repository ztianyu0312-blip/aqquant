# AQQuant 项目文档结构整理方案

## 📋 现状分析

### 当前问题
1. **文档命名混乱** - 英文和中文混用，不统一
2. **文档位置分散** - 各模块文档放在各自目录中
3. **查找困难** - 没有统一的文档导航
4. **目录不整洁** - 文档过多，难以维护

### 项目模块统计
```
aqquant/
├── api/              (API 服务)
├── config/           (配置管理)
├── industry/         (行业分析) - 文档最多 ⚠️
├── market/           (市场数据)
├── portfolio/        (持仓管理) - 文档较多 ⚠️
├── replay/           (回放系统)
├── report/           (报告生成)
├── scoring/          (评分系统) - 新增 ⚠️
├── topics/           (题材管理)
├── tools/            (工具集)
├── ui/               (用户界面)
└── utils/            (工具函数)
```

---

## 🎯 整理方案

### 第一步：文档分类

#### 1. 模块文档 (Module Documentation)
**位置**: 各模块目录下的 `docs/` 子目录
**命名规范**: 中文 + 序号

```
industry/
├── docs/
│   ├── 01_快速开始.md
│   ├── 02_完整指南.md
│   ├── 03_API参考.md
│   ├── 04_功能增强.md
│   └── 05_项目总结.md
├── shenwan.py
└── ...

portfolio/
├── docs/
│   ├── 01_快速开始.md
│   ├── 02_完整指南.md
│   ├── 03_API参考.md
│   └── 04_项目总结.md
├── holdings.py
└── ...

scoring/
├── docs/
│   ├── 01_快速开始.md
│   ├── 02_完整指南.md
│   ├── 03_API参考.md
│   ├── 04_功能增强.md
│   └── 05_项目总结.md
├── top300_scoring_system.py
└── ...
```

#### 2. 项目文档 (Project Documentation)
**位置**: 项目根目录下的 `docs/` 目录
**命名规范**: 中文 + 序号

```
docs/
├── 00_项目概览.md
├── 01_快速开始.md
├── 02_模块导航.md
├── 03_API参考.md
├── 04_开发指南.md
└── 05_常见问题.md
```

#### 3. 代码示例 (Code Examples)
**位置**: 各模块目录下的 `examples/` 子目录

```
industry/
├── examples/
│   ├── 01_基础使用.py
│   ├── 02_行业分析.py
│   └── 03_题材追踪.py

portfolio/
├── examples/
│   ├── 01_持仓分析.py
│   ├── 02_风险评估.py
│   └── 03_优化建议.py

scoring/
├── examples/
│   ├── 01_基础评分.py
│   ├── 02_行业配置.py
│   └── 03_题材追踪.py
```

---

## 📂 新的目录结构

### 完整的项目结构
```
aqquant/
│
├── docs/                          # 项目文档
│   ├── 00_项目概览.md
│   ├── 01_快速开始.md
│   ├── 02_模块导航.md
│   ├── 03_API参考.md
│   ├── 04_开发指南.md
│   └── 05_常见问题.md
│
├── api/                           # API 服务
│   ├── server.py
│   └── __init__.py
│
├── config/                        # 配置管理
│   └── endpoints.py
│
├── industry/                      # 行业分析模块
│   ├── docs/
│   │   ├── 01_快速开始.md
│   │   ├── 02_完整指南.md
│   │   ├── 03_API参考.md
│   │   ├── 04_功能增强.md
│   │   └── 05_项目总结.md
│   ├── examples/
│   │   ├── 01_基础使用.py
│   │   ├── 02_行业分析.py
│   │   └── 03_题材追踪.py
│   ├── utils/
│   │   ├── cache.py
│   │   ├── data_fetcher.py
│   │   ├── indicators.py
│   │   └── scoring.py
│   ├── shenwan.py
│   └── __init__.py
│
├── market/                        # 市场数据模块
│   ├── heat300.py
│   └── __init__.py
│
├── portfolio/                     # 持仓管理模块
│   ├── docs/
│   │   ├── 01_快速开始.md
│   │   ├── 02_完整指南.md
│   │   ├── 03_API参考.md
│   │   └── 04_项目总结.md
│   ├── examples/
│   │   ├── 01_持仓分析.py
│   │   ├── 02_风险评估.py
│   │   └── 03_优化建议.py
│   ├── holdings.py
│   ├── analyzer.py
│   └── __init__.py
│
├── replay/                        # 回放系统
│   ├── replay.py
│   └── __init__.py
│
├── report/                        # 报告生成
│   ├── daily.py
│   └── __init__.py
│
├── scoring/                       # 评分系统模块
│   ├── docs/
│   │   ├── 01_快速开始.md
│   │   ├── 02_完整指南.md
│   │   ├── 03_API参考.md
│   │   ├── 04_功能增强.md
│   │   └── 05_项目总结.md
│   ├── examples/
│   │   ├── 01_基础评分.py
│   │   ├── 02_行业配置.py
│   │   └── 03_题材追踪.py
│   ├── top300_scoring_system.py
│   ├── top300_integration.py
│   └── __init__.py
│
├── topics/                        # 题材管理
│   ├── auto.py
│   └── __init__.py
│
├── tools/                         # 工具集
│   ├── debug_network.py
│   ├── probe_eastmoney.py
│   ├── test_endpoints.py
│   └── __init__.py
│
├── ui/                            # 用户界面
│   ├── app.py
│   ├── launch.py
│   └── __init__.py
│
├── utils/                         # 工具函数
│   ├── net.py
│   └── __init__.py
│
└── __init__.py
```

---

## 🔄 迁移步骤

### 第一阶段：创建目录结构
```bash
# 为每个模块创建 docs 和 examples 目录
mkdir -p aqquant/industry/docs
mkdir -p aqquant/industry/examples
mkdir -p aqquant/portfolio/docs
mkdir -p aqquant/portfolio/examples
mkdir -p aqquant/scoring/docs
mkdir -p aqquant/scoring/examples
mkdir -p aqquant/docs
```

### 第二阶段：迁移和重命名文档

#### industry 模块
```
原文件 → 新位置 (新名称)
README.md → docs/01_快速开始.md
START_HERE.md → docs/01_快速开始.md (合并)
QUICK_REFERENCE.md → docs/02_完整指南.md (合并)
INTEGRATION_GUIDE.md → docs/03_API参考.md
IMPLEMENTATION_ROADMAP.md → docs/04_功能增强.md
PROJECT_SUMMARY.md → docs/05_项目总结.md
hot_themes_example.py → examples/03_题材追踪.py
```

#### portfolio 模块
```
原文件 → 新位置 (新名称)
README.md → docs/01_快速开始.md
QUICKSTART.md → docs/01_快速开始.md (合并)
ANALYZER_GUIDE.md → docs/02_完整指南.md
FIELD_SPECIFICATION.md → docs/03_API参考.md
PROJECT_COMPLETION.md → docs/04_项目总结.md
example_analysis.py → examples/01_持仓分析.py
```

#### scoring 模块
```
原文件 → 新位置 (新名称)
START_HERE.md → docs/01_快速开始.md
QUICK_REFERENCE.md → docs/02_完整指南.md (合并)
TOP300_GUIDE.md → docs/02_完整指南.md (合并)
ENHANCEMENT_ROADMAP.md → docs/04_功能增强.md
SUMMARY.md → docs/05_项目总结.md
example_real_usage.py → examples/01_基础评分.py
```

### 第三阶段：创建项目级文档
```
新建文件:
docs/00_项目概览.md
docs/01_快速开始.md
docs/02_模块导航.md
docs/03_API参考.md
docs/04_开发指南.md
docs/05_常见问题.md
```

---

## 📝 文档命名规范

### 序号规范
```
01_ = 快速开始 / 入门指南
02_ = 完整指南 / 详细说明
03_ = API参考 / 接口文档
04_ = 功能增强 / 高级功能 / 开发指南
05_ = 项目总结 / 完成报告
```

### 文件命名规范
```
✅ 好的命名:
- 01_快速开始.md
- 02_完整指南.md
- 03_API参考.md
- example_01_基础使用.py

❌ 不好的命名:
- START_HERE.md
- QUICK_REFERENCE.md
- example_real_usage.py
- hot_themes_example.py
```

---

## 🎯 整理优先级

### 优先级 1 (立即执行)
1. ✅ 创建目录结构
2. ✅ 创建项目级文档导航
3. ✅ 整理 scoring 模块 (新模块，最简单)

### 优先级 2 (本周内)
4. 整理 portfolio 模块 (文档较少)
5. 整理 industry 模块 (文档最多)

### 优先级 3 (后续)
6. 整理其他模块
7. 更新所有导入路径
8. 更新项目 [object Object] 整理前后对比

### 整理前
```
industry/
├── 00_START_HERE.md
├── README.md
├── QUICK_REFERENCE.md
├── START_HERE.md
├── TOP300_GUIDE.md
├── ENHANCEMENT_ROADMAP.md
├── SUMMARY.md
├── hot_themes_example.py
├── test_hot_themes.py
└── shenwan.py
(共 20+ 个文件混在一起)
```

### 整理后
```
industry/
├── docs/
│   ├── 01_快速开始.md
│   ├── 02_完整指南.md
│   ├── 03_API参考.md
│   ├── 04_功能增强.md
│   └── 05_项目总结.md
├── examples/
│   ├── 01_基础使用.py
│   ├── 02_行业分析.py
│   └── 03_题材追踪.py
├── utils/
│   ├── cache.py
│   ├── data_fetcher.py
│   ├── indicators.py
│   └── scoring.py
├── shenwan.py
└── __init__.py
(清晰有序，易于查找)
```

---

## ✅ 检查清单

### 创建目录
- [ ] aqquant/docs/
- [ ] aqquant/industry/docs/
- [ ] aqquant/industry/examples/
- [ ] aqquant/portfolio/docs/
- [ ] aqquant/portfolio/examples/
- [ ] aqquant/scoring/docs/
- [ ] aqquant/scoring/examples/

### 迁移文档
- [ ] industry 模块文档迁移
- [ ] portfolio 模块文档迁移
- [ ] scoring 模块文档迁移
- [ ] 创建项目级文档

### 清理文件
- [ ] 删除旧的英文文档
- [ ] 删除重复的文档
- [ ] 更新导入路径

### 验证
- [ ] 所有链接有效
- [ ] 所有示例可运行
- [ ] 文档完整性检查

---

## 📞 实施建议

### 快速方案 (1-2 小时)
1. 创建目录结构
2. 整理 scoring 模块
3. 创建项目导航文档

### 完整方案 (1 天)
1. 完成快速方案
2. 整理 portfolio 模块
3. 整理 industry 模块
4. 更新所有链接

### 最终方案 (2-3 天)
1. 完成完整方案
2. 整理其他模块
3. 更新项目 README
4. 创建迁移指南

---

**建议**: 先从 scoring 模块开始，作为试点，然后推广到其他模块。

---

**最后更新**: 2024-12-08  
**版本**: 1.0.0

