"""aqquant.market.mood

连板情绪高度分析模块

目标（保留原需求 + 增强可分析性）：
- 统计空间板、首板/二板/三板数、连板家数、炸板率/晋级率、梯队结构
- 提供短线可参与票集合筛选与评分（get_candidates）
- 新增：日期回放能力（date_str="YYYYMMDD"）
- 新增：验证/复盘辅助视角
    - get_warzone_candidates(date_str=None): 获取 2~4 板“战区”候选池
    - summarize_warzone_by_theme(warzone_df): 对战区做题材内对比汇总

说明：
- 由于此前 mood.py 源文件误删且无法从本地历史/反编译完整恢复，本文件为“兼容重建版”。
- 我们以“行为兼容 + 字段尽量对齐”为第一原则：
  analyze_limitup_mood / get_candidates 的返回结构、核心指标口径保持稳定。

使用:
from aqquant.market.mood import analyze_limitup_mood, get_candidates, get_warzone_candidates, summarize_warzone_by_theme
res = analyze_limitup_mood(days=10)
warzone = get_warzone_candidates(date_str="20240110")
summary = summarize_warzone_by_theme(warzone)
"""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from aqquant.utils.net import get_spot_cached

# 复用行业/题材标注工具
try:
    from aqquant.market.heat300 import (
        _map_industry_for_top300 as _map_industry_for_codes,
        _add_theme_labels as _add_theme_for_codes,
    )
except Exception:  # pragma: no cover
    _map_industry_for_codes = None  # type: ignore
    _add_theme_for_codes = None  # type: ignore

try:
    import akshare as ak
except Exception:  # pragma: no cover
    ak = None


# -----------------
# Internal helpers
# -----------------

def _ensure_theme_cols(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return df
    if "题材" not in df.columns:
        df["题材"] = ""
    if "行业" not in df.columns:
        df["行业"] = "未知"
    return df


def _safe_numeric(df: pd.DataFrame, col: str, default: float = 0.0) -> None:
    if col not in df.columns:
        df[col] = default
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default)


# -----------------
# Data access
# -----------------

def _get_limitup_pool(date_str: str | None = None) -> pd.DataFrame:
    """获取涨停池数据（优先 Eastmoney via AkShare: stock_zt_pool_em；失败则快照兜底）

    date_str:
      - None: 默认今天
      - "YYYYMMDD": 指定交易日（用于复盘回放/验证）

    返回 DF 预期字段（尽量提供）：
      代码, 名称, 涨跌幅, 连板数, 打开次数, 涨停原因, 成交额, 换手率, 流通市值, 主力净流入
    """

    # 1) 优先 Eastmoney 连板池（含连板数/开板次数/涨停原因等）
    if ak is not None and hasattr(ak, "stock_zt_pool_em"):
        try:
            d = date_str or datetime.now().strftime("%Y%m%d")
            df = ak.stock_zt_pool_em(date=d)
            if isinstance(df, pd.DataFrame) and not df.empty:
                col_map = {
                    "代码": "代码",
                    "名称": "名称",
                    "涨跌幅": "涨跌幅",
                    "连板数": "连板数",
                    "连板": "连板数",
                    "连板高度": "连板数",
                    "连续涨停天数": "连板数",
                    "连板天数": "连板数",
                    "开板数": "打开次数",
                    "开板次数": "打开次数",
                    "炸板次数": "打开次数",
                    "涨停原因类别": "涨停原因",
                    "涨停原因": "涨停原因",
                    "成交额": "成交额",
                    "成交金额": "成交额",
                    "换手率": "换手率",
                    "流通市值": "流通市值",
                    "总市值": "总市值",
                }
                for old, new in col_map.items():
                    if old in df.columns and new not in df.columns:
                        df.rename(columns={old: new}, inplace=True)

                # normalize code
                code_col = "代码" if "代码" in df.columns else None
                if not code_col:
                    for c in df.columns:
                        if str(c).endswith("代码"):
                            code_col = c
                            break
                if code_col and code_col != "代码":
                    df.rename(columns={code_col: "代码"}, inplace=True)
                if "代码" in df.columns:
                    df["代码"] = df["代码"].astype(str).str.zfill(6)

                if "打开次数" not in df.columns:
                    df["打开次数"] = 0

                # merge snapshot to fill cashflow/turnover/mcap if available
                try:
                    spot = get_spot_cached(ttl_sec=30, force_refresh=False)
                    if isinstance(spot, pd.DataFrame) and (not spot.empty) and ("代码" in spot.columns):
                        use_cols = [c for c in ["代码", "主力净流入", "换手率", "流通市值"] if c in spot.columns]
                        if len(use_cols) > 1:
                            df = df.merge(spot[use_cols].drop_duplicates("代码"), on="代码", how="left")
                except Exception:
                    pass

                return df
        except Exception as e:
            print(f"⚠ 获取涨停池失败: {e}")

    # 2) fallback: derive from spot snapshot (no true 连板数, default 1)
    try:
        spot = get_spot_cached(ttl_sec=30, force_refresh=False)
        if isinstance(spot, pd.DataFrame) and (not spot.empty) and ("涨跌幅" in spot.columns):
            df = spot[pd.to_numeric(spot["涨跌幅"], errors="coerce") >= 9.7].copy()
            df["连板数"] = 1
            keep_cols = [c for c in ["代码", "名称", "涨跌幅", "连板数", "主力净流入", "成交额", "换手率", "流通市值"] if c in df.columns]
            out = df[keep_cols].copy()
            out["打开次数"] = 0
            out["涨停原因"] = out.get("涨停原因", "")
            if "代码" in out.columns:
                out["代码"] = out["代码"].astype(str).str.zfill(6)
            return out
    except Exception:
        pass

    return pd.DataFrame()


