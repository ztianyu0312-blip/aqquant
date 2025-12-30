"""
Eastmoney endpoints configuration (tested patterns) - 2025-12-02
说明：以下为可用且常用的东财数据端点模板（https 优先）。
- 以 {ts} 表示毫秒时间戳，{pn}/{pz}/{secid}/{bk} 等为参数占位符。
- 仅做模板管理，真正的请求在工具/诊断模块里执行并支持 NO_PROXY 直连。
"""

ENDPOINTS = {
    # 全市场实时列表（clist/get）
    "market_clist": {
        "url": (
            "https://push2.eastmoney.com/api/qt/clist/get?"
            "pn={pn}&pz={pz}&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281"
            "&fltt=2&invt=2&fid=f3&fs=m%3A0+t%3A6%2Cm%3A0+t%3A80%2C"
            "m%3A1+t%3A2%2Cm%3A1+t%3A23%2Cm%3A0+t%3A81+s%3A2048"
            "&fields=f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f10,f20,f21,f62"
        ),
        "defaults": {"pn": 1, "pz": 50},
        "desc": "全市场实时列表（现货），用于快照/热度/行业聚合",
    },
    # 个股分时（资金/分时趋势）
    "stock_trends2": {
        "url": (
            "https://push2his.eastmoney.com/api/qt/stock/trends2/get?"
            "fields1=f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13"
            "&fields2=f51,f52,f53,f54,f55,f56,f57,f58&ut=bd1d9ddb04089700cf9c27f6f7426281"
            "&ndays=1&iscr=0&secid={secid}&_={ts}"
        ),
        "defaults": {"secid": "0.300059"},
        "desc": "个股分时/资金趋势（ndays=1）",
    },
    # 龙虎榜（datacenter 新接口）
    "lhb_daily": {
        "url": (
            "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_DAILYBILLBOARD_DETAILS"
            "&columns=SECURITY_CODE,TRADE_DATE,EXPLANATION,BUY_SEAT,SELL_SEAT,NET_DEAL_AMT"
            "&filter=(TRADE_DATE%3D%27{date}%27)&pageNumber=1&pageSize=50&_={ts}"
        ),
        "defaults": {"date": "2025-12-02"},
        "desc": "龙虎榜明细（按交易日）",
    },
    # 板块资金（历史）
    "block_fflow": {
        "url": (
            "https://push2his.eastmoney.com/api/qt/stock/fflow/get?"
            "fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56,f57,f58"
            "&ut=bd1d9ddb04089700cf9c27f6f7426281&secid=90.{bk}&_={ts}"
        ),
        "defaults": {"bk": "BK1027"},
        "desc": "板块历史资金（BK代码）",
    },
    # 个股逐笔（历史明细）
    "stock_details": {
        "url": (
            "https://push2.eastmoney.com/api/qt/stock/details/get?"
            "secid={secid}&fields1=f1,f2,f3,f4,f5&fields2=f51,f52,f53,f54&_={ts}"
        ),
        "defaults": {"secid": "0.300059"},
        "desc": "个股历史逐笔（分笔成交）",
    },
}

