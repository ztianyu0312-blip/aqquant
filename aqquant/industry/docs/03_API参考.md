# 热门题材 Top3 集成指南

## 快速开始

### 1. 基础使用

```python
from aqquant.industry.shenwan import get_hot_themes_top3

# 获取热门题材 Top3
result = get_hot_themes_top3()

# 访问数据
top3 = result["top3"]
print(top3)
```

### 2. 强制刷新

```python
# 忽略缓存，获取最新数据
result = get_hot_themes_top3(force_refresh=True)
```

### 3. 自定义缓存时间

```python
# 缓存 60 秒
result = get_hot_themes_top3(ttl=60.0)

# 缓存 5 秒（更新频繁）
result = get_hot_themes_top3(ttl=5.0)
```

## 常见集成场景

### 场景 1: Web 仪表板

```python
from flask import Flask, jsonify, request
from aqquant.industry.shenwan import get_hot_themes_top3, clear_hot_themes_cache

app = Flask(__name__)

@app.route("/api/hot-themes/top3")
def api_hot_themes_top3():
    """获取热门题材 Top3"""
    try:
        result = get_hot_themes_top3(force_refresh=False, ttl=30.0)
        
        return jsonify({
            "code": 0,
            "message": "success",
            "data": {
                "top3": result["top3"].to_dict(orient="records"),
                "all_themes": result["all_themes"].to_dict(orient="records"),
                "meta": result["meta"],
            }
        })
    except Exception as e:
        return jsonify({
            "code": -1,
            "message": str(e),
        }), 500

@app.route("/api/hot-themes/refresh", methods=["POST"])
def api_hot_themes_refresh():
    """强制刷新热门题材"""
    try:
        result = get_hot_themes_top3(force_refresh=True)
        
        return jsonify({
            "code": 0,
            "message": "refreshed",
            "data": {
                "top3": result["top3"].to_dict(orient="records"),
            }
        })
    except Exception as e:
        return jsonify({
            "code": -1,
            "message": str(e),
        }), 500

@app.route("/api/hot-themes/clear-cache", methods=["POST"])
def api_clear_cache():
    """清空缓存"""
    try:
        clear_hot_themes_cache()
        return jsonify({
            "code": 0,
            "message": "cache cleared",
        })
    except Exception as e:
        return jsonify({
            "code": -1,
            "message": str(e),
        }), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
```

**前端调用：**
```javascript
// 获取 Top3
fetch('/api/hot-themes/top3')
  .then(r => r.json())
  .then(data => {
    console.log('Top3:', data.data.top3);
  });

// 强制刷新
fetch('/api/hot-themes/refresh', { method: 'POST' })
  .then(r => r.json())
  .then(data => {
    console.log('刷新完成:', data.data.top3);
  });

// 清空缓存
fetch('/api/hot-themes/clear-cache', { method: 'POST' })
  .then(r => r.json())
  .then(data => {
    console.log('缓存已清空');
  });
```

### 场景 2: 定时任务

```python
import schedule
import time
from datetime import datetime
from aqquant.industry.shenwan import get_hot_themes_top3

# 存储最新的 Top3
latest_top3 = None

def fetch_hot_themes():
    """定时获取热门题材"""
    global latest_top3
    
    try:
        result = get_hot_themes_top3(force_refresh=True)
        latest_top3 = result["top3"]
        
        print(f"[{datetime.now()}] 更新热门题材 Top3:")
        for idx, row in latest_top3.iterrows():
            print(f"  #{idx+1} {row['题材']}: 热度 {row['热度']:.2f}")
    except Exception as e:
        print(f"[{datetime.now()}] 获取失败: {e}")

# 每 30 秒更新一次
schedule.every(30).seconds.do(fetch_hot_themes)

# 每天 9:30 开盘时更新
schedule.every().day.at("09:30").do(fetch_hot_themes)

# 运行调度器
while True:
    schedule.run_pending()
    time.sleep(1)
```

### 场景 3: 数据库存储

