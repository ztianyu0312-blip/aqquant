"""
Dragon Finder: A module to identify potential market leaders before they emerge.
Implements the 6-point framework for finding 'potential dragons'.
"""
from __future__ import annotations
import pandas as pd
from typing import Dict, Any, List
import time

from aqquant.market.data_utils import get_all_sectors, get_sector_daily, get_stock_daily, get_stock_intraday
from aqquant.utils.net import get_spot_cached, em_board_cons
from aqquant.market.mood import _get_limitup_pool

def find_potential_dragons() -> Dict[str, Any]:
    """
    Main function to find potential dragons based on the 6-point framework.
    """
    start_time = time.time()

    # --- Part 1: Scan for Potential Sectors ---
    all_sectors = get_all_sectors()
    spot_market = get_spot_cached(ttl_sec=3600)
    limit_up_pool = _get_limitup_pool()

    if all_sectors.empty or spot_market.empty:
        return {"dragons": pd.DataFrame(), "meta": {"error": "Failed to get sector or market data."}}

    market_avg_change = pd.to_numeric(spot_market['涨跌幅'], errors='coerce').mean()

    if not limit_up_pool.empty and '行业' in limit_up_pool.columns:
        limit_up_counts = limit_up_pool.groupby('行业')['代码'].count().to_dict()
    else:
        limit_up_counts = {}

    sector_codes = all_sectors['BK代码'].tolist()
    sector_hist_data = get_sector_daily(sector_codes, days=10)

    potential_sectors = []
    for _, sector_info in all_sectors.iterrows():
        bk_code = sector_info['BK代码']
        sector_name = sector_info['行业']
        hist_df = sector_hist_data.get(bk_code)

        if hist_df is None or hist_df.empty or len(hist_df) < 6:
            continue

        if '主力净流入' in hist_df.columns:
            hist_df['主力净流入'] = pd.to_numeric(hist_df['主力净流入'], errors='coerce').fillna(0)
        else:
            hist_df['主力净流入'] = 0

        if '涨跌幅' in hist_df.columns:
            hist_df['涨跌幅'] = pd.to_numeric(hist_df['涨跌幅'], errors='coerce').fillna(0)
        else:
            hist_df['涨跌幅'] = 0

        today = hist_df.iloc[0]
        past_5_days = hist_df.iloc[1:6]

        # Condition 1: Fund jump in sector
        avg_inflow_5d = past_5_days['主力净流入'].mean()
        if today['主力净流入'] <= max(avg_inflow_5d * 2, 1e7):
            continue

        # Condition 2: Underperforming market
        if today['涨跌幅'] >= market_avg_change:
            continue

        # Condition 3: Low sentiment
        if limit_up_counts.get(sector_name, 0) > 1:
            continue

        potential_sectors.append({
            'BK代码': bk_code,
            '行业': sector_name,
            '今日涨幅': today['涨跌幅'],
            '今日净流入': today['主力净流入'],
            '今日量比': today.get('量比', 1.0),
        })

    potential_sectors_df = pd.DataFrame(potential_sectors)
    if potential_sectors_df.empty:
        return {"dragons": pd.DataFrame(), "meta": {"error": "No potential sectors found.", "elapsed": time.time() - start_time}}

    # --- Part 2: Scan Stocks within Potential Sectors ---
    all_potential_stocks = []
    all_constituent_codes = []
    sector_constituents_map = {}
    for bk_code in potential_sectors_df['BK代码']:
        constituents = em_board_cons(bk_code)
        if not constituents.empty:
            codes = constituents['代码'].tolist()
            all_constituent_codes.extend(codes)
            sector_constituents_map[bk_code] = codes

    stock_hist_data = get_stock_daily(list(set(all_constituent_codes)), days=30)

    for _, sector_row in potential_sectors_df.iterrows():
        bk_code = sector_row['BK代码']
        sector_name = sector_row['行业']
        constituent_codes = sector_constituents_map.get(bk_code, [])
        sector_stocks_metrics = []

        for code in constituent_codes:
            stock_df = stock_hist_data.get(code)
            spot_row = spot_market[spot_market['代码'] == code].iloc[0] if code in spot_market['代码'].values else None

            if stock_df is None or stock_df.empty or len(stock_df) < 21 or spot_row is None:
                continue
            
            for col in ['收盘', '最高', '主力净流入']:
                if col in stock_df.columns:
                    stock_df[col] = pd.to_numeric(stock_df[col], errors='coerce')

            tags = []

            # 1. Relative Strength (Price & Volume)
            rs_price = spot_row['涨跌幅'] - sector_row['今日涨幅']
            rs_volume = spot_row['量比'] - sector_row['今日量比']
            if rs_price > 2 and rs_volume > 0.5:
                tags.append("相对强/放量")
            else:
                continue # Must satisfy both relative strength conditions

            # 2. Fund Jump
            today_inflow = spot_row['主力净流入']
            avg_inflow_5d = stock_df['主力净流入'].iloc[1:6].mean()
            fund_jump = today_inflow / max(abs(avg_inflow_5d), 1e5)
            if fund_jump > 2.5: tags.append("资金突变")

            # 3. Breakout Position
            ma5 = stock_df['收盘'].head(5).mean()
            ma5_prev = stock_df['收盘'].iloc[1:6].mean()
            ma20 = stock_df['收盘'].head(20).mean()
            high_20d_idx = stock_df['最高'].head(20).idxmax()
            days_since_high = stock_df.index.get_loc(high_20d_idx)

            if spot_row['收盘'] >= ma20 and ma5 > ma5_prev and days_since_high >= 5: tags.append("可启动位")

            # 4. Funding Health (Late session volume > 30%)
            is_healthy_funding = False
            intraday_df = get_stock_intraday(code)
            if not intraday_df.empty:
                try:
                    intraday_df['time'] = pd.to_datetime(intraday_df['时间']).dt.time
                    intraday_df['成交量'] = pd.to_numeric(intraday_df['成交量'], errors='coerce')
                    total_volume = intraday_df['成交量'].sum()
                    late_volume = intraday_df[intraday_df['time'] >= pd.to_datetime('14:00').time()]['成交量'].sum()
                    if total_volume > 0 and (late_volume / total_volume) > 0.3:
                        is_healthy_funding = True
                except Exception:
                    pass # Ignore if intraday processing fails
            if is_healthy_funding:
                tags.append("资金健康")

            score = 0
            if "相对强/放量" in tags: score += 30
            if "资金突变" in tags: score += 25
            if "可启动位" in tags: score += 20
            if "资金健康" in tags: score += 15

            if score > 0: # Only consider stocks that meet at least one criterion
                sector_stocks_metrics.append({
                    '代码': code, '名称': spot_row['名称'], '行业': sector_name,
                    'rs_price': rs_price, 'fund_jump': fund_jump, 'today_inflow': today_inflow,
                    'tags': tags, 'score': score
                })

        if not sector_stocks_metrics: continue

        sector_metrics_df = pd.DataFrame(sector_stocks_metrics)

        # 5 & 6. Uniqueness
        if not sector_metrics_df.empty:
            top_stock_in_sector = sector_metrics_df.sort_values('score', ascending=False).iloc[0]
            for stock in sector_stocks_metrics:
                if stock['代码'] == top_stock_in_sector['代码']:
                    stock['tags'].append("板块龙头")
                    stock['score'] += 10  # Bonus for being the leader
                    break
        all_potential_stocks.extend(sector_stocks_metrics)

    result_df = pd.DataFrame(all_potential_stocks)
    if not result_df.empty:
        result_df['tags'] = result_df['tags'].apply(lambda x: ", ".join(x))
        result_df = result_df.sort_values('score', ascending=False)

    return {"dragons": result_df, "meta": {"count": len(result_df), "elapsed": time.time() - start_time}}
