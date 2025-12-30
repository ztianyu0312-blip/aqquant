"""
AQQuant GUI launcher

Console script entrypoint: `aqquant-app`

Usage:
  # default port 8501
  aqquant-app

  # specify port
  aqquant-app --port 8502

  # or run manually
  python -m streamlit run aqquant/ui/app.py
"""
from __future__ import annotations
import argparse
import os
import subprocess
import sys
from pathlib import Path


def cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aqquant-app", description="Launch AQQuant Streamlit GUI")
    parser.add_argument("--port", type=int, default=int(os.environ.get("AQQUANT_PORT", 8501)), help="HTTP port (default: 8501)")
    parser.add_argument("--address", type=str, default=os.environ.get("AQQUANT_ADDR", "0.0.0.0"), help="Bind address (default: 0.0.0.0)")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode (no browser auto-open)")
    args = parser.parse_args(argv)

    app_path = Path(__file__).with_name("app.py").resolve()
    if not app_path.exists():
        print(f"[ERROR] app not found: {app_path}")
        return 1

    cmd = [
        sys.executable, "-m", "streamlit", "run", str(app_path),
        "--server.port", str(args.port),
        "--server.address", str(args.address),
    ]
    if args.headless:
        cmd += ["--server.headless", "true"]

    print("[AQQuant] Launching GUI:")
    print(" ", " ".join(cmd))
    try:
        return subprocess.call(cmd)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(cli())


