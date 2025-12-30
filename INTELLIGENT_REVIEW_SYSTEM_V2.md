# 智能复盘系统 V2 - 完整技术方案

**文档版本：** V2.0  
**完成日期：** 2024-12-08  
**系统状态：** 需求分析完成，可进入开发阶段  

---

## 📋 执行摘要

### 核心目标
构建一个**事件驱动 + 情绪驱动 + 题材驱动**的全自动解释系统，将"数据列表"转化为"可操作的投资决策"。

### 三层架构
```
页面层（UI/展示）
    ↓
分析层（智能逻辑）
    ↓
指标层（数据基础）
```

### 成功标志
- ✅ 能自动解释"为什么涨/为什么跌"
- ✅ 能识别市场主线和阶段
- ✅ 能提前识别启动和衰退信号
- ✅ 能给出明确的买卖建议

---

## 🧱 第1层：指标层（数据基础）

### 1.1 已有数据（可直接使用）

| 数据类型 | 具体内容 | 状态 | 来源 |
|---------|---------|------|------|
| 市场异动 | 涨停池/炸板池/跌停池 | ✅ | akshare |
| 资金流向 | 主力净流入/机构持仓 | ✅ | akshare |
| K线数据 | daily OHLCV | ✅ | akshare |
| 龙虎榜 | 明细/汇总 | ✅ | akshare |
| 连板信息 | 连板序列 | ✅ | 可计算 |
| 行业分类 | 申万一级/二级 | ✅ | akshare |

### 1.2 新增数据需求（关键）

#### ① 事件类数据表

```sql
-- 新闻事件表
CREATE TABLE event_news (
    id INT PRIMARY KEY,
    code VARCHAR(10),
    date DATE,
    title VARCHAR(500),
    content TEXT,
    source VARCHAR(50),  -- '公告' / '新闻' / '政策'
    category VARCHAR(50), -- '业绩' / '订单' / '融资' / '政策'
    sentiment INT,        -- -1(负面) / 0(中性) / 1(正面)
    impact_score FLOAT,   -- 0-100，AI评分
    created_at TIMESTAMP
);

-- 公告事件表
CREATE TABLE event_announcement (
    id INT PRIMARY KEY,
    code VARCHAR(10),
    date DATE,
    title VARCHAR(500),
    type VARCHAR(50),     -- '定增' / '订单' / '业绩' / '融资'
    amount FLOAT,
    created_at TIMESTAMP
);

-- 情绪热度表
CREATE TABLE event_sentiment (
    id INT PRIMARY KEY,
    code VARCHAR(10),
    date DATE,
    baidu_index INT,      -- 百度指数
    xueqiu_heat INT,      -- 雪球热度
    weibo_mention INT,    -- 微博提及
    created_at TIMESTAMP
);

-- AI识别的题材标签
CREATE TABLE event_ai_tags (
    id INT PRIMARY KEY,
    code VARCHAR(10),
    date DATE,
    tag VARCHAR(100),     -- '芯片' / '新能源' / '医药'
    confidence FLOAT,     -- 0-1
    source VARCHAR(50),   -- '新闻' / '公告' / '舆情'
    created_at TIMESTAMP
);
```

#### ② 题材聚类数据表

```sql
-- 题材词汇库
CREATE TABLE concept_vocabulary (
    id INT PRIMARY KEY,
    concept_name VARCHAR(100),  -- '芯片' / '新能源'
    keywords TEXT,              -- 逗号分隔的关键词
    related_stocks TEXT,        -- 相关股票代码
    category VARCHAR(50),       -- '产业' / '政策' / '热点'
    created_at TIMESTAMP
);

-- 每日题材聚类结果
CREATE TABLE concept_cluster_daily (
    id INT PRIMARY KEY,
    date DATE,
    concept_name VARCHAR(100),
    stocks_in_concept TEXT,     -- 该题材包含的股票
    strength_score FLOAT,       -- 强度评分 0-100
    diffusion_score FLOAT,      -- 扩散度 0-100
    consistency_score FLOAT,    -- 一致性 0-100
    status VARCHAR(50),         -- '启动' / '发酵' / '衰退'
    created_at TIMESTAMP
);
```

#### ③ 因果链结果表

```sql
-- 因果链分析结果
CREATE TABLE cause_chain (
    id INT PRIMARY KEY,
    code VARCHAR(10),
    date DATE,
    cause_news VARCHAR(500),    -- 新闻原因
    cause_board VARCHAR(500),   -- 板块原因
    cause_fund FLOAT,           -- 资金净流入
    cause_emotion VARCHAR(500), -- 情绪原因
    cause_technical VARCHAR(500), -- 技术原因
    primary_cause VARCHAR(100), -- 主因
    confidence FLOAT,           -- 整体置信度
    explanation TEXT,           -- 一句话解释
    created_at TIMESTAMP
);
```

### 1.3 数据更新频率

| 数据类型 | 更新频率 | 优先级 |
|---------|---------|--------|
| 涨停池/炸板池 | 实时 | P0 |
| 主力流入 | 日终 | P0 |
| 新闻/公告 | 实时 | P0 |
| 龙虎榜 | 日终 | P1 |
| 题材聚类 | 日终 | P1 |
| 因果链 | 日终 | P1 |

