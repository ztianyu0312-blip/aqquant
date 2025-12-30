# 涨停/炸板/龙虎榜 API 文档

## 概述

本模块提供了完整的涨停板、炸板风险和龙虎榜数据分析功能，支持：

- ✅ **涨停板深度分析** - 涨停原因分类、强度评估、类型判断
- ✅ **炸板风险检测** - 风险评分、因素分析、预测建议
- ✅ **龙虎榜数据分析** - 席位分类、买卖方向、成交额排名
- ✅ **综合分析** - 三合一分析 + 自动投资建议

---

## 1. 涨停板深度分析

### 函数：`analyze_limit_up_details()`

分析所有涨停股的涨停原因、强度和类型。

#### 签名

```python
def analyze_limit_up_details(
    industry_name: str = None,
    stock_codes: List[str] = None,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
```

#### 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `industry_name` | str | 行业名称，为空则分析全市场 | None |
| `stock_codes` | List[str] | 股票代码列表，为空则不限制 | None |
| `force_refresh` | bool | 是否强制刷新数据 | False |
| `ttl` | float | 缓存有效期（秒） | 30.0 |

#### 返回值

```python
{
    "limit_up_stocks": pd.DataFrame,  # 涨停股详情
    "summary": {
        "total_count": int,           # 涨停股总数
        "avg_strength": float,        # 平均涨停强度（0-100）
        "strongest_reason": str,      # 主要涨停原因
        "reason_distribution": dict,  # 涨停原因分布 {reason: count}
    },
    "meta": {
        "timestamp": float,           # 时间戳
        "errors": [str],              # 错误信息列表
    }
}
```

#### 返回的 DataFrame 列

| 列名 | 说明 | 类型 |
|------|------|------|
| `代码` | 股票代码 | str |
| `名称` | 股票名称 | str |
| `涨跌幅` | 涨跌幅(%) | float |
| `净流入` | 主力净流入(亿元) | float |
| `换手率` | 换手率(%) | float |
| `涨停原因` | 涨停原因分类 | str |
| `原因置信度` | 原因分类的置信度(0-1) | float |
| `涨停强度` | 涨停强度等级 | str |
| `强度评分` | 涨停强度评分(0-100) | float |
| `涨停类型` | 涨停类型 | str |
| `详情` | 详细描述 | str |

#### 涨停原因分类

- **题材驱动** - 受热门题材/概念驱动
- **资金驱动** - 主力资金净流入驱动
- **技术面** - 高换手率、技术面追捧
- **综合** - 综合因素驱动

#### 涨停强度等级

- **极强** - 开盘即涨停，封单牢固
- **强** - 涨停板相对稳定
- **中等** - 涨停板有一定波动
- **弱** - 涨停板封单松动

#### 涨停类型

- **开盘即涨停** - 开盘价接近涨停价
- **盘中涨停** - 盘中涨停
- **尾盘涨停** - 尾盘涨停（炸板风险较高）

#### 使用示例

```python
from aqquant.industry.shenwan import analyze_limit_up_details

# 分析全市场涨停股
result = analyze_limit_up_details()

# 查看涨停股
print(result["limit_up_stocks"])

# 查看统计
print(f"涨停股数：{result['summary']['total_count']}")
print(f"主要原因：{result['summary']['strongest_reason']}")

# 按原因分类
for reason, count in result['summary']['reason_distribution'].items():
    print(f"{reason}：{count}只")
```

---

## 2. 炸板风险检测

### 函数：`detect_board_break()`

检测涨停股的炸板风险。

#### 签名

```python
def detect_board_break(
    stock_codes: List[str] = None,
    industry_name: str = None,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
```

#### 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `stock_codes` | List[str] | 股票代码列表 | None |
| `industry_name` | str | 行业名称 | None |
| `force_refresh` | bool | 是否强制刷新 | False |
| `ttl` | float | 缓存有效期（秒） | 30.0 |

#### 返回值

```python
{
    "at_risk": pd.DataFrame,      # 高风险炸板股
    "safe": pd.DataFrame,         # 安全涨停股
    "summary": {
        "high_risk_count": int,   # 高风险股数
        "safe_count": int,        # 安全股数
        "avg_risk_score": float,  # 平均风险评分
    },
    "meta": {
        "timestamp": float,
        "errors": [str],
    }
}
```

#### 返回的 DataFrame 列

| 列名 | 说明 | 类型 |
|------|------|------|
| `代码` | 股票代码 | str |
| `名称` | 股票名称 | str |
| `涨跌幅` | 涨跌幅(%) | float |
| `当前价` | 当前价格 | float |
| `净流入` | 主力净流入(亿元) | float |
| `成交量` | 成交量(亿元) | float |
| `风险等级` | 风险等级 | str |
| `风险评分` | 风险评分(0-100) | float |
| `风险因素` | 风险因素描述 | str |
| `预测` | 投资建议 | str |

