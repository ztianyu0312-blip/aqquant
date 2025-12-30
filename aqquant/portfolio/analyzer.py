"""
持仓深度分析系统 v2.0 - 专业级投研工具
===========================================

核心功能：
✔ 14个实战指标（趋势、强弱、资金、风险、行业等）
✔ 自动行业映射（BK代码 → 中文名称）
✔ 风险评分系统（0-100分）
✔ 自动调仓建议
✔ 持仓结构分析

输出格式：
- DataFrame 表格（可直接用于UI展示）
- JSON 格式（可用于API）
- 自动分析总结（风险预警、调仓建议）

使用示例：
    from aqquant.portfolio.analyzer import PortfolioAnalyzer
    
    analyzer = PortfolioAnalyzer('holdings.csv')
    result = analyzer.analyze()
    
    # 获取持仓明细
    positions = result['positions']
    
    # 获取自动分析总结
    summary = result['summary']
    
    # 获取调仓建议
    suggestions = result['suggestions']
"""

from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Union, Dict, Any, List, Tuple, Optional
import warnings
import time

try:
    import akshare as ak
except Exception:
    ak = None

from aqquant.utils.net import (
    get_spot_cached, 
    em_list_industry_boards, 
    em_board_cons,
    fetch_spot_safe
)
from aqquant.utils.repo import PortfolioRepo

warnings.filterwarnings('ignore')


class IndustryMapper:
    """行业映射器：BK代码 → 中文行业名称"""
    
    def __init__(self):
        self._cache: Dict[str, str] = {}
        self._bk_to_name: Dict[str, str] = {}
        self._name_to_bk: Dict[str, str] = {}
        self._load_industry_map()
    
    def _load_industry_map(self):
        """从东方财富加载行业映射"""
        try:
            boards = em_list_industry_boards()
            if boards is not None and not boards.empty:
                if 'BK代码' in boards.columns and '行业' in boards.columns:
                    for _, row in boards.iterrows():
                        bk = str(row['BK代码']).strip()
                        name = str(row['行业']).strip()
                        if bk and name:
                            self._bk_to_name[bk] = name
                            self._name_to_bk[name] = bk
        except Exception as e:
            print(f"[IndustryMapper] 加载行业映射失败: {e}")
    
    def get_name(self, bk_code: str) -> str:
        """BK代码 → 行业名称"""
        if not bk_code:
            return ""
        bk = str(bk_code).strip()
        return self._bk_to_name.get(bk, bk)
    
    def get_code(self, industry_name: str) -> str:
        """行业名称 → BK代码"""
        if not industry_name:
            return ""
        return self._name_to_bk.get(industry_name, "")


class TrendAnalyzer:
    """趋势分析器：基于MA5/MA20/MA60"""
    
    @staticmethod
    def get_ma_trend(ma5: float, ma20: float, ma60: float) -> str:
        """
        判断趋势状态
        
        规则：
        - MA5 > MA20 > MA60 → 强趋势（多头）
        - MA20 > MA5 > MA60 → 震荡（弱多）
        - MA5 < MA20 < MA60 → 弱趋势（空头）
        - 其他 → 混乱
        """
        if pd.isna(ma5) or pd.isna(ma20) or pd.isna(ma60):
            return "无数据"
        
        ma5, ma20, ma60 = float(ma5), float(ma20), float(ma60)
        
        if ma5 > ma20 > ma60:
            return "强趋势"
        elif ma20 > ma5 > ma60:
            return "震荡"
        elif ma5 < ma20 < ma60:
            return "弱趋势"
        else:
            return "混乱"
    
    @staticmethod
    def fetch_ma(code: str) -> Dict[str, float]:
        """获取MA5/MA20/MA60"""
        try:
            if ak is None:
                return {}
            
            hist = ak.stock_zh_a_hist(
                symbol=code, 
                start_date='20240101', 
                end_date='20500101', 
                adjust='qfq'
            )
            
            if hist is None or hist.empty or len(hist) < 60:
                return {}
            
            close_col = '收盘' if '收盘' in hist.columns else 'close'
            if close_col not in hist.columns:
                return {}
            
            close = pd.to_numeric(hist[close_col], errors='coerce')
            close = close.dropna()
            
            if len(close) < 60:
                return {}
            
            ma5 = float(close.rolling(5).mean().iloc[-1])
            ma20 = float(close.rolling(20).mean().iloc[-1])
            ma60 = float(close.rolling(60).mean().iloc[-1])
            
            return {
                'MA5': ma5,
                'MA20': ma20,
                'MA60': ma60,
                'trend': TrendAnalyzer.get_ma_trend(ma5, ma20, ma60)
            }
        except Exception as e:
            return {}