# -----------------
# Mood metrics
# -----------------

def _calculate_mood_metrics(limitup_df: pd.DataFrame) -> Dict[str, Any]:
    """计算情绪指标（0-100）"""

    if limitup_df is None or limitup_df.empty:
        return {
            "total_count": 0,
            "space_board": 0,
            "first_board": 0,
            "second_board": 0,
            "third_board": 0,
            "continuous_board": 0,
            "blast_rate": 0.0,
            "upgrade_rate": 0.0,
            "avg_open_times": 0.0,
            "mood_score": 0,
            "mood_level": "冰点",
        }

    df = limitup_df.copy()
    if "连板数" not in df.columns:
        df["连板数"] = 1
    df["连板数"] = pd.to_numeric(df["连板数"], errors="coerce").fillna(1).astype(int)

    total = int(len(df))
    space_board = int((df["连板数"] >= 5).sum())
    first_board = int((df["连板数"] == 1).sum())
    second_board = int((df["连板数"] == 2).sum())
    third_board = int((df["连板数"] == 3).sum())
    continuous_board = int((df["连板数"] >= 2).sum())

    blast_rate = 0.0
    avg_open_times = 0.0
    if "打开次数" in df.columns:
        open_times = pd.to_numeric(df["打开次数"], errors="coerce").fillna(0)
        blasted = int((open_times >= 1).sum())
        blast_rate = float(blasted / max(1, total))
        avg_open_times = float(open_times.mean())

    upgrade_rate = float(continuous_board / max(1, total))

    mood_score = min(
        100,
        int(space_board * 20 + continuous_board * 5 + (1 - blast_rate) * 30 + upgrade_rate * 20),
    )

    if mood_score >= 80:
        mood_level = "亢奋"
    elif mood_score >= 60:
        mood_level = "活跃"
    elif mood_score >= 40:
        mood_level = "平稳"
    elif mood_score >= 20:
        mood_level = "低迷"
    else:
        mood_level = "冰点"

    return {
        "total_count": total,
        "space_board": space_board,
        "first_board": first_board,
        "second_board": second_board,
        "third_board": third_board,
        "continuous_board": continuous_board,
        "blast_rate": blast_rate,
        "upgrade_rate": upgrade_rate,
        "avg_open_times": avg_open_times,
        "mood_score": mood_score,
        "mood_level": mood_level,
    }


