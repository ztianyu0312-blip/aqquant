"""
Dragon Finder - 异常行为预警版
"""
from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, Any
import time
import os

from aqquant.market.data_utils import get_spot_cached, get_stock_daily, get_all_sectors
from aqquant.utils.net import em_board_cons


def find_anomaly_stocks(mode: str | None = None) -> Dict[str, Any]:
    """异常行为预警系统

    mode:
      - "fast": 仅基于实时快照计算（默认，秒开），不拉取全市场历史日线/板块成分。
      - "full": 计算更完整（会拉取历史日线/板块成分，耗时明显更长）。

    也可通过环境变量 AQ_ALERT_MODE=fast/full 控制默认模式。
    """
    start_time = time.time()
    mode = (mode or os.environ.get("AQ_ALERT_MODE") or "fast").lower()
    
    spot = get_spot_cached(ttl_sec=600)
    if spot.empty:
        return {"alerts": pd.DataFrame(), "meta": {"error": "Market snapshot not available."}}
    
    required_cols = ['代码', '名称', '最新价', '涨跌幅', '成交额', '主力净流入', '换手率', '最高', '最低', '昨收']
    for col in required_cols:
        if col not in spot.columns:
            spot[col] = 0

    for col in ['最新价', '涨跌幅', '成交额', '主力净流入', '换手率', '最高', '最低', '昨收']:
        spot[col] = pd.to_numeric(spot[col], errors='coerce').fillna(0)

    # fast 模式下，快照可能没有 最高/最低/昨收（当前 clist fields 不含 f15/f16/f17），
    # 如果这些字段全为 0，则跳过振幅/VWAP相关打分，避免全部变成 0。
    has_ohlc = bool((spot['最高'] > 0).any() and (spot['最低'] > 0).any() and (spot['昨收'] > 0).any())
    
    df = spot[
        (~spot['名称'].str.contains('ST', na=False)) &
        (spot['最新价'] >= 5.0) &
        (spot['成交额'] >= 1e8) &
        (spot['涨跌幅'] < 9.8)
    ].copy()
    
    if df.empty:
        return {"alerts": pd.DataFrame(), "meta": {"error": "No stocks passed filter."}}
    
    print(f"硬过滤后: {len(df)} 只")
    
    # --- 行业映射 / 历史日线：full 模式才做（否则会非常慢）---
    if mode == "full":
        all_sectors = get_all_sectors()
        stock_to_sector = {}
        if not all_sectors.empty:
            for _, row in all_sectors.iterrows():
                constituents = em_board_cons(row['BK代码'])
                if not constituents.empty:
                    for code in constituents['代码']:
                        stock_to_sector[code] = row['行业']
        df['行业'] = df['代码'].map(stock_to_sector).fillna('未知')

        # 历史主动买分：全市场逐个拉取很慢，只在 full 模式启用
        stock_codes = df['代码'].tolist()
        hist_data = get_stock_daily(stock_codes, days=10)

        active_buy_scores = {}
        for code in stock_codes:
            df_hist = hist_data.get(code, pd.DataFrame())
            score = 0
            if not df_hist.empty and len(df_hist) >= 6 and '主力净流入' in df_hist.columns:
                df_hist['主力净流入'] = pd.to_numeric(df_hist['主力净流入'], errors='coerce').fillna(0)
                today_inflow = df_hist.iloc[0]['主力净流入']
                avg_inflow_5d = df_hist.iloc[1:6]['主力净流入'].mean()

                if avg_inflow_5d != 0:
                    ratio = today_inflow / abs(avg_inflow_5d) if avg_inflow_5d < 0 else today_inflow / max(avg_inflow_5d, 1e5)
                    if ratio >= 2.5:
                        score = 30
                    elif ratio >= 2.0:
                        score = 20
                    elif ratio >= 1.5:
                        score = 10

            active_buy_scores[code] = score

        df['主动买分'] = df['代码'].map(active_buy_scores).fillna(0)
    else:
        # fast 模式：不拉行业、不拉历史；行业先标记为“未知”，主动买分置 0（后续二层精筛再补）
        df['行业'] = df.get('行业', '未知')
        df['主动买分'] = 0
    
    df['资金效率'] = abs(df['涨跌幅']) / (df['主力净流入'].abs() + 1e8)
    df['资金效率排名'] = df['资金效率'].rank(method='min', ascending=True)
    total_stocks = len(df)
    df['资金效率分'] = df['资金效率排名'].apply(lambda r: 15 if r <= total_stocks * 0.15 else (10 if r <= total_stocks * 0.30 else 0))

    if has_ohlc:
        df['振幅'] = ((df['最高'] - df['最低']) / df['昨收'] * 100).fillna(0)
        percentile_30 = df['振幅'].quantile(0.30)
        median_amplitude = df['振幅'].median()
        df['振幅分'] = df['振幅'].apply(lambda a: 10 if a < percentile_30 else (5 if a < median_amplitude else 0))

        df['均价'] = (df['最高'] + df['最低'] + df['最新价']) / 3
        df['VWAP偏离'] = abs(df['最新价'] - df['均价']) / df['均价'] * 100
        df['VWAP分'] = df['VWAP偏离'].apply(lambda d: 15 if d < 0.15 else (10 if d < 0.30 else 0))
    else:
        # 快照缺 OHLC：不做振幅/VWAP相关打分
        df['振幅'] = 0
        df['振幅分'] = 0
        df['VWAP偏离'] = 0
        df['VWAP分'] = 0

    df['尾盘分'] = 5
    
    sector_avg = df.groupby('行业')['涨跌幅'].mean().to_dict()
    market_avg = df['涨跌幅'].mean()
    df['板块修正分'] = df.apply(lambda r: 5 if sector_avg.get(r['行业'], 0) < market_avg else 0, axis=1)
    
    df['异常总分'] = df['主动买分'] + df['资金效率分'] + df['振幅分'] + df['VWAP分'] + df['尾盘分'] + df['板块修正分']
    df['异常等级'] = df['异常总分'].apply(lambda s: 'high' if s >= 70 else ('medium' if s >= 55 else ('low' if s >= 45 else 'ignore')))
    
    def gen_tags(r):
        tags = []
        if r['主动买分'] >= 20: tags.append('资金异动')
        if r['资金效率分'] >= 10: tags.append('压价吸筹')
        if r['振幅分'] >= 5: tags.append('横盘控盘')
        if r['VWAP分'] >= 10: tags.append('精准收盘')
        if r['板块修正分'] > 0: tags.append('板块冷门')
        return '、'.join(tags) if tags else '观察'
    
    df['特征标签'] = df.apply(gen_tags, axis=1)
    
    # fast 模式缺少历史/分时/OHLC 时，总分上限会更低（例如仅 资金效率分+尾盘分+板块修正分）。
    # 因此 fast 模式使用更低的入选阈值，避免页面空。
    threshold = 45
    if mode != "full":
        threshold = int(os.environ.get("AQ_ALERT_FAST_THRESHOLD", "12"))

    result = df[df['异常总分'] >= threshold].sort_values('异常总分', ascending=False)
    
    output_cols = [
        '代码', '名称', '行业', '最新价', '涨跌幅', '换手率',
        '异常总分', '异常等级', '特征标签',
        '主动买分', '资金效率分', '振幅分', 'VWAP分', '尾盘分', '板块修正分',
        '主力净流入', '成交额', '振幅', 'VWAP偏离'
    ]
    
    result = result[[col for col in output_cols if col in result.columns]]
    
    elapsed = time.time() - start_time
    print(f"异常预警完成（耗时 {elapsed:.2f}s），发现 {len(result)} 只异常股票")
    
    return {
        "alerts": result,
        "meta": {
            "count": len(result),
            "filtered_count": len(df),
            "high_alerts": len(result[result['异常等级']=='high']),
            "medium_alerts": len(result[result['异常等级']=='medium']),
            "elapsed": round(elapsed, 2),
            "version": "alert_v1.0"
        }
    }