---

## 🔍 第2层：分析层（智能逻辑）

### 2.1 模块1：市场情绪引擎

#### 核心逻辑

```python
class MarketSentimentEngine:
    """市场情绪分析引擎"""
    
    def calculate_sentiment_score(self, date):
        """
        计算市场情绪评分（0-100）
        
        指标组成：
        - 涨停数量（40%）
        - 炸板数量（20%）
        - 高位炸板数量（15%）
        - 板块一致性（15%）
        - 首板集中度（10%）
        """
        
        # 1. 涨停强度
        limit_up_count = self.get_limit_up_count(date)
        limit_up_score = min(100, limit_up_count / 50 * 100)  # 50只为满分
        
        # 2. 炸板恐慌度
        board_break_count = self.get_board_break_count(date)
        board_break_score = min(100, board_break_count / 30 * 100)
        
        # 3. 高位炸板（主线是否断板）
        high_position_breaks = self.get_high_position_breaks(date)
        high_break_score = min(100, high_position_breaks / 10 * 100)
        
        # 4. 板块一致性（是否有抱团）
        board_consistency = self.calculate_board_consistency(date)
        consistency_score = board_consistency * 100
        
        # 5. 首板集中度（是否新周期）
        first_board_concentration = self.get_first_board_concentration(date)
        concentration_score = first_board_concentration * 100
        
        # 综合评分
        sentiment_score = (
            limit_up_score * 0.40 -
            board_break_score * 0.20 -
            high_break_score * 0.15 +
            consistency_score * 0.15 +
            concentration_score * 0.10
        )
        
        return {
            "sentiment_score": sentiment_score,
            "stage": self.classify_stage(sentiment_score),
            "components": {
                "limit_up": limit_up_score,
                "board_break": board_break_score,
                "high_break": high_break_score,
                "consistency": consistency_score,
                "concentration": concentration_score,
            }
        }
    
    def classify_stage(self, score):
        """
        分类市场阶段
        
        100-80: 主升浪（强势）
        80-60: 发酵期（活跃）
        60-40: 震荡期（平衡）
        40-20: 冰点期（低迷）
        20-0: 退潮期（危险）
        """
        if score >= 80:
            return "主升浪"
        elif score >= 60:
            return "发酵期"
        elif score >= 40:
            return "震荡期"
        elif score >= 20:
            return "冰点期"
        else:
            return "退潮期"
```

#### 输出示例

```json
{
    "date": "2024-12-08",
    "sentiment_score": 72.5,
    "stage": "发酵期",
    "interpretation": "市场处于发酵期，涨停数量充足，但炸板开始增加，需要关注主线是否能继续扩散",
    "components": {
        "limit_up_count": 45,
        "board_break_count": 12,
        "high_position_breaks": 3,
        "board_consistency": 0.65,
        "first_board_concentration": 0.58
    }
}
```

---

### 2.2 模块2：题材驱动引擎（重点）

#### 核心逻辑

```python
class ConceptDrivingEngine:
    """题材驱动分析引擎"""
    
    def analyze_concept_strength(self, concept_name, date):
        """
        分析题材强度
        
        强度 = 涨停数 × 权重1 + 成交额 × 权重2 + 资金净流入 × 权重3
        """
        
        # 获取该题材的所有股票
        stocks = self.get_concept_stocks(concept_name)
        
        # 1. 涨停数量
        limit_up_stocks = self.get_limit_up_stocks(stocks, date)
        limit_up_score = len(limit_up_stocks) / len(stocks) * 100
        
        # 2. 成交额
        total_volume = sum([self.get_volume(code, date) for code in stocks])
        volume_score = min(100, total_volume / 1e9 * 100)  # 10亿为基准
        
        # 3. 资金净流入
        total_inflow = sum([self.get_inflow(code, date) for code in stocks])
        inflow_score = min(100, total_inflow / 1e8 * 100)  # 1亿为基准
        
        # 综合强度
        strength = (
            limit_up_score * 0.50 +
            volume_score * 0.30 +
            inflow_score * 0.20
        )
        
        return strength
    
    def analyze_concept_diffusion(self, concept_name, date):
        """
        分析题材扩散度（是否发酵）
        
        扩散度 = 次龙数量 + 新首板数量 + 次日溢价
        """
        
        stocks = self.get_concept_stocks(concept_name)
        
        # 1. 次龙数量（连板数2-3的股票）
        secondary_dragons = [
            code for code in stocks
            if 2 <= self.get_consecutive_limit_ups(code, date) <= 3
        ]
        secondary_count = len(secondary_dragons)
        
        # 2. 新首板数量（今日首次涨停）
        new_first_boards = [
            code for code in stocks
            if self.is_first_limit_up(code, date)
        ]
        new_first_count = len(new_first_boards)
        
        # 3. 次日溢价（今日涨停，明日高开幅度）
        next_day_premium = self.calculate_next_day_premium(stocks, date)
        
        # 综合扩散度
        diffusion = (
            secondary_count * 10 +
            new_first_count * 15 +
            next_day_premium * 5
        )
        
        return min(100, diffusion)
    
    def analyze_concept_consistency(self, concept_name, date):
        """
        分析题材一致性（危险信号）
        
        一致性 = 同题材涨停占比
        
        > 80%: 极度一致，容易死
        60-80%: 高度一致，有风险
        40-60%: 正常一致
        < 40%: 低一致，可能分化
        """
        
        stocks = self.get_concept_stocks(concept_name)
        limit_up_stocks = self.get_limit_up_stocks(stocks, date)
        
        consistency = len(limit_up_stocks) / len(stocks)
        
        if consistency > 0.80:
            risk_level = "极高"
        elif consistency > 0.60:
            risk_level = "高"
        elif consistency > 0.40:
            risk_level = "中"
        else:
            risk_level = "低"
        
        return {
            "consistency": consistency,
            "risk_level": risk_level,
            "interpretation": f"该题材一致性{consistency*100:.1f}%，{risk_level}风险"
        }
    
    def identify_concept_stage(self, concept_name, date):
        """
        识别题材所处阶段
        
        启动期: 强度上升，扩散度低
        发酵期: 强度高，扩散度高
        衰退期: 强度下降，一致性过高
        """
        
        strength = self.analyze_concept_strength(concept_name, date)
        diffusion = self.analyze_concept_diffusion(concept_name, date)
        consistency = self.analyze_concept_consistency(concept_name, date)["consistency"]
        
        # 判断阶段
        if strength > 70 and diffusion < 40:
            stage = "启动期"
        elif strength > 70 and diffusion > 40:
            stage = "发酵期"
        elif strength < 50 or consistency > 0.80:
            stage = "衰退期"
        else:
            stage = "平衡期"
        
        return {
            "stage": stage,
            "strength": strength,
            "diffusion": diffusion,
            "consistency": consistency
        }
```