def _build_ladder(limitup_df: pd.DataFrame) -> pd.DataFrame:
    """构建连板梯队"""
    if limitup_df is None or limitup_df.empty:
        return pd.DataFrame(columns=["连板高度", "数量", "代表股票"])

    df = limitup_df.copy()
    if "连板数" not in df.columns:
        df["连板数"] = 1
    df["连板数"] = pd.to_numeric(df["连板数"], errors="coerce").fillna(1).astype(int)

    ladder = (
        df.groupby("连板数")
        .agg(数量=("代码", "count"), 代表股票=("名称", lambda x: "、".join(x.head(3).tolist())))
        .reset_index()
        .rename(columns={"连板数": "连板高度"})
        .sort_values("连板高度", ascending=False)
    )
    return ladder


def _infer_reason(df: pd.DataFrame) -> pd.DataFrame:
    """若缺少涨停原因，基于题材/行业/资金简推（用于展示，不作为交易逻辑）"""
    if df is None or df.empty:
        return df
    if "涨停原因" in df.columns:
        return df

    def _r(r: pd.Series) -> str:
        parts: List[str] = []
        th = str(r.get("题材") or "").strip()
        ind = str(r.get("行业") or "").strip()
        inflow = pd.to_numeric(pd.Series([r.get("主力净流入")])).iloc[0]
        pct = pd.to_numeric(pd.Series([r.get("涨跌幅")])).iloc[0]
        if th:
            parts.append(f"题材({th})")
        if ind:
            parts.append(f"行业({ind})")
        if pd.notna(inflow) and inflow > 0:
            parts.append("资金净流入")
        if pd.notna(pct) and pct >= 9.7:
            parts.append("涨停强势")
        return "、".join(parts) or "综合因素"

    df["涨停原因"] = df.apply(_r, axis=1)
    return df


# -----------------
# Public APIs
# -----------------

def analyze_limitup_mood(
    days: int = 10,
    ttl: float = 60.0,
    force_refresh: bool = False,
    date_str: str | None = None,
) -> Dict[str, Any]:
    """连板情绪高度分析（支持日期回放）"""

    start_time = time.time()
    errors: List[str] = []

    # 获取涨停池
    limitup_df = _get_limitup_pool(date_str)

    # 题材/行业补充
    try:
        if _add_theme_for_codes is not None and isinstance(limitup_df, pd.DataFrame) and not limitup_df.empty:
            limitup_df = _add_theme_for_codes(limitup_df)
        if _map_industry_for_codes is not None and isinstance(limitup_df, pd.DataFrame) and not limitup_df.empty:
            limitup_df = _map_industry_for_codes(limitup_df, max_industries=60)  # type: ignore
        limitup_df = _ensure_theme_cols(limitup_df)
    except Exception:
        limitup_df = _ensure_theme_cols(limitup_df)

    if limitup_df is None or limitup_df.empty:
        errors.append("无法获取涨停池数据")
        return {
            "today": _calculate_mood_metrics(pd.DataFrame()),
            "ladder": pd.DataFrame(),
            "timeline": pd.DataFrame(columns=["日期", "涨停数", "连板数", "空间板", "情绪评分"]),
            "limitup_pool": pd.DataFrame(),
            "meta": {
                "timestamp": time.time(),
                "elapsed": time.time() - start_time,
                "source": "empty",
                "errors": errors,
                "date": date_str or datetime.now().strftime("%Y%m%d"),
            },
        }

    # 推断原因（可选展示字段）
    try:
        limitup_df = _infer_reason(limitup_df)
    except Exception:
        pass

    today_metrics = _calculate_mood_metrics(limitup_df)
    ladder = _build_ladder(limitup_df)

    # timeline: 原实现里是 TODO，这里保持空表（兼容结构）
    timeline = pd.DataFrame(columns=["日期", "涨停数", "连板数", "空间板", "情绪评分"])

    elapsed = time.time() - start_time

    return {
        "today": today_metrics,
        "ladder": ladder,
        "timeline": timeline,
        "limitup_pool": limitup_df,
        "meta": {
            "timestamp": time.time(),
            "elapsed": elapsed,
            "source": "akshare" if (limitup_df is not None and not limitup_df.empty and ak is not None) else "snapshot",
            "errors": errors,
            "date": date_str or datetime.now().strftime("%Y%m%d"),
        },
    }


