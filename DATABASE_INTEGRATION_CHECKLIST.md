# 数据库集成检查清单

## ✅ 快速检查清单

### 1. 数据库连接检查

```bash
# 检查 MySQL 是否运行
mysql -h 127.0.0.1 -u root -proot -e "SELECT 1"

# 检查数据库是否存在
mysql -h 127.0.0.1 -u root -proot -e "SHOW DATABASES LIKE 'aqquant'"

# 检查表是否存在
mysql -h 127.0.0.1 -u root -proot -D aqquant -e "SHOW TABLES"
```

### 2. Python 代码检查

```python
# 检查数据库连接
from aqquant.utils.db import get_store

store = get_store()
print(f"连接状态: {store.ok()}")
print(f"错误信息: {store.last_error}")

# 检查表是否存在
print(f"shenwan_top10 存在: {store.has_table('shenwan_top10')}")

# 尝试读取数据
df = store.load_df("shenwan_top10")
print(f"数据行数: {len(df)}")
print(df.head())
```

### 3. API 检查

```bash
# 检查 API 服务是否运行
curl http://localhost:8080/health

# 检查 API 端点
curl http://localhost:8080/api/industries

# 查看 API 文档
open http://localhost:8080/docs
```

### 4. Web 应用检查

```bash
# 检查 Web 应用是否运行
curl http://localhost:8000/health

# 访问主页
open http://localhost:8000

# 检查 API 调用
curl http://localhost:8000/api/industries
```

---

## 🔧 故障排查指南

### 问题 1: 数据库连接失败

**症状：**
```
❌ MySQL 连接失败: connect/create db error: ...
```

**排查步骤：**

1. **检查 MySQL 是否运行**
   ```bash
   # macOS
   brew services list | grep mysql
   
   # Linux
   systemctl status mysql
   
   # 或者检查端口
   lsof -i :3306
   ```

2. **检查连接参数**
   ```python
   import os
   print(f"MYSQL_HOST: {os.environ.get('MYSQL_HOST', '127.0.0.1')}")
   print(f"MYSQL_PORT: {os.environ.get('MYSQL_PORT', '3306')}")
   print(f"MYSQL_USER: {os.environ.get('MYSQL_USER', 'root')}")
   print(f"MYSQL_DB: {os.environ.get('MYSQL_DB', 'aqquant')}")
   ```

3. **手动测试连接**
   ```bash
   mysql -h 127.0.0.1 -u root -proot -D aqquant
   ```

4. **检查 PyMySQL 是否安装**
   ```bash
   pip install pymysql
   ```

**解决方案：**
```bash
# 启动 MySQL
brew services start mysql  # macOS
# 或
sudo systemctl start mysql  # Linux

# 创建数据库和用户
mysql -h 127.0.0.1 -u root -proot -e "CREATE DATABASE IF NOT EXISTS aqquant"

# 设置环境变量
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=root
export MYSQL_DB=aqquant
```

---

### 问题 2: 数据为空

**症状：**
```
数据库连接成功，但读取的数据为空
```

**排查步骤：**

1. **检查表是否有数据**
   ```bash
   mysql -h 127.0.0.1 -u root -proot -D aqquant -e "SELECT COUNT(*) FROM shenwan_top10"
   ```

2. **检查数据采集是否成功**
   ```python
   from aqquant.industry.shenwan import analyze_shenwan_top10
   
   result = analyze_shenwan_top10(force_refresh=True)
   print(f"行业数据: {result.get('industries')}")
   print(f"元数据: {result.get('meta')}")
   ```

3. **检查数据采集的错误**
   ```python
   result = analyze_shenwan_top10(force_refresh=True)
   meta = result.get("meta", {})
   print(f"错误: {meta.get('errors')}")
   print(f"来源: {meta.get('source')}")
   ```

**解决方案：**
```python
# 手动采集并保存数据
from aqquant.industry.shenwan import analyze_shenwan_top10
from aqquant.utils.db import get_store

# 采集数据
result = analyze_shenwan_top10(force_refresh=True, ttl=0)
industries_df = result.get("industries")

# 保存到数据库
store = get_store()
if industries_df is not None and not industries_df.empty:
    store.save_df("shenwan_top10", industries_df, mode="replace")
    print("✅ 数据已保存")
else:
    print("❌ 采集失败，无数据")
```