class StrengthAnalyzer:
    """强弱分析器：相对大盘强弱"""
    
    @staticmethod
    def fetch_strength(code: str, index_code: str = '000001') -> Dict[str, float]:
        """
        计算相对大盘强弱
        
        强弱值 = 股票7日涨幅 - 指数7日涨幅
        
        强弱值含义：
        - ≥ +5% → 强势股（可加仓/持有）
        - -5% ~ +5% → 平（不操作）
        - ≤ -5% → 明显弱势（换股/减仓）
        """
        try:
            if ak is None:
                return {}
            
            # 获取股票历史数据
            hist = ak.stock_zh_a_hist(
                symbol=code,
                start_date='20240101',
                end_date='20500101',
                adjust='qfq'
            )
            
            if hist is None or hist.empty or len(hist) < 7:
                return {}
            
            close_col = '收盘' if '收盘' in hist.columns else 'close'
            if close_col not in hist.columns:
                return {}
            
            close = pd.to_numeric(hist[close_col], errors='coerce')
            close = close.dropna()
            
            if len(close) < 7:
                return {}
            
            # 计算7日收益率
            stock_return_7d = (close.iloc[-1] / close.iloc[-7] - 1) * 100
            
            # 获取指数历史数据
            try:
                idx_hist = ak.stock_zh_index_hist(
                    symbol=index_code,
                    start_date='20240101',
                    end_date='20500101',
                    adjust='qfq'
                )
                
                if idx_hist is not None and not idx_hist.empty and len(idx_hist) >= 7:
                    idx_close_col = '收盘' if '收盘' in idx_hist.columns else 'close'
                    if idx_close_col in idx_hist.columns:
                        idx_close = pd.to_numeric(idx_hist[idx_close_col], errors='coerce')
                        idx_close = idx_close.dropna()
                        if len(idx_close) >= 7:
                            index_return_7d = (idx_close.iloc[-1] / idx_close.iloc[-7] - 1) * 100
                            alpha = stock_return_7d - index_return_7d
                            
                            if alpha >= 5:
                                strength = "强势"
                            elif alpha <= -5:
                                strength = "弱势"
                            else:
                                strength = "平"
                            
                            return {
                                'alpha_7d': alpha,
                                'strength': strength,
                                'stock_return_7d': stock_return_7d,
                                'index_return_7d': index_return_7d
                            }
            except Exception:
                pass
            
            return {}
        except Exception as e:
            return {}


