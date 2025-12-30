# AQQuant v1.0 版本发布说明

**发布日期**: 2025-12-08  
**版本号**: 1.0.0  
**状态**: 🚀 Ready for Release

---

## 📋 版本概述

AQQuant v1.0 是一个完整的量化分析平台，集成了行业分析、热门题材追踪、涨停板分析、龙虎榜数据等功能，提供 Web 界面和 RESTful API 服务。

### 核心特性
- ✅ **申万行业分析** - 实时 Top10 行业数据
- ✅ **热门题材追踪** - 自动识别市场热点
- ✅ **涨停板分析** - 深度分析涨停原因和风险
- ✅ **龙虎榜数据** - 机构和游资动向追踪
- ✅ **Web 可视化** - 美观的数据展示界面
- ✅ **RESTful API** - 完整的接口服务
- ✅ **数据持久化** - MySQL 数据存储
- ✅ **智能缓存** - 多层缓存机制
- ✅ **综合分析** - 各模块数据关联分析

---

## 🎯 功能清单

### 1. 行业分析模块 ✅
**文件**: `aqquant/industry/shenwan.py`

#### 主要功能
- `analyze_shenwan_top10()` - 申万行业 Top10 分析
  - 支持按净流入或热度排序
  - 自动生成文本评级（A/B/C/D）
  - 自动保存到 MySQL
  - 支持缓存和强制刷新

- `get_hot_themes_top3()` - 热门题材 Top3
  - 热度评分算法（涨幅 × 资金 × 涨停强度）
  - 返回全部题材用于对比
  - 支持 TTL 缓存

- `analyze_limit_up_comprehensive()` - 涨停板综合分析
  - 涨停股详情分析
  - 炸板风险检测
  - 龙虎榜数据关联
  - 自动生成投资建议

#### 数据表
```sql
-- 申万行业 Top10
CREATE TABLE shenwan_top10 (
    行业 VARCHAR(255),
    成分数 INT,
    净流入 DOUBLE,
    平均涨跌幅 DOUBLE,
    ...
);

-- 行业龙头
CREATE TABLE shenwan_leaders (
    行业 VARCHAR(255),
    龙头-流入 VARCHAR(255),
    龙头-涨幅 VARCHAR(255),
    ...
);

-- 行业成分股详情
CREATE TABLE shenwan_details (
    行业 VARCHAR(255),
    代码 VARCHAR(10),
    名称 VARCHAR(255),
    涨跌幅 DOUBLE,
    ...
);
```

### 2. Web 应用模块 ✅
**文件**: `aqquant/web/app.py`

#### 路由列表
| 路由 | 功能 | 状态 |
|------|------|------|
| `/` | 主页 - 行业 Top10 + 热门题材 | ✅ |
| `/api/industries` | API - 获取行业数据 | ✅ |
| `/api/hot-themes` | API - 获取热门题材 | ✅ |
| `/details/{industry_name}` | 行业详情页 | ✅ |
| `/health` | 健康检查 | ✅ |

#### 特性
- 三层回退机制：实时 → DB → 样例
- 完整的错误处理
- Jinja2 模板渲染
- CORS 跨域支持
- 静态文件服务

### 3. API 服务模块 ✅
**文件**: `aqquant/api/server.py`

#### 端点列表
| 方法 | 端点 | 功能 |
|------|------|------|
| GET | `/health` | 健康检查 |
| GET | `/market/top300` | 市场 Top300 分析 |
| GET | `/industry/shenwan_top10` | 申万行业分析 |
| POST | `/holdings` | 持仓分析 |

#### 启动方式
```bash
# 方式1: 直接运行
python -m aqquant.api.server --port 8080

# 方式2: 使用 CLI
aqquant-api --port 8080 --host 0.0.0.0

# 方式3: 使用 uvicorn
uvicorn aqquant.api.server:app --port 8080
```

### 4. 综合分析模块 ✅
**文件**: `aqquant/integrated_analysis.py`

#### 主要功能
- `comprehensive_market_analysis()` - 完整的市场分析
  - 整合行业 + 题材 + 涨停 + 龙虎榜
  - 计算数据关联关系
  - 自动生成投资建议

- `portfolio_industry_analysis()` - 持仓与行业关联分析
  - 持仓行业分布
  - 行业风险评估
  - 调仓建议生成

### 5. 数据库模块 ✅
**文件**: `aqquant/utils/db.py`

#### 特性
- 自动连接创建
- 自动表结构推断
- 支持 DataFrame 直接保存
- 支持 MySQL 和环境变量配置

#### 环境变量
```bash
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=root
MYSQL_DB=aqquant

# 或使用 AQ_ 前缀
AQ_MYSQL_HOST=127.0.0.1
AQ_MYSQL_PORT=3306
AQ_MYSQL_USER=root
AQ_MYSQL_PASSWORD=root
AQ_MYSQL_DB=aqquant
```

---

## 🚀 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置 MySQL
```bash
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=root
export MYSQL_DB=aqquant
```

### 3. 启动 Web 应用
```bash
cd aqquant/web
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload

# 访问 http://localhost:8000
```

### 4. 启动 API 服务
```bash
python -m aqquant.api.server --port 8080

# 访问 http://localhost:8080/docs
```

### 5. 运行快速修复检查
```bash
python quick_fix.py
```