def get_candidates(
    min_score: int = 60,
    limit: int = 50,
    ttl: float = 60.0,
    force_refresh: bool = False,
    pool: pd.DataFrame | None = None,
    date_str: str | None = None,
) -> Dict[str, Any]:
    """短线可参与票集合筛选与评分（支持日期回放）

    筛选条件（偏保守口径，保持与旧版一致的字段假设）：
    - 非一字涨停（有打开次数或换手率 > 0）
    - 换手率 5-20%
    - 流通市值 30-200 亿
    - 主力净流入 > 0
    - 连板数 1-3（排除过高板）
    - 涨跌幅 >= 9.7%

    返回:
    {
        "candidates": pd.DataFrame,
        "count": int,
        "meta": {...}
    }
    """

    start_time = time.time()
    errors: List[str] = []

    limitup_df = pool.copy() if pool is not None else _get_limitup_pool(date_str)
    if limitup_df is None or limitup_df.empty:
        errors.append("无法获取涨停池数据")
        return {
            "candidates": pd.DataFrame(),
            "count": 0,
            "meta": {
                "timestamp": time.time(),
                "elapsed": time.time() - start_time,
                "source": "empty",
                "errors": errors,
                "date": date_str or datetime.now().strftime("%Y%m%d"),
            },
        }

    df = limitup_df.copy()

    # 题材/行业补充
    try:
        if _add_theme_for_codes is not None and not df.empty:
            df = _add_theme_for_codes(df)
        if _map_industry_for_codes is not None and not df.empty:
            df = _map_industry_for_codes(df, max_industries=60)  # type: ignore
    except Exception:
        pass
    df = _ensure_theme_cols(df)

    # ensure numeric cols
    for col in ["涨跌幅", "连板数", "主力净流入", "换手率", "流通市值", "成交额"]:
        _safe_numeric(df, col, default=0.0 if col != "连板数" else 1.0)
    df["连板数"] = df["连板数"].fillna(1).astype(int)

    if "打开次数" not in df.columns:
        df["打开次数"] = 0
    df["打开次数"] = pd.to_numeric(df["打开次数"], errors="coerce").fillna(0)

    # 基础筛选
    base = df.copy()

    # 非一字（打开次数>0 或 换手率>0）
    non_one_word = (base["打开次数"] > 0) | (base["换手率"] > 0)

    cond = (
        (base["涨跌幅"] >= 9.7)
        & non_one_word
        & (base["换手率"] >= 5)
        & (base["换手率"] <= 20)
        & (base["流通市值"] >= 30e8)
        & (base["流通市值"] <= 200e8)
        & (base["主力净流入"] > 0)
        & (base["连板数"] >= 1)
        & (base["连板数"] <= 3)
    )

    cand = base[cond].copy()
    if cand.empty:
        return {
            "candidates": pd.DataFrame(),
            "count": 0,
            "meta": {
                "timestamp": time.time(),
                "elapsed": time.time() - start_time,
                "source": "akshare" if ak is not None else "snapshot",
                "errors": errors,
                "date": date_str or datetime.now().strftime("%Y%m%d"),
            },
        }

    # 评分（0-100）
    # 连板数：1板20, 2板30, 3板25
    lb_score_map = {1: 20, 2: 30, 3: 25}
    cand["lb_score"] = cand["连板数"].map(lb_score_map).fillna(15)

    # 主力净流入：归一化×30（简单缩放，避免指标膨胀）
    inflow = cand["主力净流入"].astype(float)
    inflow_norm = (inflow / inflow.abs().max()).fillna(0).clip(0, 1)
    cand["inflow_score"] = inflow_norm * 30

    # 换手率：10-15%最佳 20分（抛物线/三角形近似）
    turn = cand["换手率"].astype(float)
    cand["turn_score"] = (1 - (turn - 12.5).abs() / 7.5).clip(0, 1) * 20

    # 封板强度：(1 - 打开次数/5) × 15
    opens = cand["打开次数"].astype(float)
    cand["seal_score"] = (1 - (opens / 5)).clip(0, 1) * 15

    # 流通市值：50-100亿最佳 15分
    mcap = cand["流通市值"].astype(float)
    # 在 [50,100] 亿内得满分，向两侧线性衰减到 0
    mcap_yi = mcap / 1e8
    cand["mcap_score"] = (1 - ((mcap_yi - 75).abs() / 50)).clip(0, 1) * 15

    cand["score"] = (
        cand["lb_score"]
        + cand["inflow_score"]
        + cand["turn_score"]
        + cand["seal_score"]
        + cand["mcap_score"]
    ).round(2)

    cand = cand[cand["score"] >= float(min_score)].copy()
    cand = cand.sort_values("score", ascending=False).head(int(limit)).copy()

    keep_cols = [
        "代码",
        "名称",
        "题材",
        "行业",
        "涨跌幅",
        "连板数",
        "打开次数",
        "主力净流入",
        "换手率",
        "流通市值",
        "score",
    ]
    keep_cols = [c for c in keep_cols if c in cand.columns]

    return {
        "candidates": cand[keep_cols].reset_index(drop=True),
        "count": int(cand.shape[0]),
        "meta": {
            "timestamp": time.time(),
            "elapsed": time.time() - start_time,
            "source": "akshare" if ak is not None else "snapshot",
            "errors": errors,
            "date": date_str or datetime.now().strftime("%Y%m%d"),
        },
    }