#### 输出示例

```json
{
    "concept": "芯片",
    "date": "2024-12-08",
    "analysis": {
        "strength": 78.5,
        "diffusion": 62.3,
        "consistency": 0.72,
        "stage": "发酵期",
        "interpretation": "芯片题材处于发酵期，强度高，扩散良好，但一致性偏高，需要警惕衰退风险"
    }
}
```

---

### 2.3 模块3：龙头智能跟踪

#### 核心逻辑

```python
class LeaderHealthTracking:
    """龙头健康度跟踪"""
    
    def calculate_leader_health_score(self, code, date):
        """
        计算龙头健康度（0-100）
        
        指标：
        - 换手强弱（20%）
        - 成交额趋势（20%）
        - 主力资金方向（20%）
        - 是否强于指数（20%）
        - 是否走独立行情（20%）
        """
        
        # 1. 换手强弱（换手率 > 15% 为强）
        turnover = self.get_turnover(code, date)
        turnover_score = min(100, turnover / 15 * 100)
        
        # 2. 成交额趋势（过去5天是否上升）
        volume_trend = self.get_volume_trend(code, date, days=5)
        volume_score = volume_trend * 100  # -1 到 1 之间
        
        # 3. 主力资金方向（净流入为正）
        inflow = self.get_inflow(code, date)
        inflow_score = 100 if inflow > 0 else 0
        
        # 4. 是否强于指数
        stock_return = self.get_return(code, date)
        index_return = self.get_index_return(date)
        outperform_score = 100 if stock_return > index_return else 0
        
        # 5. 是否走独立行情
        correlation = self.get_board_correlation(code, date)
        independence_score = (1 - correlation) * 100
        
        # 综合评分
        health_score = (
            turnover_score * 0.20 +
            volume_score * 0.20 +
            inflow_score * 0.20 +
            outperform_score * 0.20 +
            independence_score * 0.20
        )
        
        return {
            "health_score": health_score,
            "status": self.classify_health_status(health_score),
            "components": {
                "turnover": turnover_score,
                "volume_trend": volume_score,
                "inflow": inflow_score,
                "outperform": outperform_score,
                "independence": independence_score
            }
        }
    
    def classify_health_status(self, score):
        """
        分类龙头健康状态
        
        80-100: 非常健康，可以追
        60-80: 健康，可以参与
        40-60: 一般，谨慎参与
        20-40: 虚弱，不建议参与
        0-20: 极度虚弱，要回避
        """
        if score >= 80:
            return "非常健康"
        elif score >= 60:
            return "健康"
        elif score >= 40:
            return "一般"
        elif score >= 20:
            return "虚弱"
        else:
            return "极度虚弱"
    
    def check_board_leadership(self, code, date):
        """
        检查龙头是否能带动板块
        
        指标：
        - 是否有跟涨股（板块联动）
        - 跟涨比例
        - 是否有补涨股
        """
        
        board = self.get_board(code)
        board_stocks = self.get_board_stocks(board)
        
        # 跟涨股数量
        follow_stocks = [
            stock for stock in board_stocks
            if self.get_return(stock, date) > 0
        ]
        follow_ratio = len(follow_stocks) / len(board_stocks)
        
        # 补涨股（同题材中龙头已连板，该股才首板）
        concept = self.get_concept(code)
        concept_stocks = self.get_concept_stocks(concept)
        
        leader_consecutive = self.get_consecutive_limit_ups(code, date)
        
        supplement_stocks = [
            stock for stock in concept_stocks
            if self.is_first_limit_up(stock, date) and
               self.get_consecutive_limit_ups(stock, date) == 1 and
               leader_consecutive >= 2
        ]
        
        return {
            "follow_ratio": follow_ratio,
            "follow_count": len(follow_stocks),
            "supplement_count": len(supplement_stocks),
            "can_drive_board": follow_ratio > 0.60,
            "has_supplement": len(supplement_stocks) > 0
        }
```

