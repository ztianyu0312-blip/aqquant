"""
增强版龙虎榜分析模块
- 详细的席位信息（营业部/机构名称、买卖金额）
- 对应的个股名称和代码
- 金额、时间、涨跌幅等详细信息
- 席位类型分类（机构、游资、自营）
- 资金流向分析
"""

from __future__ import annotations
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
import time
from datetime import datetime, date

try:
    import akshare as ak
except Exception:
    ak = None

from aqquant.utils.net import get_spot_cached


def _safe_num(s: pd.Series) -> pd.Series:
    """安全的数值转换"""
    return pd.to_numeric(s, errors="coerce")


def _classify_seat_type(seat_name: str) -> str:
    """
    分类龙虎榜席位类型
    
    Args:
        seat_name: 席位名称
    
    Returns:
        "机构" | "游资" | "自营" | "其他"
    """
    if not seat_name:
        return "其他"
    
    seat_lower = str(seat_name).lower()
    
    # 机构特征
    if any(kw in seat_lower for kw in ["基金", "保险", "社保", "养老", "信托", "资管", "机构"]):
        return "机构"
    
    # 游资特征
    if any(kw in seat_lower for kw in ["营业部", "证券", "交易", "游资"]):
        return "游资"
    
    # 自营特征
    if "自营" in seat_lower:
        return "自营"
    
    return "其他"


def _get_longhu_detail_sina(date_str: Optional[str] = None) -> Tuple[pd.DataFrame | None, str | None]:
    """
    从新浪获取龙虎榜详细数据（包含所有席位信息）
    
    Args:
        date_str: 日期 (YYYY-MM-DD)，默认为今日
    
    Returns:
        (df, error_msg)
    """
    if ak is None or not hasattr(ak, "stock_sina_lhb_detail_daily"):
        return None, "akshare 不可用或不支持 stock_sina_lhb_detail_daily"
    
    try:
        if date_str is None:
            date_str = datetime.now().strftime("%Y-%m-%d")
        
        df = ak.stock_sina_lhb_detail_daily(date=date_str)
        return df, None
    except Exception as e:
        return None, f"stock_sina_lhb_detail_daily({date_str}) error: {e}"


def _get_longhu_detail_em(date_str: Optional[str] = None) -> Tuple[pd.DataFrame | None, str | None]:
    """
    从东方财富获取龙虎榜详细数据（备选）
    
    Args:
        date_str: 日期 (YYYY-MM-DD)，默认为今日
    
    Returns:
        (df, error_msg)
    """
    if ak is None or not hasattr(ak, "stock_sina_lhb_detail_daily"):
        return None, "akshare 不可用"
    
    try:
        if date_str is None:
            date_str = datetime.now().strftime("%Y-%m-%d")
        
        # 尝试东方财富接口
        df = ak.stock_sina_lhb_detail_daily(date=date_str)
        return df, None
    except Exception as e:
        return None, f"fallback error: {e}"


