"""
申万一级行业前10板块分析（增强诊断版）+ 热门题材Top3
- 优先使用申万接口 sw_index_spot / sw_index_cons
- 兜底使用 东方财富行业列表/成分 stock_board_industry_name_em / stock_board_industry_name_cons
- 输出:
  industries: Top10行业摘要
  leaders: 行业龙头
  details: 每行业明细
  meta: 诊断信息（source/industry_count/cons_count/errors）
  
热门题材Top3:
- 热度 = 涨幅(趋势) × 资金(净流入) × 涨停强度
- 自动从概念/行业榜单检测
- 支持TTL缓存 + 手动刷新
"""
from __future__ import annotations
import pandas as pd
from typing import Dict, Any, List, Tuple, Optional
import time
import os
try:
    import akshare as ak
except Exception:
    ak = None  # optional

try:
    import pymysql
except Exception:
    pymysql = None

from aqquant.utils.net import get_spot_cached, em_list_industry_boards, em_board_cons
from aqquant.utils.db import get_store

# ============ MySQL 缓存支持（可选） ============
import io
import json

def _mysql_env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name) or os.environ.get(f"AQ_{name}") or default


class MySQLKVCache:
    """简单的 MySQL KV 缓存，持久化 DataFrame 为 JSON(split)。
    需要表结构：
      CREATE TABLE IF NOT EXISTS cache_kv(
        k VARCHAR(191) PRIMARY KEY,
        ts BIGINT NOT NULL,
        dtype VARCHAR(16) NOT NULL,
        data MEDIUMBLOB NOT NULL
      ) CHARSET=utf8mb4;
    环境变量（支持 AQ_ 前缀）：
      MYSQL_HOST / MYSQL_PORT / MYSQL_USER / MYSQL_PASSWORD / MYSQL_DB
    """
    def __init__(self):
        self._conn = None
        self._enabled = pymysql is not None
        if not self._enabled:
            return
        try:
            host = _mysql_env("MYSQL_HOST", "127.0.0.1")
            port = int(_mysql_env("MYSQL_PORT", "3306"))
            user = _mysql_env("MYSQL_USER", "root")
            password = _mysql_env("MYSQL_PASSWORD", "")
            db = _mysql_env("MYSQL_DB", None)
            if not db:
                self._enabled = False
                return
            self._conn = pymysql.connect(host=host, port=port, user=user, password=password, database=db, autocommit=True, charset="utf8mb4")
            self._ensure_table()
        except Exception:
            self._conn = None
            self._enabled = False

    def ok(self) -> bool:
        return self._enabled and (self._conn is not None)

    def _ensure_table(self):
        with self._conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS cache_kv(
                    k VARCHAR(191) PRIMARY KEY,
                    ts BIGINT NOT NULL,
                    dtype VARCHAR(16) NOT NULL,
                    data MEDIUMBLOB NOT NULL
                ) CHARSET=utf8mb4
                """
            )

    def get_df(self, key: str, ttl: float) -> pd.DataFrame | None:
        if not self.ok():
            return None
        try:
            with self._conn.cursor() as cur:
                cur.execute("SELECT ts, data FROM cache_kv WHERE k=%s", (key,))
                row = cur.fetchone()
                if not row:
                    return None
                ts, blob = row[0], row[1]
                if ttl and (time.time() - float(ts) > float(ttl)):
                    return None
                s = blob.decode("utf-8") if isinstance(blob, (bytes, bytearray)) else str(blob)
                return pd.read_json(io.StringIO(s), orient="split")
        except Exception:
            return None

    def set_df(self, key: str, df: pd.DataFrame):
        if not self.ok() or df is None:
            return
        try:
            payload = df.to_json(orient="split", date_unit="s")
            now_ts = int(time.time())
            with self._conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO cache_kv(k, ts, dtype, data) VALUES(%s,%s,%s,%s) ON DUPLICATE KEY UPDATE ts=VALUES(ts), dtype=VALUES(dtype), data=VALUES(data)",
                    (key, now_ts, "json", payload)
                )
        except Exception:
            pass


_mysql_cache = MySQLKVCache()

# 内存兜底缓存（按key存放）
_mem_cache: Dict[str, Dict[str, Any]] = {}


def _cache_get_df(key: str, ttl: float, force_refresh: bool = False) -> Optional[pd.DataFrame]:
    if not force_refresh:
        # 1) MySQL 缓存
        try:
            df = _mysql_cache.get_df(key, ttl)
            if df is not None:
                return df
        except Exception:
            pass
        # 2) 内存兜底
        mc = _mem_cache.get(key)
        if mc:
            ts = mc.get("ts", 0)
            if ttl <= 0 or (time.time() - ts) < ttl:
                return mc.get("df")
    return None


def _cache_set_df(key: str, df: pd.DataFrame):
    try:
        _mysql_cache.set_df(key, df)
    except Exception:
        pass
    _mem_cache[key] = {"ts": time.time(), "df": df}


def _cache_clear(key_prefix: str | None = None):
    # 清内存兜底
    if key_prefix is None:
        _mem_cache.clear()
    else:
        to_del = [k for k in _mem_cache.keys() if k.startswith(key_prefix)]
        for k in to_del:
            _mem_cache.pop(k, None)


def _retry_call(func, *args, tries: int = 3, delay: float = 0.6, backoff: float = 1.5, **kwargs):
    """简单重试封装：func(*args, **kwargs)
    - tries: 重试次数
    - delay: 首次等待秒数
    - backoff: 乘子
    返回 func 的返回值；若持续失败，抛出最后一次异常
    """
    last_exc = None
    wait = delay
    for _ in range(max(1, tries)):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            last_exc = e
            time.sleep(wait)
            wait *= backoff
    raise last_exc


def _assess_industries_text(inds: pd.DataFrame) -> pd.DataFrame:
    """为行业Top10生成文本评级与依据（不画图）。
    评级: A 强势 / B 转强 / C 观察 / D 回避
    依据: 由净流入、总成交额、涨停率、平均涨跌幅、热度评分等组合给出。
    """
    if inds is None or inds.empty:
        return inds
    df = inds.copy()
    def num(s):
        return pd.to_numeric(s, errors="coerce")
    for c in ["净流入","总成交额","热度评分","平均涨跌幅","涨停率","平均流通市值"]:
        if c in df.columns:
            df[c] = num(df[c])
    q75_in = df["净流入"].quantile(0.75) if "净流入" in df.columns else None
    q75_amt = df["总成交额"].quantile(0.75) if "总成交额" in df.columns else None
    q75_heat = df["热度评分"].quantile(0.75) if "热度评分" in df.columns else None
    q90_heat = df["热度评分"].quantile(0.90) if "热度评分" in df.columns else None
    med_amt = df["总成交额"].median() if "总成交额" in df.columns else None
    grades, reasons = [], []
    for _, r in df.iterrows():
        inflow = r.get("净流入", 0)
        amt = r.get("总成交额", 0)
        heat = r.get("热度评分", 0)
        up_rate = r.get("涨停率", 0)
        avg_pct = r.get("平均涨跌幅", 0)
        tag = "C 观察"
        why = []
        condA = (
            (q75_in is not None and inflow >= q75_in) and
            (q75_amt is not None and amt >= q75_amt) and
            (up_rate is not None and up_rate >= 0.03) and
            (avg_pct is not None and avg_pct >= 0.008)
        ) or (q90_heat is not None and heat >= q90_heat and (inflow or 0) > 0)
        condB_cnt = 0
        if q75_in is not None and inflow >= q75_in: condB_cnt += 1
        if q75_amt is not None and amt >= q75_amt: condB_cnt += 1
        if q75_heat is not None and heat >= q75_heat: condB_cnt += 1
        if up_rate is not None and up_rate >= 0.02: condB_cnt += 1
        if avg_pct is not None and avg_pct >= 0.005: condB_cnt += 1
        if condA:
            tag = "A 强势"; why.append("流入/成交/涨停/涨幅/热度达强势阈")
        elif condB_cnt >= 2:
            tag = "B 转强"; why.append("多项指标转强")
        elif (inflow or 0) > 0 and (((avg_pct or 0) >= -0.005 and (avg_pct or 0) <= 0.008) or (med_amt is not None and (amt or 0) >= med_amt)):
            tag = "C 观察"; why.append("流入为正但强度不足")
        else:
            tag = "D 回避"; why.append("流入转负或跌幅扩大/缩量")
        # 结构补充
        avg_floatcap = r.get("平均流通市值")
        if pd.notna(avg_floatcap):
            if avg_floatcap < 2e10:
                why.append("小票驱动")
            elif avg_floatcap > 1e11:
                why.append("大盘权重")
        grades.append(tag)
        reasons.append("；".join(why))
    df["评级"] = grades
    df["依据"] = reasons
    return df



def _safe_num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def _minmax(series: pd.Series) -> pd.Series:
    s = _safe_num(series).fillna(0)
    vmin, vmax = float(s.min()), float(s.max())
    if vmax - vmin < 1e-12:
        return pd.Series(0.0, index=s.index)
    return (s - vmin) / (vmax - vmin)


def _get_shenwan_spot() -> Tuple[pd.DataFrame | None, str | None]:
    """申万指数快照，内置快速重试，提升稳定性。"""
    if ak is None or not hasattr(ak, "sw_index_spot"):
        return None, None
    last_err = None
    for i in range(3):
        try:
            df = ak.sw_index_spot()
            return df, None
        except Exception as e:
            last_err = e
            time.sleep(0.6 * (i + 1))
    return None, f"sw_index_spot error: {last_err}"


def _get_sw_cons(index_code: str) -> Tuple[pd.DataFrame | None, str | None]:
    if ak is None or not hasattr(ak, "sw_index_cons"):
        return None, "sw_index_cons not available"
    last_err = None
    for i in range(3):
        try:
            cons = ak.sw_index_cons(index_code=index_code)
            return cons, None
        except Exception as e:
            last_err = e
            time.sleep(0.6 * (i + 1))
    return None, f"sw_index_cons({index_code}) error: {last_err}"


def _fallback_industries() -> Tuple[pd.DataFrame | None, str | None]:
    # 优先使用 Eastmoney push2 行业板块（无需 akshare），增加快速重试
    try:
        boards = _retry_call(em_list_industry_boards, tries=3, delay=0.4, backoff=1.6)
        if boards is not None and not boards.empty:
            # 直接返回包含 BK代码 与 行业 的映射表
            return boards, None
    except Exception:
        pass
    # 兜底1：同花顺行业列表（akshare ths）
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_name_ths"):
            ths = ak.stock_board_industry_name_ths()
            if ths is not None and not ths.empty:
                name_col = "行业名称" if "行业名称" in ths.columns else ("名称" if "名称" in ths.columns else ths.columns[0])
                out = ths[[name_col]].rename(columns={name_col: "行业"}).copy()
                return out, None
    except Exception as e:
        return None, f"stock_board_industry_name_ths error: {e}"
    # 兜底2：东方财富行业列表（akshare em）
    try:
        if ak is not None and hasattr(ak, "stock_board_industry_name_em"):
            em = ak.stock_board_industry_name_em()
            if em is not None and not em.empty:
                # 标准化列：行业/板块名称、BK代码（若有）
                name_col = "板块名称" if "板块名称" in em.columns else ("名称" if "名称" in em.columns else em.columns[0])
                out = em.rename(columns={name_col: "行业"}).copy()
                # 保留 BK代码 列以便后续更精确抓成分（如果存在）
                return out, None
    except Exception as e:
        return None, f"stock_board_industry_name_em error: {e}"
    return None, "eastmoney industry boards empty"
    


def _fallback_cons(ind_name_or_bk: str) -> Tuple[pd.DataFrame | None, str | None]:
    """获取行业/概念成分，带快速重试与错误隔离。"""
    # 优先 BK 代码，经由东财 push2（更稳更快）
    if ind_name_or_bk.startswith("BK"):
        try:
            cons = _retry_call(em_board_cons, ind_name_or_bk, tries=3, delay=0.4, backoff=1.6)
            return cons, None
        except Exception as e:
            return None, f"em_board_cons({ind_name_or_bk}) error: {e}"
    # 退化到按行业中文名（不稳定，仅在无 BK 时启用）
    if ak is None or not hasattr(ak, "stock_board_industry_cons_em"):
        return None, "stock_board_industry_cons_em not available"
    try:
        cons = _retry_call(ak.stock_board_industry_cons_em, symbol=ind_name_or_bk, tries=2, delay=0.4, backoff=1.6)
        return cons, None
    except Exception as e:
        return None, f"stock_board_industry_cons_em({ind_name_or_bk}) error: {e}"


# 移除重复导入：get_spot_cached 已在顶部导入

def analyze_shenwan_top10(method: str = "inflow", force_refresh: bool = True, ttl: float = 0.0) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "source": None,
        "industry_count": 0,
        "cons_count": 0,
        "errors": [],
    }

    # MySQL KV 缓存优先
    cache_top10_key = f"shenwan_top10:{method}"
    cache_leaders_key = f"shenwan_leaders:{method}"
    cache_details_key = f"shenwan_details:{method}"
    if ttl and not force_refresh:
        try:
            cache_top10 = _cache_get_df(cache_top10_key, ttl, force_refresh)
            cache_leaders = _cache_get_df(cache_leaders_key, ttl, force_refresh)
            cache_details = _cache_get_df(cache_details_key, ttl, force_refresh)
            if cache_top10 is not None and cache_leaders is not None:
                # 复原 details 结构（如有）
                details: List[Dict[str, Any]] = []
                if cache_details is not None and not cache_details.empty:
                    for ind, g in cache_details.groupby("行业"):
                        df_det = g.drop(columns=["行业"]) if "行业" in g.columns else g
                        leader_inflow = df_det.sort_values("主力净流入", ascending=False).head(1)[["代码", "名称", "涨跌幅", "主力净流入"]]
                        leader_pct = df_det.sort_values("涨跌幅", ascending=False).head(1)[["代码", "名称", "涨跌幅", "主力净流入"]]
                        details.append({
                            "行业": ind,
                            "明细": df_det.reset_index(drop=True),
                            "leader_inflow": leader_inflow.reset_index(drop=True),
                            "leader_pct": leader_pct.reset_index(drop=True),
                        })
                return {
                    "industries": cache_top10.reset_index(drop=True),
                    "leaders": cache_leaders.reset_index(drop=True),
                    "details": details,
                    "meta": {
                        "source": "cache",
                        "industry_count": int(cache_top10.shape[0]),
                        "cons_count": 0,
                        "errors": [],
                    },
                }
        except Exception:
            pass

    # 全市场快照（提供净流入/涨跌幅），使用全局TTL与刷新
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    spot_cols = ["代码", "名称", "涨跌幅", "主力净流入", "换手率", "成交额"]
    spot = spot[[c for c in spot_cols if c in spot.columns]].copy()

    # 优先申万
    sw_spot, err = _get_shenwan_spot()
    if err:
        meta["errors"].append(err)

    ind_map: List[Tuple[str, list]] = []  # (行业名称, code_list)

    if sw_spot is not None and not sw_spot.empty:
        meta["source"] = "shenwan"
        # 统一字段
        code_col = "指数代码" if "指数代码" in sw_spot.columns else ("code" if "code" in sw_spot.columns else None)
        name_col = "指数名称" if "指数名称" in sw_spot.columns else ("name" if "name" in sw_spot.columns else None)
        if code_col and name_col:
            sw_df = sw_spot[[code_col, name_col]].rename(columns={code_col: "行业代码", name_col: "行业名称"})
            # 采样前 50 行业（接口通常已是一级）
            for _, r in sw_df.head(50).iterrows():
                idx_code = str(r["行业代码"])
                idx_name = str(r["行业名称"])
                cons, e2 = _get_sw_cons(idx_code)
                if e2:
                    meta["errors"].append(e2)
                    continue
                if cons is None or cons.empty:
                    continue
                stock_code_col = (
                    "股票代码"
                    if "股票代码" in cons.columns
                    else ("证券代码" if "证券代码" in cons.columns else cons.columns[0])
                )
                codes = cons[stock_code_col].astype(str).str.zfill(6).tolist()
                ind_map.append((idx_name, codes))
    else:
        # 兜底 东方财富行业
        ind_list, e3 = _fallback_industries()
        if e3:
            meta["errors"].append(e3)
        if ind_list is not None and not ind_list.empty:
            meta["source"] = "eastmoney"
            # 若包含 BK代码 与 行业 两列，优先使用（更稳定）
            if {"BK代码", "行业"}.issubset(set(ind_list.columns)):
                for _, r in ind_list.head(50).iterrows():
                    bk = str(r["BK代码"]).strip()
                    ind_name = str(r["行业"]).strip() or bk
                    cons, e4 = _fallback_cons(bk)
                    if e4:
                        meta["errors"].append(e4)
                        continue
                    if cons is None or cons.empty:
                        continue
                    code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
                    codes = cons[code_col].astype(str).str.zfill(6).tolist()
                    ind_map.append((ind_name, codes))
            else:
                # 退化到按名称路径
                name_col = (
                    "板块名称"
                    if "板块名称" in ind_list.columns
                    else ("名称" if "名称" in ind_list.columns else ind_list.columns[0])
                )
                for ind_name in ind_list[name_col].head(50).tolist():
                    cons, e4 = _fallback_cons(ind_name)
                    if e4:
                        meta["errors"].append(e4)
                        continue
                    if cons is None or cons.empty:
                        continue
                    code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
                    codes = cons[code_col].astype(str).str.zfill(6).tolist()
                    ind_map.append((ind_name, codes))
        else:
            meta["source"] = "none"

    meta["industry_count"] = len(ind_map)

    if spot is None or spot.empty or len(ind_map) == 0:
        # DB fallback
        try:
            cached = IndustryRepo.load_shenwan()
            inds = cached.get("industries", pd.DataFrame())
            leaders = cached.get("leaders", pd.DataFrame())
            details = cached.get("details", [])
            if (isinstance(inds, pd.DataFrame) and not inds.empty):
                meta["db_fallback"] = True
                return {"industries": inds, "leaders": leaders, "details": details, "meta": meta}
        except Exception:
            pass
        return {"industries": pd.DataFrame(), "leaders": pd.DataFrame(), "details": [], "meta": meta}

    # 汇总每个行业
    rows = []
    details = []
    cons_total = 0
    for ind_name, codes in ind_map:
        sub = spot[spot["代码"].isin(codes)].copy()
        cons_total += len(codes)
        if sub.empty:
            continue
        inflow_sum = _safe_num(sub.get("主力净流入")).sum()
        avg_pct = _safe_num(sub.get("涨跌幅")).mean()
        breadth = float(((_safe_num(sub.get("涨跌幅")) > 0).sum()) / max(len(sub), 1))
        total_amt = _safe_num(sub.get("成交额")).sum()
        avg_mktcap = _safe_num(sub.get("总市值")).mean() if "总市值" in sub.columns else None
        avg_floatcap = _safe_num(sub.get("流通市值")).mean() if "流通市值" in sub.columns else None
        limit_up_cnt = int(((_safe_num(sub.get("涨跌幅")) >= 9.7).sum()))
        limit_up_rate = float(limit_up_cnt / max(len(sub), 1))
        heat = (
            _minmax(_safe_num(sub.get("换手率"))).mean() * 0.25
            + _minmax(_safe_num(sub.get("成交额"))).mean() * 0.25
            + _minmax(abs(_safe_num(sub.get("涨跌幅")))).mean() * 0.2
            + _minmax(_safe_num(sub.get("主力净流入"))).mean() * 0.3
        )

        leader_inflow = sub.sort_values("主力净流入", ascending=False).head(1)[["代码", "名称", "涨跌幅", "主力净流入"]]
        leader_pct = sub.sort_values("涨跌幅", ascending=False).head(1)[["代码", "名称", "涨跌幅", "主力净流入"]]

        rows.append(
            {
                "行业": ind_name,
                "成分数": len(sub),
                "净流入": inflow_sum,
                "平均涨跌幅": avg_pct,
                "上涨占比": breadth,
                "总成交额": total_amt,
                "涨停家数": limit_up_cnt,
                "涨停率": limit_up_rate,
                "平均总市值": avg_mktcap,
                "平均流通市值": avg_floatcap,
                "热度评分": heat,
            }
        )
        details.append(
            {
                "行业": ind_name,
                "明细": sub[["代码", "名称", "涨跌幅", "主力净流入", "换手率", "成交额"]]
                .sort_values("主力净流入", ascending=False)
                .reset_index(drop=True),
                "leader_inflow": leader_inflow.reset_index(drop=True),
                "leader_pct": leader_pct.reset_index(drop=True),
            }
        )

    meta["cons_count"] = cons_total

    ind_df = pd.DataFrame(rows)
    if ind_df.empty:
        return {"industries": ind_df, "leaders": pd.DataFrame(), "details": details, "meta": meta}

    if method == "heat" and "热度评分" in ind_df.columns:
        ind_df = ind_df.sort_values("热度评分", ascending=False)
    else:
        ind_df = ind_df.sort_values("净流入", ascending=False)

    # Top10 并生成文本评级与依据
    top10 = ind_df.head(10).reset_index(drop=True)
    try:
        top10 = _assess_industries_text(top10)
    except Exception:
        pass

    leaders_rows = []
    top_set = set(top10["行业"])
    for d in details:
        if d["行业"] in top_set:
            li = d["leader_inflow"].iloc[0] if not d["leader_inflow"].empty else None
            lp = d["leader_pct"].iloc[0] if not d["leader_pct"].empty else None
            leaders_rows.append(
                {
                    "行业": d["行业"],
                    "龙头-流入": f"{li['名称']}({li['代码']})" if li is not None else "",
                    "龙头-涨幅": f"{lp['名称']}({lp['代码']})" if lp is not None else "",
                }
            )
    leaders_df = pd.DataFrame(leaders_rows)

    result = {
        "industries": top10,
        "leaders": leaders_df,
        "details": [d for d in details if d["行业"] in top_set],
        "meta": meta,
    }
    # Persist to MySQL (best-effort) + 写入KV缓存
    try:
        # 先写KV缓存
        _cache_set_df(cache_top10_key, top10)
        _cache_set_df(cache_leaders_key, leaders_df)
        det_rows = []
        for d in result["details"]:
            ind = d.get("行业")
            df_det = d.get("明细")
            if df_det is not None and not df_det.empty:
                tmp = df_det.copy()
                tmp.insert(0, "行业", ind)
                det_rows.append(tmp)
        if det_rows:
            det_df = pd.concat(det_rows, ignore_index=True)
            _cache_set_df(cache_details_key, det_df)
        # 再写持久化表
        store = get_store()
        if store.ok():
            ok1 = store.save_df("shenwan_top10", top10, mode="replace")
            ok2 = store.save_df("shenwan_leaders", leaders_df, mode="replace")
            ok3 = True
            if det_rows:
                ok3 = store.save_df("shenwan_details", det_df, mode="replace")
            # 记录保存结果到meta
            meta["db_save"] = {
                "top10": ok1,
                "leaders": ok2,
                "details": ok3,
            }
        else:
            meta["db_save"] = {
                "top10": False,
                "leaders": False,
                "details": False,
                "reason": "store not ok",
            }
    except Exception as e:
        meta["db_save_error"] = str(e)
    return result


# ============ 热门题材 Top3 缓存与计算 ============

_hot_themes_cache: Dict[str, Any] = {
    "data": None,
    "timestamp": 0,
    "ttl": 30.0,
}


def _calculate_theme_heat(
    avg_pct: float,
    inflow_sum: float,
    limit_up_rate: float,
    cons_count: int = 1,
) -> float:
    """
    计算题材热度评分
    热度 = 涨幅(趋势) × 资金(净流入) × 涨停强度
    
    Args:
        avg_pct: 平均涨跌幅 (%)
        inflow_sum: 净流入总额 (元)
        limit_up_rate: 涨停率 (0-1)
        cons_count: 成分数（用于归一化）
    
    Returns:
        热度评分 (0-100)
    """
    # 涨幅趋势分量 (0-1)：将百分比转换为 0-1 范围
    trend_score = max(0, min(1, (avg_pct + 5) / 10))  # -5% -> 0, +5% -> 1
    
    # 资金分量 (0-1)：净流入越多越好，使用对数归一化
    # 假设 1亿元为基准
    inflow_normalized = max(0, min(1, (inflow_sum / 1e8) / 2))  # 2亿 -> 1
    
    # 涨停强度分量 (0-1)：直接使用涨停率
    limit_up_score = limit_up_rate
    
    # 综合热度 = 三个分量的加权乘积
    # 权重：趋势30% + 资金40% + 涨停强度30%
    heat_score = (
        trend_score * 0.3 +
        inflow_normalized * 0.4 +
        limit_up_score * 0.3
    )
    
    # 成分数加权（成分越多，热度越稳定）
    cons_weight = min(1, cons_count / 20)  # 20个成分为满分
    
    # 最终热度 (0-100)
    final_heat = heat_score * cons_weight * 100
    
    return round(final_heat, 2)


def _get_hot_themes_raw(
    force_refresh: bool = True,
    ttl: float = 0.0,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    获取热门题材原始数据（带缓存）
    
    Returns:
        (themes_df, meta)
        themes_df 包含列：行业/概念, 热度, 涨幅, 净流入, 涨停率, 成分数
        meta 包含诊断信息
    """
    global _hot_themes_cache
    
    meta: Dict[str, Any] = {
        "source": None,
        "cache_hit": False,
        "timestamp": None,
        "errors": [],
    }
    
    # MySQL KV 缓存优先
    now = time.time()
    cache_key = "hot_themes:all"
    if ttl and not force_refresh:
        cached = _cache_get_df(cache_key, ttl, force_refresh=False)
        if cached is not None and not cached.empty:
            meta["cache_hit"] = True
            meta["timestamp"] = now
            return cached.copy(), meta
    
    # 获取全市场快照
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    if spot is None or spot.empty:
        meta["errors"].append("全市场快照为空")
        return pd.DataFrame(), meta
    
    spot_cols = ["代码", "名称", "涨跌幅", "主力净流入", "换手率", "成交额"]
    spot = spot[[c for c in spot_cols if c in spot.columns]].copy()
    
    # 优先申万
    sw_spot, err = _get_shenwan_spot()
    if err:
        meta["errors"].append(err)
    
    ind_map: List[Tuple[str, list]] = []  # (行业/概念名称, code_list)
    
    if sw_spot is not None and not sw_spot.empty:
        meta["source"] = "shenwan"
        code_col = "指数代码" if "指数代码" in sw_spot.columns else ("code" if "code" in sw_spot.columns else None)
        name_col = "指数名称" if "指数名称" in sw_spot.columns else ("name" if "name" in sw_spot.columns else None)
        if code_col and name_col:
            sw_df = sw_spot[[code_col, name_col]].rename(columns={code_col: "行业代码", name_col: "行业名称"})
            for _, r in sw_df.head(100).iterrows():
                idx_code = str(r["行业代码"])
                idx_name = str(r["行业名称"])
                cons, e2 = _get_sw_cons(idx_code)
                if e2:
                    meta["errors"].append(e2)
                    continue
                if cons is None or cons.empty:
                    continue
                stock_code_col = (
                    "股票代码"
                    if "股票代码" in cons.columns
                    else ("证券代码" if "证券代码" in cons.columns else cons.columns[0])
                )
                codes = cons[stock_code_col].astype(str).str.zfill(6).tolist()
                ind_map.append((idx_name, codes))
    else:
        # 兜底 东方财富行业
        ind_list, e3 = _fallback_industries()
        if e3:
            meta["errors"].append(e3)
        if ind_list is not None and not ind_list.empty:
            meta["source"] = "eastmoney"
            if {"BK代码", "行业"}.issubset(set(ind_list.columns)):
                for _, r in ind_list.head(100).iterrows():
                    bk = str(r["BK代码"]).strip()
                    ind_name = str(r["行业"]).strip() or bk
                    cons, e4 = _fallback_cons(bk)
                    if e4:
                        meta["errors"].append(e4)
                        continue
                    if cons is None or cons.empty:
                        continue
                    code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
                    codes = cons[code_col].astype(str).str.zfill(6).tolist()
                    ind_map.append((ind_name, codes))
            else:
                name_col = (
                    "板块名称"
                    if "板块名称" in ind_list.columns
                    else ("名称" if "名称" in ind_list.columns else ind_list.columns[0])
                )
                for ind_name in ind_list[name_col].head(100).tolist():
                    cons, e4 = _fallback_cons(ind_name)
                    if e4:
                        meta["errors"].append(e4)
                        continue
                    if cons is None or cons.empty:
                        continue
                    code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
                    codes = cons[code_col].astype(str).str.zfill(6).tolist()
                    ind_map.append((ind_name, codes))
    
    if not ind_map:
        meta["errors"].append("未获取到任何行业/概念")
        return pd.DataFrame(), meta
    
    # 计算每个行业/概念的热度
    rows = []
    for ind_name, codes in ind_map:
        sub = spot[spot["代码"].isin(codes)].copy()
        if sub.empty:
            continue
        
        inflow_sum = _safe_num(sub.get("主力净流入")).sum()
        avg_pct = _safe_num(sub.get("涨跌幅")).mean()
        limit_up_cnt = int((_safe_num(sub.get("涨跌幅")) >= 9.7).sum())
        limit_up_rate = float(limit_up_cnt / max(len(sub), 1))
        cons_count = len(sub)
        
        # 计算热度
        heat = _calculate_theme_heat(avg_pct, inflow_sum, limit_up_rate, cons_count)
        
        rows.append({
            "题材": ind_name,
            "热度": heat,
            "涨幅": round(avg_pct, 2),
            "净流入": round(inflow_sum / 1e8, 2),  # 转换为亿元
            "涨停率": round(limit_up_rate * 100, 2),
            "成分数": cons_count,
        })
    
    themes_df = pd.DataFrame(rows)
    if not themes_df.empty:
        themes_df = themes_df.sort_values("热度", ascending=False).reset_index(drop=True)
    
    # 更新缓存：MySQL KV + 内存兜底（兼容旧全局变量）
    try:
        _cache_set_df(cache_key, themes_df)
    except Exception:
        pass
    _hot_themes_cache["data"] = themes_df.copy()
    _hot_themes_cache["timestamp"] = now
    _hot_themes_cache["ttl"] = ttl
    meta["timestamp"] = now
    
    return themes_df, meta


