"""aqquant.market.dragon_finder_v3

待启动新龙（V3, A模式）

说明：
- 该模块用于 /potentials 页面。
- A模式：宁可更早、噪音更多，也要捕捉“启动前夜”的异常候选。

本文件在一次修改中曾被“简化覆盖”，导致原先 fast/full 两套评分逻辑丢失。
此版本基于原始结构恢复了 V3 主流程（fast/full），并在不破坏原逻辑的前提下新增：
- days_in_pool：连续入池天数（中断归零）
- start_signal / start_reason：启动触发信号（默认阈值）
- out_signal / out_reason：剔除信号（默认阈值）

默认阈值（可后续参数化）：
- vol_mult=1.8, N=20, pct_chg<7, breakout_N=20, score_drop>=5, abs(pct_chg)<=1
- out: 连续3天主力净流出

注意：
- 信号层是“观察仓管理”逻辑，不作为买卖建议。
"""

from __future__ import annotations

import os
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from aqquant.market.alert_history import get_batch_history
from aqquant.market.data_utils import get_all_sectors, get_spot_cached, get_stock_daily, get_stock_intraday
from aqquant.utils.net import em_board_cons


# -----------------
# Helpers
# -----------------

def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def clamp(value, min_value, max_value):
    return max(min_value, min(value, max_value))


def _clean_dataframe(df: pd.DataFrame, required_cols: List[str]) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=required_cols)
    for col in required_cols:
        if col not in df.columns:
            df[col] = 0
    return df


def _calculate_vol_behavior(df_intra: pd.DataFrame) -> float:
    """Calculates the Volume Behavior score from intraday data."""
    df = _clean_dataframe(df_intra, ["成交量", "开盘", "收盘"])
    if df.empty or len(df) < 10:
        return 0.0

    df["成交量"] = pd.to_numeric(df["成交量"], errors="coerce").fillna(0)
    df["开盘"] = pd.to_numeric(df["开盘"], errors="coerce").fillna(0)
    df["收盘"] = pd.to_numeric(df["收盘"], errors="coerce").fillna(0)

    avg_vol = df["成交量"].mean()
    if avg_vol == 0:
        return 0.0

    df["price_change"] = df["收盘"] - df["开盘"]

    conditions = [
        (df["price_change"] > 0) & (df["成交量"] > avg_vol),
        (df["price_change"] == 0) & (df["成交量"] < avg_vol),
        (df["price_change"] < 0) & (df["成交量"] < 0.5 * avg_vol),
    ]
    df["is_smooth"] = np.select(conditions, [1, 1, 1], default=0)

    return float(df["is_smooth"].sum() / len(df)) if not df.empty else 0.0


def _calculate_close_attitude(df_intra: pd.DataFrame, full_day_change_pct: float) -> float:
    """Calculates the Close Attitude score from intraday data."""
    df = _clean_dataframe(df_intra, ["时间", "开盘", "收盘"])
    if df.empty:
        return 0.0

    df["时间"] = pd.to_datetime(df["时间"], errors="coerce")
    df = df.set_index("时间").dropna()

    try:
        price_1430 = df.loc[df.index.time <= pd.to_datetime("14:30").time()].iloc[-1]["收盘"]
        price_1500 = df.iloc[-1]["收盘"]
    except Exception:
        return 0.0

    if price_1430 == 0:
        return 0.0

    tail_change_pct = (price_1500 - price_1430) / price_1430 * 100

    if abs(full_day_change_pct) < 0.1:
        return 0.5 if abs(tail_change_pct) < 0.1 else (1.0 if tail_change_pct > 0 else 0.0)

    ratio = tail_change_pct / full_day_change_pct
    return float(clamp(ratio, 0, 1.0))


# -----------------
# Main
# -----------------

