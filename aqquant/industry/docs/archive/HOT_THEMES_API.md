# 热门题材 Top3 API 文档

## 概述

自动从概念/行业榜单检测热门题材，支持 TTL 缓存和手动刷新。

**热度计算公式：**
```
热度 = 涨幅(趋势) × 资金(净流入) × 涨停强度
```

## 核心函数

### 1. `get_hot_themes_top3(force_refresh=False, ttl=30.0)`

获取热门题材 Top3（当日）

**参数：**
- `force_refresh` (bool): 是否强制刷新，忽略缓存。默认 `False`
- `ttl` (float): 缓存有效期（秒）。默认 `30.0`

**返回值：**
```python
{
    "top3": pd.DataFrame,           # Top3题材数据
    "all_themes": pd.DataFrame,     # 全部题材数据（用于对比）
    "meta": {
        "source": str,              # 数据源："shenwan" 或 "eastmoney"
        "cache_hit": bool,          # 是否命中缓存
        "timestamp": float,         # 数据时间戳
        "errors": [str],            # 错误信息列表
    }
}
```

**DataFrame 列说明：**
| 列名 | 类型 | 说明 |
|------|------|------|
| 题材 | str | 行业/概念名称 |
| 热度 | float | 热度评分（0-100） |
| 涨幅 | float | 平均涨跌幅（%） |
| 净流入 | float | 主力净流入（亿元） |
| 涨停率 | float | 涨停率（%） |
| 成分数 | int | 成分股数量 |

**示例：**
```python
from aqquant.industry.shenwan import get_hot_themes_top3

# 获取热门题材 Top3
result = get_hot_themes_top3(force_refresh=False, ttl=30.0)

# 访问 Top3 数据
top3 = result["top3"]
print(top3)
#    题材     热度  涨幅  净流入  涨停率  成分数
# 0  AI芯片   75.32  3.45  12.50  15.00   45
# 1  新能源   68.90  2.80   8.30  10.00   52
# 2  光伏    65.20  2.15   6.80   8.00   38

# 访问诊断信息
meta = result["meta"]
print(f"数据源: {meta['source']}")
print(f"缓存命中: {meta['cache_hit']}")
print(f"错误: {meta['errors']}")
```

### 2. `clear_hot_themes_cache()`

清空热门题材缓存

**参数：** 无

**返回值：** None

**示例：**
```python
from aqquant.industry.shenwan import clear_hot_themes_cache

# 清空缓存
clear_hot_themes_cache()

# 下次调用 get_hot_themes_top3 时会重新获取数据
result = get_hot_themes_top3(force_refresh=False)
```

## 热度计算详解

热度评分由三个分量组成：

### 1. 涨幅趋势分量 (权重 30%)
```
trend_score = max(0, min(1, (avg_pct + 5) / 10))
```
- -5% → 0 分
- 0% → 0.5 分
- +5% → 1 分

### 2. 资金分量 (权重 40%)
```
inflow_normalized = max(0, min(1, (inflow_sum / 1e8) / 2))
```
- 0 亿元 → 0 分
- 1 亿元 → 0.5 分
- 2 亿元及以上 → 1 分

### 3. 涨停强度分量 (权重 30%)
```
limit_up_score = limit_up_rate
```
- 0% → 0 分
- 50% → 0.5 分
- 100% → 1 分

### 最终热度
```
heat_score = trend_score * 0.3 + inflow_normalized * 0.4 + limit_up_score * 0.3
cons_weight = min(1, cons_count / 20)  # 成分数加权
final_heat = heat_score * cons_weight * 100
```

## 缓存机制

### TTL 缓存
- 默认缓存有效期：30 秒
- 在有效期内重复调用返回缓存数据
- 缓存命中时 `meta["cache_hit"]` 为 `True`

### 强制刷新
```python
# 忽略缓存，强制获取最新数据
result = get_hot_themes_top3(force_refresh=True)
```

### 手动清空缓存
```python
# 清空缓存
clear_hot_themes_cache()

# 下次调用会重新获取数据
result = get_hot_themes_top3()
```

