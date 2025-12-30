# Top300 评分系统 - API 参考

## 📚 目录

1. [核心类](#核心类)
2. [数据类](#数据类)
3. [集成工具](#集成工具)
4. [报告生成](#报告生成)
5. [方法详解](#方法详解)

---

## 核心类

### Top300ScoringSystem

**位置**: `aqquant.scoring.top300_scoring_system`

**功能**: 核心评分系统

#### 初始化
```python
from aqquant.scoring.top300_scoring_system import Top300ScoringSystem

system = Top300ScoringSystem()
```

#### 主要方法

##### score_holdings()
```python
def score_holdings(
    self,
    holdings: pd.DataFrame,  # 持仓数据
    market_data: pd.DataFrame,  # 市场数据
    industry_data: pd.DataFrame,  # 行业数据
    themes_map: Dict[str, List[str]],  # 题材映射
) -> Dict[str, Any]:
    """
    对持仓进行三维评分
    
    参数:
        holdings: 持仓数据
            必需列: code, name, holding_pct, holding_days
        market_data: 市场数据
            必需列: 代码, 名称, 涨跌幅, 主力净流入, 换手率, 成交额
        industry_data: 行业数据
            必需列: 行业, 热度, 净流入, 涨幅
        themes_map: 题材映射
            格式: {code: [theme1, theme2, ...]}
    
    返回:
        {
            "stock_scores": [StockScore, ...],
            "industry_opps": [IndustryOpportunity, ...],
            "theme_opps": [ThemeOpportunity, ...],
            "meta": {...}
        }
    """
```

##### to_dataframes()
```python
def to_dataframes(self) -> Dict[str, pd.DataFrame]:
    """
    转换为 DataFrame 便于查看和导出
    
    返回:
        {
            "stock_scores": DataFrame,
            "industry_opps": DataFrame,
            "theme_opps": DataFrame,
        }
    """
```

##### get_summary()
```python
def get_summary(self) -> Dict[str, Any]:
    """
    获取评分系统摘要
    
    返回:
        {
            "total_holdings": int,  # 总持仓数
            "avg_composite_score": float,  # 平均评分
            "strong_count": int,  # 强势持仓数
            "watch_count": int,  # 转强/观察持仓数
            "avoid_count": int,  # 回避持仓数
            "top_industries": [IndustryOpportunity, ...],  # Top 5 行业
            "top_themes": [ThemeOpportunity, ...],  # Top 5 题材
        }
    """
```

---

## 数据类

### StockScore
```python
@dataclass
class StockScore:
    """单只股票评分"""
    code: str  # 股票代码
    name: str  # 股票名称
    
    # 持仓维度
    holding_pct: float  # 持仓占比
    holding_days: int  # 持仓天数
    
    # 行业维度
    industry: str  # 所属行业
    industry_rank: int  # 在行业中的排名
    industry_percentile: float  # 在行业中的百分位
    
    # 题材维度
    themes: List[str]  # 关联题材
    theme_heat: float  # 题材热度平均值
    
    # 基础指标
    price_change: float  # 涨跌幅
    inflow: float  # 主力净流入
    turnover: float  # 换手率
    
    # 评分
    holding_score: float  # 持仓评分 (0-100)
    industry_score: float  # 行业评分 (0-100)
    theme_score: float  # 题材评分 (0-100)
    composite_score: float  # 综合评分 (0-100)
    
    # 诊断
    signal: str  # 信号：强势/转强/观察/回避
    reason: str  # 原因简述
```

### IndustryOpportunity
```python
@dataclass
class IndustryOpportunity:
    """行业机会"""
    industry: str  # 行业名称
    
    # 行业强度
    industry_strength: float  # 0-100
    industry_signal: str  # A/B/C/D
    
    # 持仓覆盖
    holding_count: int  # 持仓数量
    holding_weight: float  # 持仓权重
    avg_holding_score: float  # 平均持仓评分
    
    # 综合机会度
    opportunity_score: float  # 0-100
    
    # 诊断
    recommendation: str  # 建议：加仓/持仓/减仓/回避
```

### ThemeOpportunity
```python
@dataclass
class ThemeOpportunity:
    """题材机会"""
    theme: str  # 题材名称
    
    # 题材热度
    theme_heat: float  # 0-100
    related_stocks: int  # 相关股票数
    
    # 持仓参与度
    holding_count: int  # 持仓中的相关股票
    holding_weight: float  # 持仓权重
    avg_holding_score: float  # 平均持仓评分
    
    # 综合机会度
    opportunity_score: float  # 0-100
    
    # 诊断
    recommendation: str  # 建议：重点关注/关注/观察/回避
```

---

## 集成工具

### Top300DataIntegrator

**位置**: `aqquant.scoring.top300_integration`

**功能**: 数据集成工具

#### 初始化
```python
from aqquant.scoring.top300_integration import Top300DataIntegrator

integrator = Top300DataIntegrator()
```

#### 主要方法

##### integrate()
```python
def integrate(
    self,
    holdings: pd.DataFrame,  # 持仓数据
    market_data: pd.DataFrame,  # 市场快照
    themes_map: Optional[Dict[str, List[str]]] = None,  # 题材映射
    use_shenwan: bool = True,  # 是否使用申万行业数据
) -> Dict[str, Any]:
    """
    集成所有数据并生成评分
    
    参数:
        holdings: 持仓数据
            必需列: code, name, holding_pct, holding_days
            可选列: industry
        market_data: 市场快照
            必需列: 代码, 名称, 涨跌幅, 主力净流入, 换手率, 成交额
        themes_map: 题材映射 {code: [theme1, theme2, ...]}
        use_shenwan: 是否使用申万行业数据
    
    返回:
        {
            "stock_scores": [StockScore, ...],
            "industry_opps": [IndustryOpportunity, ...],
            "theme_opps": [ThemeOpportunity, ...],
            "dataframes": {
                "stock_scores": DataFrame,
                "industry_opps": DataFrame,
                "theme_opps": DataFrame,
            },
            "summary": {...},
            "meta": {...}
        }
    """
```

---

## 报告生成

### Top300ReportGenerator

**位置**: `aqquant.scoring.top300_integration`

**功能**: 报告生成器

#### 静态方法

##### generate_html_report()
```python
@staticmethod
def generate_html_report(
    result: Dict[str, Any],
    output_path: str = "top300_report.html",
) -> str:
    """
    生成 HTML 报告
    
    参数:
        result: 评分结果
        output_path: 输出文件路径
    
    返回:
        输出文件路径
    """
```

##### generate_text_report()
```python
@staticmethod
def generate_text_report(result: Dict[str, Any]) -> str:
    """
    生成文本报告
    
    参数:
        result: 评分结果
    
    返回:
        报告文本
    """
```

---

## 方法详解

### 评分计算方法

#### _calc_holding_score()
```python
def _calc_holding_score(
    self,
    holding_pct: float,
    holding_days: int
) -> float:
    """
    持仓评分：持仓占比 + 持仓时间
    
    参数:
        holding_pct: 持仓占比 (0-1)
        holding_days: 持仓天数
    
    返回:
        持仓评分 (0-100)
    
    计算:
        持仓占比评分 = min(持仓占比 × 100, 50)
        持仓时间评分 = min(持仓天数 / 30 × 50, 50)
        返回 = 持仓占比评分 + 持仓时间评分
    """
```

#### _calc_industry_score()
```python
def _calc_industry_score(
    self,
    industry_row: Optional[pd.Series],
    market_row: pd.Series,
    market_data: pd.DataFrame,
) -> float:
    """
    行业评分：行业热度 + 个股表现
    
    参数:
        industry_row: 行业数据行
        market_row: 市场数据行
        market_data: 完整市场数据
    
    返回:
        行业评分 (0-100)
    """
```

#### _calc_theme_score()
```python
def _calc_theme_score(
    self,
    themes: List[str],
    market_data: pd.DataFrame,
    themes_map: Dict[str, List[str]],
) -> float:
    """
    题材评分：题材热度 + 题材中的持仓覆盖度
    
    参数:
        themes: 题材列表
        market_data: 市场数据
        themes_map: 题材映射
    
    返回:
        题材评分 (0-100)
    """
```

### 信号生成方法

#### _generate_signal()
```python
def _generate_signal(
    self,
    composite_score: float,
    holding_score: float,
    industry_score: float,
    theme_score: float,
    price_change: float,
    inflow: float,
) -> Tuple[str, str]:
    """
    生成交易信号
    
    参数:
        composite_score: 综合评分
        holding_score: 持仓评分
        industry_score: 行业评分
        theme_score: 题材评分
        price_change: 涨跌幅
        inflow: 资金净流入
    
    返回:
        (signal, reason) - 信号和原因
    
    信号:
        - "强势": 综合评分 >= 70
        - "转强": 综合评分 >= 50
        - "观察": 综合评分 >= 30
        - "回避": 综合评分 < 30
    """
```

---

## 使用示例

### 基础使用
```python
from aqquant.scoring.top300_integration import Top300DataIntegrator
import pandas as pd

# 准备数据
holdings = pd.DataFrame({
    "code": ["000001", "000858"],
    "name": ["平安银行", "五粮液"],
    "holding_pct": [0.05, 0.06],
    "holding_days": [30, 60],
})

market_data = pd.DataFrame({
    "代码": ["000001", "000858"],
    "名称": ["平安银行", "五粮液"],
    "涨跌幅": [2.5, 3.8],
    "主力净流入": [1e8, 2e8],
    "换手率": [0.02, 0.03],
    "成交额": [5e8, 8e8],
})

themes_map = {
    "000001": ["金融", "大金融"],
    "000858": ["白酒", "消费"],
}

# 运行评分
integrator = Top300DataIntegrator()
result = integrator.integrate(holdings, market_data, themes_map)

# 查看结果
print(result["dataframes"]["stock_scores"])
```

### 导出报告
```python
from aqquant.scoring.top300_integration import Top300ReportGenerator

# 生成 HTML 报告
Top300ReportGenerator.generate_html_report(result, "report.html")

# 生成文本报告
report = Top300ReportGenerator.generate_text_report(result)
print(report)

# 导出 Excel
with pd.ExcelWriter("report.xlsx") as writer:
    result["dataframes"]["stock_scores"].to_excel(
        writer, sheet_name="持仓评分", index=False
    )
    result["dataframes"]["industry_opps"].to_excel(
        writer, sheet_name="行业机会", index=False
    )
    result["dataframes"]["theme_opps"].to_excel(
        writer, sheet_name="题材热点", index=False
    )
```

---

**最后更新**: 2024-12-08  
**版本**: 1.0.0

