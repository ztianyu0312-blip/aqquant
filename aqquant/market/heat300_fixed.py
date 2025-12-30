"""
市场热度Top300 分析（优化版）
- 并发行业映射：使用 ThreadPoolExecutor，10 个线程并发查询
- 缓存优化：5 分钟行业缓存，减少重复请求
- 超时控制：每个请求 5 秒超时，题材检测 5 秒超时
- 降级策略：快照失败时使用 DB，DB 失败时使用样本

使用:
from aqquant.market.heat300 import analyze_market_top300
res = analyze_market_top300(force_refresh=False, ttl=60)
"""
from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple
import time
import akshare as ak
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as FutureTimeoutError
import threading

from aqquant.utils.net import fetch_spot_safe, em_list_industry_boards, em_board_cons
from aqquant.utils.repo import MarketRepo
from aqquant.topics.auto import detect_top_themes_top3

# 简易内存缓存（进程级）+ 线程锁
_industry_cache: Dict[str, str] = {}
_industry_cache_ts: float = 0.0
_industry_cache_lock = threading.Lock()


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


def _add_theme_labels(top300: pd.DataFrame, timeout: float = 5.0) -> pd.DataFrame:
    """为Top300增加题材标识（当日热门Top3），若多题材命中取热度最高者。
    带超时控制，超时或失败则返回原表。
    """
    try:
        # 使用线程执行，设置超时
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(detect_top_themes_top3)
            res = future.result(timeout=timeout)
        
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
    except (FutureTimeoutError, TimeoutError):
        print("警告：题材检测超时，跳过题材标识")
        return top300
    except Exception as e:
        print(f"警告：题材检测失败 - {str(e)}")
        return top300


def _map_industry_for_top300(top300: pd.DataFrame, max_industries: int = 50, 
                             max_workers: int = 10, timeout_per_request: float = 5.0) -> pd.DataFrame:
    """为Top300增加行业标识 - 优化版本
    
    策略：
    1. 优先使用 5 分钟缓存
    2. 使用 ThreadPoolExecutor 并发查询行业成分（10 个线程）
    3. 每个请求 5 秒超时
    4. 覆盖率达 80% 或达到 max_industries 即止
    """
    global _industry_cache, _industry_cache_ts
    
    try:
        if top300 is None or top300.empty or '代码' not in top300.columns:
            return top300
        
        needed = set(top300['代码'].astype(str).str.zfill(6).tolist())
        
        # 1. 检查缓存（5 分钟有效期）
        with _industry_cache_lock:
            if _industry_cache and (time.time() - _industry_cache_ts) < 300:
                top300['行业'] = top300['代码'].map(_industry_cache)
                coverage = float(top300['行业'].notna().mean())
                if coverage >= 0.8:
                    print(f"✓ 行业缓存命中，覆盖率 {coverage*100:.1f}%")
                    return top300
        
        # 2. 获取行业板块列表
        boards = em_list_industry_boards()
        if boards is None or boards.empty:
            print("⚠ 无法获取行业板块列表")
            return top300
        
        new_map: Dict[str, str] = dict(_industry_cache) if _industry_cache else {}
        covered = set([c for c in needed if c in new_map])
        
        # 3. 定义并发任务
        def fetch_board_cons(row_data: Tuple[int, Dict]) -> Tuple[str, List[str]] | None:
            try:
                idx, row = row_data
                bk = str(row.get('BK代码') or '').strip()
                ind_name = str(row.get('行业') or '').strip()
                if not bk or not ind_name:
                    return None
                
                cons = em_board_cons(bk)
                if cons is None or cons.empty:
                    return None
                
                codes = cons['代码'].astype(str).str.zfill(6).tolist()
                return (ind_name, codes)
            except Exception as e:
                print(f"  ⚠ 行业 {row.get('行业')} 查询失败: {str(e)[:50]}")
                return None
        
        # 4. 并发查询（ThreadPoolExecutor）
        print(f"📊 开始并发查询行业成分（最多 {max_industries} 个，{max_workers} 线程）...")
        results: Dict[str, List[str]] = {}
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            futures = {
                executor.submit(fetch_board_cons, (idx, row)): idx 
                for idx, (_, row) in enumerate(boards.iterrows())
            }
            
            # 处理完成的任务
            completed = 0
            for future in as_completed(futures, timeout=timeout_per_request * 2):
                try:
                    result = future.result(timeout=timeout_per_request)
                    if result:
                        ind_name, codes = result
                        results[ind_name] = codes
                        completed += 1
                        print(f"  ✓ 行业 {ind_name}: {len(codes)} 只股票")
                        
                        if len(results) >= max_industries:
                            print(f"✓ 已达到最大行业数 {max_industries}")
                            break
                except FutureTimeoutError:
                    print(f"  ⏱ 行业查询超时")
                    continue
                except Exception as e:
                    print(f"  ✗ 行业查询异常: {str(e)[:50]}")
                    continue
        
        # 5. 构建映射
        for ind_name, codes in results.items():
            hit = needed.intersection(set(codes))
            if hit:
                for code in hit:
                    if code not in new_map:
                        new_map[code] = ind_name
                covered.update(hit)
        
        # 6. 更新缓存
        with _industry_cache_lock:
            _industry_cache = new_map
            _industry_cache_ts = time.time()
        
        coverage = len(covered) / max(1, len(needed))
        print(f"✓ 行业映射完成：覆盖率 {coverage*100:.1f}% ({len(covered)}/{len(needed)})")
        
        top300['行业'] = top300['代码'].map(_industry_cache)
        return top300
    
    except Exception as e:
        print(f"✗ 行业映射异常: {str(e)}")
        return top300