## 数据源

### 优先级
1. **申万指数** (`shenwan`)
   - 使用 `akshare.sw_index_spot()` 和 `akshare.sw_index_cons()`
   - 最稳定和准确

2. **东方财富** (`eastmoney`)
   - 使用 `em_list_industry_boards()` 和 `em_board_cons()`
   - 兜底方案

### 错误处理
- 如果申万接口失败，自动降级到东方财富
- 所有错误信息记录在 `meta["errors"]` 中
- 即使有错误，仍尽力返回可用数据

## 常见问题

### Q: 数据出不来怎么办？
A: 检查以下几点：
1. 检查 `meta["errors"]` 中的错误信息
2. 尝试强制刷新：`get_hot_themes_top3(force_refresh=True)`
3. 检查网络连接和代理设置
4. 查看是否被反爬虫拦截

### Q: 缓存多久更新一次？
A: 默认 30 秒。可通过 `ttl` 参数调整：
```python
# 缓存 60 秒
result = get_hot_themes_top3(ttl=60.0)

# 缓存 5 秒（更新频繁）
result = get_hot_themes_top3(ttl=5.0)
```

### Q: 如何实时获取最新数据？
A: 使用强制刷新：
```python
result = get_hot_themes_top3(force_refresh=True)
```

### Q: 热度评分如何解读？
A: 
- 75+ : 🔥 极热（强势上升，资金涌入，涨停频繁）
- 50-75: 🌡️ 热（上升趋势，资金流入，有涨停）
- 25-50: 😐 温（小幅上升或下跌，资金平衡）
- <25 : ❄️ 冷（下跌，资金流出）

## 与申万 Top10 的区别

| 特性 | 热门题材 Top3 | 申万行业 Top10 |
|------|---------------|----------------|
| 数据源 | 概念/行业 | 申万一级行业 |
| 排序方式 | 热度评分 | 净流入/热度 |
| 更新频率 | 实时（TTL 30秒） | 实时（TTL 30秒） |
| 评级 | 热度分值 | A/B/C/D 评级 |
| 成分数 | 变动 | 相对固定 |

## 集成示例

### Flask Web API
```python
from flask import Flask, jsonify
from aqquant.industry.shenwan import get_hot_themes_top3

app = Flask(__name__)

@app.route("/api/hot-themes/top3")
def hot_themes_top3():
    result = get_hot_themes_top3(force_refresh=False, ttl=30.0)
    
    return jsonify({
        "code": 0,
        "message": "success",
        "data": {
            "top3": result["top3"].to_dict(orient="records"),
            "meta": result["meta"],
        }
    })

@app.route("/api/hot-themes/refresh", methods=["POST"])
def hot_themes_refresh():
    result = get_hot_themes_top3(force_refresh=True)
    
    return jsonify({
        "code": 0,
        "message": "refreshed",
        "data": {
            "top3": result["top3"].to_dict(orient="records"),
        }
    })
```

### 定时任务
```python
import schedule
import time
from aqquant.industry.shenwan import get_hot_themes_top3

def fetch_hot_themes():
    result = get_hot_themes_top3(force_refresh=True)
    top3 = result["top3"]
    
    # 存储到数据库或缓存
    for idx, row in top3.iterrows():
        print(f"#{idx+1} {row['题材']}: {row['热度']:.2f}")

# 每 30 秒更新一次
schedule.every(30).seconds.do(fetch_hot_themes)

while True:
    schedule.run_pending()
    time.sleep(1)
```

## 性能指标

- 首次获取：~2-5 秒（取决于网络和数据源）
- 缓存命中：<100 毫秒
- 内存占用：~10-50 MB（取决于行业/概念数量）
- 支持并发：是（使用全局缓存）

## 更新日志

### v1.0.0 (2024-12-08)
- ✅ 实现热门题材 Top3 核心功能
- ✅ 支持 TTL 缓存和手动刷新
- ✅ 支持申万和东方财富双数据源
- ✅ 完整的热度评分算法
- ✅ 详细的诊断信息

