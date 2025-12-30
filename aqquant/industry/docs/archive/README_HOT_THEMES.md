# 🔥 热门题材 Top3（当日）

## 功能概述

自动从概念/行业榜单检测热门题材，基于**涨幅 × 资金 × 涨停强度**的热度算法，支持 TTL 缓存和手动刷新。

### 核心特性

✅ **智能热度计算**
- 涨幅趋势（权重 30%）
- 主力资金（权重 40%）
- 涨停强度（权重 30%）

✅ **双数据源支持**
- 优先申万指数（最稳定）
- 兜底东方财富（自动降级）

✅ **灵活缓存机制**
- TTL 缓存（默认 30 秒）
- 手动刷新（force_refresh）
- 缓存清空（clear_cache）

✅ **完整诊断信息**
- 数据源标识
- 缓存命中状态
- 错误日志
- 时间戳

## 快速开始

### 基础使用

```python
from aqquant.industry.shenwan import get_hot_themes_top3

# 获取热门题材 Top3
result = get_hot_themes_top3()

# 访问数据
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
```

### 强制刷新

```python
# 忽略缓存，获取最新数据
result = get_hot_themes_top3(force_refresh=True)
```

### 自定义缓存

```python
# 缓存 60 秒
result = get_hot_themes_top3(ttl=60.0)

# 缓存 5 秒（更新频繁）
result = get_hot_themes_top3(ttl=5.0)
```

### 清空缓存

```python
from aqquant.industry.shenwan import clear_hot_themes_cache

clear_hot_themes_cache()
```

## API 文档

### `get_hot_themes_top3(force_refresh=False, ttl=30.0)`

获取热门题材 Top3

**参数：**
- `force_refresh` (bool): 是否强制刷新。默认 `False`
- `ttl` (float): 缓存有效期（秒）。默认 `30.0`

**返回值：**
```python
{
    "top3": pd.DataFrame,           # Top3 题材数据
    "all_themes": pd.DataFrame,     # 全部题材数据
    "meta": {
        "source": str,              # "shenwan" 或 "eastmoney"
        "cache_hit": bool,          # 是否命中缓存
        "timestamp": float,         # 数据时间戳
        "errors": [str],            # 错误信息列表
    }
}
```

**返回的 DataFrame 列：**
| 列名 | 类型 | 说明 |
|------|------|------|
| 题材 | str | 行业/概念名称 |
| 热度 | float | 热度评分（0-100） |
| 涨幅 | float | 平均涨跌幅（%） |
| 净流入 | float | 主力净流入（亿元） |
| 涨停率 | float | 涨停率（%） |
| 成分数 | int | 成分股数量 |

### `clear_hot_themes_cache()`

清空热门题材缓存

**参数：** 无

**返回值：** None

## 热度评分解读

| 热度范围 | 等级 | 含义 |
|---------|------|------|
| 75-100 | 🔥 极热 | 强势上升，资金涌入，涨停频繁 |
| 50-75 | 🌡️ 热 | 上升趋势，资金流入，有涨停 |
| 25-50 | 😐 温 | 小幅上升或下跌，资金平衡 |
| 0-25 | ❄️ 冷 | 下跌，资金流出 |

## 热度计算公式

```
热度 = (涨幅趋势 × 0.3 + 资金分量 × 0.4 + 涨停强度 × 0.3) × 成分数加权 × 100

其中：
- 涨幅趋势 = max(0, min(1, (avg_pct + 5) / 10))
  -5% → 0, 0% → 0.5, +5% → 1

- 资金分量 = max(0, min(1, (inflow_sum / 1e8) / 2))
  0亿 → 0, 1亿 → 0.5, 2亿+ → 1

- 涨停强度 = limit_up_rate (0-1)
  0% → 0, 50% → 0.5, 100% → 1

- 成分数加权 = min(1, cons_count / 20)
  1个 → 0.05, 20个+ → 1
```

## 缓存机制

### TTL 缓存
- 在有效期内重复调用返回缓存数据
- 缓存命中时 `meta["cache_hit"]` 为 `True`
- 默认有效期 30 秒

### 强制刷新
```python
result = get_hot_themes_top3(force_refresh=True)
```

### 手动清空
```python
clear_hot_themes_cache()
```

## 数据源

### 优先级
1. **申万指数** (`shenwan`)
   - 使用 `akshare.sw_index_spot()` 和 `akshare.sw_index_cons()`
   - 最稳定和准确

