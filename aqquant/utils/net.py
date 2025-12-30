"""
Network helpers for AQQuant: proxy handling and robust fetchers with diagnostics.
- 2025-12-02: Prefer EM push2 clist/get over akshare for market snapshot to avoid 82.push2 issues.
"""
from __future__ import annotations

import os
import time
from typing import Optional, Tuple, Dict, Any, List

import pandas as pd
import requests
try:
    import akshare as ak
except Exception:
    ak = None

from aqquant.config.endpoints import ENDPOINTS

# ----- Eastmoney industry boards helpers (no akshare) -----

_DEFAULT_EM_HOSTS = [
    "https://push2.eastmoney.com",
    "https://82.push2.eastmoney.com",
]

def _em_hosts() -> List[str]:
    env_hosts = os.environ.get("AQQUANT_EM_HOSTS")
    if env_hosts:
        return [h.strip() for h in env_hosts.split(",") if h.strip()]
    return _DEFAULT_EM_HOSTS

def _em_get_json(url: str) -> dict:
    """Fetch JSON with host fallbacks (push2 and 82.push2)."""
    for host in [None] + _em_hosts():
        try:
            real_url = url
            if host is not None:
                # replace scheme+host in url
                try:
                    # naive replace first occurrence of https://push2.eastmoney.com or 82.push2
                    real_url = (
                        url.replace("https://push2.eastmoney.com", host)
                           .replace("http://push2.eastmoney.com", host)
                           .replace("https://82.push2.eastmoney.com", host)
                           .replace("http://82.push2.eastmoney.com", host)
                    )
                except Exception:
                    real_url = url
            r = requests.get(real_url, headers=HEADERS, timeout=8, proxies=get_proxies())
            r.raise_for_status()
            obj = r.json()
            # minimal validation
            if isinstance(obj, dict) and ((obj.get("data") or {}).get("diff") is not None or obj.get("result") is not None):
                return obj
            # if empty, try next host
        except Exception:
            continue
    return {}


def em_list_industry_boards(max_pages: int = 3, page_size: int = 500) -> pd.DataFrame:
    """List EM industry boards via push2 clist (fs=m:90+t:2). Returns columns: BK代码, 行业."""
    # 确保东财请求不走代理
    clear_proxies()
    frames = []
    for pn in range(1, max_pages + 1):
        url = (
            "https://push2.eastmoney.com/api/qt/clist/get?"
            f"pn={pn}&pz={page_size}&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&"
            "fs=m%3A90+t%3A2&fields=f12,f14"
        )
        obj = _em_get_json(url)
        data = (((obj or {}).get("data") or {}).get("diff") or [])
        if not data:
            break
        df = pd.DataFrame(data)
        if {"f12","f14"}.issubset(df.columns):
            frames.append(df[["f12","f14"]].rename(columns={"f12":"BK代码","f14":"行业"}))
        if len(data) < page_size:
            break
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["BK代码","行业"])


def em_board_cons(bk_code: str, page_size: int = 5000) -> pd.DataFrame:
    """Get constituents for an EM board by BK代码 using fs=b:BKXXXX."""
    # 确保直连东财
    clear_proxies()
    bk = bk_code.replace("BK", "BK")
    url = (
        "https://push2.eastmoney.com/api/qt/clist/get?"
        f"pn=1&pz={page_size}&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&"
        f"fs=b%3A{bk}&fields=f12,f14"
    )
    obj = _em_get_json(url)
    data = (((obj or {}).get("data") or {}).get("diff") or [])
    if not data:
        return pd.DataFrame(columns=["代码","名称"])
    df = pd.DataFrame(data)
    if {"f12","f14"}.issubset(df.columns):
        out = df[["f12","f14"]].rename(columns={"f12":"代码","f14":"名称"})
        out["代码"] = out["代码"].astype(str).str.zfill(6)
        return out
    return pd.DataFrame(columns=["代码","名称"]) 

PROXY_KEYS = [
    "HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy",
]

_LAST_ERROR: Optional[str] = None
_LAST_OK_ROWS: Optional[int] = None

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://quote.eastmoney.com/",
    "Origin": "https://quote.eastmoney.com",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Connection": "keep-alive",
}


def _allow_proxy() -> bool:
    """Whether to honor system proxy settings. Set AQQUANT_ALLOW_PROXY=1 to enable."""
    return os.environ.get("AQQUANT_ALLOW_PROXY") == "1"


def get_proxies():
    """Return proxies param for requests.get.
    - If allow proxy: return None (let requests use env proxies like HTTPS_PROXY)
    - Else: disable proxies explicitly
    """
    return None if _allow_proxy() else {"http": None, "https": None}


def _snapshot_env() -> Dict[str, Any]:
    env = {k: os.environ.get(k) for k in [
        "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
        "http_proxy", "https_proxy", "all_proxy",
        "NO_PROXY", "no_proxy",
    ]}
    return env


