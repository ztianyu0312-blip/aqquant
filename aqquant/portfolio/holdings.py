"""
个人持仓深度分析
- 盈亏: 浮动盈亏、盈亏率、持仓权重
- 技术: MA5/MA20 趋势、RSI(14)
- 基本面: 市盈率TTM、市净率（来自行情快照）
- 建议: 减仓/加仓/观望（基于盈亏率、RSI、均线）

使用方式:
from aqquant.portfolio.holdings import analyze_holdings
res = analyze_holdings('my_holdings.csv')

CSV格式示例:
代码,数量,成本价
600000,1000,10.50
000858,500,120.00

"""
from __future__ import annotations
import akshare as ak
import pandas as pd
import numpy as np
from typing import Union, Dict, Any
from aqquant.utils.net import fetch_spot_safe


def _ensure_df(input_data: Union[str, pd.DataFrame]) -> pd.DataFrame:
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
    # 代码标准化
    df['代码'] = df['代码'].astype(str).str.zfill(6)
    df['数量'] = pd.to_numeric(df['数量'], errors='coerce').fillna(0).astype(float)
    df['成本价'] = pd.to_numeric(df['成本价'], errors='coerce').fillna(0).astype(float)
    return df


def _compute_rsi(series: pd.Series, period: int = 14) -> float:
    diff = series.diff()
    up = diff.clip(lower=0)
    down = -diff.clip(upper=0)
    roll_up = up.ewm(alpha=1/period, adjust=False).mean()
    roll_down = down.ewm(alpha=1/period, adjust=False).mean()
    rs = roll_up / (roll_down + 1e-9)
    rsi = 100 - (100 / (1 + rs))
    return float(rsi.iloc[-1])


def _get_tech(code: str) -> Dict[str, Any]:
    """获取技术指标: MA5, MA20, RSI14, 趋势"""
    try:
        hist = ak.stock_zh_a_hist(symbol=code, start_date='20240101', end_date='20500101', adjust='qfq')
        if hist is None or hist.empty:
            return {}
        # 适配列
        if '收盘' in hist.columns:
            close_col = '收盘'
        elif 'close' in hist.columns:
            close_col = 'close'
        else:
            close_col = hist.columns[2]
        if '日期' in hist.columns:
            dt_col = '日期'
        else:
            dt_col = hist.columns[0]
        hist[dt_col] = pd.to_datetime(hist[dt_col])
        hist.sort_values(dt_col, inplace=True)
        close = pd.to_numeric(hist[close_col], errors='coerce')
        ma5 = close.rolling(5).mean()
        ma20 = close.rolling(20).mean()
        rsi14 = _compute_rsi(close, 14)
        trend = '上升' if ma5.iloc[-1] > ma20.iloc[-1] else '下降'
        return {
            'MA5': float(ma5.iloc[-1]),
            'MA20': float(ma20.iloc[-1]),
            'RSI14': float(rsi14),
            '趋势': trend
        }
    except Exception:
        return {}


def _advice(row: pd.Series) -> str:
    # 基于盈亏率 & RSI & 趋势
    pnl = row.get('盈亏率', 0)
    rsi = row.get('RSI14', np.nan)
    trend = row.get('趋势', '未知')
    inflow = row.get('主力净流入', 0)
    if pd.notna(rsi):
        if pnl > 0.2 and rsi > 70:
            return '分批减仓：高位且RSI偏热'
        if pnl < -0.1 and trend == '上升' and inflow > 0:
            return '逆向加仓：抄底且主力流入'
        if trend == '下降' and rsi < 40:
            return '观望/止损：下行趋势'
    return '持有观察'


