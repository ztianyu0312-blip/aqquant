"""
复盘模块：涨停/跌停/炸板池 + 龙虎榜（可解释 + 建议）
数据来源优先 AkShare，无则降级为空/示例。
说明：
- 仅使用手动刷新 + TTL 缓存（调用侧通过 utils.net.get_spot_cached 控制全市场快照）
- AkShare 端点：
  * 涨停: ak.stock_limit_up()
  * 跌停: ak.stock_limit_down()
  * 炸板: ak.stock_zdht()  # 打开高频
  * 龙虎榜: ak.stock_sina_lhb_detail_daily(date="YYYYMMDD") 或 ak.datacenter 接口
- 可解释：为何涨停 / 为何炸板 / 龙虎榜谁参与 / 是否可介入（简单规则）
"""
from __future__ import annotations

import datetime as dt
import time
from typing import Dict, Any, Optional

import pandas as pd
import requests

try:
    import akshare as ak  # type: ignore
except Exception:
    ak = None  # optional

from aqquant.utils.net import get_spot_cached, HEADERS
from aqquant.config.endpoints import ENDPOINTS


def _to_date_str(d: Optional[dt.date]) -> str:
    d = d or dt.date.today()
    return d.strftime("%Y%m%d")


def _norm_num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def _safe_col(df: pd.DataFrame, cols: list[str]) -> Optional[str]:
    for c in cols:
        if c in df.columns:
            return c
    return None


def _attach_theme_industry(df: pd.DataFrame, spot: pd.DataFrame) -> pd.DataFrame:
    # 通过代码合并当日快照中的行业/题材（若已有则不重复）
    if df is None or df.empty:
        return df
    if "代码" not in df.columns:
        return df
    use_cols = [c for c in ["代码", "行业", "题材", "主力净流入", "涨跌幅"] if c in spot.columns or c == "代码"]
    if len(use_cols) <= 1:
        return df
    merged = df.merge(spot[use_cols].drop_duplicates("代码"), on="代码", how="left", suffixes=("", "_m"))
    for c in ["行业", "题材", "主力净流入", "涨跌幅"]:
        if c not in merged.columns and f"{c}_m" in merged.columns:
            merged[c] = merged[f"{c}_m"]
    return merged


def _reason_limit_up(row: pd.Series, peer_map: Dict[str, int]) -> str:
    reasons = []
    # 题材/行业驱动
    theme = str(row.get("题材") or "")
    ind = str(row.get("行业") or "")
    if theme and peer_map.get(f"T:{theme}", 0) >= 3:
        reasons.append(f"题材联动({theme})")
    if ind and peer_map.get(f"I:{ind}", 0) >= 3:
        reasons.append(f"行业联动({ind})")
    # 资金驱动
    inflow = _norm_num(pd.Series([row.get("主力净流入")])).iloc[0]
    if pd.notna(inflow) and inflow > 0:
        reasons.append("主力净流入")
    # 趋势
    pct = _norm_num(pd.Series([row.get("涨跌幅")])).iloc[0]
    if pd.notna(pct) and pct >= 9.7:
        reasons.append("涨停强势")
    return ",".join(reasons) or "综合因素"


def _reason_zhaban(row: pd.Series, peer_map: Dict[str, int]) -> str:
    reasons = []
    theme = str(row.get("题材") or "")
    ind = str(row.get("行业") or "")
    if theme and peer_map.get(f"T:{theme}", 0) < 2:
        reasons.append("题材弱化")
    if ind and peer_map.get(f"I:{ind}", 0) < 2:
        reasons.append("行业分歧")
    inflow = _norm_num(pd.Series([row.get("主力净流入")])).iloc[0]
    if pd.notna(inflow) and inflow < 0:
        reasons.append("资金撤退")
    # 若有打开次数/换手率字段
    open_cnt = row.get("打开次数") or row.get("炸板次数")
    if pd.notna(open_cnt):
        try:
            if float(open_cnt) >= 2:
                reasons.append("多次打开")
        except Exception:
            pass
    return ",".join(reasons) or "分歧加剧"


def _advice_entry(row: pd.Series, kind: str) -> str:
    # kind: up / down / zb
    pct = _norm_num(pd.Series([row.get("涨跌幅")])).iloc[0]
    inflow = _norm_num(pd.Series([row.get("主力净流入")])).iloc[0]
    theme = str(row.get("题材") or "")
    lb_col = _safe_col(pd.DataFrame([row]), ["连板数", "连板", "连板高度"])
    lianban = None
    if lb_col:
        try:
            lianban = int(float(row.get(lb_col)))
        except Exception:
            pass

    if kind == "up":
        if (lianban or 1) >= 2 and pd.notna(inflow) and inflow > 0 and pct >= 9.7:
            return "强趋势-仅小仓位或回落承接"
        if (lianban or 1) == 1 and pd.notna(inflow) and inflow > 0:
            return "首板-观察回撤买点"
        return "谨慎，避免追高"
    if kind == "zb":
        if pd.notna(inflow) and inflow > 0:
            return "弱转强再看，观察回封力度"
        return "回避，等待企稳"
    if kind == "down":
        return "回避，风险高"
    return "观望"