#### 输出示例

```json
{
    "code": "000001",
    "date": "2024-12-08",
    "leader_analysis": {
        "health_score": 82.5,
        "status": "非常健康",
        "board_leadership": {
            "follow_ratio": 0.72,
            "follow_count": 18,
            "supplement_count": 5,
            "can_drive_board": true,
            "has_supplement": true
        },
        "interpretation": "龙头非常健康，能有效带动板块，存在补涨机会"
    }
}
```

---

### 2.4 模块4：异动解释引擎（核心）

#### 核心逻辑

```python
class AnomalyExplanationEngine:
    """异动解释引擎 - 自动生成'为什么涨/跌'"""
    
    def explain_stock_movement(self, code, date):
        """
        完整的因果链解释
        
        流程：
        1. 找当天的所有事件
        2. 给每个事件打标签
        3. 判断事件影响力
        4. 构造因果链
        5. 输出一句话解释
        """
        
        # Step 1: 收集所有事件
        events = self.collect_events(code, date)
        
        # Step 2: 给事件打标签和评分
        tagged_events = []
        for event in events:
            tagged_event = {
                "type": self.classify_event_type(event),  # 新闻/公告/板块/情绪
                "content": event["content"],
                "impact_score": self.calculate_event_impact(event, code, date),
                "confidence": self.calculate_confidence(event)
            }
            tagged_events.append(tagged_event)
        
        # Step 3: 排序事件（按影响力）
        sorted_events = sorted(tagged_events, key=lambda x: x["impact_score"], reverse=True)
        
        # Step 4: 构造因果链
        cause_chain = {
            "primary_cause": sorted_events[0] if sorted_events else None,
            "secondary_causes": sorted_events[1:3] if len(sorted_events) > 1 else [],
            "contributing_factors": sorted_events[3:] if len(sorted_events) > 3 else []
        }
        
        # Step 5: 生成解释
        explanation = self.generate_explanation(code, date, cause_chain)
        
        return {
            "code": code,
            "date": date,
            "events": tagged_events,
            "cause_chain": cause_chain,
            "explanation": explanation,
            "confidence": self.calculate_overall_confidence(cause_chain)
        }
    
    def classify_event_type(self, event):
        """
        事件分类
        
        类型：
        - 新闻（政策/行业/公司）
        - 公告（定增/订单/业绩）
        - 板块异动（同板块涨停）
        - 情绪（热度上升）
        - 技术面（突破/支撑）
        """
        
        keywords = {
            "新闻": ["政策", "行业", "新闻", "公告"],
            "公告": ["定增", "订单", "业绩", "融资"],
            "板块": ["板块", "同涨", "联动"],
            "情绪": ["热度", "关注", "讨论"],
            "技术": ["突破", "支撑", "压力"]
        }
        
        for event_type, kws in keywords.items():
            if any(kw in event.get("content", "") for kw in kws):
                return event_type
        
        return "其他"
    
    def calculate_event_impact(self, event, code, date):
        """
        计算事件影响力（0-100）
        
        因素：
        - 事件类型（新闻最高）
        - 事件时间（当天最高）
        - 市场反应（涨幅）
        - AI评分
        """
        
        impact = 0
        
        # 事件类型权重
        type_weights = {
            "新闻": 40,
            "公告": 35,
            "板块": 25,
            "情绪": 20,
            "技术": 15
        }
        
        event_type = self.classify_event_type(event)
        impact += type_weights.get(event_type, 10)
        
        # 时间权重（当天最高）
        if event.get("date") == date:
            impact += 20
        
        # 市场反应
        stock_return = self.get_return(code, date)
        impact += min(20, stock_return * 10)
        
        # AI评分
        ai_score = event.get("ai_score", 50)
        impact += ai_score * 0.2
        
        return min(100, impact)
    
    def generate_explanation(self, code, date, cause_chain):
        """
        生成一句话解释
        
        格式：
        "今日上涨主要原因：[主因]（[置信度]），
         其次是[次因1]和[次因2]，
         市场情绪[情绪因子]"
        """
        
        primary = cause_chain["primary_cause"]
        secondary = cause_chain["secondary_causes"]
        
        if not primary:
            return "无明显驱动因素"
        
        explanation = f"今日上涨主要原因：{primary['content']}（{primary['impact_score']:.0f}分）"
        
        if secondary:
            secondary_contents = [s["content"] for s in secondary[:2]]
            explanation += f"，其次是{' 和 '.join(secondary_contents)}"
        
        # 添加情绪因子
        sentiment = self.get_market_sentiment(date)
        if sentiment > 70:
            explanation += "，市场情绪高涨"
        elif sentiment < 30:
            explanation += "，市场情绪低迷"
        
        return explanation
    
    def collect_events(self, code, date):
        """收集该股票当天的所有事件"""
        
        events = []
        
        # 新闻事件
        news = self.get_news(code, date)
        events.extend([{"type": "news", "content": n} for n in news])
        
        # 公告事件
        announcements = self.get_announcements(code, date)
        events.extend([{"type": "announcement", "content": a} for a in announcements])
        
        # 板块异动
        board = self.get_board(code)
        board_status = self.get_board_status(board, date)
        if board_status["is_strong"]:
            events.append({
                "type": "board",
                "content": f"所属板块{board}集体走强"
            })
        
        # 情绪热度
        sentiment = self.get_sentiment(code, date)
        if sentiment > 70:
            events.append({
                "type": "sentiment",
                "content": f"市场关注度上升"
            })
        
        return events
```