---

### 问题 3: API 返回空数据

**症状：**
```json
{
  "code": 0,
  "data": []
}
```

**排查步骤：**

1. **检查 API 是否连接到数据库**
   ```python
   from aqquant.api.server import app
   from aqquant.utils.db import get_store
   
   store = get_store()
   print(f"数据库连接: {store.ok()}")
   ```

2. **检查数据库中的数据**
   ```bash
   mysql -h 127.0.0.1 -u root -proot -D aqquant -e "SELECT * FROM shenwan_top10 LIMIT 5"
   ```

3. **直接调用 API 函数**
   ```python
   from aqquant.api.server import shenwan_top10
   
   result = await shenwan_top10()
   print(result)
   ```

**解决方案：**
```bash
# 重新采集数据
python FIX_AND_START.py

# 或手动采集
python -c "
from aqquant.industry.shenwan import analyze_shenwan_top10
result = analyze_shenwan_top10(force_refresh=True, ttl=0)
print(result.get('industries'))
"
```

---

### 问题 4: Web 页面显示错误

**症状：**
```
页面显示 "错误" 或 "数据为空"
```

**排查步骤：**

1. **检查 Web 应用日志**
   ```bash
   tail -f aqquant/web/web.log
   ```

2. **检查浏览器控制台**
   - 打开浏览器开发者工具 (F12)
   - 查看 Console 标签页的错误信息

3. **检查 API 调用**
   ```bash
   # 在浏览器中打开
   http://localhost:8000/api/industries
   ```

4. **检查模板文件**
   ```bash
   ls -la aqquant/web/templates/
   ```

**解决方案：**
```python
# 检查数据格式
from aqquant.web.app import df_to_dict_list
import pandas as pd

df = pd.DataFrame({
    "行业": ["房地产", "银行"],
    "涨跌幅": [2.5, 1.8]
})

result = df_to_dict_list(df)
print(result)  # 应该是 list[dict]
```

---

### 问题 5: 数据库表不存在

**症状：**
```
Table 'aqquant.shenwan_top10' doesn't exist
```

**排查步骤：**

1. **检查表是否存在**
   ```bash
   mysql -h 127.0.0.1 -u root -proot -D aqquant -e "SHOW TABLES"
   ```

2. **检查表结构**
   ```bash
   mysql -h 127.0.0.1 -u root -proot -D aqquant -e "DESCRIBE shenwan_top10"
   ```

**解决方案：**
```python
# 自动创建表
from aqquant.utils.db import get_store
import pandas as pd

store = get_store()

# 创建示例数据
df = pd.DataFrame({
    "行业": ["房地产"],
    "平均涨跌幅": [2.5],
    "净流入": [1.5e8],
})

# 保存会自动创建表
store.save_df("shenwan_top10", df, mode="replace")
```

---

### 问题 6: 数据格式错误

**症状：**
```
页面显示 "NaN" 或 "None"
```

**排查步骤：**

1. **检查数据类型**
   ```python
   df = store.load_df("shenwan_top10")
   print(df.dtypes)
   print(df.head())
   ```

2. **检查 NaN 值**
   ```python
   print(df.isnull().sum())
   ```

**解决方案：**
```python
# 清理数据
df = df.fillna(0)  # 用 0 替换 NaN
df = df.fillna("-")  # 用 "-" 替换 NaN

# 转换数据类型
df["涨跌幅"] = df["涨跌幅"].astype(float)
df["行业"] = df["行业"].astype(str)

# 保存
store.save_df("shenwan_top10", df, mode="replace")
```

---

## 📊 完整诊断脚本

