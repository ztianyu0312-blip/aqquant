# 涨停/炸板/龙虎榜 快速参考

## 🚀 快速开始

### 最简单的用法 - 综合分析

```python
from aqquant.industry.shenwan import analyze_limit_up_comprehensive

# 一行代码获取所有分析
result = analyze_limit_up_comprehensive()

# 查看投资建议
for rec in result["recommendations"]:
    print(rec)
```

---

## 📊 四大核心函数

### 1️⃣ 涨停板分析

```python
from aqquant.industry.shenwan import analyze_limit_up_details

result = analyze_limit_up_details()
# 返回：涨停股详情 + 原因分类 + 强度评估
```

**关键指标：**
- 涨停原因：题材驱动 / 资金驱动 / 技术面
- 涨停强度：极强 / 强 / 中等 / 弱
- 涨停类型：开盘即涨停 / 盘中涨停 / 尾盘涨停

---

### 2️⃣ 炸板风险检测

```python
from aqquant.industry.shenwan import detect_board_break

result = detect_board_break()
# 返回：高风险股 + 安全股 + 风险评分
```

**风险等级：**
- 🔴 极高 (80-100) - 警惕炸板
- 🟠 高 (60-79) - 存在风[object Object]中 (40-59) - 需要关注
- 🟢 低 (20-39) - 相对安全
- 🟢 极低 (0-19) - 非常安全

---

### 3️⃣ 龙虎榜分析

```python
from aqquant.industry.shenwan import analyze_longhu_board

result = analyze_longhu_board()
# 返回：龙虎榜详情 + 席位分析 + 买卖方向
```

**买卖方向：**
- 🟢 买入主导 - 机构看好
- [object Object]- 需要警惕
- ⚪ 平衡 - 市场分歧

---

### 4️⃣ 综合分析（推荐）

```python
from aqquant.industry.shenwan import analyze_limit_up_comprehensive

result = analyze_limit_up_comprehensive()
# 返回：涨停 + 炸板 + 龙虎榜 + 投资建议
```

---

## 🎯 常用场景

### 场景1：全市场涨停分析

```python
result = analyze_limit_up_details()
print(f"涨停股数：{result['summary']['total_count']}")
print(f"主要原因：{result['summary']['strongest_reason']}")
print(result['limit_up_stocks'][['代码', '名称', '涨停原因', '涨停强度']])
```

### 场景2：识别高风险炸板股

```python
result = detect_board_break()
print("⚠️ 高风险炸板股：")
print(result['at_risk'][['代码', '名称', '风险等级', '预测']])
```

### 场景3：找出机构看好的股票

```python
result = analyze_longhu_board()
print("🟢 机构看好的股票：")
for stock in result['direction_analysis']['buy_dominant']:
    print(f"  • {stock}")
```

### 场景4：行业涨停分析

```python
result = analyze_limit_up_details(industry_name="电子")
print(f"电子行业涨停股：{result['summary']['total_count']}只")
print(result['limit_up_stocks'][['代码', '名称', '涨跌幅']])
```

### 场景5：特定股票风险评估

```python
result = detect_board_break(stock_codes=["000001", "000002"])
print(result['at_risk'][['代码', '名称', '风险评分', '风险因素']])
```

### 场景6：一键获取所有分析

```python
result = analyze_limit_up_comprehensive()

# 投资建议
print("【投资建议】")
for rec in result["recommendations"]:
    print(f"• {rec}")

# 涨停统计
print(f"\n【涨停板】涨停股{result['limit_up']['summary']['total_count']}只")

# 风险统计
print(f"【炸板风险】高风险{result['board_break_risk']['summary']['high_risk_count']}只")

# 龙虎榜统计
print(f"【龙虎榜】买入主导{result['longhu_board']['summary']['buy_dominant_count']}只")
```

---

## 📈 返回数据结构

### analyze_limit_up_details() 返回的 DataFrame

```
代码      名称      涨跌幅  净流入  换手率  涨停原因  原因置信度  涨停强度  强度评分  涨停类型  详情
000001  平安银行   10.05   2.3   5.2   资金驱动   0.85      强      75      开盘即涨停  ...
000002  万科A      10.01   1.5   3.8   题材驱动   0.72      中等     65      盘中涨停   ...
```

### detect_board_break() 返回的 DataFrame

```
代码      名称      涨跌幅  当前价  净流入  成交量  风险等级  风险评分  风险因素                    预测
000001  平安银行   10.05   25.3   2.3    5.2    低      35      成交量温和；价格紧贴涨停线  ✅ 炸板风险较低
000002  万科A      10.01   15.8   -0.5   8.5    高      65      主力净流出；成交量放大      ⚠️ 警惕炸板风险
```