```python
import sqlite3
from datetime import datetime
from aqquant.industry.shenwan import get_hot_themes_top3

# 初始化数据库
def init_db():
    conn = sqlite3.connect("hot_themes.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hot_themes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rank INTEGER,
            theme_name TEXT,
            heat REAL,
            avg_pct REAL,
            inflow REAL,
            limit_up_rate REAL,
            cons_count INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

# 保存数据
def save_hot_themes():
    result = get_hot_themes_top3(force_refresh=True)
    top3 = result["top3"]
    
    conn = sqlite3.connect("hot_themes.db")
    cursor = conn.cursor()
    
    for idx, row in top3.iterrows():
        cursor.execute("""
            INSERT INTO hot_themes (rank, theme_name, heat, avg_pct, inflow, limit_up_rate, cons_count)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            idx + 1,
            row["题材"],
            row["热度"],
            row["涨幅"],
            row["净流入"],
            row["涨停率"],
            row["成分数"],
        ))
    
    conn.commit()
    conn.close()

# 查询历史数据
def query_history(days=7):
    conn = sqlite3.connect("hot_themes.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM hot_themes
        WHERE timestamp >= datetime('now', '-' || ? || ' days')
        ORDER BY timestamp DESC, rank ASC
    """, (days,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return rows

# 使用示例
if __name__ == "__main__":
    init_db()
    save_hot_themes()
    
    history = query_history(days=7)
    for row in history[:10]:
        print(row)
```

### 场景 4: 实时告警

```python
from aqquant.industry.shenwan import get_hot_themes_top3
from datetime import datetime

# 存储上一次的 Top3
previous_top3 = None

def check_hot_themes_changes():
    """检测热门题材变化并告警"""
    global previous_top3
    
    result = get_hot_themes_top3(force_refresh=True)
    current_top3 = result["top3"]
    
    if previous_top3 is None:
        previous_top3 = current_top3
        return
    
    # 获取当前和上一次的题材集合
    current_themes = set(current_top3["题材"].tolist())
    previous_themes = set(previous_top3["题材"].tolist())
    
    # 新进入 Top3
    new_themes = current_themes - previous_themes
    if new_themes:
        for theme in new_themes:
            row = current_top3[current_top3["题材"] == theme].iloc[0]
            print(f"🚀 新进入 Top3: {theme} (热度: {row['热度']:.2f})")
            # 发送告警通知（邮件、钉钉、企业微信等）
    
    # 跌出 Top3
    out_themes = previous_themes - current_themes
    if out_themes:
        for theme in out_themes:
            print(f"📉 跌出 Top3: {theme}")
    
    # 排名变化
    for theme in current_themes & previous_themes:
        current_rank = current_top3[current_top3["题材"] == theme].index[0] + 1
        previous_rank = previous_top3[previous_top3["题材"] == theme].index[0] + 1
        
        if current_rank != previous_rank:
            direction = "↑" if current_rank < previous_rank else "↓"
            print(f"{direction} {theme}: #{previous_rank} → #{current_rank}")
    
    previous_top3 = current_top3

# 定时检测
import schedule
schedule.every(30).seconds.do(check_hot_themes_changes)

while True:
    schedule.run_pending()
    import time
    time.sleep(1)
```

### 场景 5: 与申万 Top10 对比

```python
from aqquant.industry.shenwan import get_hot_themes_top3, analyze_shenwan_top10
import pandas as pd

def compare_hot_themes_with_shenwan():
    """对比热门题材 Top3 与申万行业 Top10"""
    
    # 获取热门题材 Top3
    hot_result = get_hot_themes_top3()
    hot_top3 = hot_result["top3"]
    
    # 获取申万行业 Top10
    sw_result = analyze_shenwan_top10(method="heat")
    sw_top10 = sw_result["industries"]
    
    print("=" * 80)
    print("热门题材 Top3 vs 申万行业 Top10")
    print("=" * 80)
    
    print("\n🔥 热门题材 Top3:")
    print(hot_top3[["题材", "热度", "涨幅", "净流入"]].to_string(index=False))
    
    print("\n📊 申万行业 Top10:")
    print(sw_top10[["行业", "热度评分", "平均涨跌幅", "净流入"]].head(10).to_string(index=False))
    
    # 找出重叠的题材
    hot_themes = set(hot_top3["题材"].tolist())
    sw_industries = set(sw_top10["行业"].tolist())
    
    overlap = hot_themes & sw_industries
    if overlap:
        print(f"\n✅ 重叠题材 ({len(overlap)}):")
        for theme in overlap:
            print(f"  - {theme}")
    
    # 热门题材中独有的
    unique_hot = hot_themes - sw_industries
    if unique_hot:
        print(f"\n🆕 热门题材独有 ({len(unique_hot)}):")
        for theme in unique_hot:
            print(f"  - {theme}")
    
    # 申万中独有的
    unique_sw = sw_industries - hot_themes
    if unique_sw:
        print(f"\n📈 申万独有 ({len(unique_sw)}):")
        for industry in list(unique_sw)[:5]:
            print(f"  - {industry}")

if __name__ == "__main__":
    compare_hot_themes_with_shenwan()
```

