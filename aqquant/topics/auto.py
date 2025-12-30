"""
自动热门题材Top3检测（不依赖配置）

思路：
1) 取概念板块（优先）或行业板块（兜底）的当日榜单
2) 先按板块级涨幅预选TopK（减少成分抓取量）
3) 对每个候选取成分，与全市场快照合并，计算热度：
   heat = 0.5*norm(平均涨跌幅) + 0.4*norm(主力净流入总额) + 0.1*norm(涨停家数比)
4) 选出Top3，返回概览 + 细节

注意：
- 使用 aqquant.utils.net.fetch_spot_safe() 规避代理导致的异常
- 若概念接口不可用，自动用行业接口兜底
"""
from __future__ import annotations

from typing import Dict, Any, List, Tuple
import pandas as pd
import numpy as np
try:
    import akshare as ak
except Exception:
    ak = None  # optional

from aqquant.utils.net import get_spot_cached, em_list_industry_boards, em_board_cons


def _safe_num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def _norm(series: pd.Series) -> pd.Series:
    s = _safe_num(series).fillna(0)
    vmin, vmax = float(s.min()), float(s.max())
    if vmax - vmin < 1e-12:
        return pd.Series(0.0, index=s.index)
    return (s - vmin) / (vmax - vmin)


def _get_concept_list() -> pd.DataFrame | None:
    # 优先 THS 概念列表，兜底 EM
    # THS: ak.stock_board_concept_name_ths()
    try:
        if ak is not None and hasattr(ak, "stock_board_concept_name_ths"):
            df = ak.stock_board_concept_name_ths()
            # 常见列：'概念名称' 或 '名称', '涨跌幅'
            name_col = "概念名称" if "概念名称" in df.columns else ("名称" if "名称" in df.columns else None)
            pct_col = "涨跌幅" if "涨跌幅" in df.columns else None
            if name_col:
                cols = [c for c in [name_col, pct_col] if c]
                return df[cols].rename(columns={name_col: "题材", pct_col: "板块涨跌幅"})
    except Exception:
        pass
    try:
        if ak is not None and hasattr(ak, "stock_board_concept_name_em"):
            df = ak.stock_board_concept_name_em()
            name_col = "板块名称" if "板块名称" in df.columns else ("名称" if "名称" in df.columns else None)
            pct_col = "涨跌幅" if "涨跌幅" in df.columns else None
            if name_col:
                cols = [c for c in [name_col, pct_col] if c]
                return df[cols].rename(columns={name_col: "题材", pct_col: "板块涨跌幅"})
    except Exception:
        pass
    return None


def _get_concept_cons(name: str) -> pd.DataFrame | None:
    # 优先 THS 成分，兜底 EM 概念成分
    try:
        if ak is not None and hasattr(ak, "stock_board_concept_cons_ths"):
            cons = ak.stock_board_concept_cons_ths(symbol=name)
            code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
            name_col = "名称" if "名称" in cons.columns else ("股票简称" if "股票简称" in cons.columns else None)
            keep = [code_col] + ([name_col] if name_col else [])
            cons = cons[keep].rename(columns={code_col: "代码", name_col: "名称"})
            cons["代码"] = cons["代码"].astype(str).str.zfill(6)
            return cons
    except Exception:
        pass
    try:
        if ak is not None and hasattr(ak, "stock_board_concept_cons_em"):
            cons = ak.stock_board_concept_cons_em(symbol=name)
            code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
            name_col = "名称" if "名称" in cons.columns else ("股票简称" if "股票简称" in cons.columns else None)
            keep = [code_col] + ([name_col] if name_col else [])
            cons = cons[keep].rename(columns={code_col: "代码", name_col: "名称"})
            cons["代码"] = cons["代码"].astype(str).str.zfill(6)
            return cons
    except Exception:
        pass
    return None


