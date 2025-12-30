# A股量化选股系统 - 架构设计文档

**版本**: v1.0  
**日期**: 2025-12-08

---

## 📐 系统架构概览

```
┌─────────────────────────────────────────────────────────────┐
│                     用户交互层                              │
│  (Dashboard / API / CLI)                                    │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                   5大核心模块                                │
│  ┌──────────────┬──────────────┬──────────────┐             │
│  │ 题材主线挖掘 │ 龙头识别     │ 顶部预判     │             │
│  │ (theme_      │ (leader_     │ (top_        │             │
│  │  mining)     │  ident)      │  prediction) │             │
│  └──────────────┴──────────────┴──────────────┘             │
│  ┌──────────────┬──────────────┐                            │
│  │ 基金轮动     │ 调仓引擎     │                            │
│  │ (etf_        │ (rebalance_  │                            │
│  │  rotation)   │  engine)     │                            │
│  └──────────────┴──────────────┘                            │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                   工具库层                                  │
│  ┌──────────────┬──────────────┬──────────────┐             │
│  │ data_        │ indicators   │ scoring      │             │
│  │ fetcher      │              │              │             │
│  └──────────────┴──────────────┴──────────────┘             │
│  ┌──────────────┬──────────────┐                            │
│  │ signals      │ cache        │                            │
│  │              │              │                            │
│  └──────────────┴──────────────┘                            │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                   数据源层                                  │
│  ┌──────────────┬──────────────┬──────────────┐             │
│  │ AkShare      │ Tushare      │ JQData       │             │
│  │ (优先)       │ (备选)       │ (可选)       │             │
│  └──────────────┴──────────────┴──────────────┘             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔌 核心模块接口定义

### 1. 题材主线挖掘 (theme_mining.py)

```python
class ThemeMiningEngine:
    """题材主线挖掘引擎"""
    
    def __init__(self, data_fetcher: DataFetcher, cache_ttl: float = 300):
        """初始化"""
        pass
    
    def get_top_themes(
        self, 
        top_n: int = 10,
        min_strength: float = 5.0
    ) -> Dict[str, Any]:
        """获取当日强势主线
        
        Returns:
            {
                "themes": [
                    {
                        "name": "光伏",
                        "strength": 9.2,
                        "3d_return": 15.3,
                        "inflow": 5.2e8,
                        "leaders": [...],
                        "followers": [...],
                        "lurkers": [...],
                        "events": "政策利好"
                    }
                ],
                "meta": {...}
            }
        """
        pass
    
    def identify_leaders(self, theme: str) -> List[Dict]:
        """识别主线内龙头
        
        龙头条件：
        - 连板数 >= 2 OR
        - 3日连阳 + 成交额 > 5日均量 OR
        - 当日涨停 + 封板率 > 80%
        """
        pass
    
    def identify_lurkers(self, theme: str) -> List[Dict]:
        """识别潜伏股（未启动但资金涌入）
        
        条件：
        - 当日涨幅 < 2%
        - 资金净流入 > 0
        - 成交额 > 5日均量 * 1.2
        - 换手率 < 5%
        """
        pass
    
    def extract_keywords(self, theme: str) -> List[str]:
        """提取事件驱动关键词"""
        pass
```

### 2. 龙头识别 (leader_identification.py)

```python
class LeaderIdentificationEngine:
    """板块龙头识别引擎"""
    
    def get_today_leaders(
        self,
        top_n: int = 20
    ) -> Dict[str, Any]:
        """获取今日可参与龙头
        
        Returns:
            {
                "leaders": [
                    {
                        "code": "600536",
                        "name": "中国软件",
                        "theme": "计算机",
                        "board_height": 3,
                        "today_return": 10.2,
                        "first_limit_time": "10:15",
                        "seal_success_rate": 95,
                        "volume_multiple": 1.63,
                        "leader_type": "连板龙头",
                        "signal": "强烈推荐",
                        "risk": "低"
                    }
                ],
                "fake_leaders": [...],
                "weak_to_strong": [...],
                "fund_style": {...}
            }
        """
        pass
    
    def analyze_intraday_timing(self, code: str) -> Dict:
        """分析盘中涨停时间
        
        越早涨停 → 龙头确定性越高
        """
        pass
    
    def calculate_volume_multiple(self, code: str) -> float:
        """计算成交额倍数 (vs 5日均量)"""
        pass
    
    def identify_fund_style(self) -> str:
        """判断资金风格：机构抱团 vs 游资打板"""
        pass