#### 输出示例

```json
{
    "code": "000001",
    "date": "2024-12-08",
    "explanation": {
        "primary_cause": "存储芯片涨价新闻（85分）",
        "secondary_causes": [
            "芯片板块集体走强（72分）",
            "主力资金净流入3.2亿（68分）"
        ],
        "final_explanation": "今日上涨主要原因：存储芯片涨价新闻（85分），其次是芯片板块集体走强和主力资金净流入3.2亿，市场情绪高涨",
        "confidence": 0.87
    }
}
```

---

### 2.5 模块5：策略决策模块

#### 核心逻辑

```python
class StrategyDecisionModule:
    """策略决策模块 - 生成可操作的建议"""
    
    def identify_startup_pool(self, date):
        """
        识别启动前信号（低位未启动的票）
        
        条件：
        1. 题材强度高（> 70）
        2. 该股无涨停
        3. 无大涨（< 5%）
        4. 资金开始流入
        5. 形态突破
        """
        
        startup_candidates = []
        
        # 获取所有强势题材
        strong_concepts = self.get_strong_concepts(date, threshold=70)
        
        for concept in strong_concepts:
            concept_stocks = self.get_concept_stocks(concept)
            
            for code in concept_stocks:
                # 检查条件
                if (not self.is_limit_up(code, date) and
                    self.get_return(code, date) < 0.05 and
                    self.get_inflow(code, date) > 0 and
                    self.check_technical_breakout(code, date)):
                    
                    startup_candidates.append({
                        "code": code,
                        "concept": concept,
                        "concept_strength": self.get_concept_strength(concept, date),
                        "inflow": self.get_inflow(code, date),
                        "score": self.calculate_startup_score(code, date)
                    })
        
        # 排序
        startup_candidates.sort(key=lambda x: x["score"], reverse=True)
        
        return startup_candidates[:10]  # 返回Top10
    
    def evaluate_board_leader_participation(self, code, date):
        """
        评估板块龙头是否可参与
        
        判断条件：
        1. 龙头健康度 > 60
        2. 板块扩散度 > 50
        3. 一致性 < 80%（不容易死）
        4. 换手正常（10-20%）
        5. 主力流入
        """
        
        board = self.get_board(code)
        
        # 1. 龙头健康度
        health_score = self.calculate_leader_health_score(code, date)["health_score"]
        
        # 2. 板块扩散度
        diffusion = self.analyze_concept_diffusion(board, date)
        
        # 3. 一致性
        consistency = self.analyze_concept_consistency(board, date)["consistency"]
        
        # 4. 换手
        turnover = self.get_turnover(code, date)
        
        # 5. 主力流入
        inflow = self.get_inflow(code, date)
        
        # 综合判断
        can_participate = (
            health_score > 60 and
            diffusion > 50 and
            consistency < 0.80 and
            10 < turnover < 20 and
            inflow > 0
        )
        
        return {
            "can_participate": can_participate,
            "health_score": health_score,
            "diffusion": diffusion,
            "consistency": consistency,
            "turnover": turnover,
            "inflow": inflow,
            "recommendation": "可以参与" if can_participate else "不建议参与"
        }
    
    def identify_strongest_direction(self, date, days=5):
        """
        识别最近最强的方向
        
        依据：过去N天题材热度斜率
        """
        
        concepts = self.get_all_concepts()
        concept_strength_trend = []
        
        for concept in concepts:
            strength_history = [
                self.get_concept_strength(concept, date - timedelta(days=i))
                for i in range(days)
            ]
            
            # 计算斜率（线性回归）
            slope = self.calculate_slope(strength_history)
            
            concept_strength_trend.append({
                "concept": concept,
                "current_strength": strength_history[0],
                "slope": slope,
                "trend": "上升" if slope > 0 else "下降"
            })
        
        # 排序
        concept_strength_trend.sort(key=lambda x: x["slope"], reverse=True)
        
        return concept_strength_trend[:5]  # 返回Top5
    
    def identify_weakening_direction(self, date):
        """
        识别要走弱的方向（提前调仓）
        
        危险信号：
        1. 题材强度下降
        2. 龙头断板
        3. 高位炸板增加
        4. 一致性 > 80%
        """
        
        weakening_concepts = []
        
        concepts = self.get_all_concepts()
        
        for concept in concepts:
            # 1. 强度下降
            strength_today = self.get_concept_strength(concept, date)
            strength_yesterday = self.get_concept_strength(concept, date - timedelta(days=1))
            strength_declining = strength_today < strength_yesterday
            
            # 2. 龙头断板
            leader = self.get_concept_leader(concept, date)
            leader_broken = self.is_limit_up(leader, date) == False
            
            # 3. 高位炸板
            high_breaks = self.get_high_position_breaks(concept, date)
            high_breaks_increasing = high_breaks > 2
            
            # 4. 一致性过高
            consistency = self.analyze_concept_consistency(concept, date)["consistency"]
            consistency_too_high = consistency > 0.80
            
            # 计算危险度
            danger_score = (
                (1 if strength_declining else 0) * 25 +
                (1 if leader_broken else 0) * 30 +
                (1 if high_breaks_increasing else 0) * 25 +
                (1 if consistency_too_high else 0) * 20
            )
            
            if danger_score > 0:
                weakening_concepts.append({
                    "concept": concept,
                    "danger_score": danger_score,
                    "signals": {
                        "strength_declining": strength_declining,
                        "leader_broken": leader_broken,
                        "high_breaks_increasing": high_breaks_increasing,
                        "consistency_too_high": consistency_too_high
                    }
                })
        
        # 排序
        weakening_concepts.sort(key=lambda x: x["danger_score"], reverse=True)
        
        return weakening_concepts[:5]  # 返回Top5
    
    def generate_tomorrow_strategy(self, date):
        """
        生成明日应对策略
        
        基于：
        1. 市场情绪阶段
        2. 龙头健康度
        3. 主线题材变化
        
        输出：观望 / 上车 / 打板 / 不接力
        """
        
        # 获取关键指标
        sentiment = self.calculate_sentiment_score(date)["sentiment_score"]
        stage = self.calculate_sentiment_score(date)["stage"]
        
        main_concept = self.get_main_concept(date)
        main_health = self.calculate_leader_health_score(
            self.get_concept_leader(main_concept, date), date
        )["health_score"]
        
        main_diffusion = self.analyze_concept_diffusion(main_concept, date)
        
        # 决策逻辑
        if stage == "主升浪" and main_health > 70:
            strategy = "上车"
            reason = "市场处于主升浪，龙头健康，可以上车"
        elif stage == "发酵期" and main_diffusion > 60:
            strategy = "打板"
            reason = "题材发酵良好，可以参与打板"
        elif stage == "冰点期" or stage == "退潮期":
            strategy = "观望"
            reason = "市场处于冰点或退潮，建议观望"
        elif main_health < 50:
            strategy = "不接力"
            reason = "龙头虚弱，不建议接力"
        else:
            strategy = "观望"
            reason = "市场处于平衡期，建议观望"
        
        return {
            "date": date,
            "strategy": strategy,
            "reason": reason,
            "confidence": self.calculate_strategy_confidence(sentiment, main_health, main_diffusion),
            "key_indicators": {
                "sentiment": sentiment,
                "stage": stage,
                "main_concept": main_concept,
                "main_health": main_health,
                "main_diffusion": main_diffusion
            }
        }
```