def _get_industry_list() -> pd.DataFrame | None:
    # 优先使用 东财 push2 行业列表（更稳定），再尝试 THS/EM
    try:
        # 软重试 2 次，缓解偶发空返回
        for _ in range(2):
            boards = em_list_industry_boards()
            if boards is not None and not boards.empty:
                out = boards.rename(columns={"行业": "题材"}).copy()
                if "板块涨跌幅" not in out.columns:
                    out["板块涨跌幅"] = None
                # 保留 BK 代码供后续成分抓取定位
                return out[["题材", "BK代码", "板块涨跌幅"]]
    except Exception:
        pass
    # 退化到 THS 行业列表
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_name_ths"):
            df = ak.stock_board_industry_name_ths()
            name_col = "行业名称" if "行业名称" in df.columns else ("名称" if "名称" in df.columns else None)
            pct_col = "涨跌幅" if "涨跌幅" in df.columns else None
            if name_col:
                cols = [c for c in [name_col, pct_col] if c]
                return df[cols].rename(columns={name_col: "题材", pct_col: "板块涨跌幅"})
    except Exception:
        pass
    # 再退化到 EM（akshare）
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_name_em"):
            df = ak.stock_board_industry_name_em()
            name_col = "板块名称" if "板块名称" in df.columns else ("名称" if "名称" in df.columns else None)
            pct_col = "涨跌幅" if "涨跌幅" in df.columns else None
            if name_col:
                cols = [c for c in [name_col, pct_col] if c]
                return df[cols].rename(columns={name_col: "题材", pct_col: "板块涨跌幅"})
    except Exception:
        pass
    return None


def _get_industry_cons(name: str) -> pd.DataFrame | None:
    # 优先 THS 行业成分，兜底 EM 行业成分
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_cons_ths"):
            cons = ak.stock_board_industry_cons_ths(symbol=name)
            code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
            name_col = "名称" if "名称" in cons.columns else ("股票简称" if "股票简称" in cons.columns else None)
            keep = [code_col] + ([name_col] if name_col else [])
            cons = cons[keep].rename(columns={code_col: "代码", name_col: "名称"})
            cons["代码"] = cons["代码"].astype(str).str.zfill(6)
            return cons
    except Exception:
        pass
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_cons_em"):
            cons = ak.stock_board_industry_cons_em(symbol=name)
            code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
            name_col = "名称" if "名称" in cons.columns else ("股票简称" if "股票简称" in cons.columns else None)
            keep = [code_col] + ([name_col] if name_col else [])
            cons = cons[keep].rename(columns={code_col: "代码", name_col: "名称"})
            cons["代码"] = cons["代码"].astype(str).str.zfill(6)
            return cons
    except Exception:
        pass
    return None


