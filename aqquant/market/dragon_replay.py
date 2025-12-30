"""aqquant.market.dragon_replay

Multi-day replay for '潜在新龙' (dragon_finder_v3) + "观察仓管理" state machine.

What you get:
- today: today's topN pool snapshot
- timeline: last N days records for these codes (from alert_history)
- state: A/B/C per code for the most recent available day
- transitions: A->B->C changes based on simple, explainable rules

State design (as requested):
- "一直有预期的留下"  -> A (keep / tradable)
- "降级的先观察"      -> B (watch)
- "连续降级再淘汰"    -> C (drop)

Rules (MVP, deterministic):
- A if (in_pool_streak>=2 OR start_signal==True) AND out_signal==False
- B if in pool but not A and out_signal==False
- C if out_signal==True OR B_streak>=2 OR missing in pool for >=2 days

Teaching points:
- This is NOT prediction. It's a reproducibility + risk-control layer.
- Improve win-rate by measuring transitions and tuning thresholds.

Public API:
- replay_potential_dragons(days=10, topn=40) -> dict
"""

from __future__ import annotations

import time
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from aqquant.market.alert_history import get_batch_history
from aqquant.market.dragon_finder_v3 import find_potential_dragons_v3


def _date_str(d: date) -> str:
    return d.strftime("%Y-%m-%d")


def _compute_state_for_day(item: Dict[str, Any], in_pool_streak: int, b_streak: int, miss_streak: int) -> Tuple[str, str, int, int, int]:
    """Return (state, reason, in_pool_streak, b_streak, miss_streak)."""
    start_signal = bool(item.get("start_signal") or False)
    out_signal = bool(item.get("out_signal") or False)

    if out_signal:
        return "C", "out_signal", in_pool_streak, 0, 0

    # A: keep expectation
    if (in_pool_streak >= 2 or start_signal) and not out_signal:
        return "A", ("start_signal" if start_signal else "in_pool_streak>=2"), in_pool_streak, 0, 0

    # In pool but not A => B
    return "B", "in_pool_but_not_A", in_pool_streak, b_streak + 1, 0


def replay_potential_dragons(days: int = 10, topn: int = 40) -> Dict[str, Any]:
    start_time = time.time()

    # 1) Today snapshot (source of codes)
    today_res = find_potential_dragons_v3(mode="fast")
    today_df = today_res.get("dragons")
    if not isinstance(today_df, pd.DataFrame) or today_df.empty or "代码" not in today_df.columns:
        return {
            "today": [],
            "timeline": [],
            "state": [],
            "meta": {"error": "no_today_pool", "elapsed": round(time.time() - start_time, 2)},
        }

    today_df = today_df.head(int(topn)).copy()
    today_df["代码"] = today_df["代码"].astype(str).str.zfill(6)
    codes = today_df["代码"].tolist()

    # 2) Load stored history for these codes
    hist_map = get_batch_history(codes, days=max(30, days * 3))

    # 3) Scan backwards in calendar days; keep days that exist in history
    wanted = []
    d0 = datetime.now().date()
    for i in range(days):
        wanted.append(d0 - timedelta(days=i))

    # Build index per code per date
    idx: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for code, recs in (hist_map or {}).items():
        for r in (recs or []):
            ds = str(r.get("date") or "")
            if not ds:
                continue
            idx[(str(code).zfill(6), ds)] = r

    timeline: List[Dict[str, Any]] = []
    for d in wanted:
        ds = _date_str(d)
        rows = []
        for code in codes:
            r = idx.get((code, ds))
            if not r:
                continue
            rows.append(
                {
                    "date": ds,
                    "code": code,
                    "name": r.get("name") or r.get("名称") or "",
                    "score": r.get("score"),
                    "rank": r.get("rank"),
                    "tags": r.get("tags"),
                    "alert_level": r.get("alert_level"),
                    "start_signal": r.get("start_signal"),
                    "start_reason": r.get("start_reason"),
                    "out_signal": r.get("out_signal"),
                    "out_reason": r.get("out_reason"),
                }
            )

        if rows:
            df = pd.DataFrame(rows)
            if "rank" in df.columns and df["rank"].notna().any():
                df = df.sort_values(["rank"], ascending=True)
            elif "score" in df.columns:
                df["score"] = pd.to_numeric(df["score"], errors="coerce")
                df = df.sort_values(["score"], ascending=False)
            timeline.append({"date": ds, "items": df.to_dict(orient="records")})

    # 4) State machine across available days (timeline[0] is most recent available day)
    # We compute per-code streaks by iterating from old -> new.
    state_by_code: Dict[str, Dict[str, Any]] = {c: {"code": c, "state": "B", "reason": "init", "in_pool_streak": 0, "b_streak": 0, "miss_streak": 0} for c in codes}

    # iterate from oldest to newest
    for day in reversed(timeline):
        ds = day["date"]
        present = {x["code"]: x for x in (day.get("items") or [])}
        for code in codes:
            st = state_by_code[code]

            if code not in present:
                # missing that day
                st["miss_streak"] = int(st.get("miss_streak", 0)) + 1
                st["in_pool_streak"] = 0
                # missing for 2 days => C
                if st["miss_streak"] >= 2:
                    st["state"] = "C"
                    st["reason"] = "missing>=2d"
                continue

            # present
            st["miss_streak"] = 0
            st["in_pool_streak"] = int(st.get("in_pool_streak", 0)) + 1

            item = present[code]
            # decide A/B/C
            new_state, reason, in_pool_streak, b_streak, miss_streak = _compute_state_for_day(
                item,
                in_pool_streak=int(st["in_pool_streak"]),
                b_streak=int(st.get("b_streak", 0)),
                miss_streak=int(st.get("miss_streak", 0)),
            )
            st["state"] = new_state
            st["reason"] = reason
            st["b_streak"] = b_streak
            st["miss_streak"] = miss_streak
            st["last_date"] = ds
            st["last_score"] = item.get("score")
            st["last_rank"] = item.get("rank")
            st["tags"] = item.get("tags")
            st["alert_level"] = item.get("alert_level")

            # continuous B => C
            if st["state"] == "B" and int(st.get("b_streak", 0)) >= 2:
                st["state"] = "C"
                st["reason"] = "B_streak>=2"

    state_list = list(state_by_code.values())
    # Sort state_list by state priority A > B > C, then rank
    pri = {"A": 0, "B": 1, "C": 2}
    state_list.sort(key=lambda x: (pri.get(x.get("state"), 9), x.get("last_rank") if x.get("last_rank") is not None else 9999))

    return {
        "today": today_df.to_dict(orient="records"),
        "timeline": timeline,
        "state": state_list,
        "meta": {
            "days": int(days),
            "topn": int(topn),
            "elapsed": round(time.time() - start_time, 2),
            "source": "alert_history",
        },
    }
