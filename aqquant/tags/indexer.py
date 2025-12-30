"""
标签索引器（股票 ↔︎ 题材/行业）
- 每日生成 stock_tags_today（逐股逐标签）与 tag_summary_today（逐标签汇总）快照
- 支持从概念与行业两个维度反向构建映射
- 结合全市场快照，计算强弱与热度评分

用法:
    from aqquant.tags.indexer import build_tag_index, save_today_snapshots
    res = build_tag_index(force_refresh=True)
    save_today_snapshots(res)
"""
from __future__ import annotations

from typing import Dict, Any, List, Tuple, DefaultDict
from collections import defaultdict
from datetime import datetime
import pandas as pd
import numpy as np

try:
    import akshare as ak
except Exception:
    ak = None  # optional

from aqquant.utils.net import get_spot_cached, em_list_industry_boards, em_board_cons
from aqquant.utils.db import get_store
from itertools import combinations


# -------- 同义词/别名 --------
_TAG_ALIASES = {
    "航天": ["航天", "航天航空", "航天军工", "军工", "国防军工"],
    "海峡": ["海峡", "海峡基建", "海峡板块", "福建"],
}


def normalize_tag(name: str) -> List[str]:
    """返回该标签可能对应的别名集合（包含自身）。"""
    if not name:
        return []
    name = str(name).strip()
    for k, vals in _TAG_ALIASES.items():
        if name == k or name in vals:
            return list({k, *vals})
    return [name]


# -------- 安全数值转换 --------

