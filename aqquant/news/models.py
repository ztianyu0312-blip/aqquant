"""
新闻-题材-股票关联系统数据模型
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from datetime import datetime
import json


@dataclass
class NewsItem:
    """新闻条目"""
    id: str  # 唯一标识
    source: str  # 数据源：cninfo|cailianpress|eastmoney|sina
    title: str  # 标题
    content: str  # 内容摘要
    publish_time: datetime  # 发布时间
    url: str = ""  # 原文链接
    keywords: List[str] = field(default_factory=list)  # NLP提取的关键词
    related_stocks: List[str] = field(default_factory=list)  # 相关股票代码
    related_themes: List[str] = field(default_factory=list)  # 相关题材标签
    sentiment: float = 0.0  # 情感分析：-1（负面）到 +1（正面）
    heat_score: float = 0.0  # 新闻热度：0-100
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['publish_time'] = self.publish_time.isoformat()
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> NewsItem:
        data_copy = data.copy()
        if isinstance(data_copy.get('publish_time'), str):
            data_copy['publish_time'] = datetime.fromisoformat(data_copy['publish_time'])
        if isinstance(data_copy.get('created_at'), str):
            data_copy['created_at'] = datetime.fromisoformat(data_copy['created_at'])
        if isinstance(data_copy.get('updated_at'), str):
            data_copy['updated_at'] = datetime.fromisoformat(data_copy['updated_at'])
        return cls(**data_copy)


@dataclass
class ThemeInfo:
    """题材信息"""
    theme_id: str  # 题材ID：chip|new_energy|biotech等
    theme_name: str  # 题材名称：芯片|新能源|生物医药等
    category: str  # 分类：industry|concept|event|policy
    description: str = ""  # 描述
    keywords: List[str] = field(default_factory=list)  # 关键词列表
    related_industries: List[str] = field(default_factory=list)  # 相关行业（申万代码）
    heat_score: float = 0.0  # 当前热度：0-100
    trend: str = "stable"  # 趋势：rising|stable|falling
    first_mention_date: Optional[datetime] = None  # 首次提及时间
    last_mention_date: Optional[datetime] = None  # 最后提及时间
    mention_count: int = 0  # 提及次数（近7天）
    related_news_count: int = 0  # 相关新闻数
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if self.first_mention_date:
            data['first_mention_date'] = self.first_mention_date.isoformat()
        if self.last_mention_date:
            data['last_mention_date'] = self.last_mention_date.isoformat()
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data


@dataclass
class ThemeStockRelation:
    """题材-股票关联关系"""
    relation_id: str  # 关联ID
    theme_id: str  # 题材ID
    stock_code: str  # 股票代码
    stock_name: str = ""  # 股票名称
    relation_strength: float = 0.5  # 关联强度：0-1
    is_leader: bool = False  # 是否为龙头
    leader_reason: str = ""  # 龙头原因
    mention_count: int = 0  # 在新闻中提及次数
    first_mention_date: Optional[datetime] = None  # 首次提及时间
    last_mention_date: Optional[datetime] = None  # 最后提及时间
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if self.first_mention_date:
            data['first_mention_date'] = self.first_mention_date.isoformat()
        if self.last_mention_date:
            data['last_mention_date'] = self.last_mention_date.isoformat()
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data


@dataclass
class ThemeAnalysisResult:
    """题材综合分析结果"""
    theme_id: str
    theme_name: str
    heat_score: float  # 综合热度：0-100
    trend: str  # 趋势：rising|stable|falling
    sentiment: float  # 情感倾向：-1到+1
    news_count_7d: int  # 近7天新闻数
    news_count_30d: int  # 近30天新闻数
    related_stocks: List[Dict[str, Any]] = field(default_factory=list)  # 相关股票列表
    leaders: List[Dict[str, Any]] = field(default_factory=list)  # 龙头股票
    potential_movers: List[Dict[str, Any]] = field(default_factory=list)  # 可能跟风股票
    catalysts: List[str] = field(default_factory=list)  # 催化剂
    risk_level: str = "medium"  # 风险等级：low|medium|high
    analysis_time: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['analysis_time'] = self.analysis_time.isoformat()
        return data


@dataclass
class StockThemeProfile:
    """股票的题材档案"""
    stock_code: str
    stock_name: str
    current_themes: List[str] = field(default_factory=list)  # 当前相关题材
    theme_strength: Dict[str, float] = field(default_factory=dict)  # 题材关联强度
    is_leader_of: List[str] = field(default_factory=list)  # 龙头题材
    theme_change_7d: Dict[str, str] = field(default_factory=dict)  # 近7天题材变化
    last_update: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['last_update'] = self.last_update.isoformat()
        return data


