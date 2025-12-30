"""
统一数据获取器
支持多个数据源：AkShare (优先) / Tushare (备选) / JQData (可选)
包含缓存机制和错误处理
"""

import pandas as pd
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

try:
    import akshare as ak
except ImportError:
    ak = None

import os
try:
    import tushare as ts
except ImportError:
    ts = None

from .cache import CacheManager

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataFetcher:
    """统一数据获取器"""
    
    def __init__(self, cache_ttl: float = 300, cache_dir: str = ".cache"):
        """
        初始化数据获取器
        
        Args:
            cache_ttl: 缓存TTL (秒)，默认5分钟
            cache_dir: 缓存目录
        """
        self.cache = CacheManager(cache_dir=cache_dir, ttl_memory=cache_ttl)
        self.cache_ttl = cache_ttl
        
        # 初始化数据源
        self.ak_available = ak is not None
        self.ts_available = ts is not None
        
        # 配置 Tushare token（可选）
        self.ts_pro = None
        if self.ts_available:
            token = os.environ.get("TUSHARE_TOKEN")
            try:
                if token:
                    ts.set_token(token)
                    self.ts_pro = ts.pro_api()
                else:
                    # 尝试默认连接（如果本机已配置）
                    self.ts_pro = ts.pro_api()
            except Exception as e:
                logger.warning(f"Tushare init failed: {e}")
                self.ts_pro = None
        
        if not self.ak_available:
            logger.warning("AkShare not available, some features will be limited")
        if not self.ts_available:
            logger.warning("Tushare not available, some features will be limited")
    
    # ===== 板块数据 =====
    
    def get_industry_spot(self, force_refresh: bool = False) -> pd.DataFrame:
        """
        获取板块快照（涨跌幅、成交额、资金流向）
        
        Args:
            force_refresh: 是否强制刷新
        
        Returns:
            板块快照数据
        """
        cache_key = "industry_spot"
        
        # 检查缓存
        if not force_refresh:
            cached = self.cache.get(cache_key)
            if cached is not None:
                logger.info("Using cached industry spot data")
                return cached
        
        # 获取数据
        try:
            if self.ak_available:
                logger.info("Fetching industry spot from AkShare")
                df = ak.stock_board_industry_spot_em()
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    '板块名称': 'industry',
                    '涨跌幅': 'return',
                    '成交额': 'volume',
                    '资金流向': 'inflow'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df
        except Exception as e:
            logger.error(f"Failed to fetch industry spot: {e}")
        
        # 返回空DataFrame
        return pd.DataFrame()
    
    def get_industry_constituents(self, industry: str) -> pd.DataFrame:
        """
        获取板块成分股
        
        Args:
            industry: 板块名称
        
        Returns:
            成分股数据
        """
        cache_key = f"industry_cons:{industry}"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info(f"Using cached constituents for {industry}")
            return cached
        
        # 获取数据
        try:
            if self.ak_available:
                logger.info(f"Fetching constituents for {industry} from AkShare")
                df = ak.stock_board_industry_cons_em(symbol=industry)
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    '股票代码': 'code',
                    '股票简称': 'name',
                    '代码': 'code',
                    '名称': 'name'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df
        except Exception as e:
            logger.error(f"Failed to fetch constituents for {industry}: {e}")
        
        return pd.DataFrame()
    
    # ===== 个股数据 =====
    
    def get_stock_spot(self, force_refresh: bool = False) -> pd.DataFrame:
        """
        获取全市场个股快照
        
        Args:
            force_refresh: 是否强制刷新
        
        Returns:
            个股快照数据
        """
        cache_key = "stock_spot"
        
        # 检查缓存
        if not force_refresh:
            cached = self.cache.get(cache_key)
            if cached is not None:
                logger.info("Using cached stock spot data")
                return cached
        
        # 获取数据
        try:
            if self.ak_available:
                logger.info("Fetching stock spot from AkShare")
                df = ak.stock_zh_a_spot_em()
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    '代码': 'code',
                    '名称': 'name',
                    '涨跌幅': 'return',
                    '成交额': 'volume',
                    '换手率': 'turnover',
                    '主力净流入': 'inflow'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df
        except Exception as e:
            logger.error(f"Failed to fetch stock spot: {e}")
        
        return pd.DataFrame()
    
    def get_stock_daily(self, code: str, days: int = 10) -> pd.DataFrame:
        """
        获取个股日线数据
        
        Args:
            code: 股票代码
            days: 天数
        
        Returns:
            日线数据
        """
        cache_key = f"stock_daily:{code}:{days}"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info(f"Using cached daily data for {code}")
            return cached
        
        # 获取数据
        try:
            if self.ts_available:
                logger.info(f"Fetching daily data for {code} from Tushare")
                pro = (self.ts_pro or ts.pro_api())
                
                # 计算日期范围
                end_date = datetime.now().strftime('%Y%m%d')
                start_date = (datetime.now() - timedelta(days=days*2)).strftime('%Y%m%d')
                
                df = pro.daily(ts_code=f'{code}.SH' if code.startswith('6') else f'{code}.SZ',
                              start_date=start_date, end_date=end_date)
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    'ts_code': 'code',
                    'trade_date': 'date',
                    'open': 'open',
                    'close': 'close',
                    'high': 'high',
                    'low': 'low',
                    'vol': 'volume',
                    'amount': 'amount'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df.head(days)
        except Exception as e:
            logger.error(f"Failed to fetch daily data for {code}: {e}")
        
        return pd.DataFrame()
    
    def get_stock_intraday(self, code: str) -> pd.DataFrame:
        """
        获取个股分钟数据
        
        Args:
            code: 股票代码
        
        Returns:
            分钟数据
        """
        cache_key = f"stock_intraday:{code}"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info(f"Using cached intraday data for {code}")
            return cached
        
        # 获取数据
        try:
            if self.ak_available:
                logger.info(f"Fetching intraday data for {code} from AkShare")
                df = ak.stock_zh_a_hist_min_em(symbol=code, period=1, start_date='')
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    '时间': 'time',
                    '开盘': 'open',
                    '收盘': 'close',
                    '最高': 'high',
                    '最低': 'low',
                    '成交量': 'volume'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df
        except Exception as e:
            logger.error(f"Failed to fetch intraday data for {code}: {e}")
        
        return pd.DataFrame()
    
    # ===== 资金数据 =====
    
    def get_moneyflow(self, code: str = None) -> pd.DataFrame:
        """
        获取资金流向
        
        Args:
            code: 股票代码，None表示全市场
        
        Returns:
            资金流向数据
        """
        if code is None:
            cache_key = "moneyflow:all"
        else:
            cache_key = f"moneyflow:{code}"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info(f"Using cached moneyflow data")
            return cached
        
        # 获取数据
        try:
            if self.ts_available:
                logger.info(f"Fetching moneyflow from Tushare")
                pro = (self.ts_pro or ts.pro_api())
                
                if code:
                    df = pro.moneyflow(ts_code=f'{code}.SH' if code.startswith('6') else f'{code}.SZ')
                else:
                    df = pro.moneyflow()
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    'ts_code': 'code',
                    'trade_date': 'date',
                    'buy_elv_vol': 'buy_volume',
                    'buy_elv_amount': 'buy_amount',
                    'sell_elv_vol': 'sell_volume',
                    'sell_elv_amount': 'sell_amount',
                    'net_mf_vol': 'net_volume',
                    'net_mf_amount': 'net_amount'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df
        except Exception as e:
            logger.error(f"Failed to fetch moneyflow: {e}")
        
        return pd.DataFrame()
    
    def get_north_fund(self) -> pd.DataFrame:
        """
        获取北向资金
        
        Returns:
            北向资金数据
        """
        cache_key = "north_fund"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info("Using cached north fund data")
            return cached
        
        # 获取数据
        try:
            if self.ts_available:
                logger.info("Fetching north fund from Tushare")
                pro = (self.ts_pro or ts.pro_api())
                df = pro.fund_holdings()
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    'ann_date': 'date',
                    'symbol': 'code',
                    'name': 'name',
                    'shares': 'shares',
                    'market_cap': 'market_cap',
                    'hold_ratio': 'hold_ratio'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df
        except Exception as e:
            logger.error(f"Failed to fetch north fund: {e}")
        
        return pd.DataFrame()
    
    # ===== ETF数据 =====
    
    def get_etf_spot(self) -> pd.DataFrame:
        """
        获取ETF快照
        
        Returns:
            ETF快照数据
        """
        cache_key = "etf_spot"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info("Using cached ETF spot data")
            return cached
        
        # 获取数据
        try:
            if self.ak_available:
                logger.info("Fetching ETF spot from AkShare")
                df = ak.fund_etf_spot_em()
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    '代码': 'code',
                    '名称': 'name',
                    '涨跌幅': 'return',
                    '成交额': 'volume'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df
        except Exception as e:
            logger.error(f"Failed to fetch ETF spot: {e}")
        
        return pd.DataFrame()
    
    def get_etf_history(self, code: str, days: int = 5) -> pd.DataFrame:
        """
        获取ETF历史数据
        
        Args:
            code: ETF代码
            days: 天数
        
        Returns:
            ETF历史数据
        """
        cache_key = f"etf_history:{code}:{days}"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info(f"Using cached ETF history for {code}")
            return cached
        
        # 获取数据
        try:
            if self.ak_available:
                logger.info(f"Fetching ETF history for {code} from AkShare")
                df = ak.fund_etf_hist(symbol=code, period='daily', start_date='')
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    '日期': 'date',
                    '开盘': 'open',
                    '收盘': 'close',
                    '最高': 'high',
                    '最低': 'low',
                    '成交量': 'volume',
                    '成交额': 'amount'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df.head(days)
        except Exception as e:
            logger.error(f"Failed to fetch ETF history for {code}: {e}")
        
        return pd.DataFrame()
    
    # ===== 概念/板块通用成分获取 =====

    def get_concept_constituents(self, concept: str) -> pd.DataFrame:
        """
        获取概念板块成分股（东方财富 概念板块）
        Args:
            concept: 概念名称
        Returns:
            成分股 DataFrame(code,name)
        """
        try:
            if self.ak_available and hasattr(ak, 'stock_board_concept_cons_em'):
                df = ak.stock_board_concept_cons_em(symbol=concept)
                df = self._standardize_columns(df, {
                    '股票代码': 'code',
                    '股票简称': 'name',
                    '代码': 'code',
                    '名称': 'name'
                })
                return df
        except Exception as e:
            logger.error(f"Failed to fetch concept constituents for {concept}: {e}")
        return pd.DataFrame()

    def _get_all_board_names(self) -> Dict[str, List[str]]:
        """
        获取可用的行业/概念名称列表
        Returns:
            {"industry": [...], "concept": [...]} 
        """
        names = {"industry": [], "concept": []}
        try:
            if self.ak_available and hasattr(ak, 'stock_board_industry_name_em'):
                ind = ak.stock_board_industry_name_em()
                col = '板块名称' if '板块名称' in ind.columns else (ind.columns[0] if len(ind.columns) else None)
                if col:
                    names["industry"] = list(ind[col].dropna().astype(str).unique())
        except Exception:
            pass
        try:
            if self.ak_available and hasattr(ak, 'stock_board_concept_name_em'):
                con = ak.stock_board_concept_name_em()
                col = '概念名称' if '概念名称' in con.columns else (con.columns[0] if len(con.columns) else None)
                if col:
                    names["concept"] = list(con[col].dropna().astype(str).unique())
        except Exception:
            pass
        return names

    def _fuzzy_match_name(self, name: str) -> str:
        """对输入的板块/概念名称做模糊匹配，返回最接近的名称或原名"""
        import difflib
        all_names = self._get_all_board_names()
        candidates = all_names.get("industry", []) + all_names.get("concept", [])
        if not candidates:
            return name
        matches = difflib.get_close_matches(name, candidates, n=1, cutoff=0.6)
        return matches[0] if matches else name

    def get_board_constituents(self, name: str) -> pd.DataFrame:
        """
        通用板块/概念 成分股，按顺序尝试：行业 -> 概念；若失败则做模糊匹配重试
        """
        df = self.get_industry_constituents(name)
        if df is not None and not df.empty:
            return df
        df = self.get_concept_constituents(name)
        if df is not None and not df.empty:
            return df
        # fuzzy retry
        matched = self._fuzzy_match_name(name)
        if matched and matched != name:
            df = self.get_industry_constituents(matched)
            if df is not None and not df.empty:
                return df
            df = self.get_concept_constituents(matched)
            if df is not None and not df.empty:
                return df
        return pd.DataFrame()

    # ===== 新闻数据 =====
    
    def get_news(self, keyword: str = None, limit: int = 50) -> pd.DataFrame:
        """
        获取新闻热点
        
        Args:
            keyword: 关键词
            limit: 限制数量
        
        Returns:
            新闻数据
        """
        cache_key = f"news:{keyword}:{limit}" if keyword else f"news:all:{limit}"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info(f"Using cached news data")
            return cached
        
        # 获取数据
        try:
            if self.ak_available:
                logger.info(f"Fetching news from AkShare")
                df = ak.stock_news_em(symbol=keyword) if keyword else ak.stock_news_em()
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    '时间': 'time',
                    '标题': 'title',
                    '内容': 'content',
                    '来源': 'source'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df.head(limit)
        except Exception as e:
            logger.error(f"Failed to fetch news: {e}")
        
        return pd.DataFrame()
    
    # ===== 龙虎榜 =====
    
    def get_top_holders(self, code: str) -> pd.DataFrame:
        """
        获取龙虎榜数据
        
        Args:
            code: 股票代码
        
        Returns:
            龙虎榜数据
        """
        cache_key = f"top_holders:{code}"
        
        # 检查缓存
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info(f"Using cached top holders for {code}")
            return cached
        
        # 获取数据
        try:
            if self.ts_available:
                logger.info(f"Fetching top holders for {code} from Tushare")
                pro = (self.ts_pro or ts.pro_api())
                df = pro.top10_holders(ts_code=f'{code}.SH' if code.startswith('6') else f'{code}.SZ')
                
                # 标准化列名
                df = self._standardize_columns(df, {
                    'ann_date': 'date',
                    'holder_name': 'holder',
                    'hold_amount': 'amount',
                    'hold_ratio': 'ratio'
                })
                
                # 存入缓存
                self.cache.set(cache_key, df, level="memory")
                return df
        except Exception as e:
            logger.error(f"Failed to fetch top holders for {code}: {e}")
        
        return pd.DataFrame()
    
    # ===== 辅助方法 =====
    
    def _standardize_columns(self, df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
        """
        标准化列名
        
        Args:
            df: 原始数据框
            column_mapping: 列名映射
        
        Returns:
            标准化后的数据框
        """
        if df.empty:
            return df
        
        # 找到存在的列并重命名
        rename_dict = {}
        for old_name, new_name in column_mapping.items():
            if old_name in df.columns:
                rename_dict[old_name] = new_name
        
        return df.rename(columns=rename_dict)
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        return self.cache.get_stats()
    
    def clear_cache(self, level: str = "all") -> None:
        """清空缓存"""
        self.cache.clear(level=level)
        logger.info(f"Cache cleared (level={level})")

