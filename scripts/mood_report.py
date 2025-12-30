"""CLI: generate 龙头情绪复盘 report (Markdown).

Teaching focus:
- How to connect quant analytics output (structured facts) to LLM writing (prompt engineering)
- How to do it safely: feature flag, timeout, fallback

Usage:
  python scripts/mood_report.py --date 20250110
  python scripts/mood_report.py --date 20250110 --enable-llm

Env:
  export DASHSCOPE_API_KEY="..."
  export DASHSCOPE_MODEL="qwen-plus"   # optional
  export DASHSCOPE_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"  # optional
"""

from __future__ import annotations

import argparse
import os


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=str, default=None, help="YYYYMMDD")
    parser.add_argument("--enable-llm", action="store_true", help="Call Qwen to write the report")
    parser.add_argument("--model", type=str, default=None, help="Override model, e.g. qwen-plus")
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--out", type=str, default=None, help="Output markdown file path. If not set, print to stdout")
    args = parser.parse_args()

    # If enable_llm, key must exist.
    if args.enable_llm and not os.getenv("DASHSCOPE_API_KEY"):
        print("ERROR: DASHSCOPE_API_KEY not set, but --enable-llm is on")
        return 2

    from aqquant.llm.mood_report import generate_mood_report

    res = generate_mood_report(
        date_str=args.date,
        enable_llm=args.enable_llm,
        model=args.model,
        timeout_sec=args.timeout,
    )

    md = res["markdown"]
    meta = res["meta"]

    header = f"\n<!-- meta: {meta} -->\n"
    md_out = md + header

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(md_out)
        print(f"Wrote: {args.out}")
    else:
        print(md_out)

    if meta.get("errors"):
        print("\n[WARN] LLM errors (fell back or partially degraded):")
        for e in meta["errors"]:
            print("-", e)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

