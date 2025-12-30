"""
市场热度Top300 分析（增强版）
- 综合热度评分：换手率、成交额、涨跌幅、主力净流入（MinMax加权）
- 行业分布：对当页Top300进行行业映射（Eastmoney行业成分，限量遍历，命中缓存）
- 异动识别：资金异动（F4）
- 题材标识：命中当日热门题材Top3的标的标注其题材名称（若多题材命中取热度最高）

使用:
from aqquant.market.heat300 import analyze_market_top300
res = analyze_market_top300()
"""
from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple
import time
import akshare as ak

from aqquant.utils.net import fetch_spot_safe, em_list_industry_boards, em_board_cons
from aqquant.utils.repo import MarketRepo
from aqquant.topics.auto import detect_top_themes_top3

# 简易内存缓存（进程级）
_industry_cache: Dict[str, str] = {}
_industry_cache_ts: float = 0.0


def _safe_num(s):
    return pd.to_numeric(s, errors='coerce')


def _minmax(series: pd.Series) -> pd.Series:
    s = _safe_num(series).fillna(0)
    vmin, vmax = float(s.min()), float(s.max())
    if vmax - vmin < 1e-12:
        return pd.Series(0.0, index=s.index)
    return (s - vmin) / (vmax - vmin)


def _money_anomaly(row: pd.Series) -> str:
    """F4: 资金异动预警标签
    条件：当日主力净流入≥5000万 且 净流入/成交额≥30%
    过滤：涨停且净流出；换手率<5%
    """
    inflow = row.get('主力净流入')
    amt = row.get('成交额')
    pct = row.get('涨跌幅')
    turn = row.get('换手率')
    inflow = pd.to_numeric(inflow, errors='coerce')
    amt = pd.to_numeric(amt, errors='coerce')
    pct = pd.to_numeric(pct, errors='coerce')
    turn = pd.to_numeric(turn, errors='coerce')

    if pd.isna(inflow) or pd.isna(amt) or amt <= 0:
        return ''
    ratio = inflow / amt

    # 过滤条件
    if not pd.isna(pct) and pct >= 9.7 and inflow < 0:
        return ''
    if not pd.isna(turn) and turn < 5:
        return ''

    if inflow >= 5e7 and ratio >= 0.3:
        return '资金异动'
    return ''


def _add_theme_labels(top300: pd.DataFrame) -> pd.DataFrame:
    """为Top300增加题材标识（当日热门Top3），若多题材命中取热度最高者。
    不可用或失败则返回原表。
    """
    try:
        res = detect_top_themes_top3()
        themes = res.get('themes')
        details = res.get('details', {})
        if themes is None or len(themes) == 0:
            return top300
        # 构造 code->best_theme 映射（按热度降序）
        themes_sorted = themes.sort_values('热度评分', ascending=False)
        theme_map: Dict[str, str] = {}
        for _, row in themes_sorted.iterrows():
            name = row['题材']
            d = details.get(name, {})
            members = d.get('members')
            if isinstance(members, pd.DataFrame) and '代码' in members.columns:
                for code in members['代码'].astype(str).str.zfill(6).tolist():
                    if code not in theme_map:
                        theme_map[code] = name
        if theme_map:
            top300['题材'] = top300['代码'].map(theme_map)
        return top300
    except Exception:
        return top300


def _map_industry_for_top300(top300: pd.DataFrame, max_industries: int = 50) -> pd.DataFrame:
    """为Top300增加行业标识。
    策略：优先使用 Eastmoney 行业板块（push2，无需 akshare），依次获取 BK 成分构建 code->行业 映射；
    覆盖率达80%或达到 max_industries 即止。使用进程级缓存，减少重复请求。
    """
    global _industry_cache, _industry_cache_ts
    try:
        if top300 is None or top300.empty or '代码' not in top300.columns:
            return top300
        # 先用缓存
        if _industry_cache:
            top300['行业'] = top300['代码'].map(_industry_cache)
            coverage = float(top300['行业'].notna().mean()) if '行业' in top300.columns else 0.0
            if coverage >= 0.8:
                return top300
        # Eastmoney 行业板块列表（BK代码 + 行业名）
        boards = em_list_industry_boards()
        if boards is None or boards.empty:
            return top300
        needed = set(top300['代码'].astype(str).str.zfill(6).tolist())
        new_map: Dict[str, str] = dict(_industry_cache) if _industry_cache else {}
        covered = set([c for c in needed if c in new_map])
        count = 0
        for _, row in boards.iterrows():
            if count >= max_industries or (len(covered) / max(1, len(needed))) >= 0.8:
                break
            bk = str(row.get('BK代码') or '').strip()
            ind_name = str(row.get('行业') or '').strip()
            if not bk or not ind_name:
                continue
            try:
                cons = em_board_cons(bk)
                if cons is None or cons.empty:
                    continue
                codes = cons['代码'].astype(str).str.zfill(6).tolist()
                hit = needed.intersection(set(codes))
                if hit:
                    for code in hit:
                        if code not in new_map:
                            new_map[code] = ind_name
                    covered.update(hit)
                    count += 1
            except Exception:
                continue
        _industry_cache = new_map
        _industry_cache_ts = time.time()
        top300['行业'] = top300['代码'].map(_industry_cache)
        return top300
    except Exception:
        return top300