```

### 3. 顶部预判 (top_prediction.py)

```python
class TopPredictionEngine:
    """板块顶部预判引擎"""
    
    def predict_theme_stage(self, theme: str) -> Dict[str, Any]:
        """预判板块当前阶段
        
        Returns:
            {
                "theme": "光伏",
                "stage": "高位",  # 起势/主升/高位/退潮
                "stage_score": 8.5,
                "signals": [
                    "3日涨幅 > 20%",
                    "资金连续2日流出",
                    "龙头缩量",
                    "炸板率 > 40%"
                ],
                "signal_count": 3,
                "reduce_suggestion": "中等概率减仓",
                "risk_level": "中高",
                "expected_pullback": "5-10%"
            }
        """
        pass
    
    def calculate_topping_signals(self, theme: str) -> Dict[str, bool]:
        """计算见顶信号
        
        返回各项信号是否满足：
        - 3日涨幅 > 20%
        - 资金连续2日流出
        - 龙头缩量
        - 炸板率 > 40%
        - 成交额顶背离
        - 北向资金转向流出
        - 新闻热度下降
        """
        pass
    
    def calculate_blast_rate(self, theme: str) -> float:
        """计算炸板率
        
        炸板率 = 当日炸板家数 / 当日涨停家数
        """
        pass
    
    def detect_divergence(self, theme: str) -> bool:
        """检测顶背离
        
        成交额创新高 + 涨幅下降 + 资金流入下降
        """
        pass
```

### 4. 基金轮动 (etf_rotation.py)

```python
class ETFRotationEngine:
    """基金行业轮动监测引擎"""
    
    def get_industry_rotation(self) -> Dict[str, Any]:
        """获取行业轮动情况
        
        Returns:
            {
                "strong_industries": [
                    {
                        "rank": 1,
                        "industry": "光伏",
                        "etf": "515000",
                        "etf_return": 8.5,
                        "5d_return": 15.3,
                        "volume_change": 45.2,
                        "north_inflow": 12.5e8,
                        "strength_score": 9.2,
                        "score_detail": {
                            "5d_up": 3,
                            "volume_expand": 3,
                            "north_inflow": 3,
                            "leader_volume": 2,
                            "news_heat": 2
                        }
                    }
                ],
                "weak_industries": [...],
                "rebalance_suggestion": {...}
            }
        """
        pass
    
    def calculate_industry_strength(self, industry: str) -> float:
        """计算行业强势评分 (5项制)
        
        - 5日上涨 (0-3)
        - 成交额放大 (0-3)
        - 北向资金流入 (0-3)
        - 龙头放量 (0-3)
        - 新闻热度 (0-3)
        """
        pass
    
    def calculate_industry_weakness(self, industry: str) -> float:
        """计算行业弱势评分"""
        pass
    
    def get_etf_mapping(self) -> Dict[str, str]:
        """获取行业-ETF映射表"""
        pass
```

### 5. 调仓引擎 (rebalance_engine.py)

```python
class RebalanceEngine:
    """自动调仓策略引擎"""
    
    def analyze_holdings(self, holdings: List[Dict]) -> Dict[str, Any]:
        """分析当前持仓风险
        
        Returns:
            {
                "holdings_analysis": [
                    {
                        "code": "600536",
                        "name": "中国软件",
                        "theme": "计算机",
                        "position": 5.0,
                        "cost": 25.50,
                        "current": 28.05,
                        "return": 10.0,
                        "risk_assessment": {
                            "outflow": True,
                            "blast_rate_up": True,
                            "etf_weak": False,
                            "leader_blast": False,
                            "signal_count": 2,
                            "risk_level": "中等"
                        },
                        "suggestion": "持有观察",
                        "triggers": [...]
                    }
                ],
                "rebalance_suggestions": [...],
                "hot_prediction": {...}
            }
        """
        pass
    
    def generate_replacement_suggestions(
        self,
        code: str,
        reduce_ratio: float = 0.3
    ) -> List[Dict]:
        """生成替换标的建议
        
        优先级：
        1. 有事件驱动
        2. 资金净流入 > 1000万
        3. 有涨停龙头带队
        4. 成交额增幅 > 40%
        """
        pass
    
    def predict_hot_themes(self) -> List[Dict]:
        """预判未来热点方向
        
        基于：政策支持 + 资金涌入 + 龙头放量
        """
        pass
    
    def trigger_rebalance(self, holdings: List[Dict]) -> bool:
        """判断是否触发自动调仓"""
        pass