def analyze_holdings(input_data: Union[str, pd.DataFrame]) -> Dict[str, Any]:
    """
    持仓深度分析
    Args:
        input_data: CSV路径或DataFrame，需包含 代码, 数量, 成本价
    Returns:
        dict: {
            'positions': 明细DataFrame,
            'summary': 概览指标dict
        }
    """
    hold = _ensure_df(input_data)
    # 行情快照
    spot = fetch_spot_safe()
    cols = ['代码', '名称', '最新价', '涨跌幅', '主力净流入', '主力净流入占比', '成交额', '市盈率-动态', '市净率']
    spot = spot[[c for c in cols if c in spot.columns]].copy()
    df = hold.merge(spot, on='代码', how='left')
    df['最新价'] = pd.to_numeric(df.get('最新价'), errors='coerce')
    df['涨跌幅'] = pd.to_numeric(df.get('涨跌幅'), errors='coerce')
    df['主力净流入'] = pd.to_numeric(df.get('主力净流入'), errors='coerce').fillna(0)
    # 盈亏与权重
    df['持仓成本'] = df['数量'] * df['成本价']
    df['市值'] = df['数量'] * df['最新价']
    df['浮动盈亏'] = df['市值'] - df['持仓成本']
    df['盈亏率'] = (df['最新价'] / df['成本价'] - 1).replace([np.inf, -np.inf], np.nan)
    total_value = df['市值'].sum()
    if total_value > 0:
        df['权重'] = df['市值'] / total_value
    else:
        df['权重'] = 0
    # 技术指标 - 为节约时间，仅对前20大权重计算
    tech_targets = df.sort_values('权重', ascending=False).head(20)['代码'].tolist()
    tech_map = {code: _get_tech(code) for code in tech_targets}
    df['MA5'] = df['代码'].map(lambda c: tech_map.get(c, {}).get('MA5'))
    df['MA20'] = df['代码'].map(lambda c: tech_map.get(c, {}).get('MA20'))
    df['RSI14'] = df['代码'].map(lambda c: tech_map.get(c, {}).get('RSI14'))
    df['趋势'] = df['代码'].map(lambda c: tech_map.get(c, {}).get('趋势'))

    # F5: 买卖点与仓位建议
    def _get_sr(code: str):
        try:
            hist = ak.stock_zh_a_hist(symbol=code, start_date='20240101', end_date='20500101', adjust='qfq')
            if hist is None or hist.empty:
                return {}
            dt_col = '日期' if '日期' in hist.columns else hist.columns[0]
            close_col = '收盘' if '收盘' in hist.columns else ( 'close' if 'close' in hist.columns else hist.columns[2])
            hist[dt_col] = pd.to_datetime(hist[dt_col])
            hist.sort_values(dt_col, inplace=True)
            close = pd.to_numeric(hist[close_col], errors='coerce')
            ma10 = close.rolling(10).mean().iloc[-1]
            ma20 = close.rolling(20).mean().iloc[-1]
            high20 = pd.to_numeric(hist.get('最高') if '最高' in hist.columns else hist.get('high'), errors='coerce').tail(20).max()
            low20 = pd.to_numeric(hist.get('最低') if '最低' in hist.columns else hist.get('low'), errors='coerce').tail(20).min()
            high60 = pd.to_numeric(hist.get('最高') if '最高' in hist.columns else hist.get('high'), errors='coerce').tail(60).max()
            support = np.nanmax([low20, ma20*0.98 if pd.notna(ma20) else np.nan]) if pd.notna(low20) else ma20
            return { 'ma10': float(ma10) if pd.notna(ma10) else np.nan,
                     'ma20': float(ma20) if pd.notna(ma20) else np.nan,
                     'res1': float(high20) if pd.notna(high20) else np.nan,
                     'res2': float(high60) if pd.notna(high60) else np.nan,
                     'support': float(support) if support is not None and pd.notna(support) else np.nan }
        except Exception:
            return {}

    sr_map = {code: _get_sr(code) for code in tech_targets}

    def _buy_sell_suggest(row: pd.Series) -> pd.Series:
        code = row['代码']
        latest = pd.to_numeric(row.get('最新价'), errors='coerce')
        cost = pd.to_numeric(row.get('成本价'), errors='coerce')
        r = sr_map.get(code, {})
        support = r.get('support')
        ma10 = r.get('ma10')
        res1 = r.get('res1')
        res2 = r.get('res2')
        # 买入区间
        if pd.notna(support):
            buy_low = round(support * 0.97, 2)
            buy_high = round(support * 1.02, 2)
            buy_zone = f"{buy_low}-{buy_high}"
        else:
            buy_zone = ""
        # 止损
        if pd.notna(cost) and cost > 0:
            stop_a = cost * 0.95
            stop_b = ma10 * 0.99 if ma10 and not np.isnan(ma10) else (support * 0.95 if support and not np.isnan(support) else np.nan)
            stops = [v for v in [stop_a, stop_b] if v and not np.isnan(v)]
            stop = round(min(stops), 2) if stops else np.nan
        else:
            stop = round((support * 0.95), 2) if support and not np.isnan(support) else np.nan
        # 止盈目标
        tgt1 = round(res1, 2) if res1 and not np.isnan(res1) else (round(latest*1.1,2) if latest and not np.isnan(latest) else np.nan)
        tgt2_base = res2 if res2 and not np.isnan(res2) else (tgt1*1.1 if tgt1 and not np.isnan(tgt1) else np.nan)
        tgt2 = round(tgt2_base, 2) if tgt2_base and not np.isnan(tgt2_base) else np.nan
        # 建议仓位
        ma5 = pd.to_numeric(row.get('MA5'), errors='coerce')
        ma20 = pd.to_numeric(row.get('MA20'), errors='coerce')
        rsi = pd.to_numeric(row.get('RSI14'), errors='coerce')
        inflow = pd.to_numeric(row.get('主力净流入'), errors='coerce')
        amt = pd.to_numeric(row.get('成交额'), errors='coerce')
        pct = pd.to_numeric(row.get('涨跌幅'), errors='coerce')
        trend = 1.0 if (pd.notna(ma5) and pd.notna(ma20) and ma5>ma20) else (0.7 if pd.notna(latest) and pd.notna(ma20) and latest>ma20 else 0.3)
        inflow_ratio = 0.0 if (pd.isna(inflow) or pd.isna(amt) or amt<=0) else max(0.0, min(1.0, float(inflow/amt)))
        rsi_score = 0.0 if pd.isna(rsi) else max(0.0, min(1.0, 1.0 - abs(rsi-55)/45))
        comp = 0.35*trend + 0.45*inflow_ratio + 0.2*rsi_score
        if comp < 0.3:
            pos = "0-3%"
        elif comp < 0.5:
            pos = "3-6%"
        elif comp < 0.7:
            pos = "5-8%"
        else:
            pos = "8-12%"
        return pd.Series({ '买入区间': buy_zone, '止损价': stop, '止盈目标1': tgt1, '止盈目标2': tgt2, '建议仓位': pos })

    sugg = df.apply(_buy_sell_suggest, axis=1)
    for col in ['买入区间','止损价','止盈目标1','止盈目标2','建议仓位']:
        df[col] = sugg[col]
    # 资金风险预警（F4）
    def _money_risk(row: pd.Series) -> str:
        inflow = pd.to_numeric(row.get('主力净流入'), errors='coerce')
        amt = pd.to_numeric(row.get('成交额'), errors='coerce')
        pct = pd.to_numeric(row.get('涨跌幅'), errors='coerce')
        turn = pd.to_numeric(row.get('换手率'), errors='coerce') if '换手率' in row.index else np.nan
        if pd.isna(inflow) or pd.isna(amt) or amt <= 0:
            return ''
        ratio = inflow / amt
        # 过滤：涨停且净流出、低流动性
        if not pd.isna(pct) and pct >= 9.7 and inflow < 0:
            return ''
        if not pd.isna(turn) and turn < 5:
            return ''
        if inflow >= 5e7 and ratio >= 0.3:
            return '资金大幅流入'
        if inflow <= -5e7 and (-inflow / amt) >= 0.3:
            return '资金大幅流出'
        return ''

    df['资金风险预警'] = df.apply(_money_risk, axis=1)

    # 建议
    df['建议'] = df.apply(_advice, axis=1)
    # 概览
    summary = {
        '总市值': float(total_value),
        '总持仓成本': float(df['持仓成本'].sum()),
        '总浮动盈亏': float(df['浮动盈亏'].sum()),
        '总盈亏率': float((total_value / max(df['持仓成本'].sum(), 1) - 1) if df['持仓成本'].sum() else 0),
        '持仓数量(只)': int(len(df))
    }
    # 排序展示
    display_cols = ['代码', '名称', '数量', '成本价', '最新价', '盈亏率', '浮动盈亏', '权重', '涨跌幅', '主力净流入', '市盈率-动态', '市净率', 'MA5', 'MA20', 'RSI14', '趋势', '建议']
    positions = df[[c for c in display_cols if c in df.columns]].sort_values('权重', ascending=False)
    return {'positions': positions, 'summary': summary}