#### 输出示例

```json
{
    "date": "2024-12-08",
    "strategies": {
        "startup_pool": [
            {
                "code": "000123",
                "concept": "芯片",
                "concept_strength": 78.5,
                "inflow": 2500000,
                "score": 82.3,
                "recommendation": "低位启动信号，可关注"
            }
        ],
        "strongest_direction": [
            {
                "concept": "芯片",
                "current_strength": 78.5,
                "slope": 12.3,
                "trend": "上升",
                "recommendation": "最强方向，优先参与"
            }
        ],
        "weakening_direction": [
            {
                "concept": "房地产",
                "danger_score": 75,
                "signals": {
                    "strength_declining": true,
                    "leader_broken": true,
                    "consistency_too_high": true
                },
                "recommendation": "提前调仓，规避风险"
            }
        ],
        "tomorrow_strategy": {
            "strategy": "上车",
            "reason": "市场处于主升浪，龙头健康，可以上车",
            "confidence": 0.82
        }
    }
}
```

---

## 🎨 第3层：页面层（UI展示）

### 3.1 页面1：智能复盘首页

```
┌─────────────────────────────────────────────────────┐
│           📊 智能复盘首页 - 2024-12-08              │
├─────────────────────────────────────────────────────┤
│                                                     │
│  【市场状态】                                       │
│  ┌─────────────────────────────────────────────┐  │
│  │ 情绪评分：72.5/100  |  阶段：发酵期          │  │
│  │ 涨停数：45只  |  炸板数：12只  |  高位炸板：3只 │  │
│  │ 板块一致性：65%  |  首板集中度：58%          │  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
│  【主线识别】                                       │
│  ┌─────────────────────────────────────────────┐  │
│  │ 主线：芯片 (强度：78.5/100)                  │  │
│  │ 副线：新能源 (强度：65.2/100)                │  │
│  │ 启动：医药 (强度：52.1/100)                  │  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
│  【龙头追踪】                                       │
│  ┌─────────────────────────────────────────────┐  │
│  │ 芯片龙头：000001 (健康度：82.5/100)          │  │
│  │ 状态：非常健康 ✅  |  能带动板块：是          │  │
│  │ 补涨机会：5只  |  建议：可以参与             │  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
│  【发酵检测】                                       │
│  ┌─────────────────────────────────────────────┐  │
│  │ 芯片题材扩散度：62.3/100 (良好)              │  │
│  │ 次龙数量：8只  |  新首板：5只  |  次日溢价：2.3% │  │
│  │ 一致性：72% (中等风险)  |  建议：继续关注     │  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
│  【明日建议】                                       │
│  ┌─────────────────────────────────────────────┐  │
│  │ 策略：上车 🚀                                │  │
│  │ 原因：市场处于主升浪，龙头健康，可以上车      │  │
│  │ 置信度：82%  |  风险等级：中等                │  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 3.2 页面2：题材大脑

```
┌─────────────────────────────────────────────────────┐
│           [object Object]- 主线识别中心                 │
├─────────────────────────────────────────────────────┤
│                                                     │
│  【题材排序】(按强度)                               │
│  ┌─────────────────────────────────────────────┐  │
│  │ 1. 芯片        强度：78.5  扩散：62.3  [发酵期] │  │
│  │ 2. 新能源      强度：65.2  扩散：45.1  [启动期] │  │
│  │ 3. 医药        强度：52.1  扩散：38.2  [启动期] │  │
│  │ 4. 房地产      强度：35.2  扩散：22.1  [衰退期] │  │
│  │ 5. 消费        强度：28.5  扩散：15.3  [衰退期] │  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
│  【芯片题材详情】(点击展开)                          │
│  ┌─────────────────────────────────────────────┐  │
│  │ 强度演变：[启动] → [发酵] → [衰退]            │  │
│  │ 过去5天强度：45 → 52 → 65 → 78 → 78.5 (↗)   │  │
│  │                                             │  │
│  │ 龙头链条：                                   │  │
│  │ ├─ 龙头：000001 (连板3) [健康度：82.5]      │  │
│  │ ├─ 次龙：000002 (连板2) [健康度：71.2]      │  │
│  │ ├─ 次龙：000003 (连板2) [健康度：68.5]      │  │
│  │ └─ 补涨：000004 (首板)  [可参与]            │  │
│  │                                             │  │
│  │ 成分股涨停分布：                              │  │
│  │ ├─ 涨停：12只 (60%)                         │  │
│  │ ├─ 大涨：5只 (25%)                          │  │
│  │ └─ 平稳：3只 (15%)                          │  │
│  │                                             │  │
│  │ 风险评估：                                   │  │
│  │ ├─ 一致性：72% (中等风险)                   │  │
│  │ ├─ 高位炸板：2只 (可控)                     │  │
│  │ └─ 建议：继续关注，警惕衰退                 │  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 3.3 页面3：龙头卡片