```

---

## 🛠️ 工具库接口定义

### data_fetcher.py

```python
class DataFetcher:
    """统一数据获取器"""
    
    def __init__(self, cache_ttl: float = 300):
        """初始化"""
        pass
    
    # ===== 板块数据 =====
    def get_industry_spot(self, force_refresh: bool = False) -> pd.DataFrame:
        """获取板块快照（涨跌幅、成交额、资金流向）"""
        pass
    
    def get_industry_constituents(self, industry: str) -> pd.DataFrame:
        """获取板块成分股"""
        pass
    
    # ===== 个股数据 =====
    def get_stock_spot(self, force_refresh: bool = False) -> pd.DataFrame:
        """获取全市场个股快照"""
        pass
    
    def get_stock_daily(self, code: str, days: int = 10) -> pd.DataFrame:
        """获取个股日线数据"""
        pass
    
    def get_stock_intraday(self, code: str) -> pd.DataFrame:
        """获取个股分钟数据"""
        pass
    
    # ===== 资金数据 =====
    def get_moneyflow(self, code: str = None) -> pd.DataFrame:
        """获取资金流向"""
        pass
    
    def get_north_fund(self) -> pd.DataFrame:
        """获取北向资金"""
        pass
    
    # ===== ETF数据 =====
    def get_etf_spot(self) -> pd.DataFrame:
        """获取ETF快照"""
        pass
    
    def get_etf_history(self, code: str, days: int = 5) -> pd.DataFrame:
        """获取ETF历史数据"""
        pass
    
    # ===== 新闻数据 =====
    def get_news(self, keyword: str = None, limit: int = 50) -> pd.DataFrame:
        """获取新闻热点"""
        pass
    
    # ===== 龙虎榜 =====
    def get_top_holders(self, code: str) -> pd.DataFrame:
        """获取龙虎榜数据"""
        pass
```

### indicators.py

```python
class Indicators:
    """技术指标计算"""
    
    @staticmethod
    def calculate_strength(
        board_height: int,
        return_3d: float,
        inflow: float,
        limit_up_rate: float
    ) -> float:
        """计算龙头强度"""
        pass
    
    @staticmethod
    def calculate_lurker_strength(
        inflow_ratio: float,
        volume_increase: float,
        leader_strength: float
    ) -> float:
        """计算潜伏股强度"""
        pass
    
    @staticmethod
    def calculate_theme_strength(
        return_3d: float,
        inflow: float,
        limit_up_rate: float,
        heat_score: float
    ) -> float:
        """计算板块强势度"""
        pass
    
    @staticmethod
    def calculate_heat_score(
        turnover_rate: float,
        volume: float,
        volatility: float,
        inflow: float
    ) -> float:
        """计算热度评分"""
        pass
    
    @staticmethod
    def calculate_industry_strength_score(
        return_5d: float,
        volume_change: float,
        north_inflow: float,
        leader_volume: bool,
        news_heat: int
    ) -> float:
        """计算行业强势评分 (5项制)"""
        pass