### 6. 启动所有服务
```bash
bash start_all.sh
```

---

## 📊 使用示例

### 获取行业 Top10
```python
from aqquant.industry.shenwan import analyze_shenwan_top10

result = analyze_shenwan_top10(force_refresh=True)
industries = result["industries"]
print(industries)
```

### 获取热门题材 Top3
```python
from aqquant.industry.shenwan import get_hot_themes_top3

result = get_hot_themes_top3(force_refresh=True)
top3 = result["top3"]
print(top3)
```

### 涨停板分析
```python
from aqquant.industry.shenwan import analyze_limit_up_comprehensive

result = analyze_limit_up_comprehensive(force_refresh=True)
limit_up = result["limit_up"]["stocks"]
print(limit_up)
```

### 综合市场分析
```python
from aqquant.integrated_analysis import comprehensive_market_analysis

result = comprehensive_market_analysis(force_refresh=True)
print(result["recommendations"])
```

### 持仓分析
```python
import pandas as pd
from aqquant.integrated_analysis import portfolio_industry_analysis

holdings = pd.DataFrame({
    "代码": ["000001", "000002"],
    "数量": [100, 200],
    "成本价": [10.5, 15.3]
})

result = portfolio_industry_analysis(holdings)
print(result["recommendations"])
```

---

## 📈 API 使用示例

### 获取行业数据
```bash
curl http://localhost:8080/industry/shenwan_top10?method=inflow
```

### 获取市场 Top300
```bash
curl http://localhost:8080/market/top300
```

### 持仓分析
```bash
curl -X POST http://localhost:8080/holdings \
  -H "Content-Type: application/json" \
  -d '{
    "positions": [
      {"代码": "000001", "数量": 100, "成本价": 10.5},
      {"代码": "000002", "数量": 200, "成本价": 15.3}
    ]
  }'
```

---

## 🔧 配置说明

### MySQL 配置
```python
from aqquant.utils.db import get_store

store = get_store()
if store.ok():
    print("数据库连接成功")
else:
    print(f"连接失败: {store.last_error}")
```

### 缓存配置
```python
# 使用 MySQL KV 缓存（推荐）
result = analyze_shenwan_top10(force_refresh=False, ttl=300)

# 强制刷新（忽略缓存）
result = analyze_shenwan_top10(force_refresh=True)

# 无缓存
result = analyze_shenwan_top10(ttl=0)
```

### 日志配置
```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
```

---

## 📚 文档结构

```
aqquant/
├── industry/
│   ├── shenwan.py              # 核心分析模块
│   ├── docs/                   # 详细文档
│   │   ├── 01_快速开始.md
│   │   ├── 02_完整指南.md
│   │   ├── 03_API参考.md
│   │   └── ...
│   └── examples/               # 使用示例
│
├── web/
│   ├── app.py                  # Web 应用
│   ├── templates/              # HTML 模板
│   └── static/                 # 静态文件
│
├── api/
│   └── server.py               # API 服务
│
├── utils/
│   ├── db.py                   # 数据库模块
│   ├── net.py                  # 网络工具
│   └── repo.py                 # 数据仓库
│
└── integrated_analysis.py      # 综合分析模块
```

---

## 🐛 已知问题

### 1. 数据源稳定性
- 某些数据源偶尔不可用，已实现多源回退
- 建议配置 MySQL 缓存以提高稳定性

### 2. 实时性
- 当前数据更新频率为 30 秒
- 可通过 `force_refresh=True` 强制刷新

### 3. 龙虎榜数据
- 仅在交易日有数据
- 非交易日返回空结果

---

## 🔄 更新计划

### v1.1 (计划中)
- [ ] WebSocket 实时推送
- [ ] 涨停分析页面
- [ ] 龙虎榜分析页面
- [ ] 持仓分析页面
- [ ] 新闻集成展示

### v1.2 (计划中)
- [ ] 策略回测引擎
- [ ] 自动交易接口
- [ ] 风险管理模块
- [ ] 性能优化

### v2.0 (计划中)
- [ ] 机器学习模型
- [ ] 高频数据支持
- [ ] 分布式架构
- [ ] 移动端应用

---

## 📞 支持和反馈

### 常见问题
1. **数据库连接失败**
   - 检查 MySQL 是否运行
   - 验证环境变量配置
   - 查看 `store.last_error`

2. **Web 应用无法访问**
   - 确认 uvicorn 已启动
   - 检查端口是否被占用
   - 查看启动日志

3. **数据为空**
   - 检查网络连接
   - 查看错误日志
   - 尝试强制刷新

### 获取帮助
- 📖 查看文档: `aqquant/industry/docs/`
- 💻 运行示例: `aqquant/industry/examples/`
- 🧪 查看测试: `aqquant/industry/tests/`

---

## 📝 变更日志

### v1.0.0 (2025-12-08)
- ✅ 初始版本发布
- ✅ 核心功能完整
- ✅ Web 应用可用
- ✅ API 服务可用
- ✅ 数据库集成完成
- ✅ 综合分析模块完成

---

## 📄 许可证

MIT License

---

## 🙏 致谢

感谢所有贡献者和用户的支持！

---

**版本**: 1.0.0  
**发布日期**: 2025-12-08  
**状态**: ✅ Ready

