"""
AQQuant FastAPI server

Endpoints:
- GET /health
- GET /market/top300
- GET /industry/shenwan_top10?method=inflow|heat
- POST /holdings (JSON body with positions)

CLI:
  aqquant-api --port 8080 --host 0.0.0.0
"""
from __future__ import annotations

import os
from typing import List, Optional, Any, Dict

from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from aqquant import __version__
from aqquant.market.heat300 import analyze_market_top300
from aqquant.industry.shenwan import analyze_shenwan_top10
from aqquant.portfolio import analyze_holdings
from aqquant.tags.indexer import search_by_tags, tags_of_stock, top_tags, build_tag_index, save_today_snapshots, top_tag_combos
import pandas as pd


class Position(BaseModel):
    代码: str = Field(..., description="股票代码，6位")
    数量: float = Field(..., ge=0)
    成本价: float = Field(..., ge=0)


class HoldingsRequest(BaseModel):
    positions: List[Position]


def df_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    if df is None or df.empty:
        return []
    # ensure native Python types
    return [
        {k: (v.item() if hasattr(v, "item") else v) for k, v in row.items()}
        for row in df.to_dict(orient="records")
    ]


app = FastAPI(title="AQQuant API", version=__version__, docs_url="/docs")


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/market/top300")
async def market_top300() -> dict:
    res = analyze_market_top300()
    top300 = df_to_records(res["top300"]) if isinstance(res.get("top300"), pd.DataFrame) else res.get("top300", [])
    ind = df_to_records(res["industry_summary"]) if isinstance(res.get("industry_summary"), pd.DataFrame) else res.get("industry_summary", [])
    return {"top300": top300, "industry_summary": ind}


@app.get("/industry/shenwan_top10")
async def shenwan_top10(method: str = "inflow") -> dict:
    res = analyze_shenwan_top10(method=method)
    industries = df_to_records(res["industries"]) if isinstance(res.get("industries"), pd.DataFrame) else []
    leaders = df_to_records(res["leaders"]) if isinstance(res.get("leaders"), pd.DataFrame) else []
    details: list[dict] = []
    for d in res.get("details", []):
        details.append({
            "行业": d.get("行业"),
            "明细": df_to_records(d.get("明细")) if isinstance(d.get("明细"), pd.DataFrame) else [],
            "leader_inflow": df_to_records(d.get("leader_inflow")) if isinstance(d.get("leader_inflow"), pd.DataFrame) else [],
            "leader_pct": df_to_records(d.get("leader_pct")) if isinstance(d.get("leader_pct"), pd.DataFrame) else [],
        })
    return {"industries": industries, "leaders": leaders, "details": details}


@app.post("/holdings")
async def holdings(body: HoldingsRequest = Body(...)) -> dict:
    df = pd.DataFrame([{"代码": p.代码, "数量": p.数量, "成本价": p.成本价} for p in body.positions])
    res = analyze_holdings(df)
    positions = df_to_records(res["positions"]) if isinstance(res.get("positions"), pd.DataFrame) else []
    summary = res.get("summary", {})
    # ensure basic types in summary
    summary = {k: (v.item() if hasattr(v, "item") else (float(v) if isinstance(v, (int, float)) else v)) for k, v in summary.items()}
    return {"positions": positions, "summary": summary}


@app.post("/tags/rebuild")
async def tags_rebuild(force_refresh: bool = False) -> dict:
    """重建当日标签索引快照（stock_tags_today / tag_summary_today）。
    参数: force_refresh=true 强制抓取最新快照
    返回: { meta: {...}, save: { ok_stock_tags, ok_tag_summary, last_error } }
    """
    try:
        res = build_tag_index(force_refresh=force_refresh)
        save = save_today_snapshots(res)
        return {"meta": res.get("meta", {}), "save": save}
    except Exception as e:
        return {"error": str(e)}


@app.get("/tags/search")
async def tags_search(query: str, op: str = "AND", limit: int = 200) -> dict:
    """按标签组合搜索个股。例如：?query=海峡+航天&op=AND"""
    try:
        return search_by_tags(query=query, op=op, limit=limit)
    except Exception as e:
        return {"stocks": [], "meta": {"error": str(e)}}


