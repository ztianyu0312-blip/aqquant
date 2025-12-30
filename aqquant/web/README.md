# 申万行业分析 - Web 应用

一个现代化的 FastAPI + Jinja2 + TailwindCSS 行业数据分析与可视化平台。

## 🎯 功能特性

### 核心功能
- ✅ **行业 Top10 分析** - 实时展示申万一级行业排行
- ✅ **热门题材 Top3** - 自动识别当日热门题材
- ✅ **龙头股分析** - 每个行业的净流入龙头和涨幅龙头
- ✅ **涨停板深度分析** - 涨停原因分类、强度评估
- ✅ **炸板风险检测** - 实时预警高风险涨停股
- ✅ **龙虎榜分析** - 席位分析和资金方向判断

### UI/UX 特性
- 🎨 **现代化设计** - TailwindCSS 构建的响应式界面
- 🌙 **深色模式** - 支持亮色/深色主题切换
- ⚡ **实时交互** - Alpine.js 提供流畅的前端交互
- 📱 **移动适配** - 完全响应式设计，支持各种设备
- 📊 **数据可视化** - ECharts 图表支持（可选）

## 📋 项目结构

```
aqquant/web/
├── app.py                    # FastAPI 应用主文件
├── run.py                    # 启动脚本
├── requirements.txt          # 依赖列表
├── README.md                 # 本文件
├── templates/                # Jinja2 模板目录
│   ├── base.html            # 基础模板（导航栏、页脚等）
│   ├── index.html           # 首页（Top10 + 热门题材）
│   └── industry_detail.html  # 行业详情页
└── static/                   # 静态文件目录（CSS、JS、图片等）
```

## 🚀 快速开始

### 1. 安装依赖

```bash
# 安装 web 应用依赖
pip install -r aqquant/web/requirements.txt

# 确保已安装 aqquant 核心依赖
pip install -r requirements.txt
```

### 2. 启动应用

```bash
# 方式一：使用启动脚本
python aqquant/web/run.py

# 方式二：直接使用 uvicorn
uvicorn aqquant.web.app:app --reload --host 0.0.0.0 --port 8000

# 方式三：使用 FastAPI CLI（Python 3.10+）
fastapi run aqquant/web/app.py
```

### 3. 访问应用

打开浏览器访问：
- **首页**：http://localhost:8000/
- **API 接口**：http://localhost:8000/api/industries
- **健康检查**：http://localhost:8000/health

## 📡 API 接口

### 获取行业 Top10 数据

```bash
GET /api/industries
```

**响应示例：**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "industries": [
      {
        "行业": "电子",
        "成分数": 125,
        "净流入": "12.34亿",
        "平均涨跌幅": "2.34%",
        "上涨占比": "78.40%",
        "总成交额": "456.78亿",
        "热度评分": "85.23",
        "评级": "A 强势"
      }
    ],
    "leaders": [
      {
        "行业": "电子",
        "龙头-流入": "某股票(代码)",
        "龙头-涨幅": "某股票(代码)"
      }
    ],
    "meta": {
      "source": "shenwan",
      "industry_count": 31,
      "cons_count": 3500,
      "errors": []
    },
    "timestamp": "2024-01-15T10:30:00"
  }
}
```

### 获取热门题材 Top3

```bash
GET /api/hot-themes
```

**响应示例：**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "top3": [
      {
        "题材": "AI芯片",
        "热度": "92.45",
        "涨幅": "3.45%",
        "净流入": "23.45亿",
        "涨停率": "15.20%",
        "成分数": 45
      }
    ],
    "timestamp": "2024-01-15T10:30:00"
  }
}
```

### 获取涨停板分析

```bash
GET /api/limit-up?industry=电子
```

