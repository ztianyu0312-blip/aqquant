"""LLM explain helpers for web UI.

We provide **template-first** explanations, optionally enhanced by LLM.
This design is stable for demos: even if the model times out, users still get
useful, structured output.

Explanations supported:
- stock limit-up / ladder context explanation (used by /mood explain buttons)
- risk explanation (used by /replay-report risk section)

Teaching points:
1) Contract-first prompting: define a fixed schema/outline, let LLM fill it.
2) Grounded generation: feed only verified facts from our analysis modules.
3) Graceful degradation: return rule-based content if LLM fails.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import pandas as pd

from aqquant.market.mood import analyze_limitup_mood


def _find_stock_row(limitup_pool: pd.DataFrame, code: str) -> Dict[str, Any]:
    if limitup_pool is None or limitup_pool.empty:
        return {}
    if "代码" not in limitup_pool.columns:
        return {}
    df = limitup_pool.copy()
    df["代码"] = df["代码"].astype(str).str.zfill(6)
    code = str(code).zfill(6)
    hit = df[df["代码"] == code]
    if hit.empty:
        return {}
    row = hit.iloc[0].to_dict()
    # ensure json-serializable
    out = {}
    for k, v in row.items():
        if hasattr(v, "item"):
            v = v.item()
        out[k] = v
    return out


def _rule_stock_explain(stock: Dict[str, Any], today: Dict[str, Any]) -> str:
    name = stock.get("名称", "")
    lb = stock.get("连板数", stock.get("连板高度", 1))
    opens = stock.get("打开次数", 0)
    inflow = stock.get("主力净流入", None)
    turn = stock.get("换手率", None)
    theme = stock.get("题材", "")
    reason = stock.get("涨停原因", "")

    lines = []
    lines.append(f"【定位】{name} 处于 {lb} 板梯队。")
    if theme:
        lines.append(f"【题材】{theme}。")
    if reason:
        lines.append(f"【原因】{reason}。")

    # Strength / divergence
    lines.append(f"【分歧】打开次数={opens}（越高代表分歧越大）。")
    if inflow is not None:
        lines.append(f"【资金】主力净流入={inflow}。")
    if turn is not None:
        lines.append(f"【承接】换手率={turn}。")

    # Plan
    lines.append("【明日预案】")
    lines.append("- 若竞价/开盘快速回封且打开次数维持低位：偏强一致，关注是否走‘加速’；")
    lines.append("- 若放量反复开板：分歧加剧，优先看承接强弱，避免追高；")
    lines.append("- 若资金显著转弱或高开低走：谨慎，防止情绪退潮带来的兑现。")

    # Market context
    mood_level = today.get("mood_level", "")
    mood_score = today.get("mood_score", 0)
    lines.append(f"【市场背景】情绪评分={mood_score}（{mood_level}）。")

    return "\n".join(lines)


def explain_stock_limitup(
    code: str,
    *,
    enable_llm: bool = False,
    date_str: Optional[str] = None,
) -> Dict[str, Any]:
    """Explain a stock (limit-up pool context) with optional LLM enhancement."""

    res = analyze_limitup_mood(date_str=date_str)
    today = res.get("today", {}) or {}
    pool = res.get("limitup_pool")
    if not isinstance(pool, pd.DataFrame) or pool.empty:
        return {
            "code": 0,
            "data": {
                "code": str(code).zfill(6),
                "name": "",
                "explain": "暂无涨停池数据，无法生成解释。",
                "facts": {},
                "meta": {"ai_used": False, "provider": "rule", "date": date_str},
            },
        }

    stock = _find_stock_row(pool, code)
    if not stock:
        return {
            "code": 0,
            "data": {
                "code": str(code).zfill(6),
                "name": "",
                "explain": "该股票不在当前涨停池/连板池中（或数据源未返回）。",
                "facts": {},
                "meta": {"ai_used": False, "provider": "rule", "date": date_str},
            },
        }

    base_text = _rule_stock_explain(stock, today)

    if not enable_llm:
        return {
            "code": 0,
            "data": {
                "code": stock.get("代码", str(code).zfill(6)),
                "name": stock.get("名称", ""),
                "explain": base_text,
                "facts": {"today": today, "stock": stock},
                "meta": {"ai_used": False, "provider": "rule", "date": res.get("meta", {}).get("date")},
            },
        }

    # LLM enhancement: keep the template, but allow better wording + add risk triggers.
    try:
        from aqquant.llm.qwen_client import qwen_chat

        facts = {"today": today, "stock": stock, "template": base_text}
        prompt = (
            "请基于以下JSON事实，为该股票生成‘短线解释卡片’。\n"
            "要求：\n"
            "- 必须严格引用事实，不得编造不存在的字段/事件；\n"
            "- 保持输出结构与template一致，但表达更专业；\n"
            "- 增加‘风险触发条件’一段（例如：高开低走、反复开板、资金转弱等），必须结合已给字段。\n"
            "输出纯文本，用中文。\n\n"
            f"```json\n{json.dumps(facts, ensure_ascii=False)}\n```"
        )

        txt = qwen_chat(
            messages=[{"role": "system", "content": "你是严谨的A股短线复盘研究员。"}, {"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=700,
            timeout_sec=15.0,
        ).strip()

        return {
            "code": 0,
            "data": {
                "code": stock.get("代码", str(code).zfill(6)),
                "name": stock.get("名称", ""),
                "explain": txt or base_text,
                "facts": {"today": today, "stock": stock},
                "meta": {"ai_used": True, "provider": "qwen", "date": res.get("meta", {}).get("date")},
            },
        }
    except Exception as e:
        return {
            "code": 0,
            "data": {
                "code": stock.get("代码", str(code).zfill(6)),
                "name": stock.get("名称", ""),
                "explain": base_text,
                "facts": {"today": today, "stock": stock},
                "meta": {"ai_used": False, "provider": f"rule_fallback({e})", "date": res.get("meta", {}).get("date")},
            },
        }


def explain_risk(
    title: str,
    detail: str,
    *,
    enable_llm: bool = False,
) -> Dict[str, Any]:
    """Explain a rule-based risk item with optional LLM enhancement."""

    base = f"【风险】{title}\n【规则依据】{detail}\n\n【应对建议】\n- 降低追高频率，优先等分歧后的承接确认；\n- 盘中重点盯：封板率/炸板数/2板晋级数。"

    if not enable_llm:
        return {"code": 0, "data": {"explain": base, "meta": {"ai_used": False, "provider": "rule"}}}

    try:
        from aqquant.llm.qwen_client import qwen_chat

        facts = {"title": title, "detail": detail, "template": base}
        prompt = (
            "请解释下面这条‘规则化风险提示’，并给出可执行的盘中验证点（用阈值表达）。\n"
            "要求：\n"
            "- 不能扩展到无关宏观叙事；\n"
            "- 不得编造事实；\n"
            "- 结构化输出：含义/为什么危险/如何验证(阈值)/怎么应对。\n\n"
            f"```json\n{json.dumps(facts, ensure_ascii=False)}\n```"
        )

        txt = qwen_chat(
            messages=[{"role": "system", "content": "你是严谨的A股短线风控研究员。"}, {"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=500,
            timeout_sec=15.0,
        ).strip()

        return {"code": 0, "data": {"explain": txt or base, "meta": {"ai_used": True, "provider": "qwen"}}}
    except Exception as e:
        return {"code": 0, "data": {"explain": base, "meta": {"ai_used": False, "provider": f"rule_fallback({e})"}}}

