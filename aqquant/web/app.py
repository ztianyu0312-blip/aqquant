"""
FastAPI 应用 - 申万行业分析页面

⚠️ 注意：此文件曾被误覆盖。现已恢复为可启动版本，并保留核心页面 + /replay-report 日报。

本文件负责渲染以下页面（部分依赖数据源/DB是否可用）：
- /                 首页（申万Top10）
- /top300           市场Top300
- /mood             连板情绪高度
- /potentials       异常行为预警（列表）
- /potentials?group=1 异常行为预警（行业分组）

以及若干 /api/* 辅助接口。
"""

from __future__ import annotations

import os
import math
from datetime import datetime

import pandas as pd
import numpy as np

from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from jinja2 import Environment, FileSystemLoader

from aqquant.config.settings import cfg

# ====== config ======
CACHE_TTL = int(cfg("web", "cache_ttl", default=int(os.environ.get("WEB_CACHE_TTL", "60"))))

# ====== imports: analysis modules ======
from aqquant.industry.shenwan import analyze_shenwan_top10, get_hot_themes_top3
from aqquant.market.heat300 import analyze_market_top300
from aqquant.market.mood import analyze_limitup_mood, get_candidates
from aqquant.market.dragon_finder_v3 import find_potential_dragons_v3
from aqquant.utils.db import get_store

# optional
try:
    from aqquant.utils.repo import MarketRepo
except Exception:
    MarketRepo = None  # type: ignore


def prefer_db() -> bool:
    return os.environ.get("WEB_PREFER_DB", "0") == "1"


# ====== FastAPI app ======
app = FastAPI(title="申万行业分析", description="实时行业数据分析与可视化", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====== Jinja2 ======
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")
SAMPLE_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "data", "samples"))

os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

jinja_env = Environment(
    loader=FileSystemLoader(TEMPLATES_DIR),
    autoescape=True,
    auto_reload=True,
)

if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _load_db_df(table: str, limit: int | None = None) -> pd.DataFrame:
    try:
        store = get_store()
        if store.ok() and store.has_table(table):
            return store.load_df(table, limit=limit)
    except Exception:
        pass
    return pd.DataFrame()


def _load_sample_df(name: str) -> pd.DataFrame:
    try:
        path = os.path.join(SAMPLE_DIR, f"{name}.sample.csv")
        if os.path.exists(path):
            return pd.read_csv(path)
    except Exception:
        pass
    return pd.DataFrame()