from aqquant.utils.net import get_spot_cached

def analyze_market_top300(force_refresh: bool = False, ttl: float = 30.0) -> Dict[str, Any]:
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    # 需要字段
    need_cols = ['代码', '名称', '最新价', '涨跌幅', '换手率', '成交额', '主力净流入']
    spot = spot[[c for c in need_cols if c in spot.columns]].copy()

    # 计算衍生指标
    if '主力净流入' in spot.columns and '成交额' in spot.columns:
        spot['净流入占比'] = _safe_num(spot['主力净流入']) / (_safe_num(spot['成交额']).replace(0, np.nan))
    else:
        spot['净流入占比'] = np.nan
    if '涨跌幅' in spot.columns:
        spot['涨停'] = (_safe_num(spot['涨跌幅']) >= 9.7).astype(int)
        spot['跌停'] = (_safe_num(spot['涨跌幅']) <= -9.7).astype(int)

    # 计算热度评分
    w = {
        '换手率': 0.25,
        '成交额': 0.25,
        '涨跌幅': 0.20,
        '主力净流入': 0.30,
    }
    for c in ['换手率', '成交额', '主力净流入']:
        if c not in spot.columns:
            spot[c] = 0
    if '涨跌幅' not in spot.columns:
        spot['涨跌幅'] = 0

    spot['heat_turn'] = _minmax(spot['换手率'])
    spot['heat_amt'] = _minmax(spot['成交额'])
    spot['heat_pct'] = _minmax(abs(_safe_num(spot['涨跌幅'])))
    spot['heat_flow'] = _minmax(spot['主力净流入'])

    spot['热度评分'] = (
        spot['heat_turn'] * w['换手率'] +
        spot['heat_amt'] * w['成交额'] +
        spot['heat_pct'] * w['涨跌幅'] +
        spot['heat_flow'] * w['主力净流入']
    )

    # 排序取Top300
    top300 = spot.sort_values('热度评分', ascending=False).head(300).copy()
    # 若无法获取到快照，尝试从DB回退
    if top300.empty:
        try:
            cached = MarketRepo.load_top300(limit=300)
            cached_df = cached.get("top300") if isinstance(cached, dict) else None
            if isinstance(cached_df, pd.DataFrame) and not cached_df.empty:
                top300 = cached_df
        except Exception:
            pass

    # 计算龙头分数与龙头标签（龙1/龙2/龙3）
    try:
        if not top300.empty:
            pct_rank = _minmax(_safe_num(top300.get('涨跌幅', 0)))
            inflow_rank = _minmax(_safe_num(top300.get('主力净流入', 0)))
            top300['龙头分数'] = pct_rank * 0.6 + inflow_rank * 0.4
            idx = top300['龙头分数'].sort_values(ascending=False).index.tolist()
            if len(idx) >= 1:
                top300.loc[idx[0], '龙头'] = '龙1'
            if len(idx) >= 2:
                top300.loc[idx[1], '龙头'] = '龙2'
            if len(idx) >= 3:
                top300.loc[idx[2], '龙头'] = '龙3'
    except Exception:
        pass

    # 题材标识（热门题材Top3）
    top300 = _add_theme_labels(top300)

    # 行业标识（命中缓存或限量遍历行业成分）
    # 将上限从 200 调整为 60，避免长时间阻塞（覆盖率达 80% 即提前停止）
    top300 = _map_industry_for_top300(top300, max_industries=60)
    if '行业' not in top300.columns:
        top300['行业'] = '未知'

    # 异动标签
    top300['异动'] = top300.apply(_money_anomaly, axis=1)

    # 行业分布
    if '行业' in top300.columns:
        industry_summary = top300.groupby('行业').agg(
            数量=('代码', 'count'),
            净流入=('主力净流入', 'sum'),
            平均涨跌幅=('涨跌幅', 'mean')
        ).sort_values(['数量', '净流入'], ascending=False).reset_index()
    else:
        industry_summary = pd.DataFrame(columns=['行业', '数量', '净流入', '平均涨跌幅'])

    display_cols = ['代码', '名称', '龙头', '题材', '行业', '最新价', '涨跌幅', '换手率', '量比', '振幅', '今开', '最高', '最低',
                    '成交额', '主力净流入', '净流入占比', '热度评分', '异动', '涨停', '跌停', '龙头分数']
    show_cols = [c for c in display_cols if c in top300.columns]

    result = {
        'top300': top300[show_cols].reset_index(drop=True),
        'industry_summary': industry_summary,
        'meta': {
            'timestamp': time.time(),
            'source': 'akshare',
            'top300_count': len(top300),
            'industry_count': len(industry_summary),
            'db_save': None,
            'db_save_error': None,
        }
    }
    # Persist to MySQL (best-effort)
    try:
        ok = MarketRepo.save_top300(result['top300'], industry_summary)
        result['meta']['db_save'] = ok
    except Exception as e:
        result['meta']['db_save_error'] = str(e)
    return result

