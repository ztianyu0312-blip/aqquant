# 🚀 数据库到页面打通 - 快速开始指南

## 5 分钟快速开始

### 1️⃣ 启动 MySQL

```bash
# macOS
brew services start mysql

# Linux
sudo systemctl start mysql

# 验证
mysql -h 127.0.0.1 -u root -proot -e "SELECT 1"
```

### 2️⃣ 设置环境变量

```bash
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=root
export MYSQL_DB=aqquant
```

### 3️⃣ 运行启动脚本

```bash
python FIX_AND_START.py
```

这个脚本会自动：
- ✅ 测试 MySQL 连接
- ✅ 采集数据并保存到数据库
- ✅ 启动 Web 应用 (http://localhost:8000)
- ✅ 启动 API 服务 (http://localhost:8080)

### 4️⃣ 访问应用

```bash
# Web 应用
open http://localhost:8000

# API 文档
open http://localhost:8080/docs

# API 测试
curl http://localhost:8080/api/industries
```

### 5️⃣ 验证数据

```bash
# 检查数据库中的数据
mysql -h 127.0.0.1 -u root -proot -D aqquant -e "SELECT * FROM shenwan_top10"

# 运行测试脚本
python test_database_integration.py
```

---

## 📊 数据流详解

### 完整流程

```
1. 数据采集 (aqquant/industry/shenwan.py)
   ↓
   从网络获取数据 → 处理计算 → 保存到 MySQL
   
2. 数据库存储 (MySQL)
   ↓
   表: shenwan_top10, shenwan_leaders, shenwan_details
   
3. API 服务 (aqquant/api/server.py:8080)
   ↓
   GET /api/industries → 从 MySQL 读取 → 返回 JSON
   
4. Web 应用 (aqquant/web/app.py:8000)
   ↓
   调用采集函数 或 从 MySQL 读取 → 渲染 HTML 模板
   
5. 浏览器显示
   ↓
   用户看到最终页面
```

### 关键代码片段

**步骤 1: 采集数据并保存**
```python
from aqquant.industry.shenwan import analyze_shenwan_top10
from aqquant.utils.db import get_store

# 采集数据
result = analyze_shenwan_top10(force_refresh=True)
industries_df = result["industries"]

# 保存到数据库
store = get_store()
store.save_df("shenwan_top10", industries_df, mode="replace")
```

**步骤 2: 从数据库读取**
```python
from aqquant.utils.db import get_store

store = get_store()
df = store.load_df("shenwan_top10")
print(df)
```

**步骤 3: API 返回 JSON**
```python
from fastapi import FastAPI
from aqquant.utils.db import get_store

app = FastAPI()

@app.get("/api/industries")
async def get_industries():
    store = get_store()
    df = store.load_df("shenwan_top10")
    return {
        "code": 0,
        "data": df.to_dict(orient="records")
    }
```

**步骤 4: Web 应用渲染页面**
```python
from fastapi import FastAPI
from aqquant.industry.shenwan import analyze_shenwan_top10
from aqquant.web.app import df_to_dict_list

app = FastAPI()

@app.get("/")
async def index():
    result = analyze_shenwan_top10(force_refresh=True)
    industries = df_to_dict_list(result["industries"])
    
    template = jinja_env.get_template("index.html")
    return template.render(industries=industries)
```

**步骤 5: HTML 模板显示数据**
```html
<table>
    <thead>
        <tr>
            <th>行业</th>
            <th>涨跌幅</th>
            <th>热度评分</th>
        </tr>
    </thead>
    <tbody>
        {% for industry in industries %}
        <tr>
            <td>{{ industry.行业 }}</td>
            <td>{{ industry.平均涨跌幅 }}</td>
            <td>{{ industry.热度评分 }}</td>
        </tr>
        {% endfor %}
    </tbody>
</table>
```

---

## 🔍 常见问题

### Q1: 数据库连接失败怎么办？

**A:** 检查以下几点：

```bash
# 1. MySQL 是否运行
lsof -i :3306

# 2. 环境变量是否正确
echo $MYSQL_HOST
echo $MYSQL_USER
echo $MYSQL_PASSWORD

# 3. 手动测试连接
mysql -h 127.0.0.1 -u root -proot -D aqquant
```

### Q2: 页面显示无数据怎么办？

**A:** 检查数据是否采集成功：

```python
from aqquant.industry.shenwan import analyze_shenwan_top10
from aqquant.utils.db import get_store

# 检查采集结果
result = analyze_shenwan_top10(force_refresh=True)
print(result.get("industries"))

# 检查数据库
store = get_store()
df = store.load_df("shenwan_top10")
print(f"数据行数: {len(df)}")
```

### Q3: API 返回空数据怎么办？

**A:** 确保数据已保存到数据库：

```bash
# 检查表是否有数据
mysql -h 127.0.0.1 -u root -proot -D aqquant -e "SELECT COUNT(*) FROM shenwan_top10"

# 如果为 0，运行采集
python -c "
from aqquant.industry.shenwan import analyze_shenwan_top10
result = analyze_shenwan_top10(force_refresh=True, ttl=0)
print(result)
"
```

### Q4: 如何修改数据库连接参数？

**A:** 修改环境变量：

```bash
# 方式 1: 命令行设置
export MYSQL_HOST=your_host
export MYSQL_PORT=3306
export MYSQL_USER=your_user
export MYSQL_PASSWORD=your_password
export MYSQL_DB=your_db

# 方式 2: 在代码中设置
from aqquant.utils.db import MySQLStore

store = MySQLStore(
    host="your_host",
    port=3306,
    user="your_user",
    password="your_password",
    database="your_db"
)
```

### Q5: 如何查看完整的数据流日志？

**A:** 启用调试日志：

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# 现在所有日志都会打印
from aqquant.industry.shenwan import analyze_shenwan_top10
result = analyze_shenwan_top10(force_refresh=True)
```

---

## 📁 项目文件结构

```
aqquant/
├── utils/
│   └── db.py                    # 数据库连接和操作
├── industry/
│   └── shenwan.py               # 数据采集逻辑
├── api/
│   └── server.py                # API 服务 (端口 8080)
└── web/
    ├── app.py                   # Web 应用 (端口 8000)
    ├── templates/
    │   ├── index.html           # 主页模板
    │   └── industry_detail.html  # 详情页模板
    └── static/                  # 静态文件
```

---

## 🧪 测试命令

```bash
# 1. 测试数据库连接
python -c "
from aqquant.utils.db import get_store
store = get_store()
print(f'连接: {store.ok()}')
print(f'错误: {store.last_error}')
"

# 2. 测试数据采集
python -c "
from aqquant.industry.shenwan import analyze_shenwan_top10
result = analyze_shenwan_top10(force_refresh=True)
print(result.get('industries'))
"

# 3. 测试数据库读取
python -c "
from aqquant.utils.db import get_store
store = get_store()
df = store.load_df('shenwan_top10')
print(df.head())
"

# 4. 测试 API
curl http://localhost:8080/api/industries | python -m json.tool

# 5. 测试 Web 应用
curl http://localhost:8000 | head -20

# 6. 运行完整测试
python test_database_integration.py
```

---

## 🎯 完整工作流

### 第一次使用

```bash
# 1. 启动 MySQL
brew services start mysql

# 2. 设置环境变量
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=root
export MYSQL_DB=aqquant

# 3. 运行启动脚本
python FIX_AND_START.py

# 4. 打开浏览器
open http://localhost:8000
```

### 日常使用

```bash
# 1. 启动 MySQL
brew services start mysql

# 2. 运行启动脚本
python FIX_AND_START.py

# 3. 访问应用
open http://localhost:8000
```

### 停止服务

```bash
# 停止 Web 应用和 API
pkill -f "uvicorn"
pkill -f "aqquant.api.server"

# 停止 MySQL
brew services stop mysql
```

---

## 📊 数据库表结构

### shenwan_top10 (行业 Top10)
```sql
CREATE TABLE shenwan_top10 (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  行业 VARCHAR(100),
  平均涨跌幅 DOUBLE,
  上涨家数 INT,
  下跌家数 INT,
  涨停家数 INT,
  跌停家数 INT,
  净流入 DOUBLE,
  热度评分 DOUBLE,
  更新时间 TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### shenwan_leaders (龙头股)
```sql
CREATE TABLE shenwan_leaders (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  行业 VARCHAR(100),
  代码 VARCHAR(20),
  名称 VARCHAR(100),
  涨跌幅 DOUBLE,
  主力净流入 DOUBLE,
  更新时间 TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### shenwan_details (行业明细)
```sql
CREATE TABLE shenwan_details (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  行业 VARCHAR(100),
  代码 VARCHAR(20),
  名称 VARCHAR(100),
  涨跌幅 DOUBLE,
  主力净流入 DOUBLE,
  更新时间 TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 🔗 API 端点

### 行业数据
```bash
GET http://localhost:8080/api/industries
```

响应：
```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "行业": "房地产",
      "平均涨跌幅": 2.5,
      "净流入": 150000000,
      "热度评分": 8.5
    }
  ]
}
```

### 龙头股
```bash
GET http://localhost:8080/api/leaders
```

### 行业详情
```bash
GET http://localhost:8000/details/房地产
```

---

## 💡 最佳实践

1. **定期检查数据库连接**
   ```python
   store = get_store()
   assert store.ok(), f"数据库连接失败: {store.last_error}"
   ```

2. **处理空数据**
   ```python
   df = store.load_df("table_name")
   if df.empty:
       print("警告: 表为空")
   ```

3. **添加错误处理**
   ```python
   try:
       df = store.load_df("table_name")
   except Exception as e:
       print(f"错误: {e}")
       df = pd.DataFrame()
   ```

4. **使用缓存避免频繁查询**
   ```python
   from functools import lru_cache
   
   @lru_cache(maxsize=1)
   def get_industries():
       store = get_store()
       return store.load_df("shenwan_top10")
   ```

5. **定期备份数据**
   ```bash
   mysqldump -h 127.0.0.1 -u root -proot aqquant > backup.sql
   ```

---

## 🆘 获取帮助

### 查看日志
```bash
# Web 应用日志
tail -f aqquant/web/web.log

# API 日志
tail -f api.log

# MySQL 日志
tail -f /usr/local/var/mysql/error.log  # macOS
tail -f /var/log/mysql/error.log        # Linux
```

### 运行诊断
```bash
python -c "
from aqquant.utils.db import get_store
from aqquant.industry.shenwan import analyze_shenwan_top10

# 检查数据库
store = get_store()
print(f'数据库: {store.ok()}')

# 检查采集
result = analyze_shenwan_top10(force_refresh=True)
print(f'采集: {result.get(\"industries\") is not None}')

# 检查表
print(f'表: {store.has_table(\"shenwan_top10\")}')
"
```

---

## 📚 相关文件

- `DATABASE_TO_UI_INTEGRATION_GUIDE.md` - 详细集成指南
- `DATABASE_INTEGRATION_CHECKLIST.md` - 检查清单和故障排查
- `COMPLETE_DATA_FLOW_EXAMPLE.py` - 完整示例代码
- `test_database_integration.py` - 测试脚本
- `FIX_AND_START.py` - 启动脚本