def df_to_dict_list(df: pd.DataFrame) -> list:
    """把 DataFrame 转成 list[dict]，避免在 Jinja 里调用 DataFrame 方法导致崩溃。"""
    if df is None or isinstance(df, (list, tuple)) or (hasattr(df, "empty") and df.empty):
        return []
    out: list[dict] = []
    try:
        for _, row in df.iterrows():
            d: dict = {}
            for col, val in row.items():
                if pd.isna(val):
                    d[col] = None
                elif isinstance(val, (float, int, np.integer, np.floating)):
                    # 常见金额字段统一格式化
                    if col in [
                        "净流入",
                        "主力净流入",
                        "总成交额",
                        "成交额",
                        "平均流通市值",
                        "平均总市值",
                        "流通市值",
                        "总市值",
                    ]:
                        d[col] = f"{val/1e8:.2f}亿" if abs(val) >= 1e8 else f"{val/1e4:.2f}万"
                    # 常见比例字段格式化
                    elif col in [
                        "平均涨跌幅",
                        "涨跌幅",
                        "涨幅",
                        "上涨占比",
                        "涨停率",
                        "换手率",
                        "净流入占比",
                    ]:
                        d[col] = f"{val*100:.2f}%" if val < 1 else f"{val:.2f}%"
                    else:
                        d[col] = float(val)
                else:
                    d[col] = str(val)
            out.append(d)
    except Exception:
        return []
    return out


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    try:
        industries_df: pd.DataFrame | None = None
        leaders_df: pd.DataFrame | None = None
        meta: dict = {}

        if prefer_db():
            db_top10 = _load_db_df("shenwan_top10")
            db_leaders = _load_db_df("shenwan_leaders")
            if not db_top10.empty and not db_leaders.empty:
                industries_df, leaders_df = db_top10, db_leaders
                meta = {"source": "db_prefer"}

        if industries_df is None or industries_df.empty:
            result = analyze_shenwan_top10(force_refresh=False, ttl=CACHE_TTL)
            industries_df = result.get("industries")
            leaders_df = result.get("leaders")
            meta = result.get("meta", {})
        meta = {**(meta or {}), "data_source": (meta.get("source") or "")}

        if industries_df is None or industries_df.empty:
            sample_top10 = _load_sample_df("shenwan_top10")
            sample_leaders = _load_sample_df("shenwan_leaders")
            if not sample_top10.empty:
                industries_df = sample_top10
                leaders_df = sample_leaders
                meta = {**(meta or {}), "source": f"{meta.get('source') or 'none'}+sample"}

        industries = df_to_dict_list(industries_df)
        leaders = df_to_dict_list(leaders_df)

        themes_result = get_hot_themes_top3(force_refresh=False, ttl=CACHE_TTL)
        hot_themes = df_to_dict_list(themes_result.get("top3"))
        hot_meta = themes_result.get("meta", {})
        meta = {
            **(meta or {}),
            "data_source": (meta.get("source") or ""),
            "hot_source": hot_meta.get("source"),
            "hot_cache_hit": hot_meta.get("cache_hit"),
            "hot_errors": hot_meta.get("errors", []),
        }

        template = jinja_env.get_template("index.html")
        return template.render(
            industries=industries,
            leaders=leaders,
            hot_themes=hot_themes,
            meta=meta,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
    except Exception as e:
        return f"<h1>错误</h1><p>{str(e)}</p>"


@app.get("/top300", response_class=HTMLResponse)
async def top300(request: Request):
    try:
        page = max(1, int(request.query_params.get("page", 1)))
        page_size = max(10, min(200, int(request.query_params.get("page_size", 50))))

        top300_df = None
        ind_df = None
        meta = {}

        if prefer_db() and MarketRepo is not None:
            try:
                cached = MarketRepo.load_top300(limit=300)
                if isinstance(cached, dict):
                    top300_df = cached.get("top300")
                    ind_df = cached.get("industry_summary")
                    if top300_df is not None and not top300_df.empty:
                        meta = {
                            "source": "db_prefer",
                            "top300_count": len(top300_df),
                            "industry_count": (0 if ind_df is None else len(ind_df)),
                        }
            except Exception:
                pass

        if top300_df is None or (hasattr(top300_df, "empty") and top300_df.empty):
            res = analyze_market_top300(force_refresh=False, ttl=CACHE_TTL)
            top300_df = res.get("top300")
            ind_df = res.get("industry_summary")
            meta = res.get("meta", {})

        total = int(top300_df.shape[0]) if isinstance(top300_df, pd.DataFrame) else 0
        pages = max(1, math.ceil(total / max(1, page_size)))
        page = min(page, pages)
        if isinstance(top300_df, pd.DataFrame):
            start = (page - 1) * page_size
            end = start + page_size
            top300_page = top300_df.iloc[start:end].reset_index(drop=True)
        else:
            top300_page = pd.DataFrame()

        template = jinja_env.get_template("top300.html")
        return template.render(
            top300=df_to_dict_list(top300_page),
            industry_summary=df_to_dict_list(ind_df),
            meta=meta,
            paging={"page": page, "pages": pages, "total": total, "page_size": page_size},
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
    except Exception as e:
        return f"<h1>错误</h1><p>{str(e)}</p>"


@app.get("/mood", response_class=HTMLResponse)
async def mood_page(request: Request):
    """连板情绪高度页面。"""
    try:
        date_str = request.query_params.get("date")

        res = analyze_limitup_mood(date_str=date_str, force_refresh=False, ttl=CACHE_TTL)
        today = res.get("today", {}) or {}
        meta = res.get("meta", {}) or {}

        # 候选股（用于页面后半部分的候选池）
        cand_res = get_candidates(date_str=date_str, force_refresh=False, ttl=CACHE_TTL)
        candidates = cand_res.get("candidates", []) or cand_res.get("items", []) or []
        cand_meta = cand_res.get("meta", {}) or {}

        template = jinja_env.get_template("mood.html")
        return template.render(
            today=today,
            meta=meta,
            candidates=candidates,
            cand_meta=cand_meta,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
    except Exception as e:
        return f"<h1>错误</h1><p>{str(e)}</p>"


@app.get("/potentials", response_class=HTMLResponse)
async def potentials_page(request: Request):
    """异常行为预警（A模式）"""
    try:
        group = int(request.query_params.get("group", "0"))

        # 产出 potentials 列表（dict list）
        res = find_potential_dragons_v3(force_refresh=False, ttl=CACHE_TTL)
        potentials = res.get("potentials") or res.get("items") or []
        meta = res.get("meta", {}) or {}

        if group == 1:
            groups = res.get("groups")
            if groups is None:
                # 兼容：若后端没分组，前端也能显示
                groups = [{"industry": "全部", "count": len(potentials), "stocks": potentials}]
            template = jinja_env.get_template("potentials_grouped.html")
            return template.render(
                groups=groups,
                meta=meta,
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            )

        template = jinja_env.get_template("potentials.html")
        return template.render(
            potentials=potentials,
            meta=meta,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
    except Exception as e:
        return f"<h1>错误</h1><p>{str(e)}</p>"


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
