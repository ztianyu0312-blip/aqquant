"""
简单调度运行脚本

用法：
  python examples/news_schedule_runner.py            # 每30分钟更新一次，15:30落盘日报
  python examples/news_schedule_runner.py --once    # 只运行一次更新（近3天）
  python examples/news_schedule_runner.py --once --report  # 运行一次并落盘一份日报

参数：
  --interval  分钟数，默认 30
  --time      每日报告时间，默认 15:30
  --days      回溯天数，默认 3
  --sources   逗号分隔数据源，如 cninfo,cailianpress,eastmoney,sina
"""
from __future__ import annotations
import argparse
import time
import sys

from aqquant.news.scheduler import start_scheduler, stop_scheduler, run_once


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--once', action='store_true', help='只运行一次更新')
    p.add_argument('--report', action='store_true', help='与 --once 配合，落盘一份日报')
    p.add_argument('--interval', type=int, default=30, help='更新间隔（分钟）')
    p.add_argument('--time', type=str, default='15:30', help='每日报告时间 HH:MM')
    p.add_argument('--days', type=int, default=3, help='回溯天数')
    p.add_argument('--sources', type=str, default='', help='逗号分隔数据源：cninfo,cailianpress,eastmoney,sina')
    return p.parse_args()


def main():
    args = parse_args()
    sources = None
    if args.sources:
        sources = [s.strip() for s in args.sources.split(',') if s.strip()]

    if args.once:
        run_once(days=args.days, sources=sources, write_report=args.report)
        return 0

    stop = start_scheduler(update_interval_minutes=args.interval, report_time=args.time, days=args.days, sources=sources)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop()
    return 0


if __name__ == '__main__':
    sys.exit(main())





