def clear_proxies(no_proxy_append: str = ",localhost,127.0.0.1,.eastmoney.com,82.push2.eastmoney.com,.cn") -> None:
    """Remove proxy env vars and extend NO_PROXY to allow EM endpoints go direct.
    If AQQUANT_ALLOW_PROXY=1, do nothing (honor system proxies).
    """
    if _allow_proxy():
        return
    for k in PROXY_KEYS:
        if k in os.environ:
            os.environ.pop(k, None)
    # preserve existing NO_PROXY and append common domains
    cur = os.environ.get("NO_PROXY", "") or os.environ.get("no_proxy", "")
    for token in no_proxy_append.split(","):
        token = token.strip()
        if token and token not in cur:
            cur = (cur + "," + token) if cur else token
    os.environ["NO_PROXY"] = cur


def _fill_url(tpl: str, **kwargs) -> str:
    data = {"ts": str(int(time.time() * 1000))}
    data.update(kwargs)
    return tpl.format(**data)


def _parse_clist_json(obj: Dict[str, Any]) -> pd.DataFrame:
    # Expect obj['data']['diff'] list with fields
    data = (((obj or {}).get("data") or {}).get("diff") or [])
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    # Map fields: f12=code, f14=name, f2=price, f3=pct, f8=turnover, f6=amount, f62=main inflow
    col_map = {
        "f12": "代码",
        "f14": "名称",
        "f2": "最新价",
        "f3": "涨跌幅",
        "f8": "换手率",
        "f6": "成交额",
        "f20": "总市值",
        "f21": "流通市值",
        "f62": "主力净流入",
    }
    keep = [c for c in col_map.keys() if c in df.columns]
    if not keep:
        return pd.DataFrame()
    out = df[keep].rename(columns=col_map)
    # types
    for c in ["最新价", "涨跌幅", "换手率", "成交额", "主力净流入"]:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce")
    # ensure code zero-padded
    out["代码"] = out["代码"].astype(str).str.zfill(6)
    return out


def spot_from_clist(max_pages: int = 60, page_size: int = 100) -> pd.DataFrame:
    """Fetch market snapshot via EM clist/get.

    Notes
    -----
    1. 东财接口即使传 `pz=500` 也常常只返回 100 条，
       因此把 `page_size` 固定为 100 并按页循环。
    2. 当返回字段 `data.total`>0 时继续翻页，直到拿满或遇到重复 / diff<page_size。
    3. 默认 max_pages=60 对应最多 6000 条，足够覆盖 A 股。
    """
    spec = ENDPOINTS.get("market_clist") or {}
    tpl = spec.get("url")
    if not tpl:
        return pd.DataFrame()

    frames: List[pd.DataFrame] = []
    seen_codes: set[str] = set()

    for pn in range(1, max_pages + 1):
        base_url = _fill_url(tpl, pn=pn, pz=page_size)
        page_df: pd.DataFrame | None = None
        for host in [None] + _em_hosts():
            url = base_url if host is None else (
                base_url.replace("https://push2.eastmoney.com", host)
                        .replace("http://push2.eastmoney.com", host)
                        .replace("https://82.push2.eastmoney.com", host)
                        .replace("http://82.push2.eastmoney.com", host)
            )
            try:
                r = requests.get(url, headers=HEADERS, timeout=6, proxies=get_proxies())
                r.raise_for_status()
                obj = r.json()
                page_df = _parse_clist_json(obj)
                total = (((obj or {}).get("data") or {}).get("total"))
                if page_df is not None:
                    break
            except Exception:
                page_df = None
                continue
        if page_df is None or page_df.empty:
            break  # no data -> stop
        # 去重
        page_df = page_df[~page_df["代码"].isin(seen_codes)]
        if page_df.empty:
            break
        frames.append(page_df)
        seen_codes.update(page_df["代码"].tolist())
        # 如果这一页不到 page_size，认为到末尾
        if len(page_df) < page_size:
            break
        # 如果已经取满 total，停止
        if total and len(seen_codes) >= int(total):
            break
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


# ---- Snapshot caching ----
_SPOT_CACHE_DF: pd.DataFrame | None = None
_SPOT_CACHE_TS: float | None = None

def get_spot_cached(ttl_sec: float = 60.0, force_refresh: bool = False, retries: int = 2, sleep_secs: float = 0.8, clear_proxy_first: bool = False) -> pd.DataFrame:
    """Fetch market snapshot with simple in-process TTL cache.
    - When force_refresh=False and cache age < ttl_sec, return cached snapshot.
    - Otherwise fetch fresh snapshot and update cache.
    """
    global _SPOT_CACHE_DF, _SPOT_CACHE_TS
    now = time.time()
    # fast path: valid cache
    if not force_refresh and _SPOT_CACHE_DF is not None and _SPOT_CACHE_TS is not None:
        if (now - _SPOT_CACHE_TS) < max(0.0, float(ttl_sec)):
            return _SPOT_CACHE_DF.copy()
    # fetch fresh
    df = fetch_spot_safe(retries=retries, sleep_secs=sleep_secs, clear_proxy_first=clear_proxy_first)
    if isinstance(df, pd.DataFrame) and not df.empty:
        _SPOT_CACHE_DF = df.copy()
        _SPOT_CACHE_TS = time.time()
    return df