### analyze_longhu_board() 返回的数据

```python
{
    "longhu_board": DataFrame,  # 龙虎榜详情
    "seat_analysis": DataFrame, # 席位分析
    "direction_analysis": {
        "buy_dominant": ["股票1", "股票2"],
        "sell_dominant": ["股票3"],
        "balanced": ["股票4"]
    },
    "summary": {
        "total_stocks": 20,
        "buy_dominant_count": 8,
        "sell_dominant_count": 5,
        "balanced_count": 7
    }
}
```

---

## ⚙️ 参数速查

### 通用参数

| 参数 | 说明 | 默认值 | 例子 |
|------|------|--------|------|
| `industry_name` | 行业名称 | None | `"电子"` |
| `stock_codes` | 股票代码列表 | None | `["000001", "000002"]` |
| `force_refresh` | 强制刷新 | False | `True` |
| `ttl` | 缓存有效期(秒) | 30.0 | `60.0` |

### 特定参数

| 函数 | 参数 | 说明 | 默认值 |
|------|------|------|--------|
| `analyze_longhu_board()` | `date` | 日期(YYYY-MM-DD) | None(今日) |
| `analyze_longhu_board()` | `top_n` | 返回前N条 | 20 |
| `analyze_limit_up_comprehensive()` | `include_longhu` | 包含龙虎榜 | True |

---

## 🔍 数据过滤示例

### 过滤涨停强度为"极强"的股票

```python
result = analyze_limit_up_details()
strong = result['limit_up_stocks'][result['limit_up_stocks']['涨停强度'] == '极强']
print(strong)
```

### 过滤风险评分 > 70 的股票

```python
result = detect_board_break()
high_risk = result['at_risk'][result['at_risk']['风险评分'] > 70]
print(high_risk)
```

### 过滤题材驱动的涨停股

```python
result = analyze_limit_up_details()
theme_driven = result['limit_up_stocks'][result['limit_up_stocks']['涨停原因'] == '题材驱动']
print(theme_driven)
```

### 过滤机构看好的股票

```python
result = analyze_longhu_board()
buy_dominant = result['longhu_board'][
    result['longhu_board']['代码'].isin([s.split('(')[1].rstrip(')') 
    for s in result['direction_analysis']['buy_dominant']])
]
print(buy_dominant)
```

---

## 💡 最佳实践

### ✅ 推荐做法

1. **使用综合分析** - 一次性获取所有数据
   ```python
   result = analyze_limit_up_comprehensive()
   ```

2. **检查错误信息** - 确保数据有效
   ```python
   if result["meta"]["errors"]:
       print("警告：", result["meta"]["errors"])
   ```

3. **利用投资建议** - 快速获取关键信息
   ```python
   for rec in result["recommendations"]:
       print(rec)
   ```

4. **缓存数据** - 30秒内重复调用会使用缓存
   ```python
   result1 = analyze_limit_up_details()  # 从数据源获取
   result2 = analyze_limit_up_details()  # 使用缓存（快速）
   ```

### ❌ 避免做法

1. **频繁强制刷新** - 会增加API调用
   ```python
   # ❌ 不要这样做
   for i in range(100):
       result = analyze_limit_up_details(force_refresh=True)
   ```

2. **忽视错误信息** - 可能导致数据不完整
   ```python
   # ✅ 应该检查错误
   if result["meta"]["errors"]:
       handle_errors(result["meta"]["errors"])
   ```

3. **过度过滤** - 可能导致结果为空
   ```python
   # ❌ 不要链式过滤太多条件
   result = result[result['A'] > 10][result['B'] < 5][result['C'] == 'X']
   ```

---

## 🐛 故障排除

### 问题1：返回的 DataFrame 为空

**原因：** 可能没有涨停股或数据源无法访问

**解决：**
```python
result = analyze_limit_up_details(force_refresh=True)
if result["limit_up_stocks"].empty:
    print("错误：", result["meta"]["errors"])
```

### 问题2：缓存数据不是最新的

**原因：** 使用了缓存数据

**解决：**
```python
result = analyze_limit_up_details(force_refresh=True)
```

### 问题3：某些列为空

**原因：** 数据源可能没有提供该列

**解决：**
```python
if '列名' in result['limit_up_stocks'].columns:
    print(result['limit_up_stocks']['列名'])
```

---

## 📞 获取帮助

- 查看详细文档：`SHENWAN_API.md`
- 查看使用示例：`shenwan_examples.py`
- 检查错误信息：`result["meta"]["errors"]`

---

## 版本信息

- **版本：** 1.0.0
- **更新日期：** 2024-12-08
- **状态：** ✅ 稳定版本

