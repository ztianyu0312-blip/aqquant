# 龙虎榜增强功能 - 快速开始指南

## 🚀 快速开始

### 1. 启动应用

```bash
# 启动Web应用
python -m aqquant.web.run

# 或使用uvicorn
uvicorn aqquant.web.app:app --host 0.0.0.0 --port 8000
```

### 2. 访问龙虎榜页面

打开浏览器访问：
```
http://localhost:8000/longhu-board
```

### 3. 查询特定日期

在页面上选择日期，点击"查询"按钮即可查看该日期的龙虎榜数据。

## 📊 页面功能说明

### 统计摘要
显示龙虎榜的基本统计信息：
- 🏆 龙虎榜股票总数
- 💚 买入主导的股票数
- 💔 卖出主导的股票数
- 📊 平均换手率

### 买卖方向分析
三个分类的股票列表：
- **💚 买入主导**：买入金额 > 卖出金额的股票
- **💔 卖出主导**：卖出金额 > 买入金额的股票
- **⚖️ 买卖平衡**：买卖金额基本相等的股票

### 龙虎榜股票汇总
分页显示龙虎榜股票的基本信息：
- 代码、名称
- 上榜原因（如：连续涨停、连续跌停等）
- 所属行业
- 当日涨跌幅

### 席位详细信息
显示每个席位的详细交易信息：
- **股票代码/名称**：该席位参与交易的股票
- **席位名称**：营业部或机构名称
- **席位类型**：
  - 🏦 机构：基金、保险、社保等机构投资者
  - 🎯 游资：营业部、证券公司等游资
  - 🏢 自营：证券公司自营部门
  - 📌 其他：未分类席位
- **方向**：买入或卖出
- **金额**：交易金额（自动转换为亿/万元）
- **上榜原因**：股票上榜的原因
- **行业**：股票所属行业

### 席位统计分析

#### 按席位类型统计
四张统计卡片，分别显示：
- 席位数量
- 总买入金额
- 总卖出金额
- 净买入金额（买入 - 卖出）

#### Top席位排行
按净买入金额排序的前20个席位：
- 席位名称
- 席位类型
- 买入金额
- 卖出金额
- 净买入金额

## 🔗 API接口

### 获取龙虎榜数据

```bash
# 获取今日龙虎榜数据
curl "http://localhost:8000/api/longhu-board"

# 获取特定日期的龙虎榜数据
curl "http://localhost:8000/api/longhu-board?date=2024-12-16"

# 获取前50条数据
curl "http://localhost:8000/api/longhu-board?top_n=50"
```

### 返回数据示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "stocks": [
      {
        "代码": "600000",
        "名称": "浦发银行",
        "上榜原因": "连续涨停",
        "行业": "银行",
        "涨跌幅": "9.97%"
      }
    ],
    "seats": [
      {
        "代码": "600000",
        "名称": "浦发银行",
        "席位": "机构专用席位",
        "席位类型": "机构",
        "方向": "买入",
        "金额": "5000万",
        "上榜原因": "连续涨停",
        "行业": "银行"
      }
    ],
    "seat_statistics": {
      "by_type": {
        "机构": {
          "count": 5,
          "total_buy": "2.5亿",
          "total_sell": "1.2亿",
          "net": "1.3亿"
        }
      },
      "top_seats": [
        {
          "席位": "机构专用席位",
          "类型": "机构",
          "买入": "5000万",
          "卖出": "2000万",
          "净买入": "3000万"
        }
      ]
    },
    "summary": {
      "total_stocks": 50,
      "buy_dominant": 35,
      "sell_dominant": 10,
      "avg_net_buy": "2500万"
    },
    "meta": {
      "date": "2024-12-16",
      "source": "sina",
      "timestamp": 1702728000.0,
      "errors": []
    }
  }
}
```

## 💻 Python代码示例

### 基础使用

```python
from aqquant.industry.longhu_enhanced import analyze_longhu_board_enhanced

# 获取今日龙虎榜数据
result = analyze_longhu_board_enhanced()

# 获取股票列表
stocks = result['stocks']
print(f"龙虎榜股票数：{len(stocks)}")

# 获取席位列表
seats = result['seats']
print(f"席位总数：{len(seats)}")

# 获取统计摘要
summary = result['summary']
print(f"买入主导：{summary['buy_dominant']}只")
print(f"卖出主导：{summary['sell_dominant']}只")
```

### 席位统计

```python
from aqquant.industry.longhu_enhanced import (
    analyze_longhu_board_enhanced,
    get_seat_statistics,
)

# 获取龙虎榜数据
result = analyze_longhu_board_enhanced()

# 获取席位统计
seats_df = result['seats']
seat_stats = get_seat_statistics(seats_df)

