"""
Data acquisition utilities for Dragon Finder.
Provides functions to fetch historical daily data for stocks and sectors.
"""
from __future__ import annotations
import pandas as pd
from typing import Dict, List, Optional
import time
from datetime import datetime, timedelta

from aqquant.utils.net import get_spot_cached, em_list_industry_boards

try:
    import akshare as ak
except Exception:
    ak = None

# In-memory cache
_CACHE: Dict[str, Any] = {}

def _get_from_cache(key: str, ttl: int) -> Optional[Any]:
    if key in _CACHE:
        data, timestamp = _CACHE[key]
        if time.time() - timestamp < ttl:
            return data
    return None

def _put_in_cache(key: str, data: Any):
    _CACHE[key] = (data, time.time())

def get_all_stocks() -> pd.DataFrame:
    """Get a list of all A-share stocks."""
    cached = _get_from_cache("all_stocks", 3600)  # Cache for 1 hour
    if cached is not None:
        return cached

    spot = get_spot_cached(ttl_sec=3600)
    if not spot.empty:
        stocks = spot[['代码', '名称']].copy()
        _put_in_cache("all_stocks", stocks)
        return stocks
    return pd.DataFrame()

def get_all_sectors() -> pd.DataFrame:
    """Get a list of all industry sectors from Eastmoney."""
    cached = _get_from_cache("all_sectors", 3600) # Cache for 1 hour
    if cached is not None:
        return cached

    sectors = em_list_industry_boards()
    if not sectors.empty:
        _put_in_cache("all_sectors", sectors)
        return sectors
    return pd.DataFrame()

def get_stock_daily(codes: List[str], days: int = 60) -> Dict[str, pd.DataFrame]:
    """Fetch historical daily data for a list of stock codes."""
    if not ak or not hasattr(ak, 'stock_zh_a_hist'):
        return {}

    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=days + 10)).strftime("%Y%m%d") # Fetch a bit more for MA calc

    results = {}
    for code in codes:
        try:
            cache_key = f"stock_daily_{code}_{days}"
            cached = _get_from_cache(cache_key, 1800) # Cache for 30 mins
            if cached is not None:
                results[code] = cached
                continue

            df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start_date, end_date=end_date, adjust="qfq")
            if not df.empty:
                df['日期'] = pd.to_datetime(df['日期'])
                df = df.sort_values('日期', ascending=False).head(days)
                results[code] = df
                _put_in_cache(cache_key, df)
            time.sleep(0.1) # Avoid hitting rate limits
        except Exception as e:
            print(f"Failed to fetch daily for {code}: {e}")
            results[code] = pd.DataFrame()
    return results

def get_stock_intraday(code: str) -> pd.DataFrame:
    """Fetch intraday 1-minute data for a single stock."""
    if not ak or not hasattr(ak, 'stock_zh_a_hist_min_em'):
        return pd.DataFrame()

    cache_key = f"stock_intraday_{code}"
    cached = _get_from_cache(cache_key, 300) # Cache for 5 minutes
    if cached is not None:
        return cached

    try:
        df = ak.stock_zh_a_hist_min_em(symbol=code, period='1')
        if not df.empty:
            _put_in_cache(cache_key, df)
            return df
    except Exception as e:
        print(f"Failed to fetch intraday for {code}: {e}")
    
    return pd.DataFrame()

def get_sector_daily(sector_codes: List[str], days: int = 60) -> Dict[str, pd.DataFrame]:
    """Fetch historical daily data for a list of sector codes."""
    if not ak or not hasattr(ak, 'stock_board_industry_hist_em'):
        return {}

    results = {}
    for code in sector_codes:
        try:
            cache_key = f"sector_daily_{code}_{days}"
            cached = _get_from_cache(cache_key, 1800) # Cache for 30 mins
            if cached is not None:
                results[code] = cached
                continue

            df = ak.stock_board_industry_hist_em(symbol=code, adjust="qfq")
            if not df.empty:
                df['日期'] = pd.to_datetime(df['日期'])
                df = df.sort_values('日期', ascending=True) # Sort ascending to calculate MA
                df['成交量'] = pd.to_numeric(df['成交量'], errors='coerce')
                df['5日均量'] = df['成交量'].rolling(window=5).mean().shift(1)
                df['量比'] = df['成交量'] / df['5日均量']
                df = df.sort_values('日期', ascending=False).head(days) # Sort back to descending
                results[code] = df
                _put_in_cache(cache_key, df)
            time.sleep(0.1)
        except Exception as e:
            print(f"Failed to fetch daily for sector {code}: {e}")
            results[code] = pd.DataFrame()
    return results

