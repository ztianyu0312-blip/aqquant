"""
量化工具配置文件
"""

# 常用板块列表
SECTORS = {
    '电子': '电子',
    '医药': '医药生物',
    '金融': '非银金融',
    '房地产': '房地产',
    '消费': '食品饮料',
    '化工': '化学制品',
    '机械': '机械设备',
    '汽车': '汽车',
    '钢铁': '钢铁',
    '煤炭': '煤炭',
}

# 筛选条件预设
FILTER_PRESETS = {
    '强势股': {
        'min_inflow': 1,      # 净流入>1亿
        'min_increase': 2,    # 涨幅>2%
    },
    '低吸机会': {
        'min_inflow': 0.5,    # 净流入>0.5亿
        'max_increase': -2,   # 跌幅>-2%
    },
    '温和上升': {
        'min_inflow': 0.2,    # 净流入>0.2亿
        'min_increase': 0,    # 涨幅>0%
        'max_increase': 3,    # 涨幅<3%
    },
}

# 显示设置
DISPLAY_SETTINGS = {
    'top_n': 10,              # 默认显示前N条
    'decimal_places': 2,      # 小数位数
    'use_emoji': True,        # 是否使用emoji
}

# 数据导出设置
EXPORT_SETTINGS = {
    'format': 'csv',          # 导出格式: csv, excel
    'encoding': 'utf-8-sig',  # 编码
    'include_columns': [      # 导出列
        '代码', '名称', '最新价', '涨跌幅', 
        '主力净流入', '主力净流入占比', '成交量'
    ]
}