2. **东方财富** (`eastmoney`)
   - 使用 `em_list_industry_boards()` 和 `em_board_cons()`
   - 自动降级方案

### 自动降级
- 如果申万接口失败，自动使用东方财富
- 所有错误信息记录在 `meta["errors"]`
- 即使有错误，仍尽力返回可用数据

## 使用示例

### Web API

```python
from flask import Flask, jsonify
from aqquant.industry.shenwan import get_hot_themes_top3

app = Flask(__name__)

@app.route("/api/hot-themes/top3")
def api_hot_themes_top3():
    result = get_hot_themes_top3()
    return jsonify({
        "code": 0,
        "data": {
            "top3": result["top3"].to_dict(orient="records"),
            "meta": result["meta"],
        }
    })

if __name__ == "__main__":
    app.run()
```

### 定时任务

```python
import schedule
from aqquant.industry.shenwan import get_hot_themes_top3

def fetch_hot_themes():
    result = get_hot_themes_top3(force_refresh=True)
    for idx, row in result["top3"].iterrows():
        print(f"#{idx+1} {row['题材']}: {row['热度']:.2f}")

# 每 30 秒更新一次
schedule.every(30).seconds.do(fetch_hot_themes)

while True:
    schedule.run_pending()
```

### 数据库存储

```python
import sqlite3
from aqquant.industry.shenwan import get_hot_themes_top3

result = get_hot_themes_top3(force_refresh=True)

conn = sqlite3.connect("hot_themes.db")
cursor = conn.cursor()

for idx, row in result["top3"].iterrows():
    cursor.execute("""
        INSERT INTO hot_themes (rank, theme_name, heat, avg_pct, inflow)
        VALUES (?, ?, ?, ?, ?)
    """, (idx + 1, row["题材"], row["热度"], row["涨幅"], row["净流入"]))

conn.commit()
conn.close()
```

## 常见问题

### Q: 数据出不来怎么办？
A: 检查以下几点：
1. 查看 `meta["errors"]` 中的错误信息
2. 尝试强制刷新：`get_hot_themes_top3(force_refresh=True)`
3. 检查网络连接和代理设置
4. 可能被反爬虫拦截，稍后重试

### Q: 缓存多久更新一次？
A: 默认 30 秒。可通过 `ttl` 参数调整：
```python
result = get_hot_themes_top3(ttl=60.0)  # 60 秒
```

### Q: 如何实时获取最新数据？
A: 使用强制刷新：
```python
result = get_hot_themes_top3(force_refresh=True)
```

### Q: 与申万 Top10 有什么区别？
A:
| 特性 | 热门题材 Top3 | 申万行业 Top10 |
|------|---------------|----------------|
| 数据源 | 概念/行业 | 申万一级行业 |
| 排序方式 | 热度评分 | 净流入/热度 |
| 更新频率 | 实时 | 实时 |
| 评级 | 热度分值 | A/B/C/D 评级 |
| 成分数 | 变动 | 相对固定 |

## 文件结构

```
aqquant/industry/
├── shenwan.py                    # 核心实现
├── hot_themes_example.py         # 使用示例
├── test_hot_themes.py            # 单元测试
├── HOT_THEMES_API.md             # API 详细文档
├── INTEGRATION_GUIDE.md          # 集成指南
└── README_HOT_THEMES.md          # 本文件
```

## 相关文档

- [API 详细文档](./HOT_THEMES_API.md) - 完整 API 参考
- [集成指南](./INTEGRATION_GUIDE.md) - 集成示例和最佳实践
- [使用示例](./hot_themes_example.py) - 代码示例
- [单元测试](./test_hot_themes.py) - 测试用例

## 性能指标

- 首次获取：~2-5 秒（取决于网络）
- 缓存命中：<100 毫秒
- 内存占用：~10-50 MB
- 支持并发：是（全局缓存）

## 更新日志

### v1.0.0 (2024-12-08)
- ✅ 实现热门题材 Top3 核心功能
- ✅ 支持 TTL 缓存和手动刷新
- ✅ 支持申万和东方财富双数据源
- ✅ 完整的热度评分算法
- ✅ 详细的诊断信息
- ✅ 完整的 API 文档和集成指南

## 许可证

MIT

## 支持

如有问题或建议，请提交 Issue 或 PR。