**响应示例：**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "limit_up": {
      "stocks": [
        {
          "代码": "000001",
          "名称": "某股票",
          "涨跌幅": "10.00%",
          "涨停原因": "题材驱动",
          "涨停强度": "极强",
          "强度评分": 95
        }
      ],
      "summary": {
        "total_count": 5,
        "avg_strength": 87.5,
        "strongest_reason": "题材驱动"
      }
    },
    "recommendations": [
      "✅ 今日涨停股5只，主要驱动因素：题材驱动"
    ]
  }
}
```

## 🎨 页面说明

### 首页 (/)

展示当日市场概览和行业分析：

1. **市场概览卡片**
   - 行业总数
   - 成分股总数
   - 数据来源
   - 最后更新时间

2. **热门题材 Top3**
   - 热度评分
   - 平均涨幅
   - 净流入金额
   - 涨停率

3. **行业 Top10 汇总表格**
   - 排名、行业名称、成分数
   - 净流入、平均涨幅、上涨占比
   - 总成交额、热度评分
   - 评级（A/B/C/D）

4. **行业龙头榜**
   - 净流入龙头
   - 涨幅龙头

### 行业详情页 (/details/{industry_name})

深度分析单个行业：

1. **关键指标卡片**
   - 成分数、平均涨幅、净流入、热度评分

2. **成分股详情表格**
   - 完整的成分股列表
   - 涨跌幅、净流入、换手率、成交额

3. **龙头股分析**
   - 净流入龙头详情
   - 涨幅龙头详情

4. **涨停板分析**
   - 涨停家数、平均强度、主要驱动因素
   - 涨停股详细列表

5. **炸板风险警示**
   - 高风险股票列表
   - 风险评分和预测

6. **投资建议**
   - 基于数据的自动生成建议

## 🎯 评级说明

### 行业评级标准

| 评级 | 含义 | 条件 |
|------|------|------|
| **A** | 强势 | 流入/成交/涨停/涨幅达强势阈值 |
| **B** | 转强 | 多项指标转强 |
| **C** | 观察 | 流入为正但强度不足 |
| **D** | 回避 | 流入转负或跌幅扩大 |

### 热度评分计算

热度 = 换手率(25%) + 成交额(25%) + 涨跌幅(20%) + 净流入(30%)

- 成分数加权：成分越多，热度越稳定
- 范围：0-100
- 实时更新

### 涨停强度评级

| 强度 | 评分 | 特征 |
|------|------|------|
| **极强** | 80-100 | 开盘即涨停，封单牢固 |
| **强** | 60-79 | 盘中涨停，有一定封单 |
| **中等** | 40-59 | 涨停板有所松动 |
| **弱** | <40 | 尾盘涨停，存在炸板风险 |

## 🔧 配置说明

### 环境变量

```bash
# 数据库配置（可选）
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=password
MYSQL_DATABASE=aqquant

# 应用配置
APP_HOST=0.0.0.0
APP_PORT=8000
APP_DEBUG=True
```

### TailwindCSS 配置

模板中已内置 TailwindCSS CDN，支持：
- 响应式设计
- 深色模式（class 模式）
- 自定义颜色主题
- 平滑过渡效果

### Alpine.js 功能

已集成的交互功能：
- 深色模式切换（localStorage 持久化）
- 数据刷新
- 数值格式化
- 颜色动态绑定

## 📊 数据来源

### 优先级

1. **申万指数** (akshare.sw_index_spot)
   - 最权威的行业分类
   - 实时更新

2. **东方财富** (akshare.stock_board_industry_em)
   - 备选数据源
   - 覆盖面广

### 缓存策略

- 全市场快照：TTL 30 秒
- 热门题材：TTL 30 秒
- 龙虎榜：TTL 30 秒
- 支持强制刷新

## 🚨 错误处理

应用包含完整的错误处理机制：

1. **数据获取失败** - 自动降级到备选数据源
2. **API 超时** - 自动重试（3 次）
3. **数据库连接失败** - 优雅降级，不影响页面展示
4. **模板渲染错误** - 返回友好的错误页面

## 📈 性能优化

### 前端优化
- TailwindCSS 按需加载
- Alpine.js 轻量级框架
- 响应式图片加载
- 浏览器缓存策略

### 后端优化
- 数据库连接池
- Redis 缓存（可选）
- 异步数据处理
- 增量更新

## 🔐 安全性

- CORS 跨域配置
- XSS 防护（Jinja2 自动转义）
- SQL 注入防护（使用 ORM）
- 敏感信息隐藏

## 📱 浏览器兼容性

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- 移动浏览器（iOS Safari, Chrome Mobile）

## 🐛 常见问题

### Q: 页面加载缓慢？
A: 检查网络连接和数据源可用性。可在 `app.py` 中调整 TTL 参数。

### Q: 深色模式不生效？
A: 清除浏览器缓存，检查 localStorage 中的 `darkMode` 值。

### Q: API 返回错误？
A: 检查 `meta.errors` 字段，查看具体错误信息。

### Q: 如何修改样式？
A: 编辑 `templates/base.html` 中的 TailwindCSS 配置，或在 `<style>` 标签中添加自定义 CSS。

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 📞 联系方式

如有问题或建议，请提交 Issue。

---

**最后更新**：2024-01-15
**版本**：1.0.0