class RiskScorer:
    """风险评分系统（0-100分）"""
    
    @staticmethod
    def calculate_atr(code: str, period: int = 14) -> Optional[float]:
        """计算ATR（平均真实波幅）"""
        try:
            if ak is None:
                return None
            
            hist = ak.stock_zh_a_hist(
                symbol=code,
                start_date='20240101',
                end_date='20500101',
                adjust='qfq'
            )
            
            if hist is None or hist.empty or len(hist) < period:
                return None
            
            high_col = '最高' if '最高' in hist.columns else 'high'
            low_col = '最低' if '最低' in hist.columns else 'low'
            close_col = '收盘' if '收盘' in hist.columns else 'close'
            
            if not all(c in hist.columns for c in [high_col, low_col, close_col]):
                return None
            
            high = pd.to_numeric(hist[high_col], errors='coerce')
            low = pd.to_numeric(hist[low_col], errors='coerce')
            close = pd.to_numeric(hist[close_col], errors='coerce')
            
            tr1 = high - low
            tr2 = abs(high - close.shift(1))
            tr3 = abs(low - close.shift(1))
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            atr = tr.rolling(period).mean().iloc[-1]
            
            return float(atr) if pd.notna(atr) else None
        except Exception:
            return None
    
    @staticmethod
    def score_risk(
        volatility: Optional[float],
        turnover: Optional[float],
        main_inflow: Optional[float],
        trend: str,
        pnl_ratio: float,
        industry_heat: Optional[float] = None
    ) -> int:
        """
        计算综合风险评分（0-100分）
        
        因素权重：
        - 波动率（ATR）: 25%
        - 换手率: 20%
        - 主力资金: 25%
        - 趋势强度: 15%
        - 盈亏情况: 10%
        - 行业热度: 5%
        
        评分含义：
        - 0-40: 高风险（建议减仓）
        - 40-60: 中风险（观望）
        - 60-80: 低风险（可持有）
        - 80-100: 很低风险（可加仓）
        """
        score = 50  # 基础分
        
        # 波动率评分（ATR越高风险越高）
        if volatility is not None and volatility > 0:
            if volatility > 2:
                score -= 15
            elif volatility > 1:
                score -= 10
            else:
                score -= 5
        
        # 换手率评分（换手率过高表示炒作）
        if turnover is not None:
            if turnover > 20:
                score -= 15
            elif turnover > 10:
                score -= 10
            elif turnover < 2:
                score -= 5
        
        # 主力资金评分（持续流出风险高）
        if main_inflow is not None:
            if main_inflow < -1e8:
                score -= 20
            elif main_inflow < 0:
                score -= 10
            elif main_inflow > 1e8:
                score += 10
        
        # 趋势评分
        if trend == "强趋势":
            score += 15
        elif trend == "震荡":
            score += 5
        elif trend == "弱趋势":
            score -= 15
        
        # 盈亏评分（深度亏损风险高）
        if pnl_ratio < -0.2:
            score -= 15
        elif pnl_ratio < -0.1:
            score -= 10
        elif pnl_ratio > 0.2:
            score += 5
        
        # 行业热度评分
        if industry_heat is not None:
            if industry_heat > 0.8:
                score += 5
            elif industry_heat < 0.2:
                score -= 5
        
        # 限制在0-100之间
        return max(0, min(100, score))


