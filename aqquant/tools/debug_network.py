"""
详细的网络诊断工具 - 逐个测试每个网络端点
"""
from __future__ import annotations
import os
import time
import requests
from typing import Dict, Any

from aqquant.config.endpoints import ENDPOINTS
from aqquant.utils.net import clear_proxies, HEADERS

def test_single_url(name: str, url: str, timeout: int = 8) -> Dict[str, Any]:
    """测试单个 URL，返回详细的诊断信息"""
    print(f"\n[TEST] {name}")
    print(f"  URL: {url[:100]}...")
    
    result = {
        "name": name,
        "url": url,
        "status": "unknown",
        "error": None,
        "response_time": None,
        "response_size": 0,
        "response_status": None,
    }
    
    try:
        start = time.time()
        # 不使用代理直连
        r = requests.get(
            url, 
            headers=HEADERS, 
            timeout=timeout, 
            proxies={"http": None, "https": None}
        )
        elapsed = time.time() - start
        result["response_time"] = elapsed
        result["response_status"] = r.status_code
        result["response_size"] = len(r.content)
        
        r.raise_for_status()
        
        # 尝试解析 JSON
        try:
            obj = r.json()
            result["status"] = "ok"
            # 检查数据结构
            if isinstance(obj, dict):
                if obj.get("data") and obj["data"].get("diff"):
                    result["data_rows"] = len(obj["data"]["diff"])
                    print(f"  ✓ OK ({elapsed:.2f}s, {result['response_size']} bytes, {result['data_rows']} rows)")
                else:
                    result["status"] = "empty_data"
                    print(f"  ⚠ Empty data ({elapsed:.2f}s, {result['response_size']} bytes)")
            else:
                result["status"] = "invalid_json"
                print(f"  ✗ Invalid JSON structure ({elapsed:.2f}s)")
        except Exception as e:
            result["status"] = "json_error"
            result["error"] = str(e)
            print(f"  ✗ JSON parse error: {e}")
            
    except requests.exceptions.Timeout:
        result["status"] = "timeout"
        result["error"] = f"Timeout after {timeout}s"
        print(f"  ✗ TIMEOUT ({timeout}s)")
    except requests.exceptions.ConnectionError as e:
        result["status"] = "connection_error"
        result["error"] = str(e)
        print(f"  ✗ CONNECTION ERROR: {e}")
    except requests.exceptions.HTTPError as e:
        result["status"] = "http_error"
        result["error"] = f"HTTP {r.status_code}"
        print(f"  ✗ HTTP ERROR: {r.status_code}")
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
        print(f"  ✗ ERROR: {e}")
    
    return result


def main():
    print("=" * 80)
    print("AQQUANT NETWORK DIAGNOSTICS")
    print("=" * 80)
    
    # 打印环境信息
    print("\n[ENV] Proxy settings:")
    for k in ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "all_proxy", "no_proxy"]:
        v = os.environ.get(k)
        if v:
            print(f"  {k}: {v}")
    
    # 清除代理
    print("\n[ACTION] Clearing proxies...")
    clear_proxies()
    
    # 测试各个端点
    print("\n" + "=" * 80)
    print("TESTING ENDPOINTS")
    print("=" * 80)
    
    results = []
    
    # 1. 市场快照
    if "market_clist" in ENDPOINTS:
        spec = ENDPOINTS["market_clist"]
        url = spec["url"].format(pn=1, pz=50, ts=int(time.time() * 1000))
        result = test_single_url("Market Snapshot (clist/get)", url)
        results.append(result)
    
    # 2. 行业板块列表
    url = (
        "https://push2.eastmoney.com/api/qt/clist/get?"
        "pn=1&pz=500&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&"
        "fs=m%3A90+t%3A2&fields=f12,f14"
    )
    result = test_single_url("Industry Boards List", url)
    results.append(result)
    
    # 3. 行业成分
    url = (
        "https://push2.eastmoney.com/api/qt/clist/get?"
        "pn=1&pz=5000&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&"
        "fs=b%3ABK0001&fields=f12,f14"
    )
    result = test_single_url("Industry Constituents (BK0001)", url)
    results.append(result)
    
    # 4. 备用主机测试
    print("\n" + "=" * 80)
    print("TESTING FALLBACK HOSTS")
    print("=" * 80)
    
    for host in ["https://push2.eastmoney.com", "https://82.push2.eastmoney.com"]:
        url = (
            f"{host}/api/qt/clist/get?"
            "pn=1&pz=50&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&"
            "fs=m%3A0+t%3A6&fields=f12,f14"
        )
        result = test_single_url(f"Market Snapshot via {host}", url)
        results.append(result)
    
    # 总结
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    ok_count = sum(1 for r in results if r["status"] == "ok")
    error_count = sum(1 for r in results if r["status"] != "ok")
    
    print(f"\nTotal tests: {len(results)}")
    print(f"  ✓ OK: {ok_count}")
    print(f"  ✗ Failed: {error_count}")
    
    print("\nFailed tests:")
    for r in results:
        if r["status"] != "ok":
            print(f"  - {r['name']}: {r['status']}")
            if r["error"]:
                print(f"    Error: {r['error']}")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()

