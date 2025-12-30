#!/usr/bin/env python3
"""
新闻抽取与证据入库 PoC
- 输入：日报 JSON 文件路径（如：/Users/xxx/report_2025-..json）
- 输出：news_tag_links（含证据） 表 的插入，以及控制台汇总

注意：这是可行性验证，不改动现有标签热度计算，仅验证：
1) 能从新闻结构中取到 题材/标签 + 股票
2) 能为每条 (news, tag, code) 生成证据与评分并写入 MySQL
3) 打印今天的热门标签 TopN（按新闻条数）供人工检查
"""
from __future__ import annotations

import os, sys, json, hashlib
from datetime import datetime
from typing import Dict, Any, List
import pandas as pd

from aqquant.utils.db import get_store
try:
    from aqquant.utils.net import get_spot_cached
except Exception:
    get_spot_cached = None

# 简易同义词归一（示例，可扩充）
ALIASES = {
    "ai": "人工智能",
    "人工智能": "人工智能",
    "chip": "芯片",
    "半导体": "芯片",
    "cloud": "云计算",
    "biotech": "生物医药",
    "医药": "生物医药",
    "new_energy": "新能源",
}

TRIGGERS = {
    "涨价": 1.2,
    "发射": 1.3,
    "产能": 1.1,
    "中标": 1.3,
    "军演": 1.2,
    "签约": 1.1,
    "订单": 1.1,
    "获批": 1.2,
    "涨停": 1.2,
    "封板": 1.2,
    "并购": 1.15,
}


def canonical_tag(tag: str) -> str:
    t = str(tag or "").strip()
    return ALIASES.get(t, t)


def _md5(s: str) -> str:
    return hashlib.md5(s.encode("utf-8", errors="ignore")).hexdigest()


def _detect_triggers(text: str) -> List[str]:
    if not text:
        return []
    hits = []
    for k in TRIGGERS.keys():
        if k in text:
            hits.append(k)
    return hits


def _score(title: str, has_code: bool, triggers: List[str]) -> float:
    base = 1.0
    if title:
        base += 0.5
    if has_code:
        base += 0.7
    mul = 1.0
    for t in triggers:
        mul *= TRIGGERS.get(t, 1.0)
    return round(base * mul, 4)


def load_report(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def run(path: str) -> int:
    data = load_report(path)
    latest_news = data.get("latest_news") or []
    if not latest_news:
        print("⚠️ 文件中 latest_news 为空，继续尝试 hot_themes 生成标签（无证据记录）")
    # code->name 映射（可选）
    code2name: Dict[str, str] = {}
    try:
        if get_spot_cached is not None:
            spot = get_spot_cached(ttl_sec=30.0, force_refresh=False)
            if spot is not None and not spot.empty:
                tmp = spot[["代码", "名称"]].dropna()
                code2name = {str(r["代码"]).zfill(6): str(r["名称"]) for _, r in tmp.iterrows()}
    except Exception:
        pass

    rows: List[Dict[str, Any]] = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for item in latest_news:
        title = str(item.get("title") or item.get("标题") or "").strip()
        url = item.get("url") or ""
        ptime = item.get("publish_time") or item.get("time") or now_str
        try:
            # 兼容 ISO
            _ = datetime.fromisoformat(str(ptime).replace("Z", ""))
        except Exception:
            ptime = now_str
        themes = item.get("themes") or []
        codes = [str(c).zfill(6) for c in (item.get("stocks") or [])]
        triggers = list(set(_detect_triggers(title)))

        # 没有股票也记录一条（code 为空），便于后续统计 tag news_today/news_7d
        if not codes:
            codes = [""]

        for th in themes:
            tag = str(th)
            can = canonical_tag(tag)
            news_id = _md5((url or title) + str(ptime))
            # 证据：命中关键词、片段，简单用标题演示
            keywords_matched = [tag] + triggers
            snippet = title[:120]
            hit_positions = {"title_hits": [title.find(tag)] if tag and tag in title else []}

            for code in codes:
                name = code2name.get(code, "") if code else ""
                score = _score(title, bool(code), triggers)
                rows.append({
                    "news_id": news_id,
                    "source": str(item.get("source") or "manual"),
                    "url": url,
                    "publish_time": ptime,
                    "title": title,
                    "keywords_matched": json.dumps(keywords_matched, ensure_ascii=False),
                    "snippet": snippet,
                    "hit_positions": json.dumps(hit_positions, ensure_ascii=False),
                    "tag": tag,
                    "canonical_tag": can,
                    "tag_type": "新闻",
                    "code": code,
                    "name": name,
                    "score": score,
                    "created_at": now_str,
                })

    if not rows:
        print("❌ 未生成任何 news_tag_links 行，请检查输入 JSON")
        return 1

    df = pd.DataFrame(rows)

    store = get_store()
    if not store.ok():
        print(f"❌ DB 未连接: {store.last_error}")
        return 2

    ok = store.save_df("news_tag_links", df, mode="append")
    if not ok:
        print(f"❌ 写入 news_tag_links 失败: {store.last_error}")
        return 3

    # 打印今天热门标签 TopN（按新闻条数）
    try:
        dfc = df.copy()
        dfc["d"] = dfc["publish_time"].astype(str).str[:10]
        today = datetime.now().strftime("%Y-%m-%d")
        cur = dfc[dfc["d"] == today]
        g = cur.groupby("canonical_tag").size().sort_values(ascending=False).reset_index(name="news_today")
        print("\n今日新闻标签 Top: ")
        print(g.head(10).to_string(index=False))
    except Exception:
        pass

    print(f"\n✅ 插入 news_tag_links: {len(df)} 行")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python news_poc_ingest.py /path/to/report.json")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