```
┌─────────────────────────────────────────────────────┐
│         🏆 龙头卡片 - 000001 平安银行                │
├─────────────────────────────────────────────────────┤
│                                                     │
│  【基本信息】                                       │
│  ├─ 代码：000001  |  名称：平安银行                 │
│  ├─ 所属题材：芯片  |  所属板块：金融               │
│  └─ 当前价格：25.30  |  涨跌幅：+10.05%            │
│                                                     │
│  【连板历史】                                       │
│  ├─ 当前连板：3板                                  │
│  ├─ 涨停序列：2024-12-06 → 2024-12-07 → 2024-12-08 │
│  └─ 首板日期：2024-12-06                           │
│                                                     │
│  【主力流入】                                       │
│  ├─ 今日净流入：3.2亿元  (强势)                    │
│  ├─ 5日净流入：12.5亿元  (持续)                    │
│  └─ 10日净流入：18.3亿元  (稳定)                   │
│                                                     │
│  【健康度评估】                                     │
│  ├─ 总体健康度：82.5/100  [非常健康]              │
│  ├─ 换手强度：18.5%  [强]                         │
│  ├─ 成交额趋势：↗ (上升)                          │
│  ├─ 资金方向：净流入  [正面]                      │
│  ├─ 相对强度：强于指数  [正面]                    │
│  └─ 独立性：与板块低相关  [正面]                  │
│                                                     │
│  【板块带动力】                                     │
│  ├─ 能带动板块：是 ✅                             │
│  ├─ 板块跟涨率：72%  [高]                         │
│  ├─ 补涨机会：5只  [充足]                         │
│  └─ 建议：可以参与                                │
│                                                     │
│  【上涨原因解释】                                   │
│  ├─ 主因：存储芯片涨价新闻  (85分)                │
│  ├─ 次因：芯片板块集体走强  (72分)                │
│  ├─ 次因：主力资金净流入  (68分)                  │
│  └─ 完整解释：                                     │
│    "今日上涨主要原因：存储芯片涨价新闻（85分），   │
│     其次是芯片板块集体走强和主力资金净流入3.2亿，  │
│     市场情绪高涨"                                  │
│                                                     │
│  【风险评估】                                       │
│  ├─ 风险等级：中等  ⚠️                            │
│  ├─ 主要风险：连板数过多，容易炸板                │
│  ├─ 高位炸板概率：35%                             │
│  └─ 建议：谨慎追高，可考虑分批出局                │
│                                                     │
│  【明日预测】                                       │
│  ├─ 预测涨跌：可能高开后震荡                      │
│  ├─ 建议操作：观望或分批出局                      │
│  └─ 关键价位：24.50（支撑）/ 26.00（压力）       │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 3.4 页面4：个股上涨原因解释

```
┌─────────────────────────────────────────────────────┐
│        📈 上涨原因解释 - 000001 平安银行             │
├─────────────────────────────────────────────────────┤
│                                                     │
│  【完整因果链】                                     │
│                                                     │
│  新闻事件                                           │
│  ├─ 存储芯片涨价新闻  (2024-12-08)                 │
│  │  影响力：85/100  |  置信度：92%                 │
│  │  内容：全球存储芯片价格上涨15%...               │
│  └─ 相关性：直接相关                               │
│       ↓                                             │
│  板块异动                                           │
│  ├─ 芯片板块集体走强  (2024-12-08)                 │
│  │  涨停数：12只  |  平均涨幅：+8.5%               │
│  │  板块指数：+7.2%                                │
│  └─ 相关性：间接相关                               │
│       ↓                                             │
│  资金驱动                                           │
│  ├─ 主力资金净流入  (2024-12-08)                   │
│  │  净流入：3.2亿元  |  机构持仓增加               │
│  │  成交额：12.5亿元  |  换手率：18.5%             │
│  └─ 相关性：直接相关                               │
│       ↓                                             │
│  情绪驱动                                           │
│  ├─ 市场情绪高涨  (2024-12-08)                     │
│  │  百度指数：↑ 35%  |  雪球热度：↑ 28%            │
│  │  微博提及：↑ 42%  |  讨论热度：高               │
│  └─ 相关性：间接相关                               │
│       ↓                                             │
│  个股上涨                                           │
│  └─ 000001 平安银行 +10.05%                        │
│                                                     │
│  【因素权重分析】                                   │
│  ┌─────────────────────────────────────────────┐  │
│  │ 新闻驱动：35%  ████████░░░░░░░░░░░░░░░░░░░░  │  │
│  │ 板块驱动：25%  ██████░░░░░░░░░░░░░░░░░░░░░░  │  │
│  │ 资金驱动：25%  ██████░░░░░░░░░░░░░░░░░░░░░░  │  │
│  │ 情绪驱动：15%  ███░░░░░░░░░░░░░░░░░░░░░░░░░  │  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
│  【置信度评估】                                     │
│  ├─ 整体置信度：87%  [很高]                       │
│  ├─ 新闻置信度：92%  [极高]                       │
│  ├─ 板块置信度：85%  [高]                         │
│  ├─ 资金置信度：88%  [高]                         │
│  └─ 情绪置信度：72%  [中等]                       │
│                                                     │
│  【最终结论】                                       │
│  ┌─────────────────────────────────────────────┐  │
│  │ 今日上涨主要原因：存储芯片涨价新闻（85分）      │
│  │ 其次是芯片板块集体走强和主力资金净流入3.2亿，   │
│  │ 市场情绪高涨。整体来看，上涨具有较强的基本面    │
│  │ 支撑，但需要警惕高位炸板风险。                  │
│  └─────────────────────────────────────────────┘  │
│                                                     │
└─────────────────────────────────────────────────────┘
```

---

## 🔄 数据流向图

```
┌─────────────────────────────────────────────────────────────┐
│                      数据采集层                              │
│  新闻 | 公告 | 龙虎榜 | K线 | 资金 | 热度 | 板块异动         │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│                      指标计算层                              │
│  涨停池 | 炸板池 | 连板序列 | 题材聚类 | 因果链 | 情绪评分   │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│                      分析引擎层                              │
│  情绪引擎 | 题材引擎 | 龙头引擎 | 解释引擎 | 策略引擎         │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│                      决策输出层                              │
│  首页 | 题材大脑 | 龙头卡片 | 原因解释 | 策略建议             │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 实现优先级

