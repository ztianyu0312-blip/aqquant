"""Generate '龙头情绪' report from aqquant.market.mood.

Goal: produce output that is *more valuable than generic summaries* by:
- grounding on structured metrics (ladder, warzone, funds, open times)
- providing actionable structure: "明日观察点" / "关键承接" / "风险触发条件"
- being deterministic + verifiable (tables & numeric references)

Teaching notes / key knowledge points:
A) Prompt engineering for finance:
   - Force model to reference provided facts (no fabrication)
   - Provide fixed outline and evaluation rules
B) Data-to-prompt compression:
   - Convert large DataFrames into compact JSON facts to reduce token usage and hallucination
C) Safe-by-default integration:
   - enable_llm flag, timeout, and fallback template

Public API:
- build_mood_brief(date_str=None, topn_per_tier=3) -> dict
- render_template_report(brief) -> str
- generate_mood_report(date_str=None, enable_llm=False) -> dict {brief, markdown, meta}
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from aqquant.market.mood import analyze_limitup_mood, get_warzone_candidates, summarize_warzone_by_theme


def _today_str(date_str: Optional[str]) -> str:
    return date_str or datetime.now().strftime("%Y%m%d")


def _safe_df_to_records(df: pd.DataFrame, cols: List[str], limit: int) -> List[Dict[str, Any]]:
    if df is None or df.empty:
        return []
    use = [c for c in cols if c in df.columns]
    if not use:
        return []
    out = df[use].head(limit).copy()
    return out.to_dict(orient="records")


def _pick_tier_reps(limitup_pool: pd.DataFrame, lb_min: int, lb_max: int, topn: int) -> List[Dict[str, Any]]:
    if limitup_pool is None or limitup_pool.empty:
        return []

    df = limitup_pool.copy()
    # ensure numeric
    for c in ["连板数", "打开次数", "主力净流入", "换手率", "成交额", "流通市值", "涨跌幅"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    if "连板数" not in df.columns:
        return []

    tier = df[(df["连板数"] >= lb_min) & (df["连板数"] <= lb_max)].copy()
    if tier.empty:
        return []

    # Ranking heuristic (grounded):
    # - prefer higher net inflow
    # - fewer open times (stronger seal)
    # - moderate turnover (not too low)
    inflow = tier.get("主力净流入", 0).fillna(0)
    opens = tier.get("打开次数", 0).fillna(0)
    turn = tier.get("换手率", 0).fillna(0)

    tier["_rank"] = (
        inflow.rank(pct=True, ascending=True) * 0.6
        + (1 - opens.rank(pct=True, ascending=True)) * 0.25
        + turn.rank(pct=True, ascending=True) * 0.15
    )
    tier = tier.sort_values("_rank", ascending=False)

    cols = [
        "代码",
        "名称",
        "连板数",
        "题材",
        "行业",
        "涨跌幅",
        "主力净流入",
        "打开次数",
        "换手率",
        "成交额",
        "流通市值",
        "涨停原因",
    ]
    return _safe_df_to_records(tier, cols, topn)


def build_mood_brief(date_str: Optional[str] = None, topn_per_tier: int = 3) -> Dict[str, Any]:
    """Build compact, verifiable facts for LLM writing."""

    res = analyze_limitup_mood(date_str=date_str)
    limitup_pool = res.get("limitup_pool")
    ladder = res.get("ladder")
    today = res.get("today")

    if isinstance(limitup_pool, pd.DataFrame):
        pool_df = limitup_pool
    else:
        pool_df = pd.DataFrame()

    if isinstance(ladder, pd.DataFrame):
        ladder_df = ladder
    else:
        ladder_df = pd.DataFrame()

    # Warzone: 2~4板
    warzone_df = get_warzone_candidates(date_str=date_str)
    theme_summary_df = summarize_warzone_by_theme(warzone_df)

    # --- Diagnostics computations (to surpass generic summaries) ---
    # Teaching point: turn qualitative notions like "断层/拥挤/主线强度" into numbers.
    # This makes the report verifiable and actionable.
    warzone_top1_share = None
    warzone_top3_share = None
    if isinstance(theme_summary_df, pd.DataFrame) and (not theme_summary_df.empty) and ("家数" in theme_summary_df.columns):
        tmp = theme_summary_df.copy()
        tmp["家数"] = pd.to_numeric(tmp["家数"], errors="coerce").fillna(0)
        total = float(tmp["家数"].sum())
        if total > 0:
            top_counts = tmp.sort_values("家数", ascending=False)["家数"].tolist()
            warzone_top1_share = float(top_counts[0] / total) if len(top_counts) >= 1 else None
            warzone_top3_share = float(sum(top_counts[:3]) / total) if len(top_counts) >= 3 else float(sum(top_counts) / total)

    brief: Dict[str, Any] = {
        "date": _today_str(date_str),
        "mood": today,
        "ladder_top": _safe_df_to_records(ladder_df, ["连板高度", "数量", "代表股票"], limit=8),
        "tiers": {
            "high": {"range": "4+板", "reps": _pick_tier_reps(pool_df, 4, 99, topn_per_tier)},
            "mid3": {"range": "3板", "reps": _pick_tier_reps(pool_df, 3, 3, topn_per_tier)},
            "mid2": {"range": "2板", "reps": _pick_tier_reps(pool_df, 2, 2, topn_per_tier)},
            "low1": {"range": "首板(1板)", "reps": _pick_tier_reps(pool_df, 1, 1, topn_per_tier)},
        },
        "warzone": {
            "count": int(warzone_df.shape[0]) if isinstance(warzone_df, pd.DataFrame) else 0,
            "top": _safe_df_to_records(
                warzone_df,
                ["代码", "名称", "连板数", "题材", "行业", "主力净流入", "打开次数", "换手率", "涨停原因"],
                limit=20,
            ),
            "theme_summary": _safe_df_to_records(theme_summary_df, ["题材", "家数", "最高连板", "代表股票"], limit=20),
        },
        "diagnostics": {
            "ladder_counts": {
                "ge4": int((pool_df.get("连板数") >= 4).sum()) if (not pool_df.empty and "连板数" in pool_df.columns) else 0,
                "b3": int((pool_df.get("连板数") == 3).sum()) if (not pool_df.empty and "连板数" in pool_df.columns) else 0,
                "b2": int((pool_df.get("连板数") == 2).sum()) if (not pool_df.empty and "连板数" in pool_df.columns) else 0,
                "b1": int((pool_df.get("连板数") == 1).sum()) if (not pool_df.empty and "连板数" in pool_df.columns) else 0,
            },
            "gap_flags": {
                "gap_4_to_3": bool(
                    (int((pool_df.get("连板数") >= 4).sum()) if (not pool_df.empty and "连板数" in pool_df.columns) else 0) > 0
                    and (int((pool_df.get("连板数") == 3).sum()) if (not pool_df.empty and "连板数" in pool_df.columns) else 0) == 0
                ),
                "gap_3_to_2": bool(
                    (int((pool_df.get("连板数") == 3).sum()) if (not pool_df.empty and "连板数" in pool_df.columns) else 0) > 0
                    and (int((pool_df.get("连板数") == 2).sum()) if (not pool_df.empty and "连板数" in pool_df.columns) else 0) == 0
                ),
            },
            "concentration": {
                "warzone_top1_share": warzone_top1_share,
                "warzone_top3_share": warzone_top3_share,
            },
        },
        "meta": res.get("meta", {}),
    }

    return brief


def render_template_report(brief: Dict[str, Any]) -> str:
    """Fallback deterministic report (no LLM)."""

    date = brief.get("date", "")
    mood = brief.get("mood", {}) or {}

    lines = []
    lines.append(f"# 龙头情绪复盘（{date}）")
    lines.append("")
    lines.append("## 一、情绪总览（量化指标）")
    lines.append(
        f"- 涨停家数: {mood.get('total_count', 0)} | 连板家数(≥2): {mood.get('continuous_board', 0)} | 空间板(≥5): {mood.get('space_board', 0)}"
    )
    lines.append(
        f"- 炸板率: {mood.get('blast_rate', 0):.2%} | 晋级率: {mood.get('upgrade_rate', 0):.2%} | 情绪评分: {mood.get('mood_score', 0)}（{mood.get('mood_level', '')}）"
    )
    lines.append("")

    lines.append("## 二、梯队结构（Top）")
    for r in brief.get("ladder_top", [])[:8]:
        lines.append(f"- {r.get('连板高度')}板：{r.get('数量')} 只 | 代表：{r.get('代表股票')}")
    lines.append("")

    def _sec(title: str, reps: List[Dict[str, Any]]):
        lines.append(f"## {title}")
        if not reps:
            lines.append("- （无）")
            lines.append("")
            return
        for x in reps:
            lines.append(
                f"- {x.get('名称')}({x.get('代码')}) {int(x.get('连板数') or 0)}板 | 题材:{x.get('题材','')} | 资金:{x.get('主力净流入',0)} | 打开:{x.get('打开次数',0)} | 换手:{x.get('换手率',0)}"
            )
        lines.append("")

    _sec("三、高标梯队（4+板）代表", brief.get("tiers", {}).get("high", {}).get("reps", []))
    _sec("四、3板梯队代表", brief.get("tiers", {}).get("mid3", {}).get("reps", []))
    _sec("五、2板战区代表", brief.get("tiers", {}).get("mid2", {}).get("reps", []))

    lines.append("## 六、战区题材汇总（2~4板）")
    for r in brief.get("warzone", {}).get("theme_summary", [])[:12]:
        lines.append(f"- {r.get('题材')}: {r.get('家数')} 只 | 最高{r.get('最高连板')}板 | 代表:{r.get('代表股票')}")

    lines.append("")
    lines.append("## 七、明日观察点（模板）")
    lines.append("- 观察高标是否继续向上拓展空间，若高标分歧加剧（打开次数上升/资金转弱），中位2板可能承接变差。")
    lines.append("- 观察2板战区的题材集中度：若题材快速轮动且无主线，次日情绪偏震荡。")

    return "\n".join(lines)


def _build_prompt(brief: Dict[str, Any]) -> List[Dict[str, str]]:
    """Prompt that enforces grounding + actionable insights beyond generic summaries."""

    # Teaching: why we embed JSON
    # - It anchors the model with verifiable facts.
    # - It reduces hallucination.
    facts = json.dumps(brief, ensure_ascii=False)

    system = (
        "你是一名A股短线复盘研究员，擅长用【连板梯队/资金/分歧一致/题材联动/风险触发条件】写复盘。"
        "你必须严格基于给定JSON事实写作，禁止编造不存在的数据、股票、题材。"
        "如果某字段缺失，请明确写“数据缺失，暂不判断”。"
        "输出Markdown，结构固定，且要比泛泛总结更有决策价值：\n"
        "- 每个梯队要给‘结论一句话’ + ‘明日观察点’ + ‘风险触发条件’\n"
        "- 个股点评必须引用：连板数/主力净流入/打开次数/题材(如有)\n"
        "- 给出1-2条可执行的‘明日盘中验证清单’（必须包含数值阈值，来自diagnostics/mood，例如：2板家数≥X、炸板率≤Y等）"
    )

    user = (
        "请根据以下JSON事实生成《龙头情绪复盘》：\n\n"
        "要求文章包含：\n"
        "1) 情绪总览（引用数值：涨停家数、连板家数、空间板、炸板率、晋级率、情绪评分/等级）\n"
        "2) 梯队结构（高标4+、3板、2板战区、首板扩散）\n"
        "3) 高标与战区：逐只点评（每个梯队至少3只，若不足则全部）\n"
        "4) 题材联动：基于warzone.theme_summary判断主线/分支\n"
        "5) 明日观察点 & 风险触发条件 & 盘中验证清单（量化阈值）\n"
        "6) 结构诊断：引用diagnostics.gap_flags(断层)与diagnostics.concentration(主线集中度)\n\n"
        "JSON如下：\n"
        f"```json\n{facts}\n```"
    )

    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def generate_mood_report(
    date_str: Optional[str] = None,
    *,
    enable_llm: bool = False,
    model: Optional[str] = None,
    timeout_sec: float = 20.0,
) -> Dict[str, Any]:
    """Generate report markdown with optional LLM enhancement."""

    t0 = time.time()
    brief = build_mood_brief(date_str=date_str)
    fallback_md = render_template_report(brief)

    meta = {
        "date": brief.get("date"),
        "enable_llm": bool(enable_llm),
        "model": model,
        "elapsed": None,
        "errors": [],
    }

    if not enable_llm:
        meta["elapsed"] = time.time() - t0
        return {"brief": brief, "markdown": fallback_md, "meta": meta}

    try:
        from aqquant.llm.qwen_client import qwen_chat

        messages = _build_prompt(brief)
        md = qwen_chat(messages, model=model, temperature=0.2, max_tokens=1800, timeout_sec=timeout_sec)
        md = (md or "").strip()
        if not md:
            raise RuntimeError("empty model output")

        meta["elapsed"] = time.time() - t0
        return {"brief": brief, "markdown": md, "meta": meta}
    except Exception as e:
        meta["errors"].append(str(e))
        meta["elapsed"] = time.time() - t0
        # graceful degradation
        return {"brief": brief, "markdown": fallback_md, "meta": meta}

