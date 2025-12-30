"""
Centralized settings loader for AQQuant Web.
- Reads YAML config from (priority):
  1) env AQQUANT_WEB_CONFIG
  2) ~/.aqquant/web.yaml
  3) aqquant/config/web.yaml (repo default, optional)
- Falls back to environment variables for some keys.
- Exposes cfg(*keys, default=None) helper to fetch nested config values.
"""
from __future__ import annotations
import os
from typing import Any, Dict

CONFIG: Dict[str, Any] = {}

_DEF: Dict[str, Any] = {
    "web": {
        "cache_ttl": 60,
        "prefer_db": False,
    },
    "mood": {
        "candidates": {
            "min_score": 60,
            "limit": 50,
            "turnover_min": 5.0,
            "turnover_max": 20.0,
            "float_mv_min": 30e8,
            "float_mv_max": 200e8,
        },
        "ui": {
            "board_group_rows": 50,
            "promo_group_items": 80,
        }
    },
    "promotion": {
        "days_default": 2,
        "max_top_rows": 100,
    },
    "ai": {
        "explainer_provider": "",  # dashscope|openai|doubao|""
        "model": "qwen-plus",
        "keys": {
            "dashscope": "",
            "openai": "",
            "doubao": "",
        },
        "timeout_sec": 6,
    },
}


def _load_yaml(path: str) -> Dict[str, Any]:
    try:
        import yaml  # type: ignore
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
                if isinstance(data, dict):
                    return data
    except Exception:
        return {}
    return {}


def _deep_merge(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


# Initialize CONFIG
try:
    CONFIG = _DEF
    # env path
    p_env = os.environ.get("AQQUANT_WEB_CONFIG")
    if p_env:
        CONFIG = _deep_merge(CONFIG, _load_yaml(p_env))
    # user home
    p_home = os.path.expanduser("~/.aqquant/web.yaml")
    CONFIG = _deep_merge(CONFIG, _load_yaml(p_home))
    # repo default
    here = os.path.dirname(os.path.abspath(__file__))
    p_repo = os.path.join(here, "web.yaml")
    CONFIG = _deep_merge(CONFIG, _load_yaml(p_repo))
except Exception:
    CONFIG = _DEF


def cfg(*keys: str, default: Any = None) -> Any:
    cur: Any = CONFIG
    try:
        for k in keys:
            if isinstance(cur, dict) and k in cur:
                cur = cur[k]
            else:
                return default
        return cur
    except Exception:
        return default