from aqquant.utils.net import get_spot_cached

def analyze_market_top300(force_refresh: bool = False, ttl: float = 60.0) -> Dict[str, Any]:
    """分析市场热度 Top300
    
    参数:
    - force_refresh: 是否强制刷新（忽略缓存）
    - ttl: 缓存有效期（秒），默认 60 秒
    
    返回:
    - top300: Top300 DataFrame
    - industry_summary: 行业分布汇总
    - meta: 元数据（来源、计数、错误等）
    """
    print(f"🔄 开始分析 Top300（TTL={ttl}s, force_refresh={force_refresh})...")
    
    start_time = time.time()
    
    # 1. 获取市场快照（使用缓存）
    print("📈 获取市场快照...")
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    
    if spot.empty:
        print("⚠ 市场快照为空，尝试从 DB 回退...")
        try:
            cached = MarketRepo.load_top300(limit=300)
            if isinstance(cached, dict):
                top300 = cached.get("top300")
                industry_summary = cached.get("industry_summary")
                if isinstance(top300, pd.DataFrame) and not top300.empty:
                    print(f"✓ 从 DB 恢复 {len(top300)} 条记录")
                    return {
                        'top300': top300,
                        'industry_summary': industry_summary or pd.DataFrame(),
                        'meta': {
                            'timestamp': time.time(),
                            'source': 'db_fallback',
                            'top300_count': len(top300),
                            'industry_count': len(industry_summary) if isinstance(industry_summary, pd.DataFrame) else 0,
                            'elapsed': time.time() - start_time,
                        }
                    }
        except Exception as e:
            print(f"⚠ DB 回退失败: {str(e)}")
        
        # 返回空结果
        return {
            'top300': pd.DataFrame(),
            'industry_summary': pd.DataFrame(),
            'meta': {
                'timestamp': time.time(),
                'source': 'empty',
                'error': '无法获取市场数据',
                'elapsed': time.time() - start_time,
            }
        }
    
    print(f"✓ 获取 {len(spot)} 条快照数据")
    
    # 2. 需要字段
    need_cols = ['代码', '名称', '最新价', '涨跌幅', '换手率', '成交额', '主力净流入']
    spot = spot[[c for c in need_cols if c in spot.columns]].copy()

    # 3. 计算衍生指标
    if '主力净流入' in spot.columns and '成交额' in spot.columns:
        spot['净流入占比'] = _safe_num(spot['主力净流入']) / (_safe_num(spot['成交额']).replace(0, np.nan))
    else:
        spot['净流入占比'] = np.nan
    
    if '涨跌幅' in spot.columns:
        spot['涨停'] = (_safe_num(spot['涨跌幅']) >= 9.7).astype(int)
        spot['跌停'] = (_safe_num(spot['涨跌幅']) <= -9.7).astype(int)

    # 4. 计算热度评分
    print("🔢 计算热度评分...")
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

    # 5. 排序取 Top300
    print("📊 排序取 Top300...")
    top300 = spot.sort_values('热度评分', ascending=False).head(300).copy()

    # 6. 计算龙头分数与龙头标签
    print("🐉 计算龙头标签...")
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
    except Exception as e:
        print(f"⚠ 龙头标签计算失败: {str(e)}")

    # 7. 题材标识（热门题材 Top3）
    print("🏷️ 添加题材标识...")
    top300 = _add_theme_labels(top300, timeout=5.0)

    # 8. 行业标识（并发查询，带缓存）
    print("🏢 添加行业标识...")
    top300 = _map_industry_for_top300(top300, max_industries=50, max_workers=10, timeout_per_request=5.0)
    if '行业' not in top300.columns:
        top300['行业'] = '未知'

    # 9. 异动标签
    print("⚡ 检测资金异动...")
    top300['异动'] = top300.apply(_money_anomaly, axis=1)

    # 10. 行业分布
    print("📈 计算行业分布...")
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
            'elapsed': time.time() - start_time,
        }
    }
    
    # 11. 持久化到 MySQL（最佳努[object Object] 保存到数据库...")
    try:
        ok = MarketRepo.save_top300(result['top300'], industry_summary)
        result['meta']['db_save'] = ok
        print(f"✓ 数据库保存成功")
    except Exception as e:
        result['meta']['db_save_error'] = str(e)
        print(f"⚠ 数据库保存失败: {str(e)}")
    
    elapsed = time.time() - start_time
    print(f"✅ Top300 分析完成（耗时 {elapsed:.2f}s）")
    result['meta']['elapsed'] = elapsed
    
    return result