@app.get("/tags/of/{code}")
async def tags_of(code: str) -> dict:
    """查询某只个股的标签列表与在各标签内的强度"""
    try:
        return tags_of_stock(code)
    except Exception as e:
        return {"tags": [], "meta": {"error": str(e)}}


@app.get("/tags/top")
async def tags_top_api(limit: int = 100) -> dict:
    """获取当日热度最高的标签列表（概念/行业）"""
    try:
        return top_tags(limit=limit)
    except Exception as e:
        return {"tags": [], "meta": {"error": str(e)}}


@app.get("/tags/combos")
async def tags_combos_api(top_stocks: int = 200, min_count: int = 3, limit: int = 50) -> dict:
    """自动发现“今日热门标签组合”（例如 海峡+航天、算力+芯片）。
    - top_stocks: 从哪些热门个股集合里抽取组合（依据净流入/强度/涨幅排序）
    - min_count: 一个组合至少覆盖多少只股票才纳入统计
    - limit: 返回前多少个组合
    """
    try:
        return top_tag_combos(top_stocks=top_stocks, min_count=min_count, limit=limit)
    except Exception as e:
        return {"combos": [], "meta": {"error": str(e)}}


from fastapi import Query

@app.get("/news/links")
async def news_links(tag: str | None = None, code: str | None = None, days: int = 7, page: int = 1, size: int = 50) -> dict:
    """查询新闻证据（来自 news_tag_links）。支持按标签/股票/时间过滤，分页。
    - tag: canonical_tag 或原始 tag（自动兼容 canonical_tag 列）
    - code: 6位代码
    - days: 最近N天
    - page/size: 分页参数
    """
    try:
        from aqquant.utils.db import get_store
        import pandas as pd
        store = get_store()
        if not store.ok():
            return {"code": -1, "message": store.last_error or "db not connected", "data": []}
        if not store.has_table("news_tag_links"):
            return {"code": 0, "message": "empty", "data": [], "total": 0}
        df = store.load_df("news_tag_links")
        if df is None or df.empty:
            return {"code": 0, "message": "empty", "data": [], "total": 0}
        # 过滤
        df["publish_time"] = pd.to_datetime(df["publish_time"], errors="coerce")
        cutoff = pd.Timestamp.utcnow() - pd.Timedelta(days=days)
        df = df[df["publish_time"] >= cutoff]
        if tag:
            tag = str(tag).strip()
            cols = [c for c in ["canonical_tag", "tag"] if c in df.columns]
            if cols:
                df = df[df[cols[0]].astype(str) == tag] if len(cols) == 1 else df[(df["canonical_tag"].astype(str) == tag) | (df["tag"].astype(str) == tag)]
        if code:
            df = df[df["code"].astype(str).str.zfill(6) == str(code).zfill(6)]
        # 排序、分页
        df = df.sort_values(["publish_time"], ascending=False)
        total = int(df.shape[0])
        start = max(0, (page - 1) * size)
        end = start + size
        dfp = df.iloc[start:end]
        # 选择输出列
        keep = [c for c in ["publish_time","source","title","url","canonical_tag","tag","code","name","score","keywords_matched","snippet","hit_positions"] if c in dfp.columns]
        out = [{k: (v.item() if hasattr(v, "item") else v) for k, v in r.items()} for r in dfp[keep].to_dict(orient="records")]
        return {"code": 0, "message": "success", "data": out, "total": total, "page": page, "size": size}
    except Exception as e:
        return {"code": -1, "message": str(e), "data": []}


def cli(argv: Optional[list[str]] = None) -> int:
    import argparse, uvicorn
    parser = argparse.ArgumentParser(prog="aqquant-api", description="Launch AQQuant FastAPI server")
    parser.add_argument("--port", type=int, default=int(os.environ.get("AQQUANT_API_PORT", 8080)))
    parser.add_argument("--host", type=str, default=os.environ.get("AQQUANT_API_HOST", "0.0.0.0"))
    args = parser.parse_args(argv)
    uvicorn.run("aqquant.api.server:app", host=args.host, port=args.port, reload=False, workers=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())