def find_potential_dragons_v3(mode: str | None = None) -> Dict[str, Any]:
    """待启动新龙（V3）

    mode:
      - "fast": 只做快照级粗筛 + 轻量打分（默认），页面秒开。
      - "full": 计算更完整（含行业映射、历史日线、分时），耗时更长。

    可用环境变量 AQ_POTENTIALS_MODE=fast/full 控制默认。
    """

    start_time = time.time()
    # 强制 fast 模式，解决页面超时问题
    # original: (mode or os.environ.get("AQ_POTENTIALS_MODE") or "fast").lower()
    mode = "fast"
    is_forced_fast = True

    # 1) Snapshot & hard filter
    spot = get_spot_cached(ttl_sec=600)
    if spot is None or spot.empty:
        return {"dragons": pd.DataFrame(), "meta": {"error": "Market snapshot not available."}}

    spot = _clean_dataframe(spot, ["代码", "名称", "成交额", "涨跌幅", "主力净流入", "最新价"])

    # numeric
    for c in ["成交额", "涨跌幅", "最新价", "主力净流入"]:
        spot[c] = pd.to_numeric(spot[c], errors="coerce").fillna(0)

    # 振幅
    if all(c in spot.columns for c in ["最高", "最低", "昨收"]):
        spot["最高"] = pd.to_numeric(spot["最高"], errors="coerce").fillna(0)
        spot["最低"] = pd.to_numeric(spot["最低"], errors="coerce").fillna(0)
        spot["昨收"] = pd.to_numeric(spot["昨收"], errors="coerce").fillna(0)
        spot["振幅"] = ((spot["最高"] - spot["最低"]) / spot["昨收"] * 100).where(spot["昨收"] != 0, 0).fillna(0)
    else:
        spot["振幅"] = 0

    # 炸板
    if "打开次数" in spot.columns:
        spot["打开次数"] = pd.to_numeric(spot["打开次数"], errors="coerce").fillna(0)
    else:
        spot["打开次数"] = 0

    # A模式硬过滤：价格克制 + 振幅限制 + 排除炸板
    combined_filter = (
        (~spot["名称"].astype(str).str.contains("ST", na=False))
        & (spot["成交额"] >= 1.5e8)
        & (spot["最新价"] >= 5.0)
        & (spot["涨跌幅"] >= -2.0)
        & (spot["涨跌幅"] <= 3.0)
        & (spot["振幅"] <= 5.0)
        & (spot["打开次数"] == 0)
    )

    initial_selection = spot[combined_filter].copy()

    if initial_selection.empty:
        return {"dragons": pd.DataFrame(), "meta": {"error": "No stocks passed initial selection."}}

    stock_codes = initial_selection["代码"].astype(str).tolist()

    # 2) fast/full scoring
    if mode == "full":
        # 2.1 sector mapping
        all_sectors = get_all_sectors()
        stock_to_sector: dict[str, str] = {}
        if isinstance(all_sectors, pd.DataFrame) and (not all_sectors.empty) and ("BK代码" in all_sectors.columns):
            for _, r in all_sectors.iterrows():
                try:
                    cons = em_board_cons(r["BK代码"])
                    if cons is None or cons.empty:
                        continue
                    for code in cons["代码"].astype(str).tolist():
                        stock_to_sector[code] = str(r.get("行业") or "未知")
                except Exception:
                    continue

        initial_selection["行业"] = initial_selection["代码"].astype(str).map(stock_to_sector).fillna("未知")

        # 2.2 RS vs sector mean (today)
        sector_today_change = initial_selection.groupby("行业")["涨跌幅"].mean()
        initial_selection["rs"] = initial_selection.apply(
            lambda r: float(r["涨跌幅"]) - float(sector_today_change.get(r["行业"], 0)), axis=1
        )

        # 2.3 uniqueness inside sector
        initial_selection["uniq_rank"] = initial_selection.groupby("行业")["rs"].rank(method="first", ascending=False)
        initial_selection["uniq_score"] = 1 / initial_selection["uniq_rank"].replace(0, np.nan)
        initial_selection["uniq_score"] = initial_selection["uniq_score"].replace([np.inf, -np.inf], 0).fillna(0)

        # 2.4 rs_score
        initial_selection["rs_score"] = sigmoid(initial_selection["rs"] / 1.5)

        # 2.5 fund_score: today inflow vs past 5d avg
        hist_data = get_stock_daily(stock_codes, days=10)
        fund_scores = {}
        for code in stock_codes:
            df_hist = _clean_dataframe(hist_data.get(code, pd.DataFrame()), ["主力净流入"])
            fund_score = 0.0
            if not df_hist.empty and len(df_hist) >= 6:
                df_hist["主力净流入"] = pd.to_numeric(df_hist["主力净流入"], errors="coerce").fillna(0)
                today_inflow = float(df_hist.iloc[0]["主力净流入"])
                avg_inflow_5d = float(df_hist.iloc[1:6]["主力净流入"].mean())
                denom = avg_inflow_5d if abs(avg_inflow_5d) > 1e5 else (np.sign(avg_inflow_5d) * 1e5 if avg_inflow_5d != 0 else 1e5)
                fund_ratio = today_inflow / denom
                fund_score = float(clamp(fund_ratio / 3, 0, 1.0))
            fund_scores[str(code)] = fund_score
        initial_selection["fund_score"] = initial_selection["代码"].astype(str).map(fund_scores).fillna(0)

        initial_selection["coarse_score"] = (
            0.25 * initial_selection["rs_score"]
            + 0.20 * initial_selection["fund_score"]
            + 0.10 * initial_selection["uniq_score"]
        )

        top_candidates = initial_selection.nlargest(150, "coarse_score")

        # fine scoring via intraday
        top_codes = top_candidates["代码"].astype(str).tolist()
        intra_data = {code: get_stock_intraday(code) for code in top_codes}

        fine_scores = {}
        for code in stock_codes:
            if code in intra_data:
                df_intra = intra_data.get(code, pd.DataFrame())
                vol_score = _calculate_vol_behavior(df_intra)
                # full_day_change_pct from snapshot
                try:
                    full_pct = float(initial_selection.loc[initial_selection["代码"].astype(str) == code, "涨跌幅"].iloc[0])
                except Exception:
                    full_pct = 0.0
                close_score = _calculate_close_attitude(df_intra, full_pct)
                fine_scores[code] = {"vol_score": vol_score, "close_score": close_score}
            else:
                fine_scores[code] = {"vol_score": 0.0, "close_score": 0.0}

        fine_scores_df = pd.DataFrame.from_dict(fine_scores, orient="index").reset_index().rename(columns={"index": "代码"})
        merged_df = pd.merge(initial_selection, fine_scores_df, on="代码", how="left")

    else:
        # fast 模式：不做行业映射、不拉历史、不拉分时。只用快照字段做一个轻量评分，保证页面可用。
        initial_selection["行业"] = initial_selection.get("行业", "未知")
        initial_selection["rs"] = 0
        initial_selection["uniq_score"] = 0
        initial_selection["rs_score"] = 0

        initial_selection["fund_score"] = sigmoid(pd.to_numeric(initial_selection.get("主力净流入", 0), errors="coerce").fillna(0) / 5e8)
        initial_selection["vol_score"] = sigmoid(pd.to_numeric(initial_selection.get("成交额", 0), errors="coerce").fillna(0) / 5e8)
        initial_selection["close_score"] = 0
        initial_selection["coarse_score"] = 0.6 * initial_selection["fund_score"] + 0.4 * initial_selection["vol_score"]

        merged_df = initial_selection.copy()

    # 3) final score
    stage_bonus = 0
    merged_df["NewDragonScore"] = (
        0.25 * merged_df.get("rs_score", 0)
        + 0.20 * merged_df.get("vol_score", 0)
        + 0.20 * merged_df.get("fund_score", 0)
        + 0.15 * merged_df.get("close_score", 0)
        + 0.10 * merged_df.get("uniq_score", 0)
        + 0.10 * (stage_bonus / 25)
    ) * 100

    # 4) sort top 40
    result_df = merged_df.sort_values("NewDragonScore", ascending=False).head(40).copy()

    # rename for templates
    result_df = result_df.rename(columns={"NewDragonScore": "score", "fund_score": "fund_jump", "rs_score": "rs_price"})

    def generate_tags(row: pd.Series) -> str:
        tags = []
        if float(row.get("fund_jump", 0) or 0) > 0.8:
            tags.append("💰资金异动")
        if float(row.get("rs_price", 0) or 0) > 0.8:
            tags.append("⚡强度超群")
        if float(row.get("vol_score", 0) or 0) > 0.7:
            tags.append("📊量价健康")
        if float(row.get("close_score", 0) or 0) > 0.7:
            tags.append("🎯尾盘抢筹")
        if float(row.get("rs", 0) or 0) > 3:
            tags.append("🔥板块龙头")
        return "、".join(tags) if tags else "均衡型"

    result_df["tags"] = result_df.apply(generate_tags, axis=1)
    result_df["is_limit_up"] = pd.to_numeric(result_df.get("涨跌幅", 0), errors="coerce").fillna(0) >= 9.8

    def calc_alert_level(row: pd.Series) -> str:
        if float(row.get("fund_jump", 0) or 0) > 0.8 and float(row.get("rs_price", 0) or 0) > 0.7:
            return "high"
        if float(row.get("fund_jump", 0) or 0) > 0.6 or float(row.get("rs_price", 0) or 0) > 0.6:
            return "medium"
        return "normal"

    result_df["alert_level"] = result_df.apply(calc_alert_level, axis=1)

    # 5) history: days_in_pool
    codes = result_df["代码"].astype(str).tolist()
    history_data = get_batch_history(codes, days=15)

    def _consecutive_days(code: str) -> int:
        hist_list = history_data.get(code, []) or []
        # 连续出现：从昨天开始往前数，遇到缺口即停。今天必在池（当前结果就是今天池）
        streak = 1
        target = datetime.now().date() - timedelta(days=1)
        # 历史可能含今天也可能不含，这里用 date 匹配做鲁棒处理
        dates = set([str(x.get("date")) for x in hist_list if x.get("date")])
        while target.strftime("%Y-%m-%d") in dates:
            streak += 1
            target = target - timedelta(days=1)
        return streak

    result_df["days_in_pool"] = result_df["代码"].astype(str).apply(_consecutive_days).astype(int)

    # 6) Start / Out Signals (默认阈值)
    VOL_MULT = 1.8
    VOL_N = 20
    START_PCT_LT = 7.0
    BREAKOUT_N = 20
    SCORE_DROP = 5.0
    PRICE_FLAT_PCT = 1.0
    OUT_NET_DAYS = 3

    hist_needed_days = max(VOL_N, BREAKOUT_N, 10)
    try:
        kline_map = get_stock_daily(codes, days=hist_needed_days)
    except Exception:
        kline_map = {}

    def _norm_hist(df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return pd.DataFrame()
        d = df.copy()
        if "日期" in d.columns:
            d["日期"] = pd.to_datetime(d["日期"], errors="coerce")
            d = d.dropna(subset=["日期"]).sort_values("日期", ascending=False)
        else:
            try:
                d = d.sort_index(ascending=False)
            except Exception:
                pass
        # numeric
        for c in ["成交量", "收盘", "最高", "涨跌幅", "主力净流入"]:
            if c in d.columns:
                d[c] = pd.to_numeric(d[c], errors="coerce")
        return d

    def _get_hist(code: str) -> pd.DataFrame:
        return _norm_hist(kline_map.get(code, pd.DataFrame()))

    def _calc_start_out(row: pd.Series) -> pd.Series:
        code = str(row.get("代码", ""))
        hist = _get_hist(code)

        start_signal = False
        start_reason = ""
        out_signal = False
        out_reason = ""

        # OUT-1: 连续净流出3天
        try:
            if not hist.empty and "主力净流入" in hist.columns:
                inflow = hist["主力净流入"].dropna().head(OUT_NET_DAYS)
                if len(inflow) >= OUT_NET_DAYS and (inflow < 0).all():
                    out_signal = True
                    out_reason = "NET_INFLOW_3D_NEG"
        except Exception:
            pass

        # OUT-2: score下降但价格不动
        try:
            hist_list = history_data.get(code, []) or []
            y_score = None
            today_str = datetime.now().strftime("%Y-%m-%d")
            for rec in hist_list:
                if rec.get("date") != today_str:
                    y_score = rec.get("score")
                    break
            t_score = row.get("score")
            t_pct = float(row.get("涨跌幅") or 0)
            if y_score is not None and t_score is not None:
                if (float(y_score) - float(t_score)) >= SCORE_DROP and abs(t_pct) <= PRICE_FLAT_PCT:
                    out_signal = True
                    out_reason = (out_reason + "|" if out_reason else "") + "SCORE_DOWN_PRICE_FLAT"
        except Exception:
            pass

        # START-A: 放量但不涨停（涨幅<7）
        try:
            pct = float(row.get("涨跌幅") or 0)
            if not hist.empty and "成交量" in hist.columns:
                vols = hist["成交量"].dropna()
                if len(vols) >= VOL_N:
                    today_vol = float(vols.iloc[0])
                    base = float(vols.iloc[1:VOL_N].mean()) if len(vols) > 1 else float(vols.iloc[:VOL_N].mean())
                    if base > 0:
                        vol_mult = today_vol / base
                        if vol_mult >= VOL_MULT and pct < START_PCT_LT:
                            start_signal = True
                            start_reason = "VOL_SPIKE_NO_LIMITUP"
        except Exception:
            pass

        # START-B: 突破平台但没情绪（收盘突破前20日最高，涨幅<7）
        try:
            pct = float(row.get("涨跌幅") or 0)
            if not hist.empty and "收盘" in hist.columns and "最高" in hist.columns:
                closes = hist["收盘"].dropna()
                highs = hist["最高"].dropna()
                if len(closes) >= (BREAKOUT_N + 1) and len(highs) >= (BREAKOUT_N + 1):
                    today_close = float(closes.iloc[0])
                    prev_high = float(highs.iloc[1 : BREAKOUT_N + 1].max())
                    if today_close > prev_high and pct < START_PCT_LT:
                        start_signal = True
                        start_reason = (start_reason + "|" if start_reason else "") + "BREAKOUT_LOW_EMOTION"
        except Exception:
            pass

        return pd.Series(
            {
                "start_signal": bool(start_signal),
                "start_reason": start_reason,
                "out_signal": bool(out_signal),
                "out_reason": out_reason,
            }
        )

    sig_df = result_df.apply(_calc_start_out, axis=1)
    for c in ["start_signal", "start_reason", "out_signal", "out_reason"]:
        result_df[c] = sig_df.get(c)

    # Format scores for readability
    for col in ["score", "rs_price", "vol_score", "fund_jump", "close_score", "uniq_score"]:
        if col in result_df.columns:
            result_df[col] = pd.to_numeric(result_df[col], errors="coerce").fillna(0).round(2)

    final_cols = [
        "代码",
        "名称",
        "行业",
        "涨跌幅",
        "最新价",
        "主力净流入",
        "成交额",
        "score",
        "tags",
        "alert_level",
        "is_limit_up",
        "fund_jump",
        "rs_price",
        "vol_score",
        "close_score",
        "uniq_score",
        "days_in_pool",
        "start_signal",
        "start_reason",
        "out_signal",
        "out_reason",
    ]

    # 仅保留存在列
    result_df = result_df[[c for c in final_cols if c in result_df.columns]]

    # 保存历史（用于 days_in_pool / score对比）
    try:
        from aqquant.market.alert_history import save_daily_alerts

        save_daily_alerts(result_df)
    except Exception as e:
        print(f"警告：保存历史记录失败 - {e}")

    return {
        "dragons": result_df,
        "meta": {
            "mode": mode,
            "forced_fast": bool(locals().get('is_forced_fast', False)),
            "spot_rows": int(spot.shape[0]) if isinstance(spot, pd.DataFrame) else 0,
            "filtered_count": int(initial_selection.shape[0]) if isinstance(initial_selection, pd.DataFrame) else 0,
            "count": int(result_df.shape[0]) if isinstance(result_df, pd.DataFrame) else 0,
            "candidates_refined": int(len(top_candidates)) if "top_candidates" in locals() else int(len(initial_selection)),
            "elapsed": round(time.time() - start_time, 2),
            "version": "v3.4_a_mode_restored_with_signals",
        },
    }