# 按席位类型统计
for seat_type, stats in seat_stats['by_type'].items():
    print(f"{seat_type}:")
    print(f"  席位数：{stats['count']}")
    print(f"  净买入：{stats['net']}")

# Top席位
for i, seat in enumerate(seat_stats['top_seats'][:5], 1):
    print(f"{i}. {seat['席位']} - 净买入：{seat['净买入']}")
```

### 查询特定日期

```python
from aqquant.industry.longhu_enhanced import analyze_longhu_board_enhanced

# 查询2024年12月16日的龙虎榜
result = analyze_longhu_board_enhanced(date_str="2024-12-16")

# 检查是否有数据
if result['stocks'].empty:
    print("该日期暂无龙虎榜数据")
else:
    print(f"查询日期：{result['meta']['date']}")
    print(f"数据源：{result['meta']['source']}")
    print(f"股票数：{len(result['stocks'])}")
```

## 🎯 常见操作

### 1. 查看机构买入最多的席位

```python
from aqquant.industry.longhu_enhanced import (
    analyze_longhu_board_enhanced,
    get_seat_statistics,
)

result = analyze_longhu_board_enhanced()
seats_df = result['seats']

# 筛选机构买入
jigou_buy = seats_df[
    (seats_df['席位类型'] == '机构') & 
    (seats_df['方向'] == '买入')
]

# 按金额排序
jigou_buy_sorted = jigou_buy.sort_values('金额', ascending=False)

print("机构买入Top10：")
for idx, row in jigou_buy_sorted.head(10).iterrows():
    print(f"{row['席位']} - {row['名称']} - {row['金额']}")
```

### 2. 查看游资活跃的股票

```python
result = analyze_longhu_board_enhanced()
seats_df = result['seats']

# 筛选游资
youzi = seats_df[seats_df['席位类型'] == '游资']

# 统计每只股票的游资参与度
youzi_stocks = youzi.groupby('名称').size().sort_values(ascending=False)

print("游资活跃的股票：")
for stock, count in youzi_stocks.head(10).items():
    print(f"{stock} - 游资席位数：{count}")
```

### 3. 分析买卖力量对比

```python
result = analyze_longhu_board_enhanced()
stocks_df = result['stocks']
seats_df = result['seats']

# 统计每只股票的买卖力量
for code in stocks_df['代码'].unique():
    stock_seats = seats_df[seats_df['代码'] == code]
    
    buy_total = stock_seats[stock_seats['方向'] == '买入']['金额'].sum()
    sell_total = stock_seats[stock_seats['方向'] == '卖出']['金额'].sum()
    
    if buy_total > 0 or sell_total > 0:
        ratio = buy_total / (buy_total + sell_total) if (buy_total + sell_total) > 0 else 0
        print(f"{code} - 买入比例：{ratio:.1%}")
```

## 📱 移动端访问

龙虎榜页面支持响应式设计，可以在手机上访问：

```
http://your-server:8000/longhu-board
```

## ⚙️ 配置选项

### 缓存设置

```python
# 在app.py中修改缓存TTL
CACHE_TTL = 60  # 缓存60秒

# 或通过环境变量
export WEB_CACHE_TTL=120
```

### 数据源选择

龙虎榜数据优先使用新浪数据源，如果失败会自动降级到东方财富。

## 🐛 故障排除

### 问题1：页面显示"暂无龙虎榜数据"

**原因**：
- 非交易日（周末、节假日）
- 数据源暂时不可用
- 网络连接问题

**解决**：
- 确认是否为交易日
- 检查网络连接
- 查看浏览器控制台的错误信息

### 问题2：席位信息不完整

**原因**：
- 数据源返回的列名不同
- 某些字段为空

**解决**：
- 检查 `meta.errors` 中的错误信息
- 查看原始数据源的数据格式

### 问题3：金额显示不正确

**原因**：
- 数据源返回的金额单位不同

**解决**：
- 检查数据源的金额单位
- 修改 `df_to_dict_list()` 函数中的格式化规则

## 📞 获取帮助

- 查看详细文档：`aqquant/industry/LONGHU_BOARD_ENHANCEMENT.md`
- 运行测试脚本：`python aqquant/industry/test_longhu_enhanced.py`
- 检查日志输出

## 🎉 功能亮点

✨ **完整的席位信息** - 营业部/机构名称一目了然  
✨ **详细的资金流向** - 买卖金额、净买入清晰可见  
✨ **智能席位分类** - 自动识别机构、游资、自营  
✨ **强大的统计分析** - 按类型统计、Top排行  
✨ **美观的Web界面** - 响应式设计，支持移动端  
✨ **完整的API接口** - 支持程序化调用  

现在就开始探索龙虎榜数据吧！🚀




