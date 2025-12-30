"""
FastAPI 服务 - 题材主线挖掘 MVP

启动方式：
  uvicorn aqquant.industry.api:app --host 0.0.0.0 --port 8000 --reload

依赖：
  pip install fastapi uvicorn akshare tushare pandas numpy

可选：设置环境变量 TUSHARE_TOKEN 以启用 Tushare 接口
"""

from fastapi import FastAPI, Query
from typing import Optional, Dict, Any

from .theme_mining import ThemeMiningEngine

app = FastAPI(title="AQQuant Industry API", version="0.1.0")

# 单例引擎
_engine = ThemeMiningEngine()


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "engine": "ThemeMiningEngine",
        "version": "0.1.0"
    }


@app.get("/themes")
def get_themes(
    top_n: int = Query(10, ge=1, le=30),
    min_strength: float = Query(5.0, ge=0, le=10),
    force_refresh: bool = Query(False)
) -> Dict[str, Any]:
    return _engine.get_top_themes(top_n=top_n, min_strength=min_strength, force_refresh=force_refresh)


@app.get("/theme/{name}")
def get_theme_detail(name: str) -> Dict[str, Any]:
    return _engine.get_theme_detail(name)


@app.get("/leader/{code}")
def get_leader_signal(code: str) -> Dict[str, Any]:
    return _engine.get_leader_signal(code)


@app.get("/leaders")
def get_today_leaders(
    top_n: int = Query(20, ge=1, le=100),
    min_strength: float = Query(6.0, ge=0, le=10),
    force_refresh: bool = Query(False)
) -> Dict[str, Any]:
    # 聚合各主线中的龙头并排序
    data = _engine.get_top_themes(top_n=10, min_strength=5.0, force_refresh=force_refresh)
    leaders = []
    for theme in data.get("themes", []):
        for l in theme.get("leaders", []) or []:
            item = dict(l)
            item["theme"] = theme.get("name")
            leaders.append(item)
    leaders = sorted(leaders, key=lambda x: x.get("strength", 0), reverse=True)[:top_n]
    return {
        "leaders": leaders,
        "meta": data.get("meta", {})
    }