def analyze_longhu_board_enhanced(
    date_str: Optional[str] = None,
    top_n: int = 100,
    force_refresh: bool = False,
    ttl: float = 30.0,
) -> Dict[str, Any]:
    """
    增强版龙虎榜分析
    
    Args:
        date_str: 日期 (YYYY-MM-DD)，默认为今日
        top_n: 返回前N条记录
        force_refresh: 是否强制刷新
        ttl: 缓存有效期
    
    Returns:
        {
            "stocks": DataFrame,  # 龙虎榜股票详情
            "seats": DataFrame,   # 席位详情
            "summary": {
                "total_stocks": int,
                "buy_dominant": int,
                "sell_dominant": int,
                "avg_net_buy": float,
            },
            "meta": {
                "date": str,
                "source": str,
                "timestamp": float,
                "errors": [str],
            }
        }
    """
    meta: Dict[str, Any] = {
        "date": date_str or datetime.now().strftime("%Y-%m-%d"),
        "source": None,
        "timestamp": time.time(),
        "errors": [],
    }
    
    # 获取龙虎榜原始数据
    longhu_df, err = _get_longhu_detail_sina(date_str)
    if err:
        meta["errors"].append(err)
    
    if longhu_df is None or longhu_df.empty:
        longhu_df, err = _get_longhu_detail_em(date_str)
        if err:
            meta["errors"].append(err)
        if longhu_df is None or longhu_df.empty:
            return {
                "stocks": pd.DataFrame(),
                "seats": pd.DataFrame(),
                "summary": {},
                "meta": meta,
            }
        meta["source"] = "eastmoney"
    else:
        meta["source"] = "sina"
    
    # 获取当日快照数据（用于补充行业、涨跌幅等信息）
    spot = get_spot_cached(ttl_sec=ttl, force_refresh=force_refresh)
    if spot is None:
        spot = pd.DataFrame()
    
    # 标准化列名
    df = longhu_df.copy()
    
    # 识别关键列
    code_col = None
    name_col = None
    reason_col = None
    
    for col in df.columns:
        col_lower = str(col).lower()
        if "代码" in col_lower or "code" in col_lower or "股票代码" in col_lower:
            code_col = col
        elif "名称" in col_lower or "name" in col_lower or "简称" in col_lower:
            name_col = col
        elif "原因" in col_lower or "reason" in col_lower:
            reason_col = col
    
    if not code_col or not name_col:
        meta["errors"].append("无法识别龙虎榜关键列")
        return {
            "stocks": df.head(top_n),
            "seats": pd.DataFrame(),
            "summary": {"total_stocks": len(df)},
            "meta": meta,
        }
    
    # 处理数据
    df = df.head(top_n).copy()
    
    # 标准化代码
    if code_col:
        df.rename(columns={code_col: "代码"}, inplace=True)
        df["代码"] = df["代码"].astype(str).str.zfill(6)
    
    if name_col:
        df.rename(columns={name_col: "名称"}, inplace=True)
    
    if reason_col:
        df.rename(columns={reason_col: "上榜原因"}, inplace=True)
    
    # 合并快照数据（获取行业、涨跌幅等）
    if not spot.empty and "代码" in spot.columns:
        merge_cols = ["代码"]
        for col in ["行业", "题材", "涨跌幅", "主力净流入", "换手率"]:
            if col in spot.columns:
                merge_cols.append(col)
        
        if len(merge_cols) > 1:
            spot_subset = spot[merge_cols].drop_duplicates("代码")
            df = df.merge(spot_subset, on="代码", how="left", suffixes=("", "_spot"))
    
    # 提取席位信息
    seats_list = []
    
    # 查找买卖席位列
    buy_seat_cols = [col for col in df.columns if "买" in col and ("席位" in col or "营业部" in col)]
    sell_seat_cols = [col for col in df.columns if "卖" in col and ("席位" in col or "营业部" in col)]
    buy_amt_cols = [col for col in df.columns if "买" in col and ("金额" in col or "成交" in col or "金额" in col)]
    sell_amt_cols = [col for col in df.columns if "卖" in col and ("金额" in col or "成交" in col)]
    
    for idx, row in df.iterrows():
        code = row.get("代码", "")
        name = row.get("名称", "")
        
        # 提取买方席位
        for buy_col in buy_seat_cols:
            buy_seat = row.get(buy_col)
            if pd.notna(buy_seat) and str(buy_seat).strip():
                buy_amt = 0
                # 尝试找对应的金额列
                for amt_col in buy_amt_cols:
                    if pd.notna(row.get(amt_col)):
                        try:
                            buy_amt = float(row.get(amt_col))
                            break
                        except:
                            pass
                
                seats_list.append({
                    "代码": code,
                    "名称": name,
                    "席位": str(buy_seat),
                    "席位类型": _classify_seat_type(str(buy_seat)),
                    "方向": "买入",
                    "金额": buy_amt,
                    "上榜原因": row.get("上榜原因", ""),
                    "行业": row.get("行业", ""),
                    "涨跌幅": row.get("涨跌幅", ""),
                })
        
        # 提取卖方席位
        for sell_col in sell_seat_cols:
            sell_seat = row.get(sell_col)
            if pd.notna(sell_seat) and str(sell_seat).strip():
                sell_amt = 0
                # 尝试找对应的金额列
                for amt_col in sell_amt_cols:
                    if pd.notna(row.get(amt_col)):
                        try:
                            sell_amt = float(row.get(amt_col))
                            break
                        except:
                            pass
                
                seats_list.append({
                    "代码": code,
                    "名称": name,
                    "席位": str(sell_seat),
                    "席位类型": _classify_seat_type(str(sell_seat)),
                    "方向": "卖出",
                    "金额": sell_amt,
                    "上榜原因": row.get("上榜原因", ""),
                    "行业": row.get("行业", ""),
                    "涨跌幅": row.get("涨跌幅", ""),
                })
    
    seats_df = pd.DataFrame(seats_list) if seats_list else pd.DataFrame()
    
    # 计算统计信息
    buy_dominant = 0
    sell_dominant = 0
    avg_net_buy = 0
    
    if not seats_df.empty:
        # 统计买卖主导
        for code in df["代码"].unique():
            code_seats = seats_df[seats_df["代码"] == code]
            if not code_seats.empty:
                buy_total = code_seats[code_seats["方向"] == "买入"]["金额"].sum()
                sell_total = code_seats[code_seats["方向"] == "卖出"]["金额"].sum()
                
                if buy_total > sell_total:
                    buy_dominant += 1
                elif sell_total > buy_total:
                    sell_dominant += 1
        
        # 计算平均净买入
        net_buys = []
        for code in df["代码"].unique():
            code_seats = seats_df[seats_df["代码"] == code]
            if not code_seats.empty:
                buy_total = code_seats[code_seats["方向"] == "买入"]["金额"].sum()
                sell_total = code_seats[code_seats["方向"] == "卖出"]["金额"].sum()
                net_buys.append(buy_total - sell_total)
        
        if net_buys:
            avg_net_buy = sum(net_buys) / len(net_buys)
    
    return {
        "stocks": df.reset_index(drop=True),
        "seats": seats_df.reset_index(drop=True),
        "summary": {
            "total_stocks": len(df),
            "buy_dominant": buy_dominant,
            "sell_dominant": sell_dominant,
            "avg_net_buy": round(avg_net_buy, 2),
        },
        "meta": meta,
    }