# -----------------
# New: validation helpers
# -----------------

def get_warzone_candidates(date_str: str | None = None) -> pd.DataFrame:
    """获取指定交易日的“战区”候选池（2~4 连板）"""

    limit_df = _get_limitup_pool(date_str)
    if limit_df is None or limit_df.empty:
        return pd.DataFrame(columns=["代码", "名称", "连板数", "打开次数", "题材", "行业"])

    # 补题材/行业
    try:
        if _add_theme_for_codes is not None and not limit_df.empty:
            limit_df = _add_theme_for_codes(limit_df)
        if _map_industry_for_codes is not None and not limit_df.empty:
            limit_df = _map_industry_for_codes(limit_df, max_industries=60)  # type: ignore
    except Exception:
        pass

    limit_df = _ensure_theme_cols(limit_df)

    if "连板数" not in limit_df.columns:
        limit_df["连板数"] = 1
    limit_df["连板数"] = pd.to_numeric(limit_df["连板数"], errors="coerce").fillna(1).astype(int)

    if "打开次数" not in limit_df.columns:
        limit_df["打开次数"] = 0
    limit_df["打开次数"] = pd.to_numeric(limit_df["打开次数"], errors="coerce").fillna(0).astype(int)

    warzone_df = limit_df[(limit_df["连板数"] >= 2) & (limit_df["连板数"] <= 4)].copy()

    keep_cols = [
        "代码",
        "名称",
        "连板数",
        "打开次数",
        "题材",
        "行业",
        "涨跌幅",
        "主力净流入",
        "换手率",
        "成交额",
        "涨停原因",
    ]
    keep_cols = [c for c in keep_cols if c in warzone_df.columns]
    return warzone_df[keep_cols].reset_index(drop=True)


def summarize_warzone_by_theme(warzone_df: pd.DataFrame) -> pd.DataFrame:
    """对战区 DF 做题材汇总：题材 / 家数 / 最高连板 / 代表股票"""

    if warzone_df is None or warzone_df.empty:
        return pd.DataFrame(columns=["题材", "家数", "最高连板", "代表股票"])

    w = warzone_df.copy()
    w = _ensure_theme_cols(w)

    # 空题材归一到“(无题材)”方便看
    w["题材"] = w["题材"].astype(str).replace({"": "(无题材)", "nan": "(无题材)", "None": "(无题材)"})

    out = (
        w.groupby("题材")
        .agg(家数=("代码", "count"), 最高连板=("连板数", "max"), 代表股票=("名称", lambda s: "、".join(pd.Series(s).head(3))))
        .reset_index()
        .sort_values(["家数", "最高连板"], ascending=False)
    )

    return out