def analyze_replay(date: Optional[dt.date] = None, force_refresh: bool = False, ttl: float = 30.0) -> Dict[str, Any]:
    """
    返回：{
      'limit_up': DataFrame[代码, 名称, 连板*, 行业, 题材, 主力净流入, 涨跌幅, 原始列..., 涨停理由, 入场建议]
      'limit_down': DataFrame[... , 入场建议]
      'zhaban': DataFrame[... , 炸板原因, 入场建议]
      'lhb': {
          'summary': DataFrame[代码, 名称, 净买额, 买方席位Top1, 卖方席位Top1, 机构参与(bool), 游资活跃(bool), 入场建议],
          'details': 原始DataFrame
      }
    }
    """
    day_str = _to_date_str(date)
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    if spot is None:
        spot = pd.DataFrame()

    # 统计同题材/行业家数供理由打分
    peer_map: Dict[str, int] = {}
    if not spot.empty:
        if "题材" in spot.columns:
            for k, v in spot["题材"].value_counts().items():
                peer_map[f"T:{k}"] = int(v)
        if "行业" in spot.columns:
            for k, v in spot["行业"].value_counts().items():
                peer_map[f"I:{k}"] = int(v)

    # 涨停/跌停/炸板池（优先 AkShare，失败则东财/快照兜底）
    up_df = pd.DataFrame()
    dn_df = pd.DataFrame()
    zb_df = pd.DataFrame()
    if ak is not None:
        try:
            up_df = ak.stock_limit_up()
        except Exception:
            up_df = pd.DataFrame()
        try:
            dn_df = ak.stock_limit_down()
        except Exception:
            dn_df = pd.DataFrame()
        try:
            zb_df = ak.stock_zdht()
        except Exception:
            zb_df = pd.DataFrame()

    # 兜底1：基于全市场快照推导（保障页面可用）
    try:
        if (up_df is None or up_df.empty) and not spot.empty and "涨跌幅" in spot.columns:
            up_df = spot[pd.to_numeric(spot["涨跌幅"], errors="coerce") >= 9.7][["代码","名称","涨跌幅","主力净流入"]].copy()
        if (dn_df is None or dn_df.empty) and not spot.empty and "涨跌幅" in spot.columns:
            dn_df = spot[pd.to_numeric(spot["涨跌幅"], errors="coerce") <= -9.7][["代码","名称","涨跌幅","主力净流入"]].copy()
        if (zb_df is None or zb_df.empty) and not spot.empty and "涨跌幅" in spot.columns:
            s = spot.copy()
            s["涨跌幅"] = pd.to_numeric(s["涨跌幅"], errors="coerce")
            s["主力净流入"] = pd.to_numeric(s.get("主力净流入"), errors="coerce")
            cand = s[(s["涨跌幅"] >= 5) & (s["涨跌幅"] < 9.7)]  # 接近涨停但未封死
            # 若资金撤退，更像炸板
            zb_df = cand[cand["主力净流入"] < 0][["代码","名称","涨跌幅","主力净流入"]].copy()
    except Exception:
        pass

    # 标准化代码列
    for df in [up_df, dn_df, zb_df]:
        if df is not None and not df.empty:
            code_col = _safe_col(df, ["代码", "股票代码", "证券代码"])
            name_col = _safe_col(df, ["名称", "股票简称"])
            if code_col and code_col != "代码":
                df.rename(columns={code_col: "代码"}, inplace=True)
            if name_col and name_col != "名称":
                df.rename(columns={name_col: "名称"}, inplace=True)
            if "代码" in df.columns:
                df["代码"] = df["代码"].astype(str).str.zfill(6)

    # 合并行业/题材与资金/涨幅
    up_df = _attach_theme_industry(up_df, spot)
    dn_df = _attach_theme_industry(dn_df, spot)
    zb_df = _attach_theme_industry(zb_df, spot)

    # 打标签：理由与建议
    if up_df is not None and not up_df.empty:
        up_df["涨停理由"] = up_df.apply(lambda r: _reason_limit_up(r, peer_map), axis=1)
        up_df["入场建议"] = up_df.apply(lambda r: _advice_entry(r, "up"), axis=1)
    if dn_df is not None and not dn_df.empty:
        dn_df["入场建议"] = dn_df.apply(lambda r: _advice_entry(r, "down"), axis=1)
    if zb_df is not None and not zb_df.empty:
        zb_df["炸板原因"] = zb_df.apply(lambda r: _reason_zhaban(r, peer_map), axis=1)
        zb_df["入场建议"] = zb_df.apply(lambda r: _advice_entry(r, "zb"), axis=1)

    # 龙虎榜（当日）
    lhb_details = pd.DataFrame()
    lhb_summary = pd.DataFrame()
    if ak is not None:
        try:
            # ak.stock_sina_lhb_detail_daily(date="YYYYMMDD")
            lhb_details = ak.stock_sina_lhb_detail_daily(date=day_str)
        except Exception:
            lhb_details = pd.DataFrame()
    # Fallback: Eastmoney datacenter if akshare empty
    if lhb_details is None or lhb_details.empty:
        try:
            spec = ENDPOINTS.get("lhb_daily", {})
            url_tpl = spec.get("url")
            if url_tpl:
                url = url_tpl.format(date=f"{day_str[:4]}-{day_str[4:6]}-{day_str[6:8]}", ts=str(int(time.time()*1000)))
                r = requests.get(url, headers=HEADERS, timeout=8)
                obj = r.json()
                data = ((obj or {}).get("result") or {}).get("data") or []
                if data:
                    df = pd.DataFrame(data)
                    # Try to standardize columns
                    col_map = {
                        "SECURITY_CODE": "代码",
                        "SECURITY_NAME_ABBR": "名称",
                        "EXPLANATION": "上榜原因",
                        "BUY_SEAT": "买一营业部",
                        "SELL_SEAT": "卖一营业部",
                        "NET_DEAL_AMT": "净买额",
                    }
                    keep = [c for c in col_map.keys() if c in df.columns]
                    if keep:
                        lhb_details = df[keep].rename(columns=col_map)
                        if "代码" in lhb_details.columns:
                            lhb_details["代码"] = lhb_details["代码"].astype(str).str.zfill(6)
        except Exception:
            pass

    if lhb_details is not None and not lhb_details.empty:
        # 标准化
        code_col = _safe_col(lhb_details, ["代码", "股票代码", "证券代码"])
        name_col = _safe_col(lhb_details, ["名称", "股票简称"]) 
        buy_seat = _safe_col(lhb_details, ["买一营业部", "买一席位", "买方营业部名称1"]) or ""
        sell_seat = _safe_col(lhb_details, ["卖一营业部", "卖一席位", "卖方营业部名称1"]) or ""
        net_col = _safe_col(lhb_details, ["净买额", "净额", "净买入"]) or "净买额"
        if code_col and code_col != "代码":
            lhb_details.rename(columns={code_col: "代码"}, inplace=True)
        if name_col and name_col != "名称":
            lhb_details.rename(columns={name_col: "名称"}, inplace=True)
        if "代码" in lhb_details.columns:
            lhb_details["代码"] = lhb_details["代码"].astype(str).str.zfill(6)
        # 汇总到个股级
        tmp = lhb_details.copy()
        if net_col not in tmp.columns:
            tmp[net_col] = 0
        grp = tmp.groupby(["代码", "名称"])  # type: ignore
        summ = grp[net_col].sum().reset_index().rename(columns={net_col: "净买额"})
        # 简单席位提取
        def _seat(df_g: pd.DataFrame, col: str) -> str:
            if col and col in df_g.columns:
                v = df_g[col].dropna().astype(str)
                return v.iloc[0] if len(v) else ""
            return ""
        rows = []
        for (code, name), g in grp:
            r = {
                "代码": code,
                "名称": name,
                "净买额": _norm_num(g[net_col]).sum(),
                "买方席位Top1": _seat(g, buy_seat),
                "卖方席位Top1": _seat(g, sell_seat),
            }
            seat_all = (g.get(buy_seat) or pd.Series([])).astype(str).tolist() + (g.get(sell_seat) or pd.Series([])).astype(str).tolist()
            seat_all_txt = ",".join([s for s in seat_all if s])
            r["机构参与"] = ("机构" in seat_all_txt) or ("机构专用" in seat_all_txt)
            r["游资活跃"] = ("营业部" in seat_all_txt)
            rows.append(r)
        lhb_summary = pd.DataFrame(rows)
        lhb_summary = lhb_summary.sort_values("净买额", ascending=False)
        # 合并快照，给建议
        lhb_summary = _attach_theme_industry(lhb_summary, spot)
        lhb_summary["入场建议"] = lhb_summary.apply(
            lambda r: (
                "资金明显介入-关注回落买点" if (r.get("净买额", 0) > 0 and r.get("机构参与")) else (
                "游资驱动-短线为主" if (r.get("净买额", 0) > 0 and r.get("游资活跃")) else (
                "谨慎，观察资金持续性"))
            ), axis=1
        )

    return {
        "limit_up": up_df if up_df is not None else pd.DataFrame(),
        "limit_down": dn_df if dn_df is not None else pd.DataFrame(),
        "zhaban": zb_df if zb_df is not None else pd.DataFrame(),
        "lhb": {"summary": lhb_summary if lhb_summary is not None else pd.DataFrame(), "details": lhb_details if lhb_details is not None else pd.DataFrame()},
    }

