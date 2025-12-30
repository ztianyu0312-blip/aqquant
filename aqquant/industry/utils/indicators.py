"""
技术指标计算模块
包含所有核心指标的计算逻辑
"""

import pandas as pd
import numpy as np
from typing import Union, Tuple


class Indicators:
    """技术指标计算"""
    
    @staticmethod
    def safe_num(s: Union[pd.Series, float, int]) -> Union[pd.Series, float]:
        """安全的数值转换"""
        if isinstance(s, pd.Series):
            return pd.to_numeric(s, errors='coerce').fillna(0)
        try:
            return float(s) if s is not None else 0
        except (ValueError, TypeError):
            return 0
    
    @staticmethod
    def minmax_normalize(series: pd.Series) -> pd.Series:
        """最小最大值归一化 (0-1)"""
        s = Indicators.safe_num(series)
        vmin, vmax = float(s.min()), float(s.max())
        if vmax - vmin < 1e-12:
            return pd.Series(0.0, index=s.index)
        return (s - vmin) / (vmax - vmin)
    
    # ===== 龙头相关指标 =====
    
    @staticmethod
    def calculate_leader_strength(
        board_height: Union[int, float],
        return_3d: Union[float, int],
        inflow: Union[float, int]
    ) -> float:
        """
        计算龙头强度
        
        龙头强度 = 连板数*2 + 涨幅/10 + 资金/1e8*2
        范围: 0-10分
        
        Args:
            board_height: 连板高度
            return_3d: 3日涨幅 (0-1范围)
            inflow: 资金净流入 (元)
        
        Returns:
            龙头强度 (0-10)
        """
        board_height = Indicators.safe_num(board_height)
        return_3d = Indicators.safe_num(return_3d)
        inflow = Indicators.safe_num(inflow)
        
        strength = (
            board_height * 2 +
            (return_3d / 10) * 3 +
            (inflow / 1e8) * 2
        )
        
        return min(10, max(0, strength))
    
    @staticmethod
    def calculate_seal_rate(
        limit_up_time: float,
        close_time: float = 15.0,
        open_time: float = 9.5
    ) -> float:
        """
        计算封板成功率
        
        Args:
            limit_up_time: 首次涨停时间 (小时，比如 9.5 表示 9:30)
            close_time: 收盘时间 (小时)
            open_time: 开盘时间 (小时)
        
        Returns:
            封板成功率 (0-1)，近似为涨停后封住的时间占全天交易时间的比例
        """
        limit_up_time = Indicators.safe_num(limit_up_time)
        close_time = Indicators.safe_num(close_time)
        open_time = Indicators.safe_num(open_time)
        
        if limit_up_time <= 0 or close_time <= open_time:
            return 0.0
        
        sealed_duration = max(0.0, close_time - limit_up_time)
        trading_duration = max(1e-6, close_time - open_time)
        seal_rate = sealed_duration / trading_duration
        return float(min(1.0, max(0.0, seal_rate)))
    
    @staticmethod
    def calculate_volume_multiple(
        today_volume: Union[float, int],
        avg_5d_volume: Union[float, int]
    ) -> float:
        """
        计算成交额倍数
        
        倍数 = 当日成交额 / 5日均成交额
        
        Args:
            today_volume: 当日成交额
            avg_5d_volume: 5日均成交额
        
        Returns:
            成交额倍数
        """
        today_volume = Indicators.safe_num(today_volume)
        avg_5d_volume = Indicators.safe_num(avg_5d_volume)
        
        if avg_5d_volume < 1e-12:
            return 0.0
        
        return today_volume / avg_5d_volume
    
    # ===== 板块相关指标 =====
    
    @staticmethod
    def calculate_theme_strength(
        return_3d: float,
        inflow: float,
        limit_up_rate: float,
        heat_score: float
    ) -> float:
        """
        计算板块强势度
        
        强势度 = 涨幅排名(0-3) + 资金流入(0-3) + 涨停率(0-2) + 热度(0-2)
        范围: 0-10分
        
        Args:
            return_3d: 3日涨幅 (0-1范围)
            inflow: 资金净流入 (元)
            limit_up_rate: 涨停率 (0-1范围)
            heat_score: 热度评分 (0-10)
        
        Returns:
            板块强势度 (0-10)
        """
        score = 0
        
        # 涨幅排名 (0-3)
        return_3d = Indicators.safe_num(return_3d)
        if return_3d > 0.20:
            score += 3
        elif return_3d > 0.15:
            score += 2
        elif return_3d > 0.10:
            score += 1
        
        # 资金流入 (0-3)
        inflow = Indicators.safe_num(inflow)
        if inflow > 5e8:
            score += 3
        elif inflow > 2e8:
            score += 2
        elif inflow > 0:
            score += 1
        
        # 涨停率 (0-2)
        limit_up_rate = Indicators.safe_num(limit_up_rate)
        if limit_up_rate > 0.10:
            score += 2
        elif limit_up_rate > 0.05:
            score += 1
        
        # 热度 (0-2)
        heat_score = Indicators.safe_num(heat_score)
        score += min(2, heat_score / 5)
        
        return min(10, max(0, score))
    
    @staticmethod
    def calculate_heat_score(
        turnover_rate: float,
        volume: float,
        volatility: float,
        inflow: float,
        weights: Tuple[float, float, float, float] = (0.25, 0.25, 0.2, 0.3)
    ) -> float:
        """
        计算热度评分
        
        热度 = 换手率(25%) + 成交额(25%) + 波动率(20%) + 资金流入(30%)
        范围: 0-10分
        
        Args:
            turnover_rate: 换手率 (0-1范围)
            volume: 成交额
            volatility: 波动率 (0-1范围)
            inflow: 资金净流入
            weights: 各项权重
        
        Returns:
            热度评分 (0-10)
        """
        # 归一化各项指标
        turnover_norm = min(1.0, Indicators.safe_num(turnover_rate) / 0.1)
        volume_norm = min(1.0, Indicators.safe_num(volume) / 1e9)
        volatility_norm = min(1.0, Indicators.safe_num(volatility) / 0.1)
        inflow_norm = min(1.0, max(0, Indicators.safe_num(inflow) / 1e8))
        
        # 加权求和
        heat = (
            turnover_norm * weights[0] +
            volume_norm * weights[1] +
            volatility_norm * weights[2] +
            inflow_norm * weights[3]
        ) * 10
        
        return min(10, max(0, heat))
    
    @staticmethod
    def calculate_blast_rate(
        blast_count: int,
        limit_up_count: int
    ) -> float:
        """
        计算炸板率
        
        炸板率 = 当日炸板家数 / 当日涨停家数
        
        Args:
            blast_count: 炸板家数
            limit_up_count: 涨停家数
        
        Returns:
            炸板率 (0-1)
        """
        if limit_up_count <= 0:
            return 0.0
        
        return min(1.0, max(0.0, blast_count / limit_up_count))
    
    # ===== 行业轮动指标 =====
    
    @staticmethod
    def calculate_industry_strength_score(
        return_5d: float,
        volume_change: float,
        north_inflow: float,
        leader_volume: bool,
        news_heat: int
    ) -> float:
        """
        计算行业强势评分 (5项制)
        
        强势评分 = 5日上涨(0-3) + 成交额放大(0-3) + 北向资金(0-3) + 龙头放量(0-3) + 新闻热度(0-3)
        范围: 0-15分
        
        Args:
            return_5d: 5日涨幅 (0-1范围)
            volume_change: 成交额变化 (0-1范围)
            north_inflow: 北向资金流入 (元)
            leader_volume: 龙头是否放量
            news_heat: 新闻热度 (数量)
        
        Returns:
            行业强势评分 (0-15)
        """
        score = 0
        
        # 5日上涨 (0-3)
        return_5d = Indicators.safe_num(return_5d)
        if return_5d > 0.10:
            score += 3
        elif return_5d > 0.05:
            score += 2
        elif return_5d > 0:
            score += 1
        
        # 成交额放大 (0-3)
        volume_change = Indicators.safe_num(volume_change)
        if volume_change > 0.40:
            score += 3
        elif volume_change > 0.20:
            score += 2
        elif volume_change > 0:
            score += 1
        
        # 北向资金 (0-3)
        north_inflow = Indicators.safe_num(north_inflow)
        if north_inflow > 10e8:
            score += 3
        elif north_inflow > 5e8:
            score += 2
        elif north_inflow > 0:
            score += 1
        
        # 龙头放量 (0-3)
        if leader_volume:
            score += 3
        
        # 新闻热度 (0-3)
        news_heat = int(news_heat)
        if news_heat > 10:
            score += 3
        elif news_heat > 5:
            score += 2
        elif news_heat > 0:
            score += 1
        
        return min(15, max(0, score))
    
    @staticmethod
    def calculate_industry_weakness_score(
        return_5d: float,
        north_outflow: bool,
        volume_decrease: float,
        leader_blast: bool,
        news_heat_down: bool
    ) -> float:
        """
        计算行业弱势评分
        
        Args:
            return_5d: 5日涨幅
            north_outflow: 北向资金是否流出
            volume_decrease: 成交额下降幅度
            leader_blast: 龙头是否炸板
            news_heat_down: 新闻热度是否下降
        
        Returns:
            弱势评分 (0-5)
        """
        score = 0
        
        # 下跌
        if Indicators.safe_num(return_5d) < -0.05:
            score += 1
        
        # 流出
        if north_outflow:
            score += 1
        
        # 缩量
        if Indicators.safe_num(volume_decrease) < -0.20:
            score += 1
        
        # 龙头破板
        if leader_blast:
            score += 1
        
        # 热度下降
        if news_heat_down:
            score += 1
        
        return min(5, max(0, score))
    
    # ===== 持仓风险指标 =====
    
    @staticmethod
    def calculate_holding_risk_score(
        outflow_days: int,
        blast_rate_up: bool,
        etf_weak: bool,
        leader_blast: bool
    ) -> Tuple[int, str]:
        """
        计算持仓风险评分
        
        Args:
            outflow_days: 资金流出天数
            blast_rate_up: 炸板率是否升高
            etf_weak: 行业ETF是否走弱
            leader_blast: 龙头是否炸板
        
        Returns:
            (风险评分, 风险等级)
        """
        signal_count = 0
        
        if outflow_days >= 2:
            signal_count += 1
        if blast_rate_up:
            signal_count += 1
        if etf_weak:
            signal_count += 1
        if leader_blast:
            signal_count += 1
        
        if signal_count >= 4:
            return signal_count, "极高"
        elif signal_count >= 3:
            return signal_count, "高"
        elif signal_count >= 2:
            return signal_count, "中等"
        elif signal_count >= 1:
            return signal_count, "低"
        else:
            return signal_count, "极低"
    
    # ===== 顶部预判指标 =====
    
    @staticmethod
    def detect_divergence(
        volume_today: float,
        volume_prev: float,
        return_today: float,
        return_prev: float,
        inflow_today: float,
        inflow_prev: float
    ) -> bool:
        """
        检测顶背离
        
        成交额创新高 + 涨幅下降 + 资金流入下降
        
        Args:
            volume_today: 今日成交额
            volume_prev: 前日成交额
            return_today: 今日涨幅
            return_prev: 前日涨幅
            inflow_today: 今日资金流入
            inflow_prev: 前日资金流入
        
        Returns:
            是否存在顶背离
        """
        volume_today = Indicators.safe_num(volume_today)
        volume_prev = Indicators.safe_num(volume_prev)
        return_today = Indicators.safe_num(return_today)
        return_prev = Indicators.safe_num(return_prev)
        inflow_today = Indicators.safe_num(inflow_today)
        inflow_prev = Indicators.safe_num(inflow_prev)
        
        # 成交额创新高 + 涨幅下降 + 资金流入下降
        divergence = (
            volume_today > volume_prev and
            return_today < return_prev and
            inflow_today < inflow_prev
        )
        
        return divergence
    
    @staticmethod
    def calculate_topping_signals(
        return_3d: float,
        outflow_2d: bool,
        leader_volume_down: bool,
        blast_rate: float,
        divergence: bool,
        north_outflow: bool,
        news_heat_down: bool
    ) -> Tuple[int, list]:
        """
        计算见顶信号
        
        Args:
            return_3d: 3日涨幅
            outflow_2d: 资金是否连续2日流出
            leader_volume_down: 龙头是否缩量
            blast_rate: 炸板率
            divergence: 是否存在顶背离
            north_outflow: 北向资金是否流出
            news_heat_down: 新闻热度是否下降
        
        Returns:
            (信号数量, 信号列表)
        """
        signals = []
        
        if Indicators.safe_num(return_3d) > 0.20:
            signals.append("3日涨幅 > 20%")
        
        if outflow_2d:
            signals.append("资金连续2日流出")
        
        if leader_volume_down:
            signals.append("龙头缩量")
        
        if Indicators.safe_num(blast_rate) > 0.40:
            signals.append("炸板率 > 40%")
        
        if divergence:
            signals.append("成交额顶背离")
        
        if north_outflow:
            signals.append("北向资金转向流出")
        
        if news_heat_down:
            signals.append("新闻热度快速下降")
        
        return len(signals), signals