def detect_top_themes_top3(max_candidates: int = 40, force_refresh: bool = False, ttl: float = 30.0) -> Dict[str, Any]:
    """
    自动检测当日热门题材Top3。
    Returns:
        {
          'themes': DataFrame[题材, 板块涨跌幅, 平均涨跌幅, 主力净流入, 涨停家数, 成分数, 热度评分],
          'details': { 题材: {'members': DataFrame(合并快照), 'leaders_by_inflow': df, 'leaders_by_pct': df} }
        }
    """
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)

    # 1) 概念榜单优先，兜底行业榜单
    is_concept = True
    lst = _get_concept_list()
    cons_fetcher = _get_concept_cons
    if lst is None or lst.empty:
        is_concept = False
        lst = _get_industry_list()
        cons_fetcher = _get_industry_cons
    if lst is None or lst.empty:
        # 无法获取榜单
        return {"themes": pd.DataFrame(), "details": {}, "source": "none"}

    # 预选TopK（按板块涨跌幅）
    if "板块涨跌幅" in lst.columns:
        lst = lst.sort_values("板块涨跌幅", ascending=False)
    candidates_df = lst.head(max_candidates).copy()

    rows: List[Dict[str, Any]] = []
    details: Dict[str, Any] = {}

    for _, row in candidates_df.iterrows():
        name = row["题材"]
        bk = str(row.get("BK代码") or "")
        cons = None
        if bk:
            # 直接用东财 BK 代码取成分，避免 akshare 失败
            try:
                cons = em_board_cons(bk)
            except Exception:
                cons = None
        if cons is None or cons.empty:
            cons = cons_fetcher(name)
        if cons is None or cons.empty:
            continue
        sub = cons.merge(spot, on="代码", how="left")
        if sub.empty:
            continue
        # 统一名称列，避免出现 名称_x/名称_y 导致后续 KeyError
        if "名称" not in sub.columns:
            if "名称_x" in sub.columns and "名称_y" in sub.columns:
                sub["名称"] = sub["名称_x"].fillna(sub["名称_y"])
            elif "名称_x" in sub.columns:
                sub["名称"] = sub["名称_x"]
            elif "名称_y" in sub.columns:
                sub["名称"] = sub["名称_y"]
        inflow_sum = _safe_num(sub.get("主力净流入")).sum()
        avg_pct = _safe_num(sub.get("涨跌幅")).mean()
        # 涨停家数（>=9.7%）
        limit_up = int((_safe_num(sub.get("涨跌幅")) >= 9.7).sum())
        N = len(sub)
        rows.append({
            "题材": name,
            "平均涨跌幅": avg_pct,
            "主力净流入": inflow_sum,
            "涨停家数": limit_up,
            "成分数": N,
        })
        # 选择榜单时确保必要列存在
        for c in ["主力净流入", "涨跌幅"]:
            if c not in sub.columns:
                sub[c] = pd.NA
        leaders_inflow = sub.sort_values("主力净流入", ascending=False).head(5)[["代码", "名称", "涨跌幅", "主力净流入"]]
        leaders_pct = sub.sort_values("涨跌幅", ascending=False).head(5)[["代码", "名称", "涨跌幅", "主力净流入"]]
        details[name] = {
            "members": sub,
            "leaders_by_inflow": leaders_inflow,
            "leaders_by_pct": leaders_pct,
        }

    if not rows and is_concept:
        # 概念路径未产出，退化到行业路径再尝试一次（使用 EM 行业板块，更稳定）
        lst = _get_industry_list()
        cons_fetcher = _get_industry_cons
        if lst is not None and not lst.empty:
            if "板块涨跌幅" in lst.columns:
                lst = lst.sort_values("板块涨跌幅", ascending=False)
            candidates_df = lst.head(max_candidates).copy()
            for _, row in candidates_df.iterrows():
                name = row["题材"]
                bk = str(row.get("BK代码") or "")
                cons = None
                if bk:
                    try:
                        cons = em_board_cons(bk)
                    except Exception:
                        cons = None
                if cons is None or cons.empty:
                    cons = cons_fetcher(name)
                if cons is None or cons.empty:
                    continue
                sub = cons.merge(spot, on="代码", how="left")
                if sub.empty:
                    continue
                if "名称" not in sub.columns:
                    if "名称_x" in sub.columns and "名称_y" in sub.columns:
                        sub["名称"] = sub["名称_x"].fillna(sub["名称_y"])
                    elif "名称_x" in sub.columns:
                        sub["名称"] = sub["名称_x"]
                    elif "名称_y" in sub.columns:
                        sub["名称"] = sub["名称_y"]
                inflow_sum = _safe_num(sub.get("主力净流入")).sum()
                avg_pct = _safe_num(sub.get("涨跌幅")).mean()
                limit_up = int((_safe_num(sub.get("涨跌幅")) >= 9.7).sum())
                N = len(sub)
                rows.append({
                    "题材": name,
                    "平均涨跌幅": avg_pct,
                    "主力净流入": inflow_sum,
                    "涨停家数": limit_up,
                    "成分数": N,
                })
                for c in ["主力净流入", "涨跌幅"]:
                    if c not in sub.columns:
                        sub[c] = pd.NA
                leaders_inflow = sub.sort_values("主力净流入", ascending=False).head(5)[["代码", "名称", "涨跌幅", "主力净流入"]]
                leaders_pct = sub.sort_values("涨跌幅", ascending=False).head(5)[["代码", "名称", "涨跌幅", "主力净流入"]]
                details[name] = {
                    "members": sub,
                    "leaders_by_inflow": leaders_inflow,
                    "leaders_by_pct": leaders_pct,
                }
            is_concept = False  # 已切为行业来源

    if not rows:
        return {"themes": pd.DataFrame(), "details": {}, "source": "concept" if is_concept else "industry"}

    df = pd.DataFrame(rows)
    # 计算热度
    df["heat_pct"] = _norm(df["平均涨跌幅"])  # 趋势
    df["heat_flow"] = _norm(df["主力净流入"])  # 资金
    df["heat_up"] = _norm(df["涨停家数"] / df["成分数"].replace(0, np.nan)).fillna(0)  # 氛围
    df["热度评分"] = df["heat_pct"] * 0.5 + df["heat_flow"] * 0.4 + df["heat_up"] * 0.1

    top3 = df.sort_values("热度评分", ascending=False).head(3)

    return {"themes": top3.reset_index(drop=True), "details": details, "source": "concept" if is_concept else "industry"}


