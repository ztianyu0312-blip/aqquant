from __future__ import annotations

import time
from typing import Dict, Any, Optional

import pandas as pd
from fastapi import FastAPI, Query
from pydantic import BaseModel

from aqquant.etl.collector import sync_cninfo_announcements
from aqquant.utils.db import get_store

app = FastAPI(title="AQQuant Minimal Sync API", version="0.1.0")


class AnnSyncReq(BaseModel):
    pageNum: int = 1
    pageSize: int = 100
    column: str = "szse"  # NOTE: sync_cninfo_announcements currently fetches szse; multi-plate can be added later


@app.get("/health")
def health() -> Dict[str, Any]:
    store = get_store()
    return {
        "time": int(time.time()),
        "mysql_ok": bool(store.ok()),
        "mysql_error": getattr(store, "last_error", None),
    }


@app.post("/sync/announcements")
def sync_announcements(req: AnnSyncReq) -> Dict[str, Any]:
    # Minimal wrapper to existing ETL function (currently fetches szse only)
    n = sync_cninfo_announcements(page_num=req.pageNum, page_size=req.pageSize)
    return {"ok": True, "count": int(n)}


@app.get("/announcements/latest")
def get_announcements_latest(limit: int = Query(50, ge=1, le=500)) -> Dict[str, Any]:
    store = get_store()
    df = store.load_df("announcements_cninfo") if store.ok() else pd.DataFrame()
    if df is None or df.empty:
        return {"items": [], "count": 0}
    # Normalize columns and sort by time desc if available
    cols_map = {
        "title": "title",
        "time": "time",
        "url": "url",
        "pdf": "pdf",
        "code": "code",
        "name": "name",
    }
    for c in list(df.columns):
        if c not in cols_map:
            # keep extra columns if any
            cols_map[c] = c
    try:
        if "time" in df.columns:
            df = df.sort_values("time", ascending=False)
    except Exception:
        pass
    out = df.head(int(limit)).to_dict(orient="records")
    return {"items": out, "count": len(out)}