#### 风险等级

| 等级 | 评分 | 说明 |
|------|------|------|
| 极高 | 80-100 | ⚠️ 警惕炸板风险，建议谨慎追高 |
| 高 | 60-79 | ⚠️ 存在较大炸板风险 |
| 中 | 40-59 | ⚡ 存在一定炸板风险，需要关注 |
| 低 | 20-39 | ✅ 炸板风险较低 |
| 极低 | 0-19 | ✅ 炸板风险极低，相对安全 |

#### 风险因素

- **价格位置风险** - 价格距离涨停线的距离
- **成交量风险** - 成交量是否异常放大
- **资金风险** - 主力是否持续净流入或净流出

#### 使用示例

```python
from aqquant.industry.shenwan import detect_board_break

# 检测全市场炸板风险
result = detect_board_break()

# 查看高风险股
print("高风险炸板股：")
print(result["at_risk"][["代码", "名称", "风险等级", "预测"]])

# 查看安全股
print("\n安全涨停股：")
print(result["safe"][["代码", "名称", "风险等级"]])

# 统计
print(f"\n高风险股数：{result['summary']['high_risk_count']}")
print(f"安全股数：{result['summary']['safe_count']}")
```

---

## 3. 龙虎榜数据分析

### 函数：`analyze_longhu_board()`

分析龙虎榜数据。

#### 签名

```python
def analyze_longhu_board(
    date: str = None,
    top_n: int = 20,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
```

#### 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `date` | str | 日期 (YYYY-MM-DD)，为空则为今日 | None |
| `top_n` | int | 返回前N条记录 | 20 |
| `force_refresh` | bool | 是否强制刷新 | False |
| `ttl` | float | 缓存有效期（秒） | 30.0 |

#### 返回值

```python
{
    "longhu_board": pd.DataFrame,     # 龙虎榜详情
    "seat_analysis": pd.DataFrame,    # 席位分析
    "direction_analysis": {
        "buy_dominant": [str],        # 买入主导的股票
        "sell_dominant": [str],       # 卖出主导的股票
        "balanced": [str],            # 买卖平衡的股票
    },
    "summary": {
        "total_stocks": int,          # 龙虎榜股票数
        "avg_turnover": float,        # 平均换手率
        "buy_dominant_count": int,    # 买入主导股数
        "sell_dominant_count": int,   # 卖出主导股数
        "balanced_count": int,        # 平衡股数
    },
    "meta": {
        "timestamp": float,
        "date": str,
        "source": str,                # "sina" 或 "eastmoney"
        "errors": [str],
    }
}
```

#### 席位类型

- **机构** - 基金、保险、社保、养老、信托、资管
- **游资** - 营业部、证券、交易
- **自营** - 自营席位
- **其他** - 其他类型

#### 买卖方向

- **买入主导** - 买入金额 > 总成交额的60%（机构看好）
- **卖出主导** - 卖出金额 > 总成交额的60%（需要警惕）
- **平衡** - 买卖金额接近（市场分歧）

#### 使用示例

```python
from aqquant.industry.shenwan import analyze_longhu_board

# 分析龙虎榜
result = analyze_longhu_board(date=None, top_n=20)

# 查看买入主导的股票
print("买入主导的股票（机构看好）：")
for stock in result["direction_analysis"]["buy_dominant"]:
    print(f"  • {stock}")

# 查看卖出主导的股票
print("\n卖出主导的股票（需要警惕）：")
for stock in result["direction_analysis"]["sell_dominant"]:
    print(f"  • {stock}")

# 席位分析
print("\n席位类型分布：")
print(result["seat_analysis"]["席位类型"].value_counts())
```

---

## 4. 综合分析

### 函数：`analyze_limit_up_comprehensive()`

一次性进行涨停 + 炸板 + 龙虎榜的综合分析。

#### 签名

```python
def analyze_limit_up_comprehensive(
    industry_name: str = None,
    stock_codes: List[str] = None,
    include_longhu: bool = True,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
```

#### 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `industry_name` | str | 行业名称 | None |
| `stock_codes` | List[str] | 股票代码列表 | None |
| `include_longhu` | bool | 是否包含龙虎榜分析 | True |
| `force_refresh` | bool | 是否强制刷新 | False |
| `ttl` | float | 缓存有效期（秒） | 30.0 |

#### 返回值