def get_hot_themes_top3(
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    获取热门题材 Top3（当日）
    
    热度计算：涨幅(趋势) × 资金(净流入) × 涨停强度
    
    Args:
        force_refresh: 是否强制刷新（忽略缓存）
        ttl: 缓存有效期（秒）
    
    Returns:
        {
            "top3": pd.DataFrame,  # Top3题材，包含热度/涨幅/净流入/涨停率/成分数
            "all_themes": pd.DataFrame,  # 全部题材（用于对比）
            "meta": {
                "source": "shenwan" | "eastmoney",
                "cache_hit": bool,
                "timestamp": float,
                "errors": [str],
            }
        }
    """
    themes_df, meta = _get_hot_themes_raw(force_refresh=force_refresh, ttl=ttl)
    
    top3 = themes_df.head(3).reset_index(drop=True) if not themes_df.empty else pd.DataFrame()
    
    return {
        "top3": top3,
        "all_themes": themes_df,
        "meta": meta,
    }


def clear_hot_themes_cache() -> None:
    """清空热门题材缓存"""
    global _hot_themes_cache
    _hot_themes_cache = {
        "data": None,
        "timestamp": 0,
        "ttl": 30.0,
    }


# ============ 涨停板深度分析 ============

def _classify_limit_up_reason(
    stock_code: str,
    stock_name: str,
    pct_change: float,
    inflow: float,
    turnover: float,
    themes: List[str] = None,
) -> Dict[str, Any]:
    """
    分类涨停原因
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        pct_change: 涨跌幅 (%)
        inflow: 主力净流入 (元)
        turnover: 换手率 (%)
        themes: 相关题材列表
    
    Returns:
        {
            "reason": "题材驱动" | "资金驱动" | "技术面" | "综合",
            "confidence": 0-1,
            "details": str,
            "tags": [str],
        }
    """
    if pct_change < 9.7:
        return {
            "reason": "非涨停",
            "confidence": 0.0,
            "details": "未达涨停线",
            "tags": [],
        }
    
    reasons = []
    scores = {}
    
    # 1. 题材驱动评分
    theme_score = 0.0
    if themes and len(themes) > 0:
        theme_score = min(1.0, len(themes) * 0.3)
        reasons.append(f"题材驱动({','.join(themes[:2])})")
    scores["theme"] = theme_score
    
    # 2. 资金驱动评分
    inflow_score = 0.0
    if inflow > 0:
        # 净流入越多，资金驱动越强
        inflow_score = min(1.0, inflow / 5e7)  # 5000万为基准
        reasons.append(f"资金驱动(净流入{inflow/1e8:.1f}亿)")
    scores["inflow"] = inflow_score
    
    # 3. 技术面评分
    tech_score = 0.0
    if turnover > 5:
        # 高换手率表示技术面追捧
        tech_score = min(1.0, turnover / 20)
        reasons.append(f"技术面(换手率{turnover:.1f}%)")
    scores["tech"] = tech_score
    
    # 综合评分
    max_score = max(scores.values()) if scores else 0.0
    if max_score == 0:
        primary_reason = "综合"
        confidence = 0.5
    else:
        primary_reason = max(scores, key=scores.get)
        reason_map = {"theme": "题材驱动", "inflow": "资金驱动", "tech": "技术面"}
        primary_reason = reason_map.get(primary_reason, "综合")
        confidence = max_score
    
    return {
        "reason": primary_reason,
        "confidence": round(confidence, 2),
        "details": "；".join(reasons) if reasons else "综合涨停",
        "tags": [k for k, v in scores.items() if v > 0.3],
    }


def _calculate_limit_up_strength(
    open_price: float = None,
    high_price: float = None,
    close_price: float = None,
    limit_up_price: float = None,
) -> Dict[str, Any]:
    """
    计算涨停强度（基于价格信息）
    
    Args:
        open_price: 开盘价
        high_price: 最高价
        close_price: 收盘价
        limit_up_price: 涨停价
    
    Returns:
        {
            "strength": "极强" | "强" | "中等" | "弱",
            "score": 0-100,
            "type": "开盘即涨停" | "盘中涨停" | "尾盘涨停",
            "details": str,
        }
    """
    if not limit_up_price or limit_up_price == 0:
        return {
            "strength": "未知",
            "score": 0,
            "type": "未知",
            "details": "缺少价格数据",
        }
    
    score = 50  # 基础分
    strength_type = "盘中涨停"
    details = []
    
    # 判断涨停时间类型
    if open_price and open_price >= limit_up_price * 0.99:
        strength_type = "开盘即涨停"
        score += 20
        details.append("开盘即涨停，买盘强劲")
    elif close_price and close_price >= limit_up_price * 0.99:
        strength_type = "尾盘涨停"
        score -= 10
        details.append("尾盘涨停，可能存在炸板风险")
    else:
        details.append("盘中涨停")
    
    # 涨停板封单强度（基于收盘价与涨停价的接近度）
    if close_price and limit_up_price:
        gap_ratio = (limit_up_price - close_price) / limit_up_price
        if gap_ratio < 0.001:
            score += 15
            details.append("涨停板封单牢固")
        elif gap_ratio < 0.01:
            score += 5
            details.append("涨停板有一定封单")
        else:
            score -= 10
            details.append("涨停板封单松动")
    
    # 确定强度等级
    if score >= 80:
        strength = "极强"
    elif score >= 60:
        strength = "强"
    elif score >= 40:
        strength = "中等"
    else:
        strength = "弱"
    
    return {
        "strength": strength,
        "score": max(0, min(100, score)),
        "type": strength_type,
        "details": "；".join(details),
    }


def analyze_limit_up_details(
    industry_name: str = None,
    stock_codes: List[str] = None,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    涨停板深度分析
    
    Args:
        industry_name: 行业名称（可选，用于获取该行业涨停股）
        stock_codes: 股票代码列表（可选，用于分析指定股票）
        force_refresh: 是否强制刷新
        ttl: 缓存有效期
    
    Returns:
        {
            "limit_up_stocks": pd.DataFrame,  # 涨停股详情
            "summary": {
                "total_count": int,
                "avg_strength": float,
                "strongest_type": str,
                "reason_distribution": {reason: count},
            },
            "meta": {
                "timestamp": float,
                "errors": [str],
            }
        }
    """
    meta: Dict[str, Any] = {
        "timestamp": time.time(),
        "errors": [],
    }
    
    # 获取全市场快照
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    if spot is None or spot.empty:
        meta["errors"].append("全市场快照为空")
        return {
            "limit_up_stocks": pd.DataFrame(),
            "summary": {},
            "meta": meta,
        }
    
    # 筛选涨停股
    spot_copy = spot.copy()
    spot_copy["涨跌幅"] = pd.to_numeric(spot_copy.get("涨跌幅", 0), errors="coerce")
    limit_up_df = spot_copy[spot_copy["涨跌幅"] >= 9.7].copy()
    
    # 如果指定了行业，进一步筛选
    if industry_name:
        ind_list, _ = _fallback_industries()
        if ind_list is not None and not ind_list.empty:
            if "BK代码" in ind_list.columns and "行业" in ind_list.columns:
                ind_row = ind_list[ind_list["行业"] == industry_name]
                if not ind_row.empty:
                    bk = str(ind_row.iloc[0]["BK代码"])
                    cons, _ = _fallback_cons(bk)
                    if cons is not None and not cons.empty:
                        code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
                        codes = cons[code_col].astype(str).str.zfill(6).tolist()
                        limit_up_df = limit_up_df[limit_up_df["代码"].isin(codes)]
    
    # 如果指定了股票代码，进一步筛选
    if stock_codes:
        codes = [str(c).zfill(6) for c in stock_codes]
        limit_up_df = limit_up_df[limit_up_df["代码"].isin(codes)]
    
    if limit_up_df.empty:
        return {
            "limit_up_stocks": limit_up_df,
            "summary": {
                "total_count": 0,
                "avg_strength": 0,
                "strongest_type": "无",
                "reason_distribution": {},
            },
            "meta": meta,
        }
    
    # 分析每只涨停股
    rows = []
    reason_counts = {}
    strength_scores = []
    
    for _, row in limit_up_df.iterrows():
        code = str(row.get("代码", ""))
        name = str(row.get("名称", ""))
        pct = float(row.get("涨跌幅", 0))
        inflow = float(row.get("主力净流入", 0))
        turnover = float(row.get("换手率", 0))
        
        # 分类涨停原因
        reason_info = _classify_limit_up_reason(code, name, pct, inflow, turnover)
        reason_counts[reason_info["reason"]] = reason_counts.get(reason_info["reason"], 0) + 1
        
        # 计算涨停强度
        strength_info = _calculate_limit_up_strength(
            close_price=float(row.get("最新价", 0)) if "最新价" in row else None,
            limit_up_price=float(row.get("最新价", 0)) * 1.1 if "最新价" in row else None,
        )
        strength_scores.append(strength_info["score"])
        
        rows.append({
            "代码": code,
            "名称": name,
            "涨跌幅": round(pct, 2),
            "净流入": round(inflow / 1e8, 2),
            "换手率": round(turnover, 2),
            "涨停原因": reason_info["reason"],
            "原因置信度": reason_info["confidence"],
            "涨停强度": strength_info["strength"],
            "强度评分": strength_info["score"],
            "涨停类型": strength_info["type"],
            "详情": reason_info["details"],
        })
    
    limit_up_df_result = pd.DataFrame(rows)
    
    # 汇总统计
    avg_strength = sum(strength_scores) / len(strength_scores) if strength_scores else 0
    strongest_type = max(
        [(k, v) for k, v in reason_counts.items()],
        key=lambda x: x[1],
        default=("无", 0)
    )[0]
    
    return {
        "limit_up_stocks": limit_up_df_result.sort_values("强度评分", ascending=False).reset_index(drop=True),
        "summary": {
            "total_count": len(limit_up_df_result),
            "avg_strength": round(avg_strength, 2),
            "strongest_reason": strongest_type,
            "reason_distribution": reason_counts,
        },
        "meta": meta,
    }


# ============ 炸板检测 ============

def _detect_board_break_risk(
    current_price: float,
    limit_up_price: float,
    volume_today: float,
    volume_avg: float,
    inflow: float,
) -> Dict[str, Any]:
    """
    检测炸板风险
    
    Args:
        current_price: 当前价格
        limit_up_price: 涨停价
        volume_today: 今日成交量
        volume_avg: 平均成交量
        inflow: 主力净流入
    
    Returns:
        {
            "risk_level": "极高" | "高" | "中" | "低" | "极低",
            "risk_score": 0-100,
            "factors": [str],
            "prediction": str,
        }
    """
    risk_score = 50  # 基础分
    factors = []
    
    # 1. 价格位置风险
    if limit_up_price > 0:
        price_ratio = current_price / limit_up_price
        if price_ratio < 0.95:
            risk_score += 20
            factors.append("价格距离涨停线较远，炸板风险高")
        elif price_ratio < 0.99:
            risk_score += 10
            factors.append("价格接近涨停线，存在炸板风险")
        else:
            risk_score -= 10
            factors.append("价格紧贴涨停线，封单牢固")
    
    # 2. 成交量风险
    if volume_avg > 0:
        volume_ratio = volume_today / volume_avg
        if volume_ratio > 3:
            risk_score += 15
            factors.append(f"成交量异常放大({volume_ratio:.1f}倍)，可能存在出逃")
        elif volume_ratio > 2:
            risk_score += 5
            factors.append(f"成交量明显放大({volume_ratio:.1f}倍)")
        else:
            risk_score -= 5
            factors.append("成交量温和，买盘稳定")
    
    # 3. 资金风险
    if inflow < 0:
        risk_score += 25
        factors.append(f"主力净流出({inflow/1e8:.1f}亿)，存在减仓迹象")
    elif inflow > 0:
        risk_score -= 15
        factors.append(f"主力持续净流入({inflow/1e8:.1f}亿)，支撑力度强")
    
    # 确定风险等级
    risk_score = max(0, min(100, risk_score))
    if risk_score >= 80:
        risk_level = "极高"
    elif risk_score >= 60:
        risk_level = "高"
    elif risk_score >= 40:
        risk_level = "中"
    elif risk_score >= 20:
        risk_level = "低"
    else:
        risk_level = "极低"
    
    # 预测
    if risk_level in ["极高", "高"]:
        prediction = "⚠️ 警惕炸板风险，建议谨慎追高"
    elif risk_level == "中":
        prediction = "⚡ 存在一定炸板风险，需要密切关注"
    else:
        prediction = "✅ 炸板风险较低，涨停板相对稳定"
    
    return {
        "risk_level": risk_level,
        "risk_score": risk_score,
        "factors": factors,
        "prediction": prediction,
    }


def detect_board_break(
    stock_codes: List[str] = None,
    industry_name: str = None,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    炸板风险检测
    
    Args:
        stock_codes: 股票代码列表（可选）
        industry_name: 行业名称（可选）
        force_refresh: 是否强制刷新
        ttl: 缓存有效期
    
    Returns:
        {
            "at_risk": pd.DataFrame,  # 炸板风险股票
            "safe": pd.DataFrame,  # 安全涨停股
            "summary": {
                "high_risk_count": int,
                "safe_count": int,
                "avg_risk_score": float,
            },
            "meta": {
                "timestamp": float,
                "errors": [str],
            }
        }
    """
    meta: Dict[str, Any] = {
        "timestamp": time.time(),
        "errors": [],
    }
    
    # 获取全市场快照
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    if spot is None or spot.empty:
        meta["errors"].append("全市场快照为空")
        return {
            "at_risk": pd.DataFrame(),
            "safe": pd.DataFrame(),
            "summary": {},
            "meta": meta,
        }
    
    # 筛选涨停股
    spot_copy = spot.copy()
    spot_copy["涨跌幅"] = pd.to_numeric(spot_copy.get("涨跌幅", 0), errors="coerce")
    limit_up_df = spot_copy[spot_copy["涨跌幅"] >= 9.7].copy()
    
    # 行业/股票筛选
    if industry_name:
        ind_list, _ = _fallback_industries()
        if ind_list is not None and not ind_list.empty:
            if "BK代码" in ind_list.columns and "行业" in ind_list.columns:
                ind_row = ind_list[ind_list["行业"] == industry_name]
                if not ind_row.empty:
                    bk = str(ind_row.iloc[0]["BK代码"])
                    cons, _ = _fallback_cons(bk)
                    if cons is not None and not cons.empty:
                        code_col = "代码" if "代码" in cons.columns else ("股票代码" if "股票代码" in cons.columns else cons.columns[0])
                        codes = cons[code_col].astype(str).str.zfill(6).tolist()
                        limit_up_df = limit_up_df[limit_up_df["代码"].isin(codes)]
    
    if stock_codes:
        codes = [str(c).zfill(6) for c in stock_codes]
        limit_up_df = limit_up_df[limit_up_df["代码"].isin(codes)]
    
    if limit_up_df.empty:
        return {
            "at_risk": pd.DataFrame(),
            "safe": pd.DataFrame(),
            "summary": {
                "high_risk_count": 0,
                "safe_count": 0,
                "avg_risk_score": 0,
            },
            "meta": meta,
        }
    
    # 分析每只涨停股的炸板风险
    rows = []
    risk_scores = []
    
    for _, row in limit_up_df.iterrows():
        code = str(row.get("代码", ""))
        name = str(row.get("名称", ""))
        current_price = float(row.get("最新价", 0))
        pct = float(row.get("涨跌幅", 0))
        inflow = float(row.get("主力净流入", 0))
        volume = float(row.get("成交量", 0))
        
        # 计算涨停价（简化：当前价 / (1 + 涨幅%)）
        limit_up_price = current_price / (1 + pct / 100) if pct > 0 else current_price
        limit_up_price = limit_up_price * 1.1  # 涨停价
        
        # 检测炸板风险
        risk_info = _detect_board_break_risk(
            current_price=current_price,
            limit_up_price=limit_up_price,
            volume_today=volume,
            volume_avg=volume / 1.5,  # 简化估算
            inflow=inflow,
        )
        risk_scores.append(risk_info["risk_score"])
        
        rows.append({
            "代码": code,
            "名称": name,
            "涨跌幅": round(pct, 2),
            "当前价": round(current_price, 2),
            "净流入": round(inflow / 1e8, 2),
            "成交量": round(volume / 1e8, 2),
            "风险等级": risk_info["risk_level"],
            "风险评分": risk_info["risk_score"],
            "风险因素": "；".join(risk_info["factors"]),
            "预测": risk_info["prediction"],
        })
    
    result_df = pd.DataFrame(rows)
    
    # 分离高风险和安全股
    at_risk = result_df[result_df["风险评分"] >= 60].sort_values("风险评分", ascending=False).reset_index(drop=True)
    safe = result_df[result_df["风险评分"] < 60].sort_values("风险评分", ascending=True).reset_index(drop=True)
    
    avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
    
    return {
        "at_risk": at_risk,
        "safe": safe,
        "summary": {
            "high_risk_count": len(at_risk),
            "safe_count": len(safe),
            "avg_risk_score": round(avg_risk, 2),
        },
        "meta": meta,
    }


# ============ 龙虎榜数据获取与分析 ============

def _get_longhu_board_sina(date: str = None) -> Tuple[pd.DataFrame | None, str | None]:
    """
    从新浪获取龙虎榜数据
    
    Args:
        date: 日期 (YYYY-MM-DD)，默认为今日
    
    Returns:
        (df, error_msg)
    """
    if ak is None or not hasattr(ak, "stock_longhu_board_sina"):
        return None, "akshare 不可用或不支持 stock_longhu_board_sina"
    
    try:
        if date is None:
            import datetime
            date = datetime.datetime.now().strftime("%Y-%m-%d")
        
        df = ak.stock_longhu_board_sina(date=date)
        return df, None
    except Exception as e:
        return None, f"stock_longhu_board_sina({date}) error: {e}"


def _get_longhu_board_em(date: str = None) -> Tuple[pd.DataFrame | None, str | None]:
    """
    从东方财富获取龙虎榜数据（备选）
    
    Args:
        date: 日期 (YYYY-MM-DD)，默认为今日
    
    Returns:
        (df, error_msg)
    """
    if ak is None or not hasattr(ak, "stock_longhu_board_em"):
        return None, "akshare 不可用或不支持 stock_longhu_board_em"
    
    try:
        if date is None:
            import datetime
            date = datetime.datetime.now().strftime("%Y-%m-%d")
        
        df = ak.stock_longhu_board_em(date=date)
        return df, None
    except Exception as e:
        return None, f"stock_longhu_board_em({date}) error: {e}"


def _classify_seat_type(seat_name: str) -> str:
    """
    分类龙虎榜席位类型
    
    Args:
        seat_name: 席位名称
    
    Returns:
        "机构" | "游资" | "自营" | "其他"
    """
    if not seat_name:
        return "其他"
    
    seat_lower = seat_name.lower()
    
    # 机构特征
    if any(kw in seat_lower for kw in ["基金", "保险", "社保", "养老", "信托", "资管"]):
        return "机构"
    
    # 游资特征
    if any(kw in seat_lower for kw in ["营业部", "证券", "交易"]):
        return "游资"
    
    # 自营特征
    if "自营" in seat_lower:
        return "自营"
    
    return "其他"


def analyze_longhu_board(
    date: str = None,
    top_n: int = 20,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    龙虎榜深度分析
    
    Args:
        date: 日期 (YYYY-MM-DD)，默认为今日
        top_n: 返回前N条记录
        force_refresh: 是否强制刷新
        ttl: 缓存有效期
    
    Returns:
        {
            "longhu_board": pd.DataFrame,  # 龙虎榜详情
            "seat_analysis": pd.DataFrame,  # 席位分析
            "direction_analysis": {
                "buy_dominant": [str],  # 买入主导的股票
                "sell_dominant": [str],  # 卖出主导的股票
                "balanced": [str],  # 买卖平衡的股票
            },
            "summary": {
                "total_stocks": int,
                "avg_turnover": float,
                "buy_dominant_count": int,
                "sell_dominant_count": int,
            },
            "meta": {
                "timestamp": float,
                "date": str,
                "source": str,
                "errors": [str],
            }
        }
    """
    meta: Dict[str, Any] = {
        "timestamp": time.time(),
        "date": date,
        "source": None,
        "errors": [],
    }
    
    # 优先新浪数据源
    longhu_df, err = _get_longhu_board_sina(date)
    if err:
        meta["errors"].append(err)
    
    if longhu_df is None or longhu_df.empty:
        # 兜底东方财富
        longhu_df, err = _get_longhu_board_em(date)
        if err:
            meta["errors"].append(err)
        if longhu_df is None or longhu_df.empty:
            return {
                "longhu_board": pd.DataFrame(),
                "seat_analysis": pd.DataFrame(),
                "direction_analysis": {
                    "buy_dominant": [],
                    "sell_dominant": [],
                    "balanced": [],
                },
                "summary": {},
                "meta": meta,
            }
        meta["source"] = "eastmoney"
    else:
        meta["source"] = "sina"
    
    # 标准化列名
    df = longhu_df.copy()
    
    # 尝试识别关键列
    code_col = None
    name_col = None
    turnover_col = None
    buy_col = None
    sell_col = None
    
    for col in df.columns:
        col_lower = col.lower()
        if "代码" in col_lower or "code" in col_lower:
            code_col = col
        elif "名称" in col_lower or "name" in col_lower:
            name_col = col
        elif "换手" in col_lower or "turnover" in col_lower:
            turnover_col = col
        elif "买入" in col_lower or "buy" in col_lower:
            buy_col = col
        elif "卖出" in col_lower or "sell" in col_lower:
            sell_col = col
    
    if not code_col or not name_col:
        meta["errors"].append("无法识别龙虎榜关键列")
        return {
            "longhu_board": df.head(top_n),
            "seat_analysis": pd.DataFrame(),
            "direction_analysis": {
                "buy_dominant": [],
                "sell_dominant": [],
                "balanced": [],
            },
            "summary": {
                "total_stocks": len(df),
            },
            "meta": meta,
        }
    
    # 处理数据
    df = df.head(top_n).copy()
    
    # 提取席位信息（通常在列名中）
    seat_analysis_rows = []
    direction_analysis = {
        "buy_dominant": [],
        "sell_dominant": [],
        "balanced": [],
    }
    
    for _, row in df.iterrows():
        code = str(row.get(code_col, ""))
        name = str(row.get(name_col, ""))
        
        # 分析买卖方向
        buy_amount = 0
        sell_amount = 0
        
        if buy_col:
            buy_amount = float(row.get(buy_col, 0))
        if sell_col:
            sell_amount = float(row.get(sell_col, 0))
        
        total_amount = buy_amount + sell_amount
        if total_amount > 0:
            buy_ratio = buy_amount / total_amount
            
            if buy_ratio > 0.6:
                direction_analysis["buy_dominant"].append(f"{name}({code})")
            elif buy_ratio < 0.4:
                direction_analysis["sell_dominant"].append(f"{name}({code})")
            else:
                direction_analysis["balanced"].append(f"{name}({code})")
        
        # 席位分析
        for col in df.columns:
            if "席位" in col or "营业部" in col:
                seat_name = str(row.get(col, ""))
                seat_type = _classify_seat_type(seat_name)
                
                seat_analysis_rows.append({
                    "股票": f"{name}({code})",
                    "席位": seat_name,
                    "席位类型": seat_type,
                    "买入": buy_amount,
                    "卖出": sell_amount,
                })
    
    seat_analysis_df = pd.DataFrame(seat_analysis_rows) if seat_analysis_rows else pd.DataFrame()
    
    # 汇总统计
    avg_turnover = 0
    if turnover_col:
        turnover_values = pd.to_numeric(df[turnover_col], errors="coerce")
        avg_turnover = float(turnover_values.mean()) if not turnover_values.empty else 0
    
    return {
        "longhu_board": df.reset_index(drop=True),
        "seat_analysis": seat_analysis_df,
        "direction_analysis": direction_analysis,
        "summary": {
            "total_stocks": len(df),
            "avg_turnover": round(avg_turnover, 2),
            "buy_dominant_count": len(direction_analysis["buy_dominant"]),
            "sell_dominant_count": len(direction_analysis["sell_dominant"]),
            "balanced_count": len(direction_analysis["balanced"]),
        },
        "meta": meta,
    }


# ============ 综合分析：涨停 + 炸板 + 龙虎榜 ============

def analyze_limit_up_comprehensive(
    industry_name: str = None,
    stock_codes: List[str] = None,
    include_longhu: bool = True,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    涨停板综合分析（涨停 + 炸板 + 龙虎榜）
    
    Args:
        industry_name: 行业名称（可选）
        stock_codes: 股票代码列表（可选）
        include_longhu: 是否包含龙虎榜分析
        force_refresh: 是否强制刷新
        ttl: 缓存有效期
    
    Returns:
        {
            "limit_up": {
                "stocks": pd.DataFrame,
                "summary": dict,
            },
            "board_break_risk": {
                "at_risk": pd.DataFrame,
                "safe": pd.DataFrame,
                "summary": dict,
            },
            "longhu_board": {
                "stocks": pd.DataFrame,
                "seat_analysis": pd.DataFrame,
                "direction_analysis": dict,
                "summary": dict,
            },
            "recommendations": [str],  # 投资建议
            "meta": dict,
        }
    """
    result = {
        "limit_up": {},
        "board_break_risk": {},
        "longhu_board": {},
        "recommendations": [],
        "meta": {
            "timestamp": time.time(),
            "errors": [],
        },
    }
    
    # 1. 涨停板分析
    limit_up_result = analyze_limit_up_details(
        industry_name=industry_name,
        stock_codes=stock_codes,
        force_refresh=force_refresh,
        ttl=ttl,
    )
    result["limit_up"] = {
        "stocks": limit_up_result["limit_up_stocks"],
        "summary": limit_up_result["summary"],
    }
    result["meta"]["errors"].extend(limit_up_result["meta"]["errors"])
    
    # 2. 炸板风险检测
    board_break_result = detect_board_break(
        stock_codes=stock_codes,
        industry_name=industry_name,
        force_refresh=force_refresh,
        ttl=ttl,
    )
    result["board_break_risk"] = {
        "at_risk": board_break_result["at_risk"],
        "safe": board_break_result["safe"],
        "summary": board_break_result["summary"],
    }
    result["meta"]["errors"].extend(board_break_result["meta"]["errors"])
    
    # 3. 龙虎榜分析（可选）
    if include_longhu:
        longhu_result = analyze_longhu_board(
            date=None,
            top_n=20,
            force_refresh=force_refresh,
            ttl=ttl,
        )
        result["longhu_board"] = {
            "stocks": longhu_result["longhu_board"],
            "seat_analysis": longhu_result["seat_analysis"],
            "direction_analysis": longhu_result["direction_analysis"],
            "summary": longhu_result["summary"],
        }
        result["meta"]["errors"].extend(longhu_result["meta"]["errors"])
    
    # 4. 生成投资建议
    recommendations = []
    
    if result["limit_up"]["summary"].get("total_count", 0) > 0:
        total = result["limit_up"]["summary"]["total_count"]
        reason = result["limit_up"]["summary"].get("strongest_reason", "")
        recommendations.append(f"✅ 今日涨停股{total}只，主要驱动因素：{reason}")
    
    if result["board_break_risk"]["summary"].get("high_risk_count", 0) > 0:
        high_risk = result["board_break_risk"]["summary"]["high_risk_count"]
        recommendations.append(f"⚠️ 检测到{high_risk}只高风险炸板股，建议谨慎追高")
    
    if result["board_break_risk"]["summary"].get("safe_count", 0) > 0:
        safe = result["board_break_risk"]["summary"]["safe_count"]
        recommendations.append(f"✅ {safe}只涨停股炸板风险较低，相对安全")
    
    if include_longhu and result["longhu_board"]["summary"].get("buy_dominant_count", 0) > 0:
        buy_count = result["longhu_board"]["summary"]["buy_dominant_count"]
        recommendations.append(f"📊 龙虎榜中{buy_count}只股票呈买入主导，机构看好")
    
    result["recommendations"] = recommendations
    
    return result
