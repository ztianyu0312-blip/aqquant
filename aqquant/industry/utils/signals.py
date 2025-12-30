"""
信号生成模块
基于评分生成交易信号
"""

from typing import Dict, Any


class SignalGenerator:
    """信号生成器"""
    
    @staticmethod
    def generate_leader_signal(
        strength: float,
        time_score: float,
        seal_rate: float,
        volume_multiple: float
    ) -> Dict[str, Any]:
        """
        生成龙头参与信号
        
        Args:
            strength: 龙头强度 (0-10)
            time_score: 涨停时间评分 (0-3)
            seal_rate: 封板成功率 (0-1)
            volume_multiple: 成交额倍数
        
        Returns:
            信号结果字典
        """
        # 基础信号
        if strength >= 8.5 and time_score >= 2 and seal_rate > 0.8 and volume_multiple > 1.5:
            signal = "强烈推荐"
            confidence = 0.95
            risk = "低"
        elif strength >= 7.0 and time_score >= 1 and seal_rate > 0.6 and volume_multiple > 1.2:
            signal = "推荐"
            confidence = 0.80
            risk = "低"
        elif strength >= 5.0 and seal_rate > 0.4:
            signal = "观察"
            confidence = 0.60
            risk = "中"
        else:
            signal = "回避"
            confidence = 0.30
            risk = "高"
        
        return {
            'signal': signal,
            'confidence': confidence,
            'risk_level': risk,
            'details': {
                'strength': strength,
                'time_score': time_score,
                'seal_rate': seal_rate,
                'volume_multiple': volume_multiple
            }
        }
    
    @staticmethod
    def generate_reduce_signal(
        signal_count: int,
        stage: str
    ) -> Dict[str, Any]:
        """
        生成减仓信号
        
        Args:
            signal_count: 见顶信号数量
            stage: 板块阶段
        
        Returns:
            信号结果字典
        """
        if signal_count >= 4 or stage == "退潮":
            signal = "强烈减仓"
            probability = "高概率"
            reduce_ratio = 0.6
        elif signal_count >= 3 or stage == "高位":
            signal = "中等减仓"
            probability = "中等概率"
            reduce_ratio = 0.4
        elif signal_count >= 2:
            signal = "轻度减仓"
            probability = "低概率"
            reduce_ratio = 0.2
        else:
            signal = "持有观察"
            probability = "极低概率"
            reduce_ratio = 0.0
        
        return {
            'signal': signal,
            'probability': probability,
            'reduce_ratio': reduce_ratio,
            'signal_count': signal_count,
            'stage': stage
        }
    
    @staticmethod
    def generate_rebalance_signal(
        risk_level: str,
        signal_count: int,
        outflow_days: int
    ) -> Dict[str, Any]:
        """
        生成调仓触发信号
        
        Args:
            risk_level: 风险等级
            signal_count: 风险信号数量
            outflow_days: 资金流出天数
        
        Returns:
            信号结果字典
        """
        # 触发条件
        trigger = False
        action = "HOLD"
        
        if risk_level == "极高" or signal_count >= 4:
            trigger = True
            action = "SELL"
        elif risk_level == "高" or signal_count >= 3:
            trigger = True
            action = "REDUCE"
        elif risk_level == "中等" or (signal_count >= 2 and outflow_days >= 2):
            trigger = True
            action = "WATCH"
        
        return {
            'trigger': trigger,
            'action': action,
            'risk_level': risk_level,
            'signal_count': signal_count,
            'outflow_days': outflow_days,
            'reason': f"{risk_level}风险 + {signal_count}条信号"
        }
    
    @staticmethod
    def generate_theme_signal(
        strength: float,
        stage: str,
        signal_count: int
    ) -> Dict[str, Any]:
        """
        生成主线参与信号
        
        Args:
            strength: 主线强势度 (0-10)
            stage: 主线阶段
            signal_count: 见顶信号数量
        
        Returns:
            信号结果字典
        """
        if strength >= 8.0 and stage in ["起势", "主升"] and signal_count <= 1:
            signal = "强烈推荐"
            action = "BUY"
            confidence = 0.90
        elif strength >= 6.0 and stage in ["起势", "主升"] and signal_count <= 2:
            signal = "推荐"
            action = "BUY"
            confidence = 0.75
        elif strength >= 4.0 and stage == "主升" and signal_count <= 2:
            signal = "观察"
            action = "WATCH"
            confidence = 0.60
        elif stage == "高位" or signal_count >= 3:
            signal = "减仓"
            action = "SELL"
            confidence = 0.80
        else:
            signal = "回避"
            action = "HOLD"
            confidence = 0.40
        
        return {
            'signal': signal,
            'action': action,
            'confidence': confidence,
            'strength': strength,
            'stage': stage,
            'signal_count': signal_count
        }
    
    @staticmethod
    def generate_etf_signal(
        strength_score: float,
        rating: str
    ) -> Dict[str, Any]:
        """
        生成ETF轮动信号
        
        Args:
            strength_score: 强势评分 (0-15)
            rating: 强弱评级
        
        Returns:
            信号结果字典
        """
        if strength_score >= 12 and rating == "强势":
            signal = "增加配置"
            action = "BUY"
            confidence = 0.85
        elif strength_score >= 9 and rating in ["强势", "中强"]:
            signal = "保持配置"
            action = "HOLD"
            confidence = 0.75
        elif strength_score >= 6 and rating == "中等":
            signal = "观察"
            action = "WATCH"
            confidence = 0.60
        else:
            signal = "减少配置"
            action = "SELL"
            confidence = 0.80
        
        return {
            'signal': signal,
            'action': action,
            'confidence': confidence,
            'strength_score': strength_score,
            'rating': rating
        }
    
    @staticmethod
    def generate_replacement_signal(
        current_risk: str,
        target_strength: float,
        same_theme: bool
    ) -> Dict[str, Any]:
        """
        生成替换标的信号
        
        Args:
            current_risk: 当前持仓风险等级
            target_strength: 目标强度
            same_theme: 是否同板块
        
        Returns:
            信号结果字典
        """
        if current_risk in ["高", "极高"] and target_strength >= 7.0 and same_theme:
            signal = "强烈推荐替换"
            confidence = 0.90
        elif current_risk == "中等" and target_strength >= 6.0 and same_theme:
            signal = "推荐替换"
            confidence = 0.75
        elif target_strength >= 5.0 and same_theme:
            signal = "可考虑替换"
            confidence = 0.60
        else:
            signal = "保持持仓"
            confidence = 0.40
        
        return {
            'signal': signal,
            'confidence': confidence,
            'current_risk': current_risk,
            'target_strength': target_strength,
            'same_theme': same_theme
        }

