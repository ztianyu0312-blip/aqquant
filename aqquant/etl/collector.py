"""
AQQuant ETL Collector
- One-click data collection to MySQL for market & shenwan modules
- Supports one-shot and loop modes

Usage:
  # one-shot
  python -m aqquant.etl.collector --once

  # loop every 300 seconds
  python -m aqquant.etl.collector --interval 300
"""
from __future__ import annotations

import time
import argparse
from typing import Optional, Dict, Any
import json
from urllib import request

from aqquant.market.heat300 import analyze_market_top300
from aqquant.industry.shenwan import analyze_shenwan_top10
from aqquant.utils.db import get_store


def _http_post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str] | None = None, timeout: float = 8.0):
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=data, method="POST")
    if headers:
        for k, v in headers.items():
            req.add_header(k, v)
    if not headers or "Content-Type" not in headers:
        req.add_header("Content-Type", "application/json")
    with request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        try:
            return json.loads(raw.decode("utf-8", errors="ignore"))
        except Exception:
            return {}


def sync_cninfo_announcements(page_num: int = 1, page_size: int = 100) -> int:
    """Sync latest announcements from CNInfo (official, no key required).
    Saves into table: announcements_cninfo
    Columns: title, time, url, pdf, code, name
    Returns affected row count.
    """
    url = "https://www.cninfo.com.cn/new/hisAnnouncement/query"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Content-Type": "application/json",
        "Referer": "https://www.cninfo.com.cn/",
    }
    payload = {
        "pageNum": int(page_num),
        "pageSize": int(page_size),
        "tabName": "fulltext",
        "column": "szse",  # or "sse"; can loop two plates if needed
        "plate": "",
        "stock": "",
        "searchkey": "",
        "secid": "",
        "category": "",
        "trade": "",
    }
    try:
        obj = _http_post_json(url, payload, headers=headers, timeout=8.0)
    except Exception as e:
        print(f"[CNINFO] request error: {e}")
        return 0
    ann = (obj or {}).get("announcements") or []
    if not ann:
        print("[CNINFO] empty announcements")
        return 0
    rows = []
    for it in ann:
        rows.append({
            "title": it.get("announcementTitle"),
            "time": it.get("announcementTime"),
            "url": f"https://www.cninfo.com.cn/new/disclosure/detail?stockCode={it.get('secCode')}&announcementId={it.get('announcementId')}",
            "pdf": "https://static.cninfo.com.cn/" + str(it.get("adjunctUrl", "")),
            "code": it.get("secCode"),
            "name": it.get("secName"),
        })
    try:
        import pandas as pd
        df = pd.DataFrame(rows)
        store = get_store()
        if store.ok() and not df.empty:
            store.save_df("announcements_cninfo", df, mode="replace")
            return len(df)
        return 0
    except Exception as e:
        print(f"[CNINFO] save error: {e}")
        return 0


def collect_once() -> None:
    # 市场+申万：若外网受限可能失败，单独容错，确保公告可落库
    try:
        result = analyze_market_top300(force_refresh=True, ttl=0)
        meta = result.get('meta', {})
        db_save = meta.get('db_save')
        db_error = meta.get('db_save_error')
        if db_save:
            print(f"[ETL] market_top300 saved: {meta.get('top300_count', 0)} stocks, {meta.get('industry_count', 0)} industries")
        else:
            print(f"[ETL] market_top300 failed to save: {db_error or 'unknown error'}")
    except Exception as e:
        print(f"[ETL] analyze_market_top300 error: {e}")
    
    try:
        result = analyze_shenwan_top10(method="inflow", force_refresh=True, ttl=0)
        meta = result.get('meta', {})
        db_save = meta.get('db_save', {})
        db_error = meta.get('db_save_error')
        if db_save.get('top10'):
            print(f"[ETL] shenwan_top10 saved: {meta.get('industry_count', 0)} industries, {meta.get('cons_count', 0)} stocks")
        else:
            print(f"[ETL] shenwan_top10 failed to save: {db_error or 'unknown error'}")
    except Exception as e:
        print(f"[ETL] analyze_shenwan_top10 error: {e}")
    
    # 官方公告：已验证可用
    try:
        n = sync_cninfo_announcements(page_num=1, page_size=100)
        print(f"[ETL] cninfo announcements synced: {n}")
    except Exception as e:
        print(f"[ETL] cninfo error: {e}")


def loop_collect(interval: int = 300) -> None:
    assert interval >= 30, "interval too small; recommend >=30s"
    while True:
        start = time.time()
        try:
            collect_once()
            print(f"[ETL] collect_once done in {time.time()-start:.1f}s")
        except Exception as e:
            print(f"[ETL] error: {e}")
        time.sleep(interval)


def cli(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="aqquant-etl")
    g = p.add_mutually_exclusive_group(required=False)
    g.add_argument("--once", action="store_true", help="Run once and exit")
    p.add_argument("--interval", type=int, default=0, help="Loop interval seconds; 0=disabled")
    args = p.parse_args(argv)

    if args.once:
        collect_once()
        return 0
    if args.interval and args.interval > 0:
        loop_collect(args.interval)
        return 0
    # default: run once
    collect_once()
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
