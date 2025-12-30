"""
Repository layer similar to MyBatis-Plus style (lightweight) for AQQuant.
- Unifies CRUD for market/industry/portfolio datasets
- Backed by MySQLStore (PyMySQL). No heavy ORM required.
- Default DSN: 127.0.0.1:3306 root/root db=aqquant

Usage:
    from aqquant.utils.repo import MarketRepo, IndustryRepo, PortfolioRepo
    MarketRepo.save_top300(df_top300, df_industry)
    cached = MarketRepo.load_top300()

Notes:
- This repo focuses on tabular datasets (DataFrame in/out), aligning with data pipelines.
- If you prefer full ORM (SQLAlchemy/SQLModel), we can add models later while keeping the same facade.
"""
from __future__ import annotations

import pandas as pd
from typing import Optional, Dict, Any, Tuple

from aqquant.utils.db import get_store


class MarketRepo:
    _cn2en = {
        '代码':'code','名称':'name','龙头':'leader_tag','题材':'theme','行业':'industry',
        '最新价':'latest_price','涨跌幅':'pct_change','换手率':'turnover_rate','量比':'volume_ratio',
        '振幅':'amplitude','今开':'open_price','最高':'high_price','最低':'low_price','成交额':'turnover',
        '主力净流入':'main_cap_inflow','净流入占比':'inflow_ratio','热度评分':'heat_score','异动':'abnormal_tag',
        '涨停':'limit_up','跌停':'limit_down','龙头分数':'leader_score'
    }
    _en2cn = {v:k for k,v in _cn2en.items()}

    @staticmethod
    def _table_uses_english() -> bool:
        store = get_store()
        if not store.ok():
            return False
        try:
            df = store.load_df("market_top300", limit=1)
            if isinstance(df, pd.DataFrame) and not df.empty:
                return 'code' in df.columns or 'name' in df.columns
            # if empty table, try describe
            with store.conn.cursor() as cur:
                cur.execute("SHOW COLUMNS FROM `market_top300`")
                cols = [r[0] for r in cur.fetchall()]
                return any(c in cols for c in ('code','name'))
        except Exception:
            return False

    @staticmethod
    def _cn_to_en_df(df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return df
        return df.rename(columns={k:v for k,v in MarketRepo._cn2en.items() if k in df.columns})

    @staticmethod
    def _en_to_cn_df(df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return df
        return df.rename(columns={k:v for k,v in MarketRepo._en2cn.items() if k in df.columns})

    @staticmethod
    def save_top300(top300: pd.DataFrame, industry_summary: pd.DataFrame) -> bool:
        store = get_store()
        if not store.ok():
            return False
        use_en = MarketRepo._table_uses_english()
        df_to_save = MarketRepo._cn_to_en_df(top300) if use_en else top300
        ok1 = store.save_df("market_top300", df_to_save.reset_index(drop=True), mode="replace")
        ok2 = store.save_df("market_top300_industry", industry_summary.reset_index(drop=True), mode="replace")
        return bool(ok1 and ok2)

    @staticmethod
    def load_top300(limit: Optional[int] = None) -> Dict[str, pd.DataFrame]:
        store = get_store()
        if not store.ok():
            return {"top300": pd.DataFrame(), "industry_summary": pd.DataFrame()}
        t1 = store.load_df("market_top300", limit=limit)
        t2 = store.load_df("market_top300_industry")
        # map back to CN if english columns
        if isinstance(t1, pd.DataFrame) and not t1.empty and ('code' in t1.columns or 'name' in t1.columns):
            t1 = MarketRepo._en_to_cn_df(t1)
        return {"top300": t1, "industry_summary": t2}


class IndustryRepo:
    _top10_cn2en = {
        '行业':'industry','成分数':'component_count','净流入':'net_inflow','平均涨跌幅':'avg_pct_change',
        '上涨占比':'up_ratio','总成交额':'total_amount','涨停家数':'limit_up_count','涨停率':'limit_up_ratio',
        '平均总市值':'avg_total_mv','平均流通市值':'avg_float_mv','热度评分':'hot_score','评级':'rating','依据':'rating_reason'
    }
    _leaders_cn2en = {'行业':'industry','龙头-流入':'leader_inflow','龙头-涨幅':'leader_pct'}
    _details_cn2en = {
        '行业':'industry','代码':'code','名称':'name','涨跌幅':'pct_change','主力净流入':'main_net_inflow','换手率':'turnover_rate','成交额':'amount'
    }
    _top10_en2cn = {v:k for k,v in _top10_cn2en.items()}

    @staticmethod
    def save_shenwan(top10: pd.DataFrame, leaders: pd.DataFrame, details: Optional[pd.DataFrame] = None) -> bool:
        store = get_store()
        if not store.ok():
            return False
        t10 = top10.rename(columns={k:v for k,v in IndustryRepo._top10_cn2en.items() if k in top10.columns})
        ldr = leaders.rename(columns={k:v for k,v in IndustryRepo._leaders_cn2en.items() if k in leaders.columns})
        det = None
        if isinstance(details, pd.DataFrame) and not details.empty:
            det = details.rename(columns={k:v for k,v in IndustryRepo._details_cn2en.items() if k in details.columns})
        ok1 = store.save_df("shenwan_top10", t10.reset_index(drop=True), mode="replace")
        ok2 = store.save_df("shenwan_leaders", ldr.reset_index(drop=True), mode="replace")
        ok3 = True
        if isinstance(det, pd.DataFrame) and not det.empty:
            ok3 = store.save_df("shenwan_details", det.reset_index(drop=True), mode="replace")
        return bool(ok1 and ok2 and ok3)

    @staticmethod
    def load_shenwan() -> Dict[str, pd.DataFrame]:
        """Load last shenwan snapshot from DB (top10/leaders/details)."""
        store = get_store()
        if not store.ok():
            return {"industries": pd.DataFrame(), "leaders": pd.DataFrame(), "details": []}
        top10 = store.load_df("shenwan_top10")
        leaders = store.load_df("shenwan_leaders")
        det = store.load_df("shenwan_details")
        # map to CN for UI
        if isinstance(top10, pd.DataFrame) and not top10.empty and 'industry' in top10.columns:
            top10 = top10.rename(columns={k:v for k,v in IndustryRepo._top10_en2cn.items() if k in top10.columns})
        if isinstance(leaders, pd.DataFrame) and not leaders.empty and 'industry' in leaders.columns:
            leaders = leaders.rename(columns={'industry':'行业','leader_inflow':'龙头-流入','leader_pct':'龙头-涨幅'})
        details_list = []
        if isinstance(det, pd.DataFrame) and not det.empty:
            # ensure CN cols for grouping
            det_cn = det.rename(columns={'industry':'行业','code':'代码','name':'名称','pct_change':'涨跌幅','main_net_inflow':'主力净流入','turnover_rate':'换手率','amount':'成交额'})
            for ind in det_cn["行业"].dropna().unique().tolist():
                sub = det_cn[det_cn["行业"] == ind].copy()
                details_list.append({
                    "行业": ind,
                    "明细": sub[[c for c in sub.columns if c in ["代码","名称","涨跌幅","主力净流入","换手率","成交额"]]].reset_index(drop=True)
                })
        return {"industries": top10, "leaders": leaders, "details": details_list}


class PortfolioRepo:
    @staticmethod
    def save_positions(positions: pd.DataFrame) -> bool:
        store = get_store()
        if not store.ok():
            return False
        return store.save_df("portfolio_positions", positions.reset_index(drop=True), mode="replace")

    @staticmethod
    def save_summary(summary: Dict[str, Any]) -> bool:
        store = get_store()
        if not store.ok() or not isinstance(summary, dict) or not summary:
            return False
        df = pd.DataFrame([summary])
        return store.save_df("portfolio_summary", df, mode="replace")

    @staticmethod
    def save_suggestions(suggestions: list[dict]) -> bool:
        store = get_store()
        if not store.ok() or not suggestions:
            return False
        df = pd.DataFrame(suggestions)
        return store.save_df("portfolio_suggestions", df, mode="replace")

    @staticmethod
    def load_positions(limit: Optional[int] = None) -> pd.DataFrame:
        store = get_store()
        if not store.ok():
            return pd.DataFrame()
        return store.load_df("portfolio_positions", limit=limit)

    @staticmethod
    def load_summary() -> Dict[str, Any]:
        store = get_store()
        if not store.ok():
            return {}
        df = store.load_df("portfolio_summary", limit=1)
        if isinstance(df, pd.DataFrame) and not df.empty:
            row = df.iloc[0].to_dict()
            return {k: (v.item() if hasattr(v, "item") else v) for k, v in row.items()}
        return {}

    @staticmethod
    def load_suggestions(limit: Optional[int] = None) -> list[dict]:
        store = get_store()
        if not store.ok():
            return []
        df = store.load_df("portfolio_suggestions", limit=limit)
        if isinstance(df, pd.DataFrame) and not df.empty:
            return [{k: (v.item() if hasattr(v, "item") else v) for k, v in r.items()} for r in df.to_dict(orient="records")]
        return []