def _safe_num_series(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce").fillna(0)


def _safe_num(v) -> float:
    try:
        return float(v)
    except Exception:
        return 0.0


# -------- 抓取列表与成分 --------

def _concept_list() -> pd.DataFrame:
    # 优先 THS 概念
    try:
        if ak is not None and hasattr(ak, "stock_board_concept_name_ths"):
            df = ak.stock_board_concept_name_ths()
            name_col = "概念名称" if "概念名称" in df.columns else ("名称" if "名称" in df.columns else None)
            if name_col:
                return df[[name_col]].rename(columns={name_col: "标签"})
    except Exception:
        pass
    # 兜底 EM 概念
    try:
        if ak is not None and hasattr(ak, "stock_board_concept_name_em"):
            df = ak.stock_board_concept_name_em()
            name_col = "板块名称" if "板块名称" in df.columns else ("名称" if "名称" in df.columns else None)
            if name_col:
                return df[[name_col]].rename(columns={name_col: "标签"})
    except Exception:
        pass
    return pd.DataFrame(columns=["标签"])  # 空


def _concept_cons(name: str) -> pd.DataFrame:
    try:
        if ak is not None and hasattr(ak, "stock_board_concept_cons_ths"):
            cons = ak.stock_board_concept_cons_ths(symbol=name)
            code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
            name_col = "名称" if "名称" in cons.columns else ("股票简称" if "股票简称" in cons.columns else None)
            keep = [code_col] + ([name_col] if name_col else [])
            out = cons[keep].rename(columns={code_col: "代码", name_col: "名称"})
            out["代码"] = out["代码"].astype(str).str.zfill(6)
            return out
    except Exception:
        pass
    try:
        if ak is not None and hasattr(ak, "stock_board_concept_cons_em"):
            cons = ak.stock_board_concept_cons_em(symbol=name)
            code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
            name_col = "名称" if "名称" in cons.columns else ("股票简称" if "股票简称" in cons.columns else None)
            keep = [code_col] + ([name_col] if name_col else [])
            out = cons[keep].rename(columns={code_col: "代码", name_col: "名称"})
            out["代码"] = out["代码"].astype(str).str.zfill(6)
            return out
    except Exception:
        pass
    return pd.DataFrame(columns=["代码", "名称"])  # 空


def _industry_list() -> pd.DataFrame:
    try:
        boards = em_list_industry_boards()
        if boards is not None and not boards.empty:
            return boards.rename(columns={"行业": "标签"})[["BK代码", "标签"]]
    except Exception:
        pass
    # 兜底 THS/EM 行业名称（无 BK 亦可）
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_name_ths"):
            df = ak.stock_board_industry_name_ths()
            name_col = "行业名称" if "行业名称" in df.columns else ("名称" if "名称" in df.columns else None)
            if name_col:
                return df[[name_col]].rename(columns={name_col: "标签"})
    except Exception:
        pass
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_name_em"):
            df = ak.stock_board_industry_name_em()
            name_col = "板块名称" if "板块名称" in df.columns else ("名称" if "名称" in df.columns else None)
            if name_col:
                return df[[name_col]].rename(columns={name_col: "标签"})
    except Exception:
        pass
    return pd.DataFrame(columns=["标签"])  # 空


def _industry_cons(name: str, bk: str | None = None) -> pd.DataFrame:
    # 优先东财 BK 代码
    if bk:
        try:
            return em_board_cons(bk)
        except Exception:
            pass
    # 兜底 THS/EM
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_cons_ths"):
            cons = ak.stock_board_industry_cons_ths(symbol=name)
            code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
            name_col = "名称" if "名称" in cons.columns else ("股票简称" if "股票简称" in cons.columns else None)
            keep = [code_col] + ([name_col] if name_col else [])
            out = cons[keep].rename(columns={code_col: "代码", name_col: "名称"})
            out["代码"] = out["代码"].astype(str).str.zfill(6)
            return out
    except Exception:
        pass
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_cons_em"):
            cons = ak.stock_board_industry_cons_em(symbol=name)
            code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
            name_col = "名称" if "名称" in cons.columns else ("股票简称" if "股票简称" in cons.columns else None)
            keep = [code_col] + ([name_col] if name_col else [])
            out = cons[keep].rename(columns={code_col: "代码", name_col: "名称"})
            out["代码"] = out["代码"].astype(str).str.zfill(6)
            return out
    except Exception:
        pass
    return pd.DataFrame(columns=["代码", "名称"])  # 空


# -------- 指标与评分 --------

def _norm(s: pd.Series) -> pd.Series:
    s = _safe_num_series(s)
    if s.empty:
        return s
    vmin, vmax = float(s.min()), float(s.max())
    if vmax - vmin < 1e-9:
        return pd.Series(0.0, index=s.index)
    return (s - vmin) / (vmax - vmin)


def score_tag_strength(df_members: pd.DataFrame) -> float:
    # 热度评分：趋势0.5 + 资金0.4 + 涨停氛围0.1
    pct = _safe_num_series(df_members.get("涨跌幅", pd.Series()))
    flow = _safe_num_series(df_members.get("主力净流入", pd.Series()))
    up = (pct >= 9.7).astype(float)
    up_ratio = up.sum() / max(len(df_members), 1)
    score = (_norm(pct).mean() * 0.5 + _norm(flow).mean() * 0.4 + up_ratio * 0.1)
    return float(round(score, 4))


def score_stock_in_tag(row: pd.Series, members: pd.DataFrame) -> float:
    # 个股在标签内的强度：涨幅rank与净流入rank 均值
    if members is None or members.empty:
        return 0.0
    tmp = members.copy()
    tmp["涨跌幅"] = _safe_num_series(tmp.get("涨跌幅", 0))
    tmp["主力净流入"] = _safe_num_series(tmp.get("主力净流入", 0))
    # rank 越大越强
    tmp["rank_pct"] = tmp["涨跌幅"].rank(pct=True)
    tmp["rank_flow"] = tmp["主力净流入"].rank(pct=True)
    me = tmp[tmp["代码"] == row.get("代码")]
    if me.empty:
        return 0.0
    r = float(me["rank_pct"].iloc[0] * 0.6 + me["rank_flow"].iloc[0] * 0.4)
    return round(r, 4)


# -------- 组合挖掘：热门标签组合（自动） --------

def top_tag_combos(top_stocks: int = 200, min_count: int = 3, limit: int = 50) -> Dict[str, Any]:
    """基于当下“热门个股”，自动挖掘今日热门标签组合（两两组合）。
    步骤：
    1) 读取 stock_tag_count_today（热门个股排名：主力净流入 -> 个股强度 -> 平均涨跌幅）
    2) 对这些个股的标签做两两组合，统计全市场拥有该组合的股票集合
    3) 对每个组合计算：覆盖数、平均涨跌幅、净流入总额、平均个股强度、热度评分
    4) 返回 Top N 组合以及各组合的示例股票
    """
    store = get_store()
    if not store.ok():
        return {"combos": [], "meta": {"error": "db not connected"}}
    # 读取标签明细与聚合
    st = store.load_df("stock_tags_today") if store.has_table("stock_tags_today") else pd.DataFrame()
    sc = store.load_df("stock_tag_count_today") if store.has_table("stock_tag_count_today") else pd.DataFrame()
    if st is None or st.empty:
        return {"combos": [], "meta": {"error": "empty stock_tags_today"}}
    # 选取热门个股（若聚合表缺失则临时聚合）
    if sc is None or sc.empty:
        tmp = st.groupby(["代码", "名称"], as_index=False).agg({
            "个股强度": "mean", "涨跌幅": "mean", "主力净流入": "sum"})
        sc = tmp
    # 排序与截断
    for col in ["主力净流入", "个股强度", "涨跌幅"]:
        if col not in sc.columns:
            sc[col] = 0
        sc[col] = pd.to_numeric(sc[col], errors="coerce").fillna(0)
    sc_sorted = sc.sort_values(["主力净流入", "个股强度", "涨跌幅"], ascending=False).head(top_stocks)
    hot_codes = set(sc_sorted["代码"].astype(str).tolist())
    # code -> tags
    cur = st.copy()
    cur["代码"] = cur["代码"].astype(str)
    code2tags = cur.groupby("代码")["标签"].apply(lambda s: sorted(set([str(x) for x in s if str(x).strip()]))).to_dict()
    # 全市场：标签->codes 反向索引（方便组合聚合）
    tag2codes: Dict[str, set] = defaultdict(set)
    for code, tags in code2tags.items():
        for t in tags:
            tag2codes[t].add(code)
    # 统计组合
    combo_stats: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for code in hot_codes:
        tags = code2tags.get(code, [])
        if not tags or len(tags) < 2:
            continue
        for t1, t2 in combinations(tags, 2):
            a, b = sorted([t1, t2])
            key = (a, b)
            if key in combo_stats:
                continue  # 组合键仅按标签，不重复由多个热门个股触发即可
            # 拥有该组合的股票集合 = 交集
            codes_ab = list(tag2codes.get(a, set()) & tag2codes.get(b, set()))
            if len(codes_ab) < min_count:
                continue
            # 聚合指标
            subset = sc[sc["代码"].astype(str).isin(codes_ab)].copy()
            if subset.empty:
                # 若聚合表无，回退到 st 聚合
                subset = st[st["代码"].astype(str).isin(codes_ab)].groupby(["代码", "名称"], as_index=False).agg({
                    "个股强度": "mean", "涨跌幅": "mean", "主力净流入": "sum"})
            mean_pct = pd.to_numeric(subset.get("平均涨跌幅") if "平均涨跌幅" in subset.columns else subset.get("涨跌幅"), errors="coerce").fillna(0).mean()
            sum_flow = pd.to_numeric(subset.get("主力净流入"), errors="coerce").fillna(0).sum()
            mean_strength = pd.to_numeric(subset.get("个股强度"), errors="coerce").fillna(0).mean()
            combo_stats[key] = {
                "标签1": a,
                "标签2": b,
                "覆盖数": int(len(codes_ab)),
                "平均涨跌幅": float(round(mean_pct, 4)),
                "主力净流入": float(round(sum_flow, 2)),
                "平均强度": float(round(mean_strength, 4)),
                "示例股票": subset.sort_values(["个股强度", "主力净流入", "涨跌幅"], ascending=False).head(10)[["代码","名称","个股强度","涨跌幅","主力净流入"]].to_dict("records"),
            }
    if not combo_stats:
        return {"combos": [], "meta": {"count": 0}}
    # 计算热度评分并排序
    dfc = pd.DataFrame(combo_stats.values())
    for c in ["平均涨跌幅", "主力净流入", "覆盖数", "平均强度"]:
        if c not in dfc.columns:
            dfc[c] = 0.0
        dfc[c] = pd.to_numeric(dfc[c], errors="coerce").fillna(0)
    def _norm(s: pd.Series) -> pd.Series:
        if s.empty:
            return s
        vmin, vmax = float(s.min()), float(s.max())
        if vmax - vmin < 1e-9:
            return pd.Series(0.0, index=s.index)
        return (s - vmin) / (vmax - vmin)
    dfc["score_pct"] = _norm(dfc["平均涨跌幅"])      # 趋势
    dfc["score_flow"] = _norm(dfc["主力净流入"])     # 资金
    dfc["score_cov"] = _norm(dfc["覆盖数"])        # 覆盖
    dfc["score_str"] = _norm(dfc["平均强度"])      # 强度
    dfc["热度评分"] = dfc["score_pct"]*0.4 + dfc["score_flow"]*0.4 + dfc["score_cov"]*0.1 + dfc["score_str"]*0.1
    dfc = dfc.sort_values(["热度评分","主力净流入","覆盖数"], ascending=False).head(limit).reset_index(drop=True)
    return {"combos": dfc.to_dict("records"), "meta": {"count": int(dfc.shape[0])}}


# -------- 主流程：构建索引 --------

def build_tag_index(max_concepts: int = 120, max_industries: int = 120, force_refresh: bool = False, ttl: float = 30.0) -> Dict[str, Any]:
    """构建【股票-标签】索引并返回 DataFrame 结果。
    Returns: {
        'stock_tags': DataFrame[代码, 名称, 标签, 标签类型, 涨跌幅, 主力净流入, 标签强度, 个股强度, 更新时间],
        'tag_summary': DataFrame[标签, 标签类型, 成分数, 平均涨跌幅, 主力净流入, 涨停家数, 热度评分, 更新时间],
        'meta': {...}
    }
    """
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    if spot is None or spot.empty:
        return {"stock_tags": pd.DataFrame(), "tag_summary": pd.DataFrame(), "meta": {"error": "empty snapshot"}}

    # 1) 收集概念与行业候选
    concept_df = _concept_list().dropna().drop_duplicates().head(max_concepts)
    industry_df = _industry_list().dropna().drop_duplicates().head(max_industries)

    # 2) 逐标签抓取成分并与快照合并
    tag_to_members: Dict[Tuple[str, str], pd.DataFrame] = {}

    # 概念
    for _, r in concept_df.iterrows():
        tag = str(r.get("标签") or "").strip()
        if not tag:
            continue
        cons = _concept_cons(tag)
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
        tag_to_members[(tag, "概念")] = sub

    # 行业
    for _, r in industry_df.iterrows():
        tag = str(r.get("标签") or "").strip()
        if not tag:
            continue
        bk = str(r.get("BK代码") or "").strip() if "BK代码" in r else None
        cons = _industry_cons(tag, bk=bk if bk else None)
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
        tag_to_members[(tag, "行业")] = sub

    if not tag_to_members:
        return {"stock_tags": pd.DataFrame(), "tag_summary": pd.DataFrame(), "meta": {"error": "no tags"}}

    # 3) 组装 tag_summary
    ts_rows: List[Dict[str, Any]] = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for (tag, ttype), mem in tag_to_members.items():
        N = int(mem.shape[0])
        pct_avg = _safe_num_series(mem.get("涨跌幅", pd.Series())).mean()
        flow_sum = _safe_num_series(mem.get("主力净流入", pd.Series())).sum()
        up_cnt = int((_safe_num_series(mem.get("涨跌幅", pd.Series())) >= 9.7).sum())
        heat = score_tag_strength(mem)
        ts_rows.append({
            "标签": tag,
            "标签类型": ttype,
            "成分数": N,
            "平均涨跌幅": round(pct_avg, 4),
            "主力净流入": round(flow_sum, 2),
            "涨停家数": up_cnt,
            "热度评分": round(heat, 4),
            "更新时间": now_str,
        })
    tag_summary = pd.DataFrame(ts_rows)

    # 4) 组装 stock_tags（逐股逐标签一行）
    st_rows: List[Dict[str, Any]] = []
    for (tag, ttype), mem in tag_to_members.items():
        mem2 = mem.copy()
        mem2["标签"] = tag
        mem2["标签类型"] = ttype
        mem2["个股强度"] = mem2.apply(lambda row: score_stock_in_tag(row, mem), axis=1)
        keep_cols = [c for c in [
            "代码", "名称", "标签", "标签类型", "涨跌幅", "主力净流入", "个股强度"
        ] if c in mem2.columns]
        tmp = mem2[keep_cols].copy()
        tmp["更新时间"] = now_str
        st_rows.append(tmp)
    stock_tags = pd.concat(st_rows, ignore_index=True) if st_rows else pd.DataFrame(
        columns=["代码","名称","标签","标签类型","涨跌幅","主力净流入","个股强度","更新时间"]
    )

    # 5) 返回
    return {
        "stock_tags": stock_tags,
        "tag_summary": tag_summary.sort_values(["热度评分","主力净流入"], ascending=False).reset_index(drop=True),
        "meta": {
            "tags": int(tag_summary.shape[0]),
            "relations": int(stock_tags.shape[0]),
            "timestamp": now_str,
        }
    }


def save_today_snapshots(res: Dict[str, Any]) -> Dict[str, Any]:
    """保存当日快照到 MySQL。表名：stock_tags_today, tag_summary_today, stock_tag_count_today"""
    store = get_store()
    ok1 = ok2 = ok3 = False
    if store.ok():
        st = res.get("stock_tags")
        ts = res.get("tag_summary")
        if isinstance(st, pd.DataFrame) and not st.empty:
            ok1 = store.save_df("stock_tags_today", st, mode="replace")
            # 计算每只股票的标签数量与聚合指标
            try:
                agg = st.groupby(["代码", "名称"], as_index=False).agg({
                    "标签": "count",
                    "涨跌幅": "mean",
                    "主力净流入": "sum",
                    "个股强度": "mean",
                }).rename(columns={"标签": "标签数", "涨跌幅": "平均涨跌幅"})
                agg["更新时间"] = st["更新时间"].iloc[0] if "更新时间" in st.columns and not st["更新时间"].empty else None
                ok3 = store.save_df("stock_tag_count_today", agg, mode="replace")
            except Exception:
                ok3 = False
        if isinstance(ts, pd.DataFrame) and not ts.empty:
            ok2 = store.save_df("tag_summary_today", ts, mode="replace")
    return {"ok_stock_tags": ok1, "ok_tag_summary": ok2, "ok_stock_tag_count": ok3, "last_error": store.last_error if store else None}


def search_by_tags(query: str, op: str = "AND", limit: int = 200) -> Dict[str, Any]:
    """按标签组合搜索个股。
    - query 形如 "海峡+航天"（默认 AND），支持空格分隔
    - 返回匹配个股列表（聚合其多标签的强度/涨幅/净流入）
    
    性能优化：
    1. 使用 isin 而非 contains（快 10-100 倍）
    2. 提前展开别名，避免重复计算
    3. 分组前过滤，减少数据量
    """
    store = get_store()
    if not store.ok():
        return {"stocks": [], "meta": {"error": "db not connected"}}
    df = store.load_df("stock_tags_today")
    if df is None or df.empty:
        return {"stocks": [], "meta": {"error": "empty stock_tags_today"}}

    # 解析标签并展开别名
    raw_tokens = [t for t in str(query).replace("+", " ").split() if t]
    if not raw_tokens:
        return {"stocks": [], "meta": {"count": 0, "query": query, "op": op}}
    
    # 提前展开所有别名
    token_alias_sets: List[set] = [set(normalize_tag(t)) for t in raw_tokens]

    # 过滤（使用 isin 而非 contains）
    cur = df.copy()
    cur["标签"] = cur["标签"].astype(str)
    
    if op.upper() == "AND":
        # AND 逻辑：需要同一只股票同时拥有所有 token 中的至少一个别名
        base = df.copy()
        base["代码"] = base["代码"].astype(str)
        base["标签"] = base["标签"].astype(str)
        matched_codes = None
        for alias_set in token_alias_sets:
            codes_i = set(base[base["标签"].isin(list(alias_set))]["代码"].astype(str).unique().tolist())
            if matched_codes is None:
                matched_codes = codes_i
            else:
                matched_codes = matched_codes & codes_i
        matched_codes = matched_codes or set()
        cur = base[base["代码"].astype(str).isin(list(matched_codes))]
    else:  # OR
        # OR 逻辑：任意 token 匹配
        all_aliases = set()
        for alias_set in token_alias_sets:
            all_aliases.update(alias_set)
        cur = cur[cur["标签"].isin(list(all_aliases))]

    if cur.empty:
        return {"stocks": [], "meta": {"count": 0, "query": query, "op": op}}

    # 聚合到个股层面：合并多个标签下的强度（均值）、涨幅（均值）、净流入（和），并统计标签数
    grp = cur.groupby(["代码", "名称"], as_index=False).agg({
        "个股强度": "mean",
        "涨跌幅": "mean",
        "主力净流入": "sum",
        "标签": "nunique",
    }).rename(columns={"标签": "标签数"})
    
    grp = grp.sort_values(["个股强度", "主力净流入", "涨跌幅"], ascending=False).head(limit)

    return {
        "stocks": grp.to_dict(orient="records"),
        "meta": {
            "count": int(grp.shape[0]),
            "query": query,
            "op": op,
        }
    }


def tags_of_stock(code: str) -> Dict[str, Any]:
    """返回某只个股的标签列表及在各标签内的强度。"""
    store = get_store()
    if not store.ok():
        return {"tags": [], "meta": {"error": "db not connected"}}
    df = store.load_df("stock_tags_today")
    if df is None or df.empty:
        return {"tags": [], "meta": {"error": "empty stock_tags_today"}}
    cur = df[df["代码"].astype(str).str.zfill(6) == str(code).zfill(6)].copy()
    if cur.empty:
        return {"tags": [], "meta": {"count": 0}}
    cur = cur.sort_values(["个股强度", "主力净流入", "涨跌幅"], ascending=False)
    return {"tags": cur.to_dict(orient="records"), "meta": {"count": int(cur.shape[0])}}


def top_tags(limit: int = 100, allow_fallback: bool = True) -> Dict[str, Any]:
    """返回当日热度最高的标签列表（概念/行业）。
    
    参数：
    - limit: 返回标签数量
    - allow_fallback: 若 DB 失败，是否临时构建索引作为兜底
    
    返回：
    {
        "tags": [...],
        "meta": {"count": ..., "source": "db" | "fallback", "error": "..."}
    }
    """
    store = get_store()
    
    # 尝试从 DB 读取
    if store.ok():
        try:
            df = store.load_df("tag_summary_today")
            if df is not None and not df.empty:
                cur = df.sort_values(["热度评分", "主力净流入"], ascending=False).head(limit)
                return {
                    "tags": cur.to_dict(orient="records"),
                    "meta": {"count": int(cur.shape[0]), "source": "db"}
                }
        except Exception as e:
            if not allow_fallback:
                return {"tags": [], "meta": {"error": f"db error: {str(e)}", "source": "db"}}
    
    # Fallback：临时构建索引
    if allow_fallback:
        try:
            res = build_tag_index(force_refresh=False, ttl=30.0)
            ts = res.get("tag_summary")
            if isinstance(ts, pd.DataFrame) and not ts.empty:
                cur = ts.sort_values(["热度评分", "主力净流入"], ascending=False).head(limit)
                return {
                    "tags": cur.to_dict(orient="records"),
                    "meta": {"count": int(cur.shape[0]), "source": "fallback"}
                }
        except Exception as e:
            return {"tags": [], "meta": {"error": f"fallback error: {str(e)}", "source": "fallback"}}
    
    return {"tags": [], "meta": {"error": "no data available", "source": "none"}}