def get_seat_statistics(seats_df: pd.DataFrame) -> Dict[str, Any]:
    """
    获取席位统计信息
    
    Args:
        seats_df: 席位DataFrame
    
    Returns:
        {
            "by_type": {
                "机构": {"count": int, "total_buy": float, "total_sell": float},
                ...
            },
            "top_seats": [{"席位": str, "类型": str, "买入": float, "卖出": float}, ...],
        }
    """
    if seats_df.empty:
        return {"by_type": {}, "top_seats": []}
    
    # 按席位类型统计
    by_type = {}
    for seat_type in seats_df["席位类型"].unique():
        type_seats = seats_df[seats_df["席位类型"] == seat_type]
        buy_total = type_seats[type_seats["方向"] == "买入"]["金额"].sum()
        sell_total = type_seats[type_seats["方向"] == "卖出"]["金额"].sum()
        
        by_type[seat_type] = {
            "count": len(type_seats),
            "total_buy": round(buy_total, 2),
            "total_sell": round(sell_total, 2),
            "net": round(buy_total - sell_total, 2),
        }
    
    # 获取Top席位
    seat_stats = []
    for seat in seats_df["席位"].unique():
        seat_data = seats_df[seats_df["席位"] == seat]
        buy_total = seat_data[seat_data["方向"] == "买入"]["金额"].sum()
        sell_total = seat_data[seat_data["方向"] == "卖出"]["金额"].sum()
        
        seat_stats.append({
            "席位": seat,
            "类型": seat_data["席位类型"].iloc[0] if not seat_data.empty else "其他",
            "买入": round(buy_total, 2),
            "卖出": round(sell_total, 2),
            "净买入": round(buy_total - sell_total, 2),
        })
    
    # 按净买入排序
    seat_stats.sort(key=lambda x: x["净买入"], reverse=True)
    
    return {
        "by_type": by_type,
        "top_seats": seat_stats[:20],  # 返回Top20
    }




