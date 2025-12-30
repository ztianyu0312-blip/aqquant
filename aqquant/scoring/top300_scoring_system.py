"""
Top300 评分系统 - 持仓 × 行业 × 题材 三维评分框架
================================================================
核心思路：
1. 持仓评分：你持有的股票在行业中的表现排名
2. 行业评分：行业本身的强弱势（来自 shenwan.py）
3. 题材评分：题材热度 × 持仓覆盖度
4. 综合评分：三维加权评分，找出最值得关注的机会

输出：
- 持仓排行榜（按综合评分排序）
- 行业机会表（行业强度 × 持仓覆盖度）
- 题材热点表（题材热度 × 持仓参与度）
- 关键指标对标（你的持仓 vs 行业平均 vs 全市场）
"""

from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class StockScore:
    """单只股票评分"""
    code: str
    name: str
    # 持仓维度
    holding_pct: float  # 持仓占比
    holding_days: int  # 持仓天数
    # 行业维度
    industry: str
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


@dataclass
class IndustryOpportunity:
    """行业机会"""
    industry: str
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


@dataclass
class ThemeOpportunity:
    """题材机会"""
    theme: str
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


class Top300ScoringSystem:
    """Top300 评分系统"""
    
    def __init__(self):
        self.stock_scores: Dict[str, StockScore] = {}
        self.industry_opps: Dict[str, IndustryOpportunity] = {}
        self.theme_opps: Dict[str, ThemeOpportunity] = {}
        self.meta: Dict[str, Any] = {}
    
    def score_holdings(
        self,
        holdings: pd.DataFrame,  # 持仓数据：code, name, holding_pct, holding_days
        market_data: pd.DataFrame,  # 市场数据：代码, 名称, 涨跌幅, 主力净流入, 换手率, 成交额
        industry_data: pd.DataFrame,  # 行业数据：行业, 成分数, 净流入, 平均涨跌幅, 热度评分
        themes_map: Dict[str, List[str]],  # 题材映射：{code: [theme1, theme2, ...]}
    ) -> Dict[str, Any]:
        """
        对持仓进行三维评分
        
        Args:
            holdings: 持仓数据
            market_data: 市场数据（全市场快照）
            industry_data: 行业数据（来自 shenwan.py 的 Top10）
            themes_map: 题材映射
        
        Returns:
            {
                "stock_scores": [StockScore, ...],
                "industry_opps": [IndustryOpportunity, ...],
                "theme_opps": [ThemeOpportunity, ...],
                "meta": {...}
            }
        """
        self.meta = {
            "timestamp": datetime.now().isoformat(),
            "holding_count": len(holdings),
            "market_count": len(market_data),
            "industry_count": len(industry_data),
        }
        
        # 1. 准备数据
        holdings = holdings.copy()
        market_data = market_data.copy()
        industry_data = industry_data.copy()
        
        # 2. 数据标准化
        self._normalize_data(market_data, industry_data)
        
        # 3. 为每只持仓股票评分
        self._score_individual_stocks(holdings, market_data, industry_data, themes_map)
        
        # 4. 计算行业机会
        self._calculate_industry_opportunities(industry_data)
        
        # 5. 计算题材机会
        self._calculate_theme_opportunities(themes_map)
        
        return {
            "stock_scores": list(self.stock_scores.values()),
            "industry_opps": list(self.industry_opps.values()),
            "theme_opps": list(self.theme_opps.values()),
            "meta": self.meta,
        }
    
    def _normalize_data(self, market_data: pd.DataFrame, industry_data: pd.DataFrame):
        """数据标准化"""
        # 市场数据转数值
        for col in ["涨跌幅", "主力净流入", "换手率", "成交额"]:
            if col in market_data.columns:
                market_data[col] = pd.to_numeric(market_data[col], errors="coerce").fillna(0)
        
        # 行业数据转数值
        for col in ["净流入", "平均涨跌幅", "热度评分", "涨停率"]:
            if col in industry_data.columns:
                industry_data[col] = pd.to_numeric(industry_data[col], errors="coerce").fillna(0)
    
    def _score_individual_stocks(
        self,
        holdings: pd.DataFrame,
        market_data: pd.DataFrame,
        industry_data: pd.DataFrame,
        themes_map: Dict[str, List[str]],
    ):
        """为每只持仓股票评分"""
        
        # 构建市场数据索引
        market_dict = {}
        for _, row in market_data.iterrows():
            code = str(row.get("代码", "")).strip()
            if code:
                market_dict[code] = row
        
        # 构建行业数据索引
        industry_dict = {}
        for _, row in industry_data.iterrows():
            ind_name = str(row.get("行业", "")).strip()
            if ind_name:
                industry_dict[ind_name] = row
        
        for _, holding in holdings.iterrows():
            code = str(holding.get("code", "")).strip()
            name = str(holding.get("name", "")).strip()
            holding_pct = float(holding.get("holding_pct", 0))
            holding_days = int(holding.get("holding_days", 0))
            
            if not code:
                continue
            
            # 获取市场数据
            market_row = market_dict.get(code)
            if market_row is None:
                continue
            
            price_change = float(market_row.get("涨跌幅", 0))
            inflow = float(market_row.get("主力净流入", 0))
            turnover = float(market_row.get("换手率", 0))
            
            # 获取行业信息（需要从持仓中获取或从市场数据推断）
            industry = str(holding.get("industry", "未分类")).strip()
            
            # 获取行业数据
            industry_row = industry_dict.get(industry)
            
            # 获取题材
            themes = themes_map.get(code, [])
            
            # 计算各维度评分
            holding_score = self._calc_holding_score(holding_pct, holding_days)
            industry_score = self._calc_industry_score(industry_row, market_row, market_data)
            theme_score = self._calc_theme_score(themes, market_data, themes_map)
            
            # 综合评分（加权）
            composite_score = (
                holding_score * 0.3 +  # 持仓维度权重
                industry_score * 0.4 +  # 行业维度权重
                theme_score * 0.3  # 题材维度权重
            )
            
            # 行业排名
            industry_rank, industry_percentile = self._get_industry_rank(
                code, industry, market_data, industry_row
            )
            
            # 生成信号
            signal, reason = self._generate_signal(
                composite_score, holding_score, industry_score, theme_score,
                price_change, inflow
            )
            
            # 题材热度平均值
            theme_heat = self._calc_avg_theme_heat(themes, market_data, themes_map) if themes else 0
            
            score = StockScore(
                code=code,
                name=name,
                holding_pct=holding_pct,
                holding_days=holding_days,
                industry=industry,
                industry_rank=industry_rank,
                industry_percentile=industry_percentile,
                themes=themes,
                theme_heat=theme_heat,
                price_change=price_change,
                inflow=inflow,
                turnover=turnover,
                holding_score=holding_score,
                industry_score=industry_score,
                theme_score=theme_score,
                composite_score=composite_score,
                signal=signal,
                reason=reason,
            )
            
            self.stock_scores[code] = score
    
    def _calc_holding_score(self, holding_pct: float, holding_days: int) -> float:
        """
        持仓评分：持仓占比 + 持仓时间
        - 持仓占比越大，越值得关注
        - 持仓时间越长，越有把握
        """
        # 持仓占比评分 (0-50)
        pct_score = min(holding_pct * 100, 50)  # 5% 持仓 = 50 分
        
        # 持仓时间评分 (0-50)
        # 30天以上 = 50分，0天 = 0分
        days_score = min(holding_days / 30 * 50, 50)
        
        return pct_score + days_score
    
    def _calc_industry_score(
        self,
        industry_row: Optional[pd.Series],
        market_row: pd.Series,
        market_data: pd.DataFrame,
    ) -> float:
        """
        行业评分：行业强度 + 个股在行业中的表现
        """
        if industry_row is None:
            # 如果没有行业数据，用个股表现评分
            price_change = float(market_row.get("涨跌幅", 0))
            inflow = float(market_row.get("主力净流入", 0))
            
            # 价格表现 (0-50)
            price_score = max(0, min((price_change + 10) / 20 * 50, 50))
            
            # 资金表现 (0-50)
            inflow_pct = inflow / market_data.get("主力净流入", pd.Series([1])).max() if "主力净流入" in market_data.columns else 0
            inflow_score = max(0, min(inflow_pct * 50, 50))
            
            return price_score + inflow_score
        
        # 有行业数据的情况
        # 行业热度评分 (0-50)
        heat = float(industry_row.get("热度评分", 0))
        heat_score = min(heat * 50, 50)  # 热度评分 0-1，映射到 0-50
        
        # 个股在行业中的表现 (0-50)
        price_change = float(market_row.get("涨跌幅", 0))
        avg_pct = float(industry_row.get("平均涨跌幅", 0))
        pct_diff = price_change - avg_pct
        pct_score = max(0, min((pct_diff + 10) / 20 * 50, 50))
        
        return heat_score + pct_score
    
    def _calc_theme_score(
        self,
        themes: List[str],
        market_data: pd.DataFrame,
        themes_map: Dict[str, List[str]],
    ) -> float:
        """
        题材评分：题材热度 + 题材中的持仓覆盖度
        """
        if not themes:
            return 0
        
        # 计算每个题材的热度
        theme_scores = []
        for theme in themes:
            # 找出所有属于该题材的股票
            theme_stocks = [
                code for code, ts in themes_map.items()
                if theme in ts
            ]
            
            if not theme_stocks:
                continue
            
            # 计算该题材的平均热度
            theme_data = market_data[market_data["代码"].isin(theme_stocks)]
            if theme_data.empty:
                continue
            
            avg_inflow = pd.to_numeric(theme_data.get("主力净流入", pd.Series([0])), errors="coerce").mean()
            avg_pct = pd.to_numeric(theme_data.get("涨跌幅", pd.Series([0])), errors="coerce").mean()
            
            # 题材热度评分 (0-100)
            inflow_score = max(0, min(avg_inflow / 1e8 * 50, 50))  # 1亿净流入 = 50分
            pct_score = max(0, min((avg_pct + 10) / 20 * 50, 50))
            
            theme_scores.append(inflow_score + pct_score)
        
        return sum(theme_scores) / len(theme_scores) if theme_scores else 0
    
    def _get_industry_rank(
        self,
        code: str,
        industry: str,
        market_data: pd.DataFrame,
        industry_row: Optional[pd.Series],
    ) -> Tuple[int, float]:
        """获取股票在行业中的排名"""
        if industry_row is None:
            return 0, 0
        
        # 获取该行业的所有成分股
        # 这里需要从 market_data 中筛选出该行业的股票
        # 假设 market_data 中有 industry 列
        if "industry" not in market_data.columns:
            return 0, 0
        
        industry_stocks = market_data[market_data["industry"] == industry].copy()
        if industry_stocks.empty:
            return 0, 0
        
        # 按涨跌幅排序
        industry_stocks = industry_stocks.sort_values("涨跌幅", ascending=False).reset_index(drop=True)
        
        # 找出该股票的排名
        rank_df = industry_stocks[industry_stocks["代码"] == code]
        if rank_df.empty:
            return 0, 0
        
        rank = rank_df.index[0] + 1
        percentile = (1 - rank / len(industry_stocks)) * 100
        
        return rank, percentile
    
    def _calc_avg_theme_heat(
        self,
        themes: List[str],
        market_data: pd.DataFrame,
        themes_map: Dict[str, List[str]],
    ) -> float:
        """计算题材热度平均值"""
        if not themes:
            return 0
        
        heat_scores = []
        for theme in themes:
            theme_stocks = [
                code for code, ts in themes_map.items()
                if theme in ts
            ]
            
            if not theme_stocks:
                continue
            
            theme_data = market_data[market_data["代码"].isin(theme_stocks)]
            if theme_data.empty:
                continue
            
            avg_inflow = pd.to_numeric(theme_data.get("主力净流入", pd.Series([0])), errors="coerce").mean()
            avg_pct = pd.to_numeric(theme_data.get("涨跌幅", pd.Series([0])), errors="coerce").mean()
            
            heat = (avg_inflow / 1e8 * 0.5 + (avg_pct + 10) / 20 * 0.5) * 100
            heat_scores.append(max(0, min(heat, 100)))
        
        return sum(heat_scores) / len(heat_scores) if heat_scores else 0
    
    def _generate_signal(
        self,
        composite_score: float,
        holding_score: float,
        industry_score: float,
        theme_score: float,
        price_change: float,
        inflow: float,
    ) -> Tuple[str, str]:
        """生成交易信号"""
        reasons = []
        
        if composite_score >= 70:
            signal = "强势"
            if industry_score >= 60:
                reasons.append("行业强势")
            if holding_score >= 60:
                reasons.append("持仓权重大")
            if theme_score >= 60:
                reasons.append("题材热")
            if price_change > 5:
                reasons.append("涨幅领先")
            if inflow > 0:
                reasons.append("资金净流入")
        elif composite_score >= 50:
            signal = "转强"
            if industry_score >= 50:
                reasons.append("行业转强")
            if holding_score >= 50:
                reasons.append("持仓稳定")
            if price_change > 0:
                reasons.append("上涨趋势")
        elif composite_score >= 30:
            signal = "观察"
            if holding_score >= 40:
                reasons.append("持仓值得观察")
            if industry_score >= 30:
                reasons.append("行业有机会")
            reasons.append("等待确认")
        else:
            signal = "回避"
            if inflow < 0:
                reasons.append("资金净流出")
            if price_change < -5:
                reasons.append("跌幅较大")
            reasons.append("风险较大")
        
        reason = "；".join(reasons) if reasons else "综合评分较低"
        
        return signal, reason
    
    def _calculate_industry_opportunities(self, industry_data: pd.DataFrame):
        """计算行业机会"""
        for _, ind_row in industry_data.iterrows():
            industry = str(ind_row.get("行业", "")).strip()
            if not industry:
                continue
            
            # 行业强度评分
            heat = float(ind_row.get("热度评分", 0))
            inflow = float(ind_row.get("净流入", 0))
            pct = float(ind_row.get("平均涨跌幅", 0))
            
            heat_score = min(heat * 100, 100)
            inflow_score = max(0, min(inflow / 1e9 * 50, 50))
            pct_score = max(0, min((pct + 10) / 20 * 50, 50))
            
            industry_strength = (heat_score * 0.4 + inflow_score * 0.3 + pct_score * 0.3)
            
            # 持仓覆盖
            holding_stocks = [
                s for s in self.stock_scores.values()
                if s.industry == industry
            ]
            
            holding_count = len(holding_stocks)
            holding_weight = sum(s.holding_pct for s in holding_stocks)
            avg_holding_score = (
                sum(s.holding_score for s in holding_stocks) / len(holding_stocks)
                if holding_stocks else 0
            )
            
            # 综合机会度
            opportunity_score = (
                industry_strength * 0.6 +
                min(holding_weight * 100, 100) * 0.2 +
                avg_holding_score * 0.2
            )
            
            # 建议
            if opportunity_score >= 70 and holding_count > 0:
                recommendation = "加仓"
            elif opportunity_score >= 50 and holding_count > 0:
                recommendation = "持仓"
            elif opportunity_score >= 30:
                recommendation = "观察"
            else:
                recommendation = "回避"
            
            opp = IndustryOpportunity(
                industry=industry,
                industry_strength=industry_strength,
                industry_signal=ind_row.get("评级", "C"),
                holding_count=holding_count,
                holding_weight=holding_weight,
                avg_holding_score=avg_holding_score,
                opportunity_score=opportunity_score,
                recommendation=recommendation,
            )
            
            self.industry_opps[industry] = opp
    
    def _calculate_theme_opportunities(self, themes_map: Dict[str, List[str]]):
        """计算题材机会"""
        theme_stats: Dict[str, Dict[str, Any]] = {}
        
        # 统计每个题材
        for code, themes in themes_map.items():
            for theme in themes:
                if theme not in theme_stats:
                    theme_stats[theme] = {
                        "stocks": [],
                        "holding_stocks": [],
                    }
                
                theme_stats[theme]["stocks"].append(code)
                
                if code in self.stock_scores:
                    theme_stats[theme]["holding_stocks"].append(code)
        
        # 计算每个题材的机会
        for theme, stats in theme_stats.items():
            # 题材热度
            holding_stocks_data = [
                self.stock_scores[code] for code in stats["holding_stocks"]
                if code in self.stock_scores
            ]
            
            if not holding_stocks_data:
                continue
            
            avg_theme_heat = sum(s.theme_heat for s in holding_stocks_data) / len(holding_stocks_data)
            
            # 持仓参与度
            holding_count = len(stats["holding_stocks"])
            holding_weight = sum(
                self.stock_scores[code].holding_pct
                for code in stats["holding_stocks"]
                if code in self.stock_scores
            )
            avg_holding_score = sum(
                self.stock_scores[code].holding_score
                for code in stats["holding_stocks"]
                if code in self.stock_scores
            ) / len(holding_stocks_data)
            
            # 综合机会度
            opportunity_score = (
                avg_theme_heat * 0.5 +
                min(holding_weight * 100, 100) * 0.3 +
                avg_holding_score * 0.2
            )
            
            # 建议
            if opportunity_score >= 70:
                recommendation = "重点关注"
            elif opportunity_score >= 50:
                recommendation = "关注"
            elif opportunity_score >= 30:
                recommendation = "观察"
            else:
                recommendation = "回避"
            
            opp = ThemeOpportunity(
                theme=theme,
                theme_heat=avg_theme_heat,
                related_stocks=len(stats["stocks"]),
                holding_count=holding_count,
                holding_weight=holding_weight,
                avg_holding_score=avg_holding_score,
                opportunity_score=opportunity_score,
                recommendation=recommendation,
            )
            
            self.theme_opps[theme] = opp
    
    def to_dataframes(self) -> Dict[str, pd.DataFrame]:
        """转换为 DataFrame 便于查看和导出"""
        
        # 持仓评分表
        stock_scores_df = pd.DataFrame([asdict(s) for s in self.stock_scores.values()])
        if not stock_scores_df.empty:
            stock_scores_df = stock_scores_df.sort_values("composite_score", ascending=False)
            stock_scores_df["themes"] = stock_scores_df["themes"].apply(lambda x: "；".join(x) if x else "")
        
        # 行业机会表
        industry_opps_df = pd.DataFrame([asdict(o) for o in self.industry_opps.values()])
        if not industry_opps_df.empty:
            industry_opps_df = industry_opps_df.sort_values("opportunity_score", ascending=False)
        
        # 题材机会表
        theme_opps_df = pd.DataFrame([asdict(o) for o in self.theme_opps.values()])
        if not theme_opps_df.empty:
            theme_opps_df = theme_opps_df.sort_values("opportunity_score", ascending=False)
        
        return {
            "stock_scores": stock_scores_df,
            "industry_opps": industry_opps_df,
            "theme_opps": theme_opps_df,
        }
    
    def get_summary(self) -> Dict[str, Any]:
        """获取评分系统摘要"""
        stock_scores_list = list(self.stock_scores.values())
        
        if not stock_scores_list:
            return {
                "total_holdings": 0,
                "avg_composite_score": 0,
                "strong_count": 0,
                "watch_count": 0,
                "avoid_count": 0,
                "top_industries": [],
                "top_themes": [],
            }
        
        return {
            "total_holdings": len(stock_scores_list),
            "avg_composite_score": sum(s.composite_score for s in stock_scores_list) / len(stock_scores_list),
            "strong_count": len([s for s in stock_scores_list if s.signal == "强势"]),
            "watch_count": len([s for s in stock_scores_list if s.signal in ["转强", "观察"]]),
            "avoid_count": len([s for s in stock_scores_list if s.signal == "回避"]),
            "top_industries": sorted(
                self.industry_opps.values(),
                key=lambda x: x.opportunity_score,
                reverse=True
            )[:5],
            "top_themes": sorted(
                self.theme_opps.values(),
                key=lambda x: x.opportunity_score,
                reverse=True
            )[:5],
        }

