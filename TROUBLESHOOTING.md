# AQQuant 数据导入问题诊断与解决方案

## 问题描述

你看到 `announcements_cninfo` 表里有数据，但其他表（`market_top300`、`shenwan_top10` 等）没有数据。

## 根本原因分析

### 为什么 `announcements_cninfo` 有数据？

✅ **官方公告数据源稳定可靠**
- 数据源：CNInfo 官方 API（`https://www.cninfo.com.cn/new/hisAnnouncement/query`）
- 特点：
  - 直接调用，无需代理
  - API 返回格式固定
  - 数据源稳定，不易失败
  - 异常处理完善

### 为什么其他表没有数据？

❌ **市场和行业数据源依赖外部库和网络**

| 表名 | 数据源 | 问题 |
|------|--------|------|
| `market_top300` | akshare 库 + 东方财富 API | 网络限制、代理问题、库版本问题 |
| `shenwan_top10` | akshare 库 + 申万接口 | 网络限制、接口超时、数据为空 |
| `shenwan_leaders` | 同上 | 同上 |
| `shenwan_details` | 同上 | 同上 |

## 数据流程对比

### ✅ 成功的流程（announcements_cninfo）

```python
def sync_cninfo_announcements():
    # 1. 直接调用官方 API
    obj = _http_post_json(url, payload)  # 稳定
    ann = obj.get("announcements") or []
    
    # 2. 构建 DataFrame
    df = pd.DataFrame(rows)
    
    # 3. 保存到数据库
    store.save_df("announcements_cninfo", df, mode="replace")
    return len(df)  # 返回保存行数
```

### ❌ 失败的流程（market_top300、shenwan_top10）

```python
def collect_once():
    try:
        analyze_market_top300(force_refresh=True, ttl=0)
        # 如果这里失败，异常被捕获
    except Exception as e:
        print(f"error: {e}")  # 只打印日志，不保存任何数据
        # ❌ 表保持空状态
```

## 诊断步骤

### 第一步：运行诊断工具

```bash
python -m aqquant.etl.diagnose
```

这会输出：
- ✅ 数据库连接状态
- ✅ 所有表的存在情况和行数
- ✅ 数据质量检查
- ✅ 问题诊断和建议

### 第二步：查看具体错误

如果诊断显示表无数据，运行以下命令查看详细错误：

```bash
python -m aqquant.etl.collector --once
```

观察输出日志，会显示：
- `[ETL] market_top300 saved: XXX stocks` - 成功
- `[ETL] market_top300 failed to save: XXX` - 失败原因

## 常见问题与解决方案

### 问题 1：数据库连接失败

**症状：** 诊断工具显示 "❌ 连接失败"

**解决方案：**

1. 检查 MySQL 是否运行
   ```bash
   mysql -h 127.0.0.1 -u root -p
   ```

2. 检查环境变量配置
   ```bash
   # 支持以下环境变量（优先级从高到低）
   export MYSQL_HOST=127.0.0.1
   export MYSQL_PORT=3306
   export MYSQL_USER=root
   export MYSQL_PASSWORD=root
   export MYSQL_DB=aqquant
   
   # 或使用 AQ_ 前缀
   export AQ_MYSQL_HOST=127.0.0.1
   ```

3. 检查 PyMySQL 是否安装
   ```bash
   pip install pymysql
   ```

### 问题 2：market_top300 表无数据

**症状：** 表存在但行数为 0

**解决方案：**

1. **检查网络连接**
   ```bash
   # 测试是否能访问东方财富
   curl -I https://push2.eastmoney.com/
   ```

2. **检查 akshare 库**
   ```bash
   python -c "import akshare as ak; print(ak.__version__)"
   ```
   
   如果失败，重新安装：
   ```bash
   pip install --upgrade akshare
   ```

3. **手动测试数据获取**
   ```python
   from aqquant.market.heat300 import analyze_market_top300
   result = analyze_market_top300(force_refresh=True, ttl=0)
   
   # 查看 meta 信息
   print(result.get('meta'))
   
   # 查看是否有数据
   print(f"Top300 count: {len(result['top300'])}")
   print(f"DB save: {result['meta'].get('db_save')}")
   print(f"DB error: {result['meta'].get('db_save_error')}")
   ```

### 问题 3：shenwan_top10 表无数据

**症状：** 表存在但行数为 0

**解决方案：**