```python
#!/usr/bin/env python3
"""
完整诊断脚本 - 检查数据库集成的所有方面
"""

def diagnose():
    print("=" * 70)
    print("  数据库集成诊断")
    print("=" * 70)
    
    # 1. 检查 MySQL 连接
    print("\n【1】检查 MySQL 连接")
    print("-" * 70)
    from aqquant.utils.db import get_store
    
    store = get_store()
    print(f"连接状态: {'✅ 成功' if store.ok() else '❌ 失败'}")
    if not store.ok():
        print(f"错误信息: {store.last_error}")
        return
    
    # 2. 检查表
    print("\n【2】检查数据库表")
    print("-" * 70)
    tables = ["shenwan_top10", "shenwan_leaders", "shenwan_details"]
    for table in tables:
        exists = store.has_table(table)
        print(f"{table}: {'✅ 存在' if exists else '❌ 不存在'}")
    
    # 3. 检查数据
    print("\n【3】检查数据内容")
    print("-" * 70)
    for table in tables:
        if store.has_table(table):
            df = store.load_df(table, limit=1)
            print(f"{table}: {len(df)} 行")
            if not df.empty:
                print(df.head(1))
    
    # 4. 检查数据采集
    print("\n【4】检查数据采集")
    print("-" * 70)
    try:
        from aqquant.industry.shenwan import analyze_shenwan_top10
        result = analyze_shenwan_top10(force_refresh=True, ttl=0)
        meta = result.get("meta", {})
        print(f"来源: {meta.get('source')}")
        print(f"错误: {meta.get('errors', [])}")
        print(f"行业数: {meta.get('industry_count')}")
    except Exception as e:
        print(f"❌ 采集失败: {e}")
    
    # 5. 检查 API
    print("\n【5】检查 API 服务")
    print("-" * 70)
    try:
        import requests
        response = requests.get("http://localhost:8080/health", timeout=2)
        print(f"API 服务: ✅ 运行中")
        print(f"响应: {response.json()}")
    except Exception as e:
        print(f"API 服务: ❌ 未运行 ({e})")
    
    # 6. 检查 Web 应用
    print("\n【6】检查 Web 应用")
    print("-" * 70)
    try:
        import requests
        response = requests.get("http://localhost:8000/health", timeout=2)
        print(f"Web 应用: ✅ 运行中")
        print(f"响应: {response.json()}")
    except Exception as e:
        print(f"Web 应用: ❌ 未运行 ({e})")
    
    print("\n" + "=" * 70)
    print("  诊断完成")
    print("=" * 70)

if __name__ == "__main__":
    diagnose()
```

---

## 🚀 快速修复步骤

如果遇到问题，按以下步骤快速修复：

### 步骤 1: 重启 MySQL
```bash
# macOS
brew services restart mysql

# Linux
sudo systemctl restart mysql
```

### 步骤 2: 重新采集数据
```bash
python FIX_AND_START.py
```

### 步骤 3: 验证数据
```bash
mysql -h 127.0.0.1 -u root -proot -D aqquant -e "SELECT COUNT(*) FROM shenwan_top10"
```

### 步骤 4: 重启服务
```bash
# 杀死旧进程
pkill -f "uvicorn"
pkill -f "aqquant.api.server"

# 重新启动
python FIX_AND_START.py
```

### 步骤 5: 访问应用
```bash
# Web 应用
open http://localhost:8000

# API 文档
open http://localhost:8080/docs
```

---

## 📝 常见错误信息解释

| 错误信息 | 原因 | 解决方案 |
|---------|------|--------|
| `connect/create db error` | MySQL 未运行或连接参数错误 | 启动 MySQL，检查环境变量 |
| `Table doesn't exist` | 表未创建 | 运行数据采集，自动创建表 |
| `Empty DataFrame` | 数据库中无数据 | 运行数据采集 |
| `Connection refused` | API/Web 服务未运行 | 运行 FIX_AND_START.py |
| `NaN` 或 `None` | 数据格式错误 | 检查数据类型，清理数据 |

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

3. **添加日志**
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   logger = logging.getLogger(__name__)
   logger.info(f"保存 {len(df)} 条数据")
   ```

4. **使用异常处理**
   ```python
   try:
       df = store.load_df("table_name")
   except Exception as e:
       logger.error(f"读取失败: {e}")
       df = pd.DataFrame()
   ```

5. **备份重要数据**
   ```bash
   mysqldump -h 127.0.0.1 -u root -proot aqquant > backup.sql
   ```