```

### scoring.py

```python
class ScoringSystem:
    """评分系统"""
    
    @staticmethod
    def score_leader(
        board_height: int,
        first_limit_time: str,
        seal_rate: float,
        volume_multiple: float,
        inflow: float
    ) -> Dict[str, Any]:
        """龙头评分"""
        pass
    
    @staticmethod
    def score_theme_stage(
        return_3d: float,
        inflow_2d: bool,
        leader_volume: bool,
        blast_rate: float,
        divergence: bool,
        north_outflow: bool,
        news_heat_down: bool
    ) -> Dict[str, Any]:
        """板块阶段评分"""
        pass
    
    @staticmethod
    def score_industry_rotation(
        return_5d: float,
        volume_change: float,
        north_inflow: float,
        leader_volume: bool,
        news_heat: int
    ) -> float:
        """行业轮动评分"""
        pass
    
    @staticmethod
    def score_holding_risk(
        outflow_days: int,
        blast_rate_up: bool,
        etf_weak: bool,
        leader_blast: bool
    ) -> Dict[str, Any]:
        """持仓风险评分"""
        pass
```

### signals.py

```python
class SignalGenerator:
    """信号生成器"""
    
    @staticmethod
    def generate_leader_signal(
        board_height: int,
        first_limit_time: str,
        seal_rate: float,
        volume_multiple: float
    ) -> str:
        """生成龙头参与信号
        
        返回: "强烈推荐" / "推荐" / "观察" / "回避"
        """
        pass
    
    @staticmethod
    def generate_reduce_signal(
        signal_count: int
    ) -> str:
        """生成减仓信号
        
        1-2条: 低概率
        3条: 中等概率
        4条+: 高概率
        """
        pass
    
    @staticmethod
    def generate_rebalance_signal(
        risk_level: str,
        signal_count: int
    ) -> bool:
        """生成调仓触发信号"""
        pass
```

---

## 📊 数据流示例

### 题材主线挖掘流程

```python
# 1. 获取数据
industry_spot = fetcher.get_industry_spot()  # 板块快照
stock_spot = fetcher.get_stock_spot()        # 个股快照

# 2. 计算指标
for industry in industry_spot:
    # 获取成分股
    constituents = fetcher.get_industry_constituents(industry)
    
    # 计算板块强势度
    strength = indicators.calculate_theme_strength(
        return_3d=industry['3d_return'],
        inflow=industry['inflow'],
        limit_up_rate=industry['limit_up_rate'],
        heat_score=industry['heat_score']
    )
    
    # 识别龙头
    leaders = identify_leaders(constituents)
    
    # 识别潜伏股
    lurkers = identify_lurkers(constituents)

# 3. 生成输出
output = {
    "themes": sorted_themes,
    "leaders": leaders_list,
    "lurkers": lurkers_list,
    "events": extract_keywords()
}
```

---

## 🔄 缓存策略

### 缓存层次

```
L1: 内存缓存 (TTL: 5分钟)
    - 板块快照
    - 个股快照
    - 实时行情

L2: 磁盘缓存 (TTL: 1小时)
    - 日线数据
    - 资金流向
    - 新闻数据

L3: 数据库缓存 (TTL: 1天)
    - 历史数据
    - 统计数据
```

### 缓存键设计

```python
cache_key = f"{data_type}:{timestamp}:{params_hash}"

例如：
- "industry_spot:20251208_093000:all"
- "stock_daily:600536:20251208"
- "moneyflow:600536:20251208"
```

---

## ⚡ 性能优化

### 1. 数据获取优化

```python
# 批量获取而非逐个获取
stocks = fetcher.get_stock_spot()  # 一次获取全市场

# 使用缓存避免重复请求
@cache(ttl=300)
def get_industry_spot():
    return ak.stock_board_industry_spot_em()
```

### 2. 计算优化

```python
# 向量化计算而非循环
df['strength'] = (
    df['board_height'] * 2 +
    df['return_3d'] / 10 +
    df['inflow'] / 1e8 * 2
)

# 并行处理
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=4) as executor:
    results = executor.map(process_industry, industries)
```

### 3. 内存优化

```python
# 及时释放大对象
del large_df

# 使用生成器而非列表
def process_stocks():
    for stock in stocks:
        yield process_one(stock)
