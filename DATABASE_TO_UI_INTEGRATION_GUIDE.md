# [object Object]QQuant 数据库到页面打通完整指南

## 🎯 核心架构

```
MySQL 数据库 → 数据采集层 → 缓存层 → API 服务 → Web 应用 → 浏览器页面
```

---

## 📋 第一步：数据库设计

### 1.1 关键数据表

你的项目需要以下表结构：

```sql
-- 申万行业 Top10
CREATE TABLE `shenwan_top10` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `行业` VARCHAR(100),
  `平均涨跌幅` DOUBLE,
  `上涨家数` INT,
  `下跌家数` INT,
  `涨停家数` INT,
  `跌停家数` INT,
  `平均流通市值` DOUBLE,
  `净流入` DOUBLE,
  `上涨占比` DOUBLE,
  `涨停率` DOUBLE,
  `热度评分` DOUBLE,
  `更新时间` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 行业龙头股
CREATE TABLE `shenwan_leaders` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `行业` VARCHAR(100),
  `代码` VARCHAR(20),
  `名称` VARCHAR(100),
  `涨跌幅` DOUBLE,
  `主力净流入` DOUBLE,
  `更新时间` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 行业明细股票
CREATE TABLE `shenwan_details` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `行业` VARCHAR(100),
  `代码` VARCHAR(20),
  `名称` VARCHAR(100),
  `涨跌幅` DOUBLE,
  `主力净流入` DOUBLE,
  `更新时间` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 热门题材
CREATE TABLE `hot_themes` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `题材` VARCHAR(100),
  `热度评分` DOUBLE,
  `涉及股数` INT,
  `更新时间` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 涨停分析
CREATE TABLE `limit_up_analysis` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `行业` VARCHAR(100),
  `代码` VARCHAR(20),
  `名称` VARCHAR(100),
  `涨停原因` VARCHAR(255),
  `更新时间` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.2 数据库连接配置

在 `aqquant/utils/db.py` 中已经实现了 MySQL 连接：

```python
from aqquant.utils.db import get_store

# 获取数据库连接
store = get_store()

# 保存 DataFrame 到数据库
store.save_df("shenwan_top10", df, mode="replace")

# 从数据库读取
df = store.load_df("shenwan_top10")
```

---

## 🔄 第二步：数据采集层

### 2.1 数据采集流程

在 `aqquant/industry/shenwan.py` 中实现数据采集：

```python
from aqquant.utils.db import get_store
import pandas as pd

def analyze_shenwan_top10(force_refresh=False, ttl=3600):
    """
    采集申万行业 Top10 数据
    
    流程：
    1. 从网络抓取实时数据
    2. 处理和计算指标
    3. 保存到 MySQL 数据库
    4. 返回结果
    """
    
    # 1. 抓取实时数据
    industries_df = fetch_from_network()  # 网络数据源
    
    # 2. 数据处理
    industries_df = process_data(industries_df)
    
    # 3. 保存到数据库
    store = get_store()
    if store.ok():
        store.save_df("shenwan_top10", industries_df, mode="replace")
    
    # 4. 返回结果
    return {
        "industries": industries_df,
        "leaders": leaders_df,
        "meta": {
            "source": "network",
            "cache_hit": False,
            "timestamp": datetime.now().isoformat()
        }
    }
```

### 2.2 数据采集的三层回退机制

```python
def get_data_with_fallback(table_name, sample_name):
    """
    三层回退机制：
    1. 实时数据（网络）
    2. 数据库快照
    3. 样例数据
    """
    
    # 第一层：实时数据
    try:
        df = fetch_from_network()
        if not df.empty:
            # 保存到数据库
            store = get_store()
            store.save_df(table_name, df)
            return df, "network"
    except Exception as e:
        print(f"网络获取失败: {e}")
    
    # 第二层：数据库快照
    try:
        store = get_store()
        if store.ok() and store.has_table(table_name):
            df = store.load_df(table_name)
            if not df.empty:
                return df, "database"
    except Exception as e:
        print(f"数据库获取失败: {e}")
    
    # 第三层：样例数据
    try:
        df = pd.read_csv(f"aqquant/data/samples/{sample_name}.sample.csv")
        if not df.empty:
            return df, "sample"
    except Exception as e:
        print(f"样例获取失败: {e}")
    
    return pd.DataFrame(), "none"
```

---

## 🌐 第三步：API 服务层

### 3.1 API 端点设计

在 `aqquant/api/server.py` 中定义 API：

```python
from fastapi import FastAPI
from aqquant.utils.db import get_store
import pandas as pd