def fetch_spot_safe(retries: int = 2, sleep_secs: float = 0.8, clear_proxy_first: bool = True) -> pd.DataFrame:
    """Fetch A-share snapshot; prefer EM clist; return empty DataFrame on failure."""
    global _LAST_ERROR, _LAST_OK_ROWS
    _LAST_ERROR = None
    _LAST_OK_ROWS = None

    if clear_proxy_first:
        clear_proxies()

    last_err: Optional[Exception] = None
    # Try clist first (no need to retry too many times)
    try:
        df_clist = spot_from_clist()
        if isinstance(df_clist, pd.DataFrame) and not df_clist.empty:
            _LAST_OK_ROWS = int(df_clist.shape[0])
            return df_clist
    except Exception as e:
        last_err = e

    # Retry small sleep and one more try
    time.sleep(sleep_secs)
    try:
        df_clist = spot_from_clist()
        if isinstance(df_clist, pd.DataFrame) and not df_clist.empty:
            _LAST_OK_ROWS = int(df_clist.shape[0])
            return df_clist
    except Exception as e:
        last_err = e

    # Fallback 1: AkShare 全市场快照
    if ak is not None:
        try:
            df_ak = ak.stock_zh_a_spot()
            if isinstance(df_ak, pd.DataFrame) and not df_ak.empty:
                # 统一列名
                col_map = {
                    "代码": "代码",
                    "名称": "名称",
                    "最新价": "最新价",
                    "涨跌幅": "涨跌幅",
                    "换手率": "换手率",
                    "成交额": "成交额",
                }
                out = pd.DataFrame()
                for src, dst in col_map.items():
                    if src in df_ak.columns:
                        out[dst] = pd.to_numeric(df_ak[src], errors="coerce") if dst in ["最新价","涨跌幅","换手率","成交额"] else df_ak[src]
                # 确保基本列
                if "代码" in df_ak.columns:
                    out["代码"] = df_ak["代码"].astype(str).str.zfill(6)
                else:
                    # 尝试英文列
                    code_col = next((c for c in df_ak.columns if c.lower() in ("code","证券代码")), None)
                    if code_col:
                        out["代码"] = df_ak[code_col].astype(str).str.zfill(6)
                if "名称" not in out.columns:
                    name_col = next((c for c in df_ak.columns if c in ("名称","股票简称","name")), None)
                    if name_col:
                        out["名称"] = df_ak[name_col]
                # 填充缺失列
                for c in ["最新价","涨跌幅","换手率","成交额"]:
                    if c not in out.columns:
                        out[c] = pd.NA
                if not out.empty and "代码" in out.columns:
                    out["主力净流入"] = pd.NA
                    _LAST_OK_ROWS = int(out.shape[0])
                    return out
        except Exception as e:
            last_err = e

    # Fallback: empty df with minimal columns
    _LAST_ERROR = str(last_err) if last_err else "empty snapshot"
    return pd.DataFrame(columns=["代码", "名称", "最新价", "涨跌幅", "换手率", "成交额", "主力净流入"])


def fetch_spot_with_meta(retries: int = 2, sleep_secs: float = 0.8, clear_proxy_first: bool = False) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Fetch snapshot and return (df, meta) with diagnostics (ok, error, env, rows)."""
    env_before = _snapshot_env()
    df = fetch_spot_safe(retries=retries, sleep_secs=sleep_secs, clear_proxy_first=clear_proxy_first)
    ok = df is not None and not df.empty
    meta = {
        "ok": bool(ok),
        "rows": int(df.shape[0]) if isinstance(df, pd.DataFrame) else 0,
        "last_error": _LAST_ERROR,
        "env": env_before,
        "env_after": _snapshot_env(),
    }
    return df, meta


def spot_cache_info() -> Dict[str, Any]:
    now = time.time()
    ts = _SPOT_CACHE_TS or None
    age = (now - ts) if ts else None
    rows = int(_SPOT_CACHE_DF.shape[0]) if isinstance(_SPOT_CACHE_DF, pd.DataFrame) else None
    return {"ts": ts, "age": age, "rows": rows}


def net_diagnostics() -> Dict[str, Any]:
    """Expose last fetch status and current env for UI debug panel."""
    cache = spot_cache_info()
    return {
        "last_error": _LAST_ERROR,
        "last_ok_rows": _LAST_OK_ROWS,
        "cache_ts": cache.get("ts"),
        "cache_age": cache.get("age"),
        "cache_rows": cache.get("rows"),
        "env": _snapshot_env(),
    }
