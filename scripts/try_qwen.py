"""Quick smoke test for DashScope (Qwen) OpenAI-compatible endpoint.

Usage:
  export DASHSCOPE_API_KEY="..."
  python scripts/try_qwen.py

Notes:
- This script reads the API key ONLY from environment variables.
- It is safe to commit (no secrets inside).
"""

import os
import sys


def main() -> int:
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("ERROR: DASHSCOPE_API_KEY is not set.\n" "Set it first, e.g.:\n  export DASHSCOPE_API_KEY=\"...\"\n")
        return 2

    try:
        from openai import OpenAI
    except Exception as e:
        print(
            "ERROR: openai python package not available.\n"
            "Install it with:\n  pip install -U openai\n\n"
            f"Import error: {e}"
        )
        return 3

    base_url = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    model = os.getenv("DASHSCOPE_MODEL", "qwen-plus")

    client = OpenAI(api_key=api_key, base_url=base_url)

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是一个严谨的助手，用中文回答。"},
                {"role": "user", "content": "返回一句话：DashScope Qwen API 调用成功"},
            ],
            temperature=0.1,
        )
        print(resp.choices[0].message.content)
        return 0
    except Exception as e:
        print("ERROR: request failed:")
        print(e)
        print("\nTips:")
        print("- Check DASHSCOPE_API_KEY is valid")
        print("- Check base_url:", base_url)
        print("- If you are using intl region, set:")
        print('  export DASHSCOPE_BASE_URL="https://dashscope-intl.aliyuncs.com/compatible-mode/v1"')
        return 4


if __name__ == "__main__":
    raise SystemExit(main())