```

---

## 🧪 测试策略

### 单元测试

```python
# tests/test_indicators.py
def test_calculate_strength():
    result = Indicators.calculate_strength(
        board_height=3,
        return_3d=15.3,
        inflow=5.2e8,
        limit_up_rate=0.08
    )
    assert 8 < result < 10
```

### 集成测试

```python
# tests/test_theme_mining.py
def test_get_top_themes():
    engine = ThemeMiningEngine(fetcher)
    result = engine.get_top_themes(top_n=10)
    
    assert len(result['themes']) <= 10
    assert all('strength' in t for t in result['themes'])
    assert result['themes'][0]['strength'] >= result['themes'][-1]['strength']
```

### 回测框架

```python
# 基于历史数据验证信号准确率
def backtest_leader_signal(start_date, end_date):
    for date in date_range(start_date, end_date):
        leaders = get_leaders(date)
        actual_return = get_actual_return(leaders, date)
        
        # 计算准确率
        accuracy = (actual_return > 0).sum() / len(leaders)
```

---

## 📈 输出格式规范

### JSON 输出示例

```json
{
  "themes": [
    {
      "name": "光伏",
      "strength": 9.2,
      "3d_return": 15.3,
      "inflow": 520000000,
      "leaders": [
        {
          "code": "600536",
          "name": "中国软件",
          "strength": 9,
          "return": 25.5,
          "type": "core"
        }
      ],
      "followers": [...],
      "lurkers": [...],
      "events": "政策利好"
    }
  ],
  "meta": {
    "timestamp": "2025-12-08T09:30:00Z",
    "data_source": "akshare",
    "cache_hit": true
  }
}
```

### DataFrame 输出示例

```python
# 龙头清单
leaders_df = pd.DataFrame({
    'code': ['600536', '603658'],
    'name': ['中国软件', '鸣志电器'],
    'theme': ['计算机', '计算机'],
    'strength': [9, 6],
    'return': [25.5, 12.3],
    'signal': ['强烈推荐', '推荐']
})
```

---

## 🔐 错误处理

### 数据获取失败

```python
try:
    data = fetcher.get_industry_spot()
except Exception as e:
    logger.error(f"Failed to fetch industry spot: {e}")
    # 使用缓存数据或返回空结果
    data = cache.get('industry_spot') or pd.DataFrame()
```

### 指标计算异常

```python
try:
    strength = calculate_strength(...)
except ValueError as e:
    logger.warning(f"Invalid input for strength calculation: {e}")
    strength = 0  # 默认值
```

---

## 📝 配置管理

### config.yaml

```yaml
# 数据源配置
data_sources:
  akshare:
    enabled: true
    priority: 1
  tushare:
    enabled: true
    priority: 2
  jqdata:
    enabled: false
    priority: 3

# 缓存配置
cache:
  ttl_spot: 300        # 快照缓存5分钟
  ttl_daily: 3600      # 日线缓存1小时
  ttl_history: 86400   # 历史缓存1天

# 指标阈值
thresholds:
  min_strength: 5.0
  min_inflow: 1e7
  min_volume_multiple: 1.2
  max_turnover: 5.0

# 信号阈值
signals:
  leader_board_height: 2
  leader_seal_rate: 0.8
  reduce_signal_count: 3
  rebalance_trigger_count: 2
```

---

## 🚀 部署架构

### 本地开发

```
aqquant/
├── industry/
│   ├── __init__.py
│   ├── theme_mining.py
│   ├── leader_identification.py
│   ├── top_prediction.py
│   ├── etf_rotation.py
│   ├── rebalance_engine.py
│   ├── utils/
│   │   ├── data_fetcher.py
│   │   ├── indicators.py
│   │   ├── scoring.py
│   │   └── signals.py
│   └── tests/
```

### 云端部署

```
API Server (FastAPI)
    ├── /api/themes
    ├── /api/leaders
    ├── /api/top_prediction
    ├── /api/etf_rotation
    └── /api/rebalance

Database (PostgreSQL)
    ├── industry_data
    ├── stock_data
    ├── signal_history
    └── backtest_results

Cache (Redis)
    ├── spot_data
    ├── indicators
    └── signals
```

---

**下一步**: 开始 Phase 1 实现 (theme_mining.py)

