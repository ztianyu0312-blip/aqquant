"""
简易定时任务：周期更新新闻题材数据 + 每日报告落盘

默认：
- 每 30 分钟 执行一次增量更新（update_news_data）
- 每天 15:30 生成当日市场报告到 ~/.aqquant/reports/YYYY-MM-DD.json

使用：
from aqquant.news.scheduler import start_scheduler, stop_scheduler
stop_fn = start_scheduler(update_interval_minutes=30, report_time="15:30", days=3)
# ... 运行中 ...
stop_fn()  # 停止

或直接运行脚本 examples/news_schedule_runner.py
"""
from __future__ import annotations
import threading
import time
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Callable, List, Optional

from aqquant.news.integrated_analysis import update_all_data, get_daily_report

logger = logging.getLogger(__name__)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s %(levelname)s [%(name)s] %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


class _SchedulerThread(threading.Thread):
    def __init__(
        self,
        update_interval_minutes: int = 30,
        report_time: str = "15:30",
        days: int = 3,
        sources: Optional[List[str]] = None,
        output_dir: Optional[str] = None,
    ):
        super().__init__(daemon=True)
        self.update_interval = max(1, int(update_interval_minutes))
        self.report_hhmm = report_time
        self.days = int(days)
        self.sources = sources
        self.stop_event = threading.Event()
        self.output_dir = os.path.expanduser(output_dir or os.path.join("~", ".aqquant", "reports"))
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        self._next_update = datetime.now()
        self._next_report = self._calc_next_report_time(datetime.now())

    def _calc_next_report_time(self, now: datetime) -> datetime:
        try:
            hh, mm = self.report_hhmm.split(":")
            target = now.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
        except Exception:
            target = now.replace(hour=15, minute=30, second=0, microsecond=0)
        if target <= now:
            target = target + timedelta(days=1)
        return target

    def _run_update(self):
        try:
            logger.info(f"[Scheduler] 执行增量更新：days={self.days}, sources={self.sources}")
            summary = update_all_data(days=self.days, sources=self.sources)
            logger.info(f"[Scheduler] 更新完成：news={summary.get('news_count')}, themes={summary.get('themes_updated')}")
        except Exception as e:
            logger.exception(f"[Scheduler] 更新失败：{e}")

    def _run_report(self):
        try:
            logger.info("[Scheduler] 生成每日报告...")
            report = get_daily_report()
            ts = datetime.now().strftime("%Y-%m-%d")
            out_path = os.path.join(self.output_dir, f"report_{ts}.json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            logger.info(f"[Scheduler] 报告已写入：{out_path}")
        except Exception as e:
            logger.exception(f"[Scheduler] 报告生成失败：{e}")

    def run(self):
        # 立即先跑一次更新
        self._run_update()
        self._next_update = datetime.now() + timedelta(minutes=self.update_interval)
        logger.info(f"[Scheduler] 下一次更新：{self._next_update.strftime('%Y-%m-%d %H:%M:%S')} ; 下一次日报：{self._next_report.strftime('%Y-%m-%d %H:%M:%S')}")
        while not self.stop_event.is_set():
            now = datetime.now()
            # 周期更新
            if now >= self._next_update:
                self._run_update()
                self._next_update = now + timedelta(minutes=self.update_interval)
                logger.info(f"[Scheduler] 下一次更新：{self._next_update.strftime('%Y-%m-%d %H:%M:%S')}")
            # 每日报告
            if now >= self._next_report:
                self._run_report()
                self._next_report = self._calc_next_report_time(now + timedelta(seconds=1))
                logger.info(f"[Scheduler] 下一次日报：{self._next_report.strftime('%Y-%m-%d %H:%M:%S')}")
            # 睡眠
            time.sleep(1)

    def stop(self):
        self.stop_event.set()


_running_thread: Optional[_SchedulerThread] = None


def start_scheduler(
    update_interval_minutes: int = 30,
    report_time: str = "15:30",
    days: int = 3,
    sources: Optional[List[str]] = None,
    output_dir: Optional[str] = None,
) -> Callable[[], None]:
    """
    启动后台定时任务线程

    Returns: 停止函数 stop()
    """
    global _running_thread
    if _running_thread is not None:
        logger.info("[Scheduler] 已在运行，无需重复启动")
        return _running_thread.stop
    t = _SchedulerThread(
        update_interval_minutes=update_interval_minutes,
        report_time=report_time,
        days=days,
        sources=sources,
        output_dir=output_dir,
    )
    _running_thread = t
    t.start()
    logger.info("[Scheduler] 已启动")
    return t.stop


def stop_scheduler() -> None:
    """停止后台定时任务线程"""
    global _running_thread
    if _running_thread is not None:
        _running_thread.stop()
        _running_thread = None
        logger.info("[Scheduler] 已停止")


def run_once(days: int = 3, sources: Optional[List[str]] = None, write_report: bool = False, output_dir: Optional[str] = None) -> None:
    """立即执行一次更新；可选生成日报"""
    try:
        summary = update_all_data(days=days, sources=sources)
        logger.info(f"[Scheduler] 手动更新完成：news={summary.get('news_count')}, themes={summary.get('themes_updated')}")
    except Exception:
        logger.exception("[Scheduler] 手动更新失败")
    if write_report:
        try:
            report = get_daily_report()
            ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")
            out_dir = os.path.expanduser(output_dir or os.path.join("~", ".aqquant", "reports"))
            Path(out_dir).mkdir(parents=True, exist_ok=True)
            out_path = os.path.join(out_dir, f"report_{ts}.json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            logger.info(f"[Scheduler] 手动报告已写入：{out_path}")
        except Exception:
            logger.exception("[Scheduler] 手动报告生成失败")





