```python
{
    "limit_up": {
        "stocks": pd.DataFrame,       # 涨停股详情
        "summary": dict,              # 涨停统计
    },
    "board_break_risk": {
        "at_risk": pd.DataFrame,      # 高风险股
        "safe": pd.DataFrame,         # 安全股
        "summary": dict,              # 风险统计
    },
    "longhu_board": {
        "stocks": pd.DataFrame,       # 龙虎榜详情
        "seat_analysis": pd.DataFrame,# 席位分析
        "direction_analysis": dict,   # 买卖方向
        "summary": dict,              # 龙虎榜统计
    },
    "recommendations": [str],         # 投资建议列表
    "meta": {
        "timestamp": float,
        "errors": [str],
    }
}
```

#### 使用示例

```python
from aqquant.industry.shenwan import analyze_limit_up_comprehensive

# 综合分析
result = analyze_limit_up_comprehensive(
    industry_name=None,
    stock_codes=None,
    include_longhu=True,
)

# 查看投资建议
print("【投资建议】")
for rec in result["recommendations"]:
    print(f"• {rec}")

# 查看涨停分析
print("\n【涨停板分析】")
print(f"涨停股数：{result['limit_up']['summary']['total_count']}")
print(f"主要原因：{result['limit_up']['summary']['strongest_reason']}")

# 查看炸板风险
print("\n【炸板风险检测】")
print(f"高风险股：{result['board_break_risk']['summary']['high_risk_count']}")
print(f"安全股：{result['board_break_risk']['summary']['safe_count']}")

# 查看龙虎榜
print("\n【龙虎榜分析】")
print(f"买入主导：{result['longhu_board']['summary']['buy_dominant_count']}")
print(f"卖出主导：{result['longhu_board']['summary']['sell_dominant_count']}")
```

---

## 5. 辅助函数

### 私有函数（内部使用）

#### `_classify_limit_up_reason()`

分类涨停原因。

```python
def _classify_limit_up_reason(
    stock_code: str,
    stock_name: str,
    pct_change: float,
    inflow: float,
    turnover: float,
    themes: List[str] = None,
) -> Dict[str, Any]:
```

#### `_calculate_limit_up_strength()`

计算涨停强度。

```python
def _calculate_limit_up_strength(
    open_price: float = None,
    high_price: float = None,
    close_price: float = None,
    limit_up_price: float = None,
) -> Dict[str, Any]:
```

#### `_detect_board_break_risk()`

检测炸板风险。

```python
def _detect_board_break_risk(
    current_price: float,
    limit_up_price: float,
    volume_today: float,
    volume_avg: float,
    inflow: float,
) -> Dict[str, Any]:
```

#### `_classify_seat_type()`

分类龙虎榜席位类型。

```python
def _classify_seat_type(seat_name: str) -> str:
```

---

## 6. 数据源

### 优先级

1. **申万接口** (`sw_index_spot`, `sw_index_cons`)
2. **东方财富** (`em_list_industry_boards`, `em_board_cons`)
3. **新浪龙虎榜** (`stock_longhu_board_sina`)
4. **东方财富龙虎榜** (`stock_longhu_board_em`)

### 缓存机制

- 所有函数都支持 TTL 缓存
- 默认缓存有效期：30秒
- 支持强制刷新：`force_refresh=True`

---

## 7. 错误处理

所有函数都返回 `meta` 字段，包含错误信息：

```python
result = analyze_limit_up_details()
if result["meta"]["errors"]:
    print("错误信息：")
    for error in result["meta"]["errors"]:
        print(f"  • {error}")
```

---

## 8. 性能建议

1. **首次调用** - 会从数据源获取数据，耗时较长
2. **缓存命中** - 30秒内的重复调用会使用缓存，速度快
3. **强制刷新** - 设置 `force_refresh=True` 会忽略缓存
4. **批量分析** - 建议使用 `analyze_limit_up_comprehensive()` 一次性获取所有数据

---

## 9. 常见问题

### Q1: 如何只分析某个行业的涨停股？

```python
result = analyze_limit_up_details(industry_name="电子")
```

### Q2: 如何分析特定股票的炸板风险？

```python
result = detect_board_break(stock_codes=["000001", "000002"])
```

### Q3: 如何获取龙虎榜的历史数据？

```python
result = analyze_longhu_board(date="2024-01-15")
```

### Q4: 如何禁用龙虎榜分析？

```python
result = analyze_limit_up_comprehensive(include_longhu=False)
```

### Q5: 如何强制刷新数据？

```python
result = analyze_limit_up_details(force_refresh=True)
```

---

## 10. 更新日志

### v1.0.0 (2024-12-08)

- ✅ 实现涨停板深度分析
- ✅ 实现炸板风险检测
- ✅ 实现龙虎榜数据分析
- ✅ 实现综合分析功能
- ✅ 添加缓存机制
- ✅ 添加错误处理

---

## 11. 许可证

MIT License

