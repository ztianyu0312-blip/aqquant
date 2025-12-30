"""
A模式异常检测过滤器配置
可以定义多组过滤条件，系统会分别显示每组的筛选结果
"""
from typing import List, Dict, Any

# 基础过滤器模板
def base_filter() -> Dict[str, Any]:
    return {
        'min_price': 5.0,         # 最低价格
        'max_st_percent': 0,      # ST股最大占比(0表示不允许ST)
        'min_change_pct': -2.0,   # 最小涨跌幅(%)
        'max_change_pct': 3.0,    # 最大涨跌幅(%)
        'max_amplitude': 5.0,     # 最大振幅(%)
        'exclude_limit_up': True,  # 是否排除涨停
        'exclude_limit_down': True,  # 是否排除跌停
        'min_turnover': 0,        # 最小换手率(%)
        'max_turnover': 30,       # 最大换手率(%)
        'min_volume_ratio': 0.5,  # 最小量比
        'max_volume_ratio': 5.0,  # 最大量比
        'min_market_cap': 2e9,    # 最小市值(亿)
        'max_market_cap': 500e9,  # 最大市值(亿)
        'min_trade_amount': 1e7,  # 最小成交额(万)
        'sectors': [],            # 行业过滤(空表示全部)
        'exclude_sectors': [],    # 排除的行业
        'limit': 50,              # 最大返回数量
    }

# 默认A模式配置
A_MODE_CONFIGS = [
    {
        'name': 'A1-严格模式',
        'desc': '最严格的筛选条件，信号最少但最可靠',
        'filters': {
            'min_price': 8.0,
            'max_amplitude': 4.0,
            'min_change_pct': -1.0,
            'max_change_pct': 2.0,
            'min_turnover': 1.0,
            'min_trade_amount': 2e7,
            'limit': 30
        }
    },
    {
        'name': 'A2-平衡模式',
        'desc': '平衡信号质量和数量',
        'filters': {
            'min_price': 5.0,
            'max_amplitude': 5.0,
            'min_change_pct': -2.0,
            'max_change_pct': 3.0,
            'min_turnover': 0.5,
            'min_trade_amount': 1e7,
            'limit': 50
        }
    },
    {
        'name': 'A3-宽松模式',
        'desc': '较宽松的条件，信号较多',
        'filters': {
            'min_price': 3.0,
            'max_amplitude': 6.0,
            'min_change_pct': -3.0,
            'max_change_pct': 5.0,
            'min_turnover': 0.3,
            'min_trade_amount': 5e6,
            'limit': 80
        }
    },
    {
        'name': 'A4-尾盘异动',
        'desc': '尾盘30分钟异动',
        'filters': {
            'min_price': 5.0,
            'max_amplitude': 8.0,
            'min_change_pct': -1.0,
            'max_change_pct': 5.0,
            'min_turnover': 0.8,
            'min_volume_ratio': 1.5,
            'min_trade_amount': 1e7,
            'limit': 50
        }
    },
    {
        'name': 'A5-小盘股',
        'desc': '小盘股机会',
        'filters': {
            'min_price': 3.0,
            'max_market_cap': 50e9,
            'min_change_pct': -3.0,
            'max_change_pct': 5.0,
            'min_turnover': 1.0,
            'min_volume_ratio': 1.2,
            'limit': 50
        }
    },
    {
        'name': 'A6-机构票',
        'desc': '机构资金介入',
        'filters': {
            'min_price': 10.0,
            'min_market_cap': 30e9,
            'max_market_cap': 200e9,
            'min_change_pct': -2.0,
            'max_change_pct': 3.0,
            'min_turnover': 2.0,
            'min_trade_amount': 3e7,
            'limit': 40
        }
    },
    {
        'name': 'A7-超跌反弹',
        'desc': '超跌后的反弹机会',
        'filters': {
            'min_price': 5.0,
            'min_change_pct': -10.0,
            'max_change_pct': 0.0,
            'max_amplitude': 8.0,
            'min_turnover': 1.5,
            'min_volume_ratio': 1.5,
            'limit': 40
        }
    },
    {
        'name': 'A8-突破形态',
        'desc': '突破关键位',
        'filters': {
            'min_price': 5.0,
            'min_change_pct': 0.0,
            'max_change_pct': 5.0,
            'max_amplitude': 8.0,
            'min_turnover': 1.2,
            'min_volume_ratio': 1.8,
            'limit': 50
        }
    }
]

def get_filter_config(name: str) -> Dict[str, Any]:
    """获取指定名称的过滤器配置"""
    for cfg in A_MODE_CONFIGS:
        if cfg['name'] == name:
            return {**base_filter(), **cfg['filters']}
    return base_filter()  # 默认返回基础配置

def get_all_configs() -> List[Dict[str, Any]]:
    """获取所有过滤器配置"""
    return [
        {**cfg, 'filters': {**base_filter(), **cfg['filters']}}
        for cfg in A_MODE_CONFIGS
    ]

# 动态添加过滤器
def add_custom_filter(name: str, desc: str, **filters):
    """
    动态添加自定义过滤器
    
    Args:
        name: 过滤器名称
        desc: 描述
        **filters: 过滤条件，覆盖默认值
    """
    global A_MODE_CONFIGS
    
    # 检查是否已存在同名过滤器
    for i, cfg in enumerate(A_MODE_CONFIGS):
        if cfg['name'] == name:
            A_MODE_CONFIGS[i] = {
                'name': name,
                'desc': desc,
                'filters': {**base_filter(), **filters}
            }
            return
    
    # 添加新过滤器
    A_MODE_CONFIGS.append({
        'name': name,
        'desc': desc,
        'filters': {**base_filter(), **filters}
    })