### Phase 1：基础设施（第1-2周）

- [ ] 建立数据库表结构
- [ ] 实现数据采集管道
- [ ] 实现指标计算层

### Phase 2：核心引擎（第3-4周）

- [ ] 实现市场情绪引擎
- [ ] 实现题材驱动引擎
- [ ] 实现龙头跟踪引擎

### Phase 3：智能分析（第5-6周）

- [ ] 实现异动解释引擎
- [ ] 实现策略决策模块
- [ ] 实现因果链构造

### Phase 4：前端展示（第7-8周）

- [ ] 实现首页展示
- [ ] 实现题材大脑
- [ ] 实现龙头卡片
- [ ] 实现原因解释页面

---

## 🎯 成功指标

| 指标 | 目标 | 验证方式 |
|------|------|---------|
| 解释准确率 | > 85% | 与实际涨跌对比 |
| 启动信号准确率 | > 75% | 与后续涨停对比 |
| 龙头健康度准确率 | > 80% | 与后续走势对比 |
| 系统响应时间 | < 5秒 | 性能测试 |
| 用户满意度 | > 4/5 | 用户反馈 |

---

## 🚀 总结

这个系统的核心价值在于：

✅ **从数据到决策** - 不是列表，是可操作的建议  
✅ **自动化解释** - 自动回答"为什么涨/跌"  
✅ **提前预警** - 识别启动和衰退信号  
✅ **智能跟踪** - 龙头健康度实时监控  
✅ **策略指导** - 明确的买卖建议  

这就是你想要的"能自动解释市场和个股行为"的系统。