1. **检查申万接口**
   ```python
   from aqquant.industry.shenwan import analyze_shenwan_top10
   result = analyze_shenwan_top10(force_refresh=True, ttl=0)
   
   # 查看诊断信息
   meta = result.get('meta', {})
   print(f"Source: {meta.get('source')}")
   print(f"Industry count: {meta.get('industry_count')}")
   print(f"Errors: {meta.get('errors')}")
   print(f"DB save: {meta.get('db_save')}")
   ```

2. **检查是否有数据返回**
   ```python
   # 如果 industry_count 为 0，说明没有获取到行业数据
   # 可能原因：
   # - akshare 库版本问题
   # - 网络连接问题
   # - API 接口变更
   ```

3. **使用兜底方案**
   - 代码已支持自动兜底（申万 → 东方财富）
   - 如果申万接口失败，会自动尝试东方财富接口

### 问题 4：数据导入后又消失

**症状：** 第一次导入有数据，第二次运行就没有了

**可能原因：**
- 使用了 `mode="replace"` 导致数据被覆盖
- 新的数据获取失败，覆盖了旧数据

**解决方案：**
- 检查数据源是否稳定
- 可以修改为 `mode="append"` 保留历史数据（需要修改代码）

## 改进措施

我已经为你的代码添加了以下改进：

### 1. 增强的错误追踪

**文件：** `aqquant/market/heat300.py`

```python
result = {
    'top300': top300[show_cols].reset_index(drop=True),
    'industry_summary': industry_summary,
    'meta': {
        'timestamp': time.time(),
        'source': 'akshare',
        'top300_count': len(top300),
        'industry_count': len(industry_summary),
        'db_save': None,           # ✅ 保存是否成功
        'db_save_error': None,     # ✅ 保存失败原因
    }
}
```

### 2. 增强的日志输出

**文件：** `aqquant/etl/collector.py`

```python
# 现在会输出详细的保存状态
[ETL] market_top300 saved: 300 stocks, 10 industries
[ETL] shenwan_top10 saved: 10 industries, 500 stocks
[ETL] market_top300 failed to save: connection refused
```

### 3. 诊断工具

**文件：** `aqquant/etl/diagnose.py`

```bash
python -m aqquant.etl.diagnose
```

输出示例：
```
【1】数据库连接状态
✅ 已连接
   Host: 127.0.0.1:3306
   User: root
   Database: aqquant

【2】数据库表状态
market_top300                 ✅ 存在      (  300 行)
shenwan_top10                 ❌ 不存在    (    0 行)
announcements_cninfo          ✅ 存在      (  100 行)

【3】数据质量检查
market_top300                 ✅ 有数据        (  300 行)
shenwan_top10                 ❌ 无数据        (    0 行)
announcements_cninfo          ✅ 有数据        (  100 行)

【4】问题诊断与建议
1. [object Object]shenwan_top10 表无数据
   [object Object] 检查网络连接和 akshare 库是否正常。运行 collector --once
```

## 快速修复步骤

### 方案 A：完整重新导入

```bash
# 1. 运行诊断
python -m aqquant.etl.diagnose

# 2. 一次性导入所有数据
python -m aqquant.etl.collector --once

# 3. 验证结果
python -m aqquant.etl.diagnose
```

### 方案 B：持续导入

```bash
# 每 5 分钟导入一次数据
python -m aqquant.etl.collector --interval 300
```

### 方案 C：调试模式

```python
# 在 Python 中手动测试
from aqquant.market.heat300 import analyze_market_top300
from aqquant.industry.shenwan import analyze_shenwan_top10

# 测试市场数据
result1 = analyze_market_top300(force_refresh=True, ttl=0)
print("Market meta:", result1.get('meta'))

# 测试申万数据
result2 = analyze_shenwan_top10(force_refresh=True, ttl=0)
print("Shenwan meta:", result2.get('meta'))
```

## 总结

| 数据源 | 稳定性 | 解决方案 |
|--------|--------|---------|
| announcements_cninfo | ✅ 高 | 官方 API，无需特殊处理 |
| market_top300 | 🟡 中 | 检查网络和 akshare，使用诊断工具 |
| shenwan_top10 | 🟡 中 | 检查网络和申万接口，有兜底方案 |

**建议：**
1. 定期运行 `diagnose` 工具检查数据状态
2. 使用 `--interval` 参数定期导入数据
3. 监控日志输出，及时发现问题
4. 如果数据源不稳定，可以考虑增加重试机制或使用缓存