app = FastAPI()

@app.get("/api/industries")
async def get_industries():
    """获取行业数据"""
    store = get_store()
    
    # 从数据库读取
    df = store.load_df("shenwan_top10")
    
    # 转换为 JSON
    data = df.to_dict(orient="records")
    
    return {
        "code": 0,
        "message": "success",
        "data": data
    }

@app.get("/api/industry/{industry_name}")
async def get_industry_details(industry_name: str):
    """获取行业详情"""
    store = get_store()
    
    # 从数据库查询
    df = store.load_df("shenwan_details")
    industry_df = df[df["行业"] == industry_name]
    
    return {
        "code": 0,
        "message": "success",
        "data": industry_df.to_dict(orient="records")
    }
```

### 3.2 API 调用流程

```
前端页面 → HTTP GET /api/industries → API 服务
                                        ↓
                                   数据库查询
                                        ↓
                                   返回 JSON
                                        ↓
                                   前端渲染
```

---

## 🎨 第四步：Web 应用层

### 4.1 Web 应用架构

在 `aqquant/web/app.py` 中实现：

```python
from fastapi import FastAPI
from aqquant.utils.db import get_store
from aqquant.industry.shenwan import analyze_shenwan_top10

app = FastAPI()

@app.get("/")
async def index():
    """主页 - 显示行业 Top10"""
    
    # 方式1：直接调用分析函数（会自动保存到数据库）
    result = analyze_shenwan_top10(force_refresh=True)
    industries = result["industries"]
    
    # 方式2：从数据库读取
    store = get_store()
    industries = store.load_df("shenwan_top10")
    
    # 转换为模板可用的格式
    industries_list = df_to_dict_list(industries)
    
    # 渲染 HTML 模板
    template = jinja_env.get_template("index.html")
    return template.render(industries=industries_list)
```

### 4.2 模板中的数据绑定

在 `aqquant/web/templates/index.html` 中：

```html
<!DOCTYPE html>
<html>
<head>
    <title>申万行业分析</title>
