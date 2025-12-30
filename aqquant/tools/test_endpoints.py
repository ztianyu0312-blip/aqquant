from __future__ import annotations
import time
import json
import re
import os
from typing import Dict, Any
import requests

from aqquant.config.endpoints import ENDPOINTS

HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"}

def _fill(url: str, defaults: Dict[str, Any]) -> str:
    ts = str(int(time.time() * 1000))
    data = {"ts": ts}
    data.update(defaults or {})
    return url.format(**data)


def _fetch(name: str, url: str) -> Dict[str, Any]:
    try:
        r = requests.get(url, headers=HEADERS, timeout=8)
        text = r.text.strip()
        meta = {
            "name": name,
            "status": r.status_code,
            "length": len(text),
            "ok": r.ok,
            "url": url,
        }
        # JSONP? 切壳
        m = re.match(r'^[a-zA-Z_\$][\w\$]*\((.*)\)\;?$', text)
        if m:
            try:
                data = json.loads(m.group(1))
                meta["parsed"] = True
                meta["keys"] = list(data.keys())[:5]
            except Exception:
                meta["parsed"] = False
        else:
            try:
                data = r.json()
                meta["parsed"] = True
                meta["keys"] = list(data.keys())[:5]
            except Exception:
                meta["parsed"] = False
        return meta
    except requests.exceptions.ProxyError as e:
        return {"name": name, "status": None, "ok": False, "error": f"ProxyError: {e}", "url": url}
    except Exception as e:
        return {"name": name, "status": None, "ok": False, "error": f"{type(e).__name__}: {e}", "url": url}


def main():
    # 打印关键环境变量（用于诊断代理）
    env = {k: os.environ.get(k) for k in ["HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY","http_proxy","https_proxy","all_proxy","no_proxy"]}
    print("ENV:", env)

    results = []
    for key, spec in ENDPOINTS.items():
        url = _fill(spec["url"], spec.get("defaults", {}))
        meta = _fetch(key, url)
        results.append(meta)
        print(f"\n[{key}] status={meta.get('status')} ok={meta.get('ok')} len={meta.get('length')} parsed={meta.get('parsed')} keys={meta.get('keys')}\n  url={meta.get('url')}\n  error={meta.get('error')}")

    # 简洁汇总
    ok_cnt = sum(1 for m in results if m.get("ok"))
    print(f"\nSUMMARY: {ok_cnt}/{len(results)} endpoints OK")


if __name__ == "__main__":
    main()


