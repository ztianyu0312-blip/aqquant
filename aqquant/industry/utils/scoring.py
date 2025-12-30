"""
评分系统模块
包含龙头、板块、行业、持仓等多维度评分逻辑
"""

from typing import Dict, Any, Tuple
from .indicators import Indicators


class ScoringSystem:
    """评分系统"""
    
    @staticmethod
    def score_leader(
        board_height: int,
        first_limit_time: float,
        seal_rate: float,
        volume_multiple: float,
        inflow: float
    ) -> Dict[str, Any]:
        """
        龙头评分
        
        综合考虑：连板高度、涨停时间、封板成功率、成交额倍数、资金流入
        
        Args:
            board_height: 连板高度
            first_limit_time: 首次涨停时间 (小时，9.5-15)
            seal_rate: 封板成功率 (0-1)
            volume_multiple: 成交额倍数
            inflow: 资金净流入 (元)
        
        Returns:
            评分结果字典
        """
        # 基础强度
        strength = Indicators.calculate_leader_strength(board_height, 0, inflow)
        
        # 涨停时间评分 (越早越强)
        time_score = 0
        if first_limit_time < 10.0:  # 9:30-10:00
            time_score = 3
        elif first_limit_time < 11.0:  # 10:00-11:00
            time_score = 2
        elif first_limit_time < 14.0:  # 11:00-14:00
            time_score = 1
        else:  # 14:00+
            time_score = 0
        
        # 封板成功率评分
        seal_score = min(2, seal_rate * 2)
        
        # 成交额倍数评分
        if volume_multiple > 2.0:
            volume_score = 3
        elif volume_multiple > 1.5:
            volume_score = 2
        elif volume_multiple > 1.2:
            volume_score = 1
        else:
            volume_score = 0
        
        # 总分 (0-10)
        total_score = min(10, (
            (board_height / 3) * 2 +
            time_score / 3 +
            seal_score / 2 +
            volume_score / 3
        ))
        
        return {
            'strength': strength,
            'time_score': time_score,
            'seal_score': seal_score,
            'volume_score': volume_score,
            'total_score': total_score,
            'details': {
                'board_height': board_height,
                'first_limit_time': first_limit_time,
                'seal_rate': seal_rate,
                'volume_multiple': volume_multiple,
                'inflow': inflow
            }
        }
    
    @staticmethod
    def score_theme(
        return_3d: float,
        inflow: float,
        limit_up_rate: float,
        heat_score: float,
        constituents_count: int
    ) -> Dict[str, Any]:
        """
        板块评分
        
        Args:
            return_3d: 3日涨幅
            inflow: 资金净流入
            limit_up_rate: 涨停率
            heat_score: 热度评分
            constituents_count: 成分股数量
        
        Returns:
            评分结果字典
        """
        # 计算强势度
        strength = Indicators.calculate_theme_strength(
            return_3d, inflow, limit_up_rate, heat_score
        )
        
        # 判断阶段
        if return_3d < 0.10 and inflow > 0 and limit_up_rate < 0.05:
            stage = "起势"
            stage_score = 2
        elif 0.10 <= return_3d <= 0.20 and inflow > 0 and 0.05 <= limit_up_rate <= 0.15:
            stage = "主升"
            stage_score = 6
        elif return_3d > 0.20 and inflow < 0 and limit_up_rate > 0.15:
            stage = "高位"
            stage_score = 8
        else:
            stage = "退潮"
            stage_score = 4
        
        return {
            'strength': strength,
            'stage': stage,
            'stage_score': stage_score,
            'return_3d': return_3d,
            'inflow': inflow,
            'limit_up_rate': limit_up_rate,
            'heat_score': heat_score,
            'constituents_count': constituents_count
        }
    
    @staticmethod
    def score_industry_rotation(
        return_5d: float,
        volume_change: float,
        north_inflow: float,
        leader_volume: bool,
        news_heat: int
    ) -> Dict[str, Any]:
        """
        行业轮动评分
        
        Args:
            return_5d: 5日涨幅
            volume_change: 成交额变化
            north_inflow: 北向资金流入
            leader_volume: 龙头是否放量
            news_heat: 新闻热度
        
        Returns:
            评分结果字典
        """
        # 计算强势评分
        strength_score = Indicators.calculate_industry_strength_score(
            return_5d, volume_change, north_inflow, leader_volume, news_heat
        )
        
        # 判断强弱
        if strength_score >= 12:
            rating = "强势"
        elif strength_score >= 9:
            rating = "中强"
        elif strength_score >= 6:
            rating = "中等"
        else:
            rating = "弱势"
        
        return {
            'strength_score': strength_score,
            'rating': rating,
            'return_5d': return_5d,
            'volume_change': volume_change,
            'north_inflow': north_inflow,
            'leader_volume': leader_volume,
            'news_heat': news_heat,
            'details': {
                '5日涨幅': f"{return_5d*100:.1f}%",
                '成交额变化': f"{volume_change*100:.1f}%",
                '北向资金': f"{north_inflow/1e8:.1f}亿",
                '龙头放量': "是" if leader_volume else "否",
                '新闻热度': news_heat
            }
        }
    
    @staticmethod
    def score_holding_risk(
        code: str,
        name: str,
        theme: str,
        outflow_days: int,
        blast_rate_up: bool,
        etf_weak: bool,
        leader_blast: bool
    ) -> Dict[str, Any]:
        """
        持仓风险评分
        
        Args:
            code: 股票代码
            name: 股票名称
            theme: 所属板块
            outflow_days: 资金流出天数
            blast_rate_up: 炸板率是否升高
            etf_weak: 行业ETF是否走弱
            leader_blast: 龙头是否炸板
        
        Returns:
            评分结果字典
        """
        # 计算风险评分
        signal_count, risk_level = Indicators.calculate_holding_risk_score(
            outflow_days, blast_rate_up, etf_weak, leader_blast
        )
        
        # 生成建议
        if risk_level == "极高":
            suggestion = "大幅减仓 > 60%"
            action = "SELL"
        elif risk_level == "高":
            suggestion = "减仓 30-50%"
            action = "REDUCE"
        elif risk_level == "中等":
            suggestion = "准备减仓"
            action = "WATCH"
        elif risk_level == "低":
            suggestion = "持有观察"
            action = "HOLD"
        else:
            suggestion = "继续持有"
            action = "HOLD"
        
        return {
            'code': code,
            'name': name,
            'theme': theme,
            'signal_count': signal_count,
            'risk_level': risk_level,
            'suggestion': suggestion,
            'action': action,
            'triggers': {
                '资金流出 > 2日': outflow_days >= 2,
                '炸板率升高': blast_rate_up,
                '行业ETF走弱': etf_weak,
                '龙头炸板': leader_blast
            }
        }
    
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
        """
        板块阶段评分
        
        Args:
            return_3d: 3日涨幅
            inflow_2d: 资金是否连续2日流入
            leader_volume: 龙头是否放量
            blast_rate: 炸板率
            divergence: 是否存在顶背离
            north_outflow: 北向资金是否流出
            news_heat_down: 新闻热度是否下降
        
        Returns:
            评分结果字典
        """
        # 计算见顶信号
        signal_count, signals = Indicators.calculate_topping_signals(
            return_3d, not inflow_2d, not leader_volume, blast_rate,
            divergence, north_outflow, news_heat_down
        )
        
        # 判断阶段
        if signal_count >= 5:
            stage = "退潮"
            stage_score = 9
        elif signal_count >= 3:
            stage = "高位"
            stage_score = 7
        elif signal_count >= 1:
            stage = "主升"
            stage_score = 5
        else:
            stage = "起势"
            stage_score = 2
        
        # 生成减仓建议
        if signal_count >= 4:
            reduce_suggestion = "大幅减仓 > 60%"
            reduce_probability = "高概率"
        elif signal_count >= 3:
            reduce_suggestion = "减仓 40-50%"
            reduce_probability = "中等概率"
        elif signal_count >= 2:
            reduce_suggestion = "减仓 20-30%"
            reduce_probability = "低概率"
        else:
            reduce_suggestion = "持有观察"
            reduce_probability = "极低概率"
        
        return {
            'stage': stage,
            'stage_score': stage_score,
            'signal_count': signal_count,
            'signals': signals,
            'reduce_suggestion': reduce_suggestion,
            'reduce_probability': reduce_probability,
            'details': {
                '3日涨幅': f"{return_3d*100:.1f}%",
                '资金连续流入': inflow_2d,
                '龙头放量': leader_volume,
                '炸板率': f"{blast_rate*100:.1f}%",
                '顶背离': divergence,
                '北向流出': north_outflow,
                '热度下降': news_heat_down
            }
        }