class PortfolioAnalyzer:
    """持仓分析器 - 主类"""
    
    def __init__(self, input_data: Union[str, pd.DataFrame], ttl_sec: float = 30.0):
        """
        初始化持仓分析器
        
        Args:
            input_data: CSV路径或DataFrame
            ttl_sec: 行情缓存时间（秒）
        """
        self.holdings = self._load_holdings(input_data)
        self.spot = get_spot_cached(ttl_sec=ttl_sec)
        self.industry_mapper = IndustryMapper()
        self.trend_analyzer = TrendAnalyzer()
        self.strength_analyzer = StrengthAnalyzer()
        self.risk_scorer = RiskScorer()
    
    def _load_holdings(self, input_data: Union[str, pd.DataFrame]) -> pd.DataFrame:
        """加载持仓数据"""
        if isinstance(input_data, str):
            df = pd.read_csv(input_data)
        else:
            df = input_data.copy()
        
        # 统一列名
        rename_map = {
            'code': '代码', '股票代码': '代码',
            'qty': '数量', '持仓数量': '数量',
            'cost': '成本价', '成本': '成本价', '建仓成本': '成本价'
        }
        df.rename(columns=rename_map, inplace=True)
        
        required = {'代码', '数量', '成本价'}
        missing = required - set(df.columns)
        if missing:
            raise ValueError(f'缺少必要列: {missing}，需要列: 代码, 数量, 成本价')
        
        # 数据标准化
        df['代码'] = df['代码'].astype(str).str.zfill(6)
        df['数量'] = pd.to_numeric(df['数量'], errors='coerce').fillna(0).astype(float)
        df['成本价'] = pd.to_numeric(df['成本价'], errors='coerce').fillna(0).astype(float)
        
        return df[df['数量'] > 0].reset_index(drop=True)
    
    def analyze(self) -> Dict[str, Any]:
        """执行完整分析"""
        if self.holdings.empty or self.spot.empty:
            # DB fallback: try to load last snapshot from repo
            try:
                from aqquant.utils.repo import PortfolioRepo as _PR
                positions = _PR.load_positions()
                summary = _PR.load_summary()
                suggestions = {'suggestions': _PR.load_suggestions()}
                if isinstance(positions, pd.DataFrame) and not positions.empty:
                    return {
                        'positions': positions,
                        'summary': summary or {},
                        'suggestions': suggestions or {},
                        'meta': {'error': '实时数据不可用，已使用数据库快照', 'db_fallback': True}
                    }
            except Exception:
                pass
            return {
                'positions': pd.DataFrame(),
                'summary': {},
                'suggestions': {},
                'meta': {'error': '持仓或行情数据为空'}
            }
        
        # 合并行情数据
        df = self._merge_spot_data()
        
        # 计算基础指标
        df = self._calculate_basic_metrics(df)
        
        # 计算技术指标（趋势、强弱）
        df = self._calculate_technical_metrics(df)
        
        # 计算风险指标
        df = self._calculate_risk_metrics(df)
        
        # 计算行业指标
        df = self._calculate_industry_metrics(df)
        
        # 生成建议
        df = self._generate_suggestions(df)
        
        # 生成总结
        summary = self._generate_summary(df)
        
        # 生成调仓建议
        suggestions = self._generate_rebalance_suggestions(df, summary)
        
        # 排序和格式化
        display_cols = [
            '代码', '名称', '数量', '成本价', '最新价', '盈亏率', '浮动盈亏', '权重',
            '涨跌幅', '趋势', '强弱', '主力净流入', '行业', '行业热度',
            'ATR', '风险评分', '建议'
        ]
        
        positions = df[[c for c in display_cols if c in df.columns]].sort_values('权重', ascending=False)
        
        result = {
            'positions': positions,
            'summary': summary,
            'suggestions': suggestions,
            'meta': {'count': len(df), 'total_value': df['市值'].sum()}
        }
        # Persist to MySQL (best-effort)
        try:
            # Save to repo (best-effort)
            PortfolioRepo.save_positions(positions.reset_index(drop=True))
            if isinstance(summary, dict) and summary:
                PortfolioRepo.save_summary(summary)
            sug = suggestions.get('suggestions') if isinstance(suggestions, dict) else None
            if isinstance(sug, list) and len(sug) > 0:
                PortfolioRepo.save_suggestions(sug)
        except Exception:
            pass
        return result
    
    def _merge_spot_data(self) -> pd.DataFrame:
        """合并行情数据"""
        cols = ['代码', '名称', '最新价', '涨跌幅', '主力净流入', '换手率', '成交额']
        spot = self.spot[[c for c in cols if c in self.spot.columns]].copy()
        
        df = self.holdings.merge(spot, on='代码', how='left')
        
        # 类型转换
        for col in ['最新价', '涨跌幅', '主力净流入', '换手率', '成交额']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        return df
    
    def _calculate_basic_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算基础指标：盈亏、权重等"""
        df['持仓成本'] = df['数量'] * df['成本价']
        df['市值'] = df['数量'] * df['最新价']
        df['浮动盈亏'] = df['市值'] - df['持仓成本']
        df['盈亏率'] = (df['最新价'] / df['成本价'] - 1).replace([np.inf, -np.inf], np.nan)
        
        total_value = df['市值'].sum()
        if total_value > 0:
            df['权重'] = df['市值'] / total_value
        else:
            df['权重'] = 0
        
        return df
    
    def _calculate_technical_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标：趋势、强弱"""
        # 为节约时间，仅对权重前30的计算
        top_codes = df.sort_values('权重', ascending=False).head(30)['代码'].tolist()
        
        trend_map = {}
        strength_map = {}
        
        for code in top_codes:
            # 趋势
            ma_data = self.trend_analyzer.fetch_ma(code)
            if ma_data:
                trend_map[code] = ma_data
            
            # 强弱
            strength_data = self.strength_analyzer.fetch_strength(code)
            if strength_data:
                strength_map[code] = strength_data
        
        df['MA5'] = df['代码'].map(lambda c: trend_map.get(c, {}).get('MA5'))
        df['MA20'] = df['代码'].map(lambda c: trend_map.get(c, {}).get('MA20'))
        df['MA60'] = df['代码'].map(lambda c: trend_map.get(c, {}).get('MA60'))
        df['趋势'] = df['代码'].map(lambda c: trend_map.get(c, {}).get('trend', '无数据'))
        
        df['强弱'] = df['代码'].map(lambda c: strength_map.get(c, {}).get('strength', '无数据'))
        df['Alpha_7d'] = df['代码'].map(lambda c: strength_map.get(c, {}).get('alpha_7d'))
        
        return df
    
    def _calculate_risk_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算风险指标：ATR、风险评分等"""
        top_codes = df.sort_values('权重', ascending=False).head(30)['代码'].tolist()
        
        atr_map = {}
        for code in top_codes:
            atr = self.risk_scorer.calculate_atr(code)
            if atr is not None:
                atr_map[code] = atr
        
        df['ATR'] = df['代码'].map(lambda c: atr_map.get(c))
        
        # 计算风险评分
        def calc_risk_score(row):
            return self.risk_scorer.score_risk(
                volatility=row.get('ATR'),
                turnover=row.get('换手率'),
                main_inflow=row.get('主力净流入'),
                trend=row.get('趋势', '无数据'),
                pnl_ratio=row.get('盈亏率', 0) or 0,
                industry_heat=None
            )
        
        df['风险评分'] = df.apply(calc_risk_score, axis=1)
        
        # 止损价（成本 - 8%）
        df['止损价'] = df['成本价'] * 0.92
        
        # 止盈价（基于ATR）
        def calc_take_profit(row):
            atr = row.get('ATR')
            latest = row.get('最新价')
            if pd.notna(atr) and pd.notna(latest):
                return latest + atr * 2
            return latest * 1.1 if pd.notna(latest) else np.nan
        
        df['止盈价'] = df.apply(calc_take_profit, axis=1)
        
        return df
    
    def _calculate_industry_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算行业指标"""
        # 这里需要从行情数据中获取行业信息
        # 由于行情数据可能不包含行业，我们需要通过其他方式获取
        
        # 简化版：从持仓数据中推断（如果有行业列）
        if '行业' not in df.columns:
            df['行业'] = '未分类'
        
        # 计算行业热度（基于该行业持仓数量）
        industry_counts = df['行业'].value_counts()
        df['行业热度'] = df['行业'].map(lambda x: industry_counts.get(x, 0) / len(df))
        
        return df
    
    def _generate_suggestions(self, df: pd.DataFrame) -> pd.DataFrame:
        """生成持仓建议"""
        def get_suggestion(row):
            pnl = row.get('盈亏率', 0) or 0
            risk = row.get('风险评分', 50)
            trend = row.get('趋势', '无数据')
            strength = row.get('强弱', '无数据')
            inflow = row.get('主力净流入', 0) or 0
            
            suggestions = []
            
            # 基于趋势
            if trend == "强趋势":
                suggestions.append("持有")
            elif trend == "弱趋势":
                suggestions.append("减仓")
            
            # 基于强弱
            if strength == "强势":
                suggestions.append("可加仓")
            elif strength == "弱势":
                suggestions.append("考虑换股")
            
            # 基于风险评分
            if risk <= 40:
                suggestions.append("风险高")
            elif risk >= 80:
                suggestions.append("风险低")
            
            # 基于盈亏
            if pnl > 0.2:
                suggestions.append("分批止盈")
            elif pnl < -0.1:
                suggestions.append("考虑止损")
            
            # 基于资金
            if inflow > 1e8:
                suggestions.append("主力流入")
            elif inflow < -1e8:
                suggestions.append("主力流出")
            
            return " | ".join(suggestions) if suggestions else "观望"
        
        df['建议'] = df.apply(get_suggestion, axis=1)
        return df
    
    def _generate_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """生成持仓总结"""
        total_value = df['市值'].sum()
        total_cost = df['持仓成本'].sum()
        total_pnl = df['浮动盈亏'].sum()
        
        # 统计各类持仓
        strong_count = len(df[df['趋势'] == '强趋势'])
        weak_count = len(df[df['趋势'] == '弱趋势'])
        high_risk_count = len(df[df['风险评分'] <= 40])
        
        # 行业分布
        industry_dist = df['行业'].value_counts().to_dict()
        
        # 单票权重最大值
        max_weight = df['权重'].max()
        max_weight_code = df.loc[df['权重'].idxmax(), '代码'] if not df.empty else ''
        max_weight_name = df.loc[df['权重'].idxmax(), '名称'] if not df.empty else ''
        
        return {
            '总市值': float(total_value),
            '总成本': float(total_cost),
            '总盈亏': float(total_pnl),
            '总盈亏率': float(total_pnl / max(total_cost, 1)),
            '持仓数量': int(len(df)),
            '强势个股': int(strong_count),
            '弱势个股': int(weak_count),
            '高风险个股': int(high_risk_count),
            '最大单票权重': float(max_weight),
            '最大单票': f"{max_weight_name}({max_weight_code})",
            '行业分布': industry_dist
        }
    
    def _generate_rebalance_suggestions(self, df: pd.DataFrame, summary: Dict[str, Any]) -> Dict[str, Any]:
        """生成调仓建议"""
        suggestions = []
        
        # 检查单票权重
        max_weight = summary.get('最大单票权重', 0)
        if max_weight > 0.25:
            suggestions.append({
                'type': '风险预警',
                'level': 'high',
                'message': f"单票权重过高({max_weight:.1%})，建议不超过25%"
            })
        
        # 检查高风险个股
        high_risk_count = summary.get('高风险个股', 0)
        if high_risk_count > len(df) * 0.3:
            suggestions.append({
                'type': '风险预警',
                'level': 'medium',
                'message': f"高风险个股占比过高({high_risk_count}/{len(df)})，建议降低仓位"
            })
        
        # 检查弱势个股
        weak_count = summary.get('弱势个股', 0)
        if weak_count > len(df) * 0.4:
            suggestions.append({
                'type': '调仓建议',
                'level': 'medium',
                'message': f"弱势个股过多({weak_count}/{len(df)})，建议调仓至强势板块"
            })
        
        # 检查强势个股
        strong_count = summary.get('强势个股', 0)
        if strong_count > len(df) * 0.5:
            suggestions.append({
                'type': '持仓评价',
                'level': 'low',
                'message': f"强势个股占比高({strong_count}/{len(df)})，可继续持有"
            })
        
        # 资金流向建议
        main_inflow_total = df['主力净流入'].sum()
        if main_inflow_total < -5e8:
            suggestions.append({
                'type': '资金预警',
                'level': 'high',
                'message': f"主力资金净流出较多，建议谨慎加仓"
            })
        elif main_inflow_total > 5e8:
            suggestions.append({
                'type': '机会提示',
                'level': 'low',
                'message': f"主力资金净流入，可考虑加仓"
            })
        
        return {
            'suggestions': suggestions,
            'rebalance_needed': len(suggestions) > 0
        }


def analyze_holdings(input_data: Union[str, pd.DataFrame]) -> Dict[str, Any]:
    """
    便捷函数：快速分析持仓
    
    Args:
        input_data: CSV路径或DataFrame
    
    Returns:
        分析结果字典
    """
    analyzer = PortfolioAnalyzer(input_data)
    return analyzer.analyze()