## 错误处理

### 常见错误及解决方案

```python
from aqquant.industry.shenwan import get_hot_themes_top3

def safe_get_hot_themes():
    """安全获取热门题材，带错误处理"""
    try:
        result = get_hot_themes_top3(force_refresh=False, ttl=30.0)
        
        # 检查是否有错误
        if result["meta"]["errors"]:
            print(f"⚠️  警告: {result['meta']['errors']}")
        
        # 检查数据是否为空
        if result["top3"].empty:
            print("❌ 未获取到数据")
            # 尝试强制刷新
            result = get_hot_themes_top3(force_refresh=True)
        
        return result
    
    except Exception as e:
        print(f"❌ 获取失败: {e}")
        return None

# 使用示例
result = safe_get_hot_themes()
if result:
    print(result["top3"])
```

## 性能优化

### 1. 缓存策略

```python
# 根据使用场景调整 TTL
# 高频更新（实时交易）
result = get_hot_themes_top3(ttl=5.0)

# 中等更新（仪表板）
result = get_hot_themes_top3(ttl=30.0)

# 低频更新（日报）
result = get_hot_themes_top3(ttl=300.0)
```

### 2. 批量操作

```python
# 避免频繁调用，使用缓存数据
result = get_hot_themes_top3()
top3 = result["top3"]
all_themes = result["all_themes"]

# 在内存中进行多次操作
for idx, row in top3.iterrows():
    process_theme(row)
```

### 3. 异步处理

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=2)

async def fetch_hot_themes_async():
    """异步获取热门题材"""
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        executor,
        get_hot_themes_top3,
        True,  # force_refresh
        30.0,  # ttl
    )
    return result

# 使用示例
async def main():
    result = await fetch_hot_themes_async()
    print(result["top3"])

asyncio.run(main())
```

## 监控和日志

```python
import logging
from aqquant.industry.shenwan import get_hot_themes_top3

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_hot_themes_with_logging():
    """带日志的热门题材获取"""
    logger.info("开始获取热门题材...")
    
    try:
        result = get_hot_themes_top3(force_refresh=False, ttl=30.0)
        
        meta = result["meta"]
        logger.info(f"数据源: {meta['source']}")
        logger.info(f"缓存命中: {meta['cache_hit']}")
        
        if meta["errors"]:
            for err in meta["errors"]:
                logger.warning(f"错误: {err}")
        
        top3 = result["top3"]
        logger.info(f"获取 {len(top3)} 条数据")
        
        for idx, row in top3.iterrows():
            logger.info(f"#{idx+1} {row['题材']}: 热度 {row['热度']:.2f}")
        
        return result
    
    except Exception as e:
        logger.error(f"获取失败: {e}", exc_info=True)
        return None
```

## 测试

```python
# 运行单元测试
python -m pytest aqquant/industry/test_hot_themes.py -v

# 运行特定测试
python -m pytest aqquant/industry/test_hot_themes.py::TestCalculateThemeHeat -v

# 生成覆盖率报告
python -m pytest aqquant/industry/test_hot_themes.py --cov=aqquant.industry.shenwan
```

## 常见问题

### Q: 如何处理网络超时？
A: 增加重试机制：
```python
import time

def get_hot_themes_with_retry(max_retries=3):
    for attempt in range(max_retries):
        try:
            return get_hot_themes_top3(force_refresh=True)
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"重试 {attempt+1}/{max_retries}...")
                time.sleep(2 ** attempt)  # 指数退避
            else:
                raise
```

### Q: 如何在多进程环境中使用？
A: 缓存是全局的，需要注意线程安全：
```python
from threading import Lock

cache_lock = Lock()

def get_hot_themes_thread_safe():
    with cache_lock:
        return get_hot_themes_top3()
```

### Q: 如何导出数据到 CSV？
A: 使用 pandas 的 to_csv 方法：
```python
result = get_hot_themes_top3()
result["top3"].to_csv("hot_themes_top3.csv", index=False, encoding="utf-8-sig")
result["all_themes"].to_csv("hot_themes_all.csv", index=False, encoding="utf-8-sig")
```

## 更新和维护

- 定期检查 `meta["errors"]` 中的错误信息
- 监控缓存命中率，调整 TTL 参数
- 定期清空缓存以获取最新数据
- 关注数据源的 API 变化

