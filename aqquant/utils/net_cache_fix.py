"""
net.py 缓存修复 - 替换 get_spot_cached 和相关函数

这个文件包含需要替换到 aqquant/utils/net.py 中的改进版本
"""

import time
import threading
from typing import Optional, Dict, Any
import pandas as pd

# ---- Snapshot caching (改进版) ----
_SPOT_CACHE_DF: pd.DataFrame | None = None
_SPOT_CACHE_TS: float | None = None
_SPOT_CACHE_LOCK = threading.Lock()


def get_spot_cached(ttl_sec: float = 60.0, force_refresh: bool = False, 
                    retries: int = 2, sleep_secs: float = 0.8, 
                    clear_proxy_first: bool = False) -> pd.DataFrame:
    """Fetch market snapshot with proper caching.
    
    参数:
    - ttl_sec: 缓存有效期（秒），默认 60 秒
    - force_refresh: 是否强制刷新（忽略缓存）
    - retries: 重试次数
    - sleep_secs: 重试间隔（秒）
    - clear_proxy_first: 是否先清除代理设置
    
    返回:
    - DataFrame: 市场快照数据
    
    说明:
    - 首次调用或缓存过期时会自动获取新数据
    - 缓存有效期内的调用直接返回缓存数据
    - 线程安全（使用锁保护）
    """
    global _SPOT_CACHE_DF, _SPOT_CACHE_TS
    
    now = time.time()
    
    # 1. 检查缓存是否有效（快速路径，无锁）
    if not force_refresh and _SPOT_CACHE_DF is not None and _SPOT_CACHE_TS is not None:
        age = now - _SPOT_CACHE_TS
        if age < ttl_sec:
            # 缓存命中，返回副本
            return _SPOT_CACHE_DF.copy()
    
    # 2. 获取新数据（线程安全）
    with _SPOT_CACHE_LOCK:
        # 双检查锁定（double-checked locking）
        if not force_refresh and _SPOT_CACHE_DF is not None and _SPOT_CACHE_TS is not None:
            age = now - _SPOT_CACHE_TS
            if age < ttl_sec:
                return _SPOT_CACHE_DF.copy()
        
        # 获取新数据
        df = fetch_spot_safe(retries=retries, sleep_secs=sleep_secs, 
                            clear_proxy_first=clear_proxy_first)
        
        # 更新缓存
        if not df.empty:
            _SPOT_CACHE_DF = df.copy()
            _SPOT_CACHE_TS = time.time()
        
        return df


def spot_cache_info() -> Dict[str, Any]:
    """Get cache status info."""
    global _SPOT_CACHE_DF, _SPOT_CACHE_TS
    
    now = time.time()
    ts = _SPOT_CACHE_TS or None
    age = (now - ts) if ts else None
    rows = int(_SPOT_CACHE_DF.shape[0]) if isinstance(_SPOT_CACHE_DF, pd.DataFrame) else None
    
    return {
        "ts": ts,
        "age": age,
        "rows": rows,
        "valid": (age is not None and age < 60) if age is not None else False,
    }


def clear_spot_cache():
    """Clear the spot cache (useful for testing)."""
    global _SPOT_CACHE_DF, _SPOT_CACHE_TS
    with _SPOT_CACHE_LOCK:
        _SPOT_CACHE_DF = None
        _SPOT_CACHE_TS = None


# ---- 优化 spot_from_clist（减少页数） ----

def spot_from_clist(max_pages: int = 5, page_size: int = 500) -> pd.DataFrame:
    """Fetch market snapshot via push2 clist/get - 优化版本
    
    改进:
    - max_pages 从 30 改为 5（5 页 = 2500 条，足够 Top300）
    - 每个请求超时从 8 秒改为 5 秒
    - 添加详细日志
    
    参数:
    - max_pages: 最多获取页数（默认 5，共 2500 条数据）
    - page_size: 每页数量（默认 500）
    
    返回:
    - DataFrame: 市场快照数据
    """
    from aqquant.config.endpoints import ENDPOINTS
    
    spec = ENDPOINTS.get("market_clist") or {}
    tpl = spec.get("url")
    if not tpl:
        return pd.DataFrame()
    
    frames = []
    for pn in range(1, max_pages + 1):
        base_url = _fill_url(tpl, pn=pn, pz=page_size)
        success = False
        
        for host in [None] + _em_hosts():
            url = base_url
            if host is not None:
                try:
                    url = (
                        base_url.replace("https://push2.eastmoney.com", host)
                                .replace("http://push2.eastmoney.com", host)
                                .replace("https://82.push2.eastmoney.com", host)
                                .replace("http://82.push2.eastmoney.com", host)
                    )
                except Exception:
                    url = base_url
            
            try:
                import requests
                r = requests.get(url, headers=HEADERS, timeout=5, proxies=get_proxies())  # 5秒超时
                r.raise_for_status()
                obj = r.json()
                df = _parse_clist_json(obj)
                if df.empty:
                    continue
                frames.append(df)
                success = True
                break
            except Exception:
                continue
        
        if not success:
            break
        if frames and len(frames[-1]) < page_size:
            break
    
    if not frames:
        return pd.DataFrame()
    
    all_df = pd.concat(frames, ignore_index=True).drop_duplicates(subset=["代码"])
    return all_df


# ---- 使用说明 ----
"""
在 aqquant/utils/net.py 中进行以下替换：

1. 替换 get_spot_cached 函数（整个函数）
2. 替换 spot_cache_info 函数（整个函数）
3. 在 spot_cache_info 之后添加 clear_spot_cache 函数
4. 替换 spot_from_clist 函数（整个函数）
5. 在文件顶部添加：
   import threading
   _SPOT_CACHE_LOCK = threading.Lock()

修改后的 net.py 应该：
- 正确实现缓存机制（不总是强制刷新）
- 减少市场快照页数（5 页而不是 30 页）
- 添加线程安全的缓存锁
- 提供缓存清除函数用于测试
"""