</head>
<body>
    <h1>申万行业 Top10</h1>
    
    <!-- 表格绑定数据 -->
    <table>
        <thead>
            <tr>
                <th>行业</th>
                <th>平均涨跌幅</th>
                <th>净流入</th>
                <th>热度评分</th>
            </tr>
        </thead>
        <tbody>
            <!-- Jinja2 模板循环 -->
            {% for industry in industries %}
            <tr>
                <td>{{ industry.行业 }}</td>
                <td>{{ industry.平均涨跌幅 }}</td>
                <td>{{ industry.净流入 }}</td>
                <td>{{ industry.热度评分 }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    
    <!-- 或者使用 JavaScript 动态加载 -->
    <script>
        // 从 API 获取数据
        fetch('/api/industries')
            .then(res => res.json())
            .then(data => {
                // 渲染表格
                const tbody = document.querySelector('tbody');
                data.data.forEach(industry => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td>${industry.行业}</td>
                        <td>${industry.平均涨跌幅}</td>
                        <td>${industry.净流入}</td>
                        <td>${industry.热度评分}</td>
                    `;
                    tbody.appendChild(tr);
                });
            });
    </script>
</body>
</html>
```

---

## 🔗 第五步：完整数据流示例

### 5.1 从数据库到页面的完整流程

```
1️⃣ 数据采集 (aqquant/industry/shenwan.py)
   ├─ 从网络抓取数据
   ├─ 处理和计算
   └─ 保存到 MySQL
      └─ INSERT INTO shenwan_top10 VALUES (...)

2️⃣ API 服务 (aqquant/api/server.py)
   ├─ 接收 HTTP 请求: GET /api/industries
   ├─ 从数据库查询: SELECT * FROM shenwan_top10
   └─ 返回 JSON 响应

3️⃣ Web 应用 (aqquant/web/app.py)
   ├─ 接收 HTTP 请求: GET /
   ├─ 调用数据采集函数或从数据库读取
   └─ 渲染 HTML 模板

4️⃣ 前端页面 (aqquant/web/templates/index.html)
   ├─ 显示 HTML 内容
   ├─ 或调用 JavaScript 从 API 获取数据
   └─ 动态渲染表格和图表

5️⃣ 浏览器显示
   └─ 用户看到最终页面
```

### 5.2 实际代码示例

**步骤 1：数据采集并保存到数据库**

```python
# aqquant/industry/shenwan.py
from aqquant.utils.db import get_store

def analyze_shenwan_top10(force_refresh=False):
    # 采集数据
    industries_df = fetch_industries_from_network()
    
    # 保存到数据库
    store = get_store()
    store.save_df("shenwan_top10", industries_df, mode="replace")
    
    return {"industries": industries_df}
```

**步骤 2：API 从数据库读取并返回**

```python
# aqquant/api/server.py
@app.get("/api/industries")
async def get_industries():
    store = get_store()
    df = store.load_df("shenwan_top10")
    
    return {
        "code": 0,
        "data": df.to_dict(orient="records")
    }
```

**步骤 3：Web 应用渲染页面**

```python
# aqquant/web/app.py
@app.get("/")
async def index():
    result = analyze_shenwan_top10(force_refresh=True)
    industries = result["industries"]
    
    template = jinja_env.get_template("index.html")
    return template.render(industries=df_to_dict_list(industries))
```

**步骤 4：HTML 模板显示数据**

```html
<!-- aqquant/web/templates/index.html -->
<table>
    {% for ind in industries %}
    <tr>
        <td>{{ ind.行业 }}</td>
        <td>{{ ind.平均涨跌幅 }}</td>
    </tr>
    {% endfor %}
</table>
```

---

## 🚀 第六步：启动和测试

### 6.1 启动所有服务

```bash
# 使用启动脚本
python FIX_AND_START.py
```

### 6.2 验证数据流

```bash
# 1. 检查数据库连接
mysql -h 127.0.0.1 -u root -proot -D aqquant
SELECT * FROM shenwan_top10;

# 2. 测试 API
curl http://localhost:8080/api/industries

# 3. 访问 Web 应用
open http://localhost:8000

# 4. 查看 API 文档
open http://localhost:8080/docs
```

### 6.3 调试技巧

```python
# 在代码中添加日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 检查数据库连接
from aqquant.utils.db import get_store
store = get_store()
print(f"数据库连接: {store.ok()}")
print(f"错误信息: {store.last_error}")

# 检查表是否存在
print(f"表存在: {store.has_table('shenwan_top10')}")

# 读取数据
df = store.load_df("shenwan_top10")
print(df.head())
```

---

## 📊 第七步：性能优化

### 7.1 缓存策略

```python
from functools import lru_cache
import time

# 使用缓存避免频繁查询
@lru_cache(maxsize=1)
def get_industries_cached():
    store = get_store()
    return store.load_df("shenwan_top10")

# 定期刷新缓存
def refresh_cache():
    get_industries_cached.cache_clear()
```

### 7.2 数据库索引

```sql
-- 为常用查询字段添加索引
CREATE INDEX idx_industry ON shenwan_top10(行业);
CREATE INDEX idx_code ON shenwan_details(代码);
CREATE INDEX idx_timestamp ON shenwan_top10(更新时间);
```

### 7.3 批量操作

```python
# 使用 executemany 批量插入
store.save_df("shenwan_top10", df, mode="replace")
```

---

## 🔍 故障排查

### 问题 1：数据库连接失败

```python
from aqquant.utils.db import get_store

store = get_store()
if not store.ok():
    print(f"错误: {store.last_error}")
    # 检查 MySQL 是否运行
    # 检查环境变量是否正确
```

### 问题 2：数据为空

```python
# 检查数据采集是否成功
result = analyze_shenwan_top10(force_refresh=True)
print(result.get("industries"))

# 检查数据库是否有数据
store = get_store()
df = store.load_df("shenwan_top10")
print(f"行数: {len(df)}")
```

### 问题 3：页面显示不正确

```python
# 检查数据格式转换
industries = df_to_dict_list(df)
print(industries)  # 应该是 list[dict]

# 检查模板变量
template.render(industries=industries)
```

---

## 📚 总结

| 层级 | 文件 | 职责 |
|------|------|------|
| 数据库 | MySQL | 存储数据 |
| 采集层 | `aqquant/industry/shenwan.py` | 获取和处理数据，保存到数据库 |
| API 层 | `aqquant/api/server.py` | 提供 HTTP 接口，从数据库读取数据 |
| Web 层 | `aqquant/web/app.py` | 渲染 HTML 页面，调用采集函数或 API |
| 前端 | `aqquant/web/templates/` | 显示数据，与用户交互 |

**关键点：**
- ✅ 数据采集后必须保存到数据库
- ✅ API 从数据库读取数据
- ✅ Web 应用可以直接调用采集函数或从数据库读取
- ✅ 前端通过 Jinja2 模板或 JavaScript 显示数据
- ✅ 使用三层回退机制确保数据可用性



