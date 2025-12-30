from __future__ import annotations
import os
import time
import json
from typing import Dict, Any

import pandas as pd
import requests

from aqquant.config.endpoints import ENDPOINTS
from aqquant.utils.net import (
    clear_proxies,
    spot_from_clist,
    get_spot_cached,
    em_list_industry_boards,
    em_board_cons,
    net_diagnostics,
)
from aqquant.topics.auto import detect_top_themes_top3

HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"}


def _fill_url(tpl: str, **kwargs) -> str:
    data = {"ts": str(int(time.time() * 1000))}
    data.update(kwargs)
    return tpl.format(**data)


def test_env() -> Dict[str, Any]:
    """Print and return environment snapshot for proxies."""
    env = {k: os.environ.get(k) for k in [
        "HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY",
        "http_proxy","https_proxy","all_proxy","no_proxy"
    ]}
    print("ENV:", env)
    return env


def test_market_clist() -> pd.DataFrame:
    print("\n[TEST] market snapshot via push2 clist/get")
    clear_proxies()
    df = spot_from_clist(max_pages=3, page_size=200)
    print(" rows:", 0 if df is None else df.shape)
    print(" head:")
    print((df.head(3) if isinstance(df, pd.DataFrame) else pd.DataFrame()).to_string(index=False))
    return df


def test_industry_list_and_cons() -> Dict[str, Any]:
    print("\n[TEST] industry boards list and one board constituents via push2")
    clear_proxies()
    boards = em_list_industry_boards()
    out: Dict[str, Any] = {"boards_rows": 0, "cons_rows": 0, "bk": None}
    if boards is not None and not boards.empty:
        out["boards_rows"] = int(boards.shape[0])
        print(" boards rows:", boards.shape)
        print(" boards head:")
        print(boards.head(5).to_string(index=False))
        # pick first board
        bk = str(boards.iloc[0]["BK代码"]).strip()
        out["bk"] = bk
        cons = em_board_cons(bk)
        out["cons_rows"] = 0 if cons is None else int(cons.shape[0])
        print(" cons rows:", 0 if cons is None else cons.shape)
        if cons is not None:
            print(cons.head(5).to_string(index=False))
    else:
        print(" boards empty.")
    return out


def test_shenwan_pipeline_sample() -> Dict[str, Any]:
    """Minimal pipeline sample: get spot + boards + one cons, join to compute metrics."""
    print("\n[TEST] shenwan pipeline sample (join spot + one industry cons)")
    spot = get_spot_cached(ttl_sec=10, force_refresh=True)
    boards = em_list_industry_boards()
    if spot is None or spot.empty:
        print(" spot empty")
        return {"ok": False, "reason": "spot empty"}
    if boards is None or boards.empty:
        print(" boards empty")
        return {"ok": False, "reason": "boards empty"}
    bk = str(boards.iloc[0]["BK代码"]).strip()
    cons = em_board_cons(bk)
    if cons is None or cons.empty:
        print(" cons empty")
        return {"ok": False, "reason": "cons empty"}
    sub = cons.merge(spot, on="代码", how="left")
    print(" join rows:", sub.shape)
    print(sub.head(10).to_string(index=False))
    return {"ok": True, "rows": int(sub.shape[0])}


def main():
    print("AQQUANT EASTMONEY PROBE")
    test_env()
    diag = net_diagnostics()
    print("net_diagnostics:", {k: diag.get(k) for k in ["last_error","last_ok_rows","cache_rows","cache_age"]})
    _ = test_market_clist()
    meta = test_industry_list_and_cons()
    pipe = test_shenwan_pipeline_sample()
    print("\nSUMMARY:")
    print(" market rows:", diag.get("last_ok_rows"))
    print(" boards rows:", meta.get("boards_rows"), " first bk:", meta.get("bk"))
    print(" cons rows:", meta.get("cons_rows"))
    print(" pipeline ok:", pipe.get("ok"), pipe)


if __name__ == "__main__":
    main()

