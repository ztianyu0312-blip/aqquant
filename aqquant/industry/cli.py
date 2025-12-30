"""
命令行工具 - 快速输出今日主线/龙头/潜伏股 (MVP)

用法:
  python -m aqquant.industry.cli --top 8 --min-strength 5 --refresh

依赖:
  pip install akshare pandas numpy
  (可选) pip install tushare && export TUSHARE_TOKEN=xxx
"""

import argparse
import json
from datetime import datetime

from .theme_mining import ThemeMiningEngine


def main():
    parser = argparse.ArgumentParser(description="AQQuant 题材主线挖掘 CLI")
    parser.add_argument("--top", type=int, default=10, help="返回主线数量")
    parser.add_argument("--min-strength", type=float, default=5.0, help="最小强势度阈值(0-10)")
    parser.add_argument("--refresh", action="store_true", help="强制刷新数据")
    parser.add_argument("--json", action="store_true", help="以JSON格式输出")
    parser.add_argument("--theme", type=str, default=None, help="直接按名称查询某个板块/概念")
    args = parser.parse_args()

    engine = ThemeMiningEngine()

    # 单主题查询模式
    if args.theme:
        detail = engine.get_theme_detail(args.theme)
        if args.json:
            print(json.dumps(detail, ensure_ascii=False, indent=2, default=str))
            return
        if 'error' in detail:
            print(f"[ERROR] {detail['error']}")
            return
        print("\n=== AQQuant 主线详情 ===")
        print(f"主线: {detail['name']}  强度: {detail['strength']:.1f}/10  3日涨幅: {detail['return_3d']:.1f}%  净流入: {detail['inflow']:,.0f}")
        if detail.get('leaders'):
            print("  龙头:")
            for l in detail['leaders']:
                print(f"    - {l['name']}({l['code']}) 强度{l['strength']:.1f} 涨幅{l['return']:.1f}% 流入{l['inflow']:/>10.0f}")
        if detail.get('followers'):
            print("  跟风:")
            for f in detail['followers']:
                print(f"    - {f['name']}({f['code']}) 强度{f['strength']:.1f} 涨幅{f['return']:.1f}% 流入{f['inflow']:/>10.0f}")
        if detail.get('lurkers'):
            print("  潜伏:")
            for s in detail['lurkers']:
                print(f"    - {s['name']}({s['code']}) 强度{s['strength']:.1f} 涨幅{s['return']:.1f}% 流入{s['inflow']:/>10.0f} 换手{s.get('turnover', 0):.2f}%")
        print(f"  事件: {detail.get('events', '资金驱动')}")
        return

    # Top 主线模式
    data = engine.get_top_themes(top_n=args.top, min_strength=args.min_strength, force_refresh=args.refresh)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, default=str))
        return

    themes = data.get("themes", [])
    meta = data.get("meta", {})

    print("\n=== AQQuant 今日主线 (MVP) ===")
    print(f"时间: {meta.get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))}")
    print(f"数量: {len(themes)}\n")

    for i, t in enumerate(themes, 1):
        print(f"[{i}] 主线: {t['name']}  强度: {t['strength']:.1f}/10  3日涨幅: {t['return_3d']:.1f}%  净流入: {t['inflow']:,.0f}")
        leaders = t.get('leaders') or []
        followers = t.get('followers') or []
        lurkers = t.get('lurkers') or []
        if leaders:
            print("  龙头:")
            for l in leaders:
                print(f"    - {l['name']}({l['code']}) 强度{l['strength']:.1f} 涨幅{l['return']:.1f}% 流入{l['inflow']:/>10.0f}")
        if followers:
            print("  跟风:")
            for f in followers:
                print(f"    - {f['name']}({f['code']}) 强度{f['strength']:.1f} 涨幅{f['return']:.1f}% 流入{f['inflow']:/>10.0f}")
        if lurkers:
            print("  潜伏:")
            for s in lurkers:
                print(f"    - {s['name']}({s['code']}) 强度{s['strength']:.1f} 涨幅{s['return']:.1f}% 流入{s['inflow']:/>10.0f} 换手{s.get('turnover', 0):.2f}%")
        print(f"  事件: {t.get('events', '资金驱动')}")
        print()


if __name__ == "__main__":
    main()

