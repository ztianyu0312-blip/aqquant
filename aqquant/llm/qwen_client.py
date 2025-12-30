"""DashScope (Qwen) client with dual-channel compatibility.

This module provides a unified `qwen_chat` function that can call the Qwen model
via two different client libraries:
1. OpenAI-compatible SDK (`openai` package) - Primary
2. Native DashScope SDK (`dashscope` package) - Fallback

It will try the OpenAI-compatible way first, and if it fails, it will
automatically fall back to the native DashScope SDK.

Teaching notes / key knowledge points:
1) API Abstraction & Fallback: Provides a single interface for multiple underlying
   implementations, increasing reliability. If one channel is down or a package
   is missing, the other can take over.
2) OpenAI-compatible API: A common industry pattern where services expose an
   API that mimics OpenAI's, allowing use of the same client tools.
3) Native SDK: Vendor-specific library that may offer more features or better
   performance for that vendor's services.
4) Optional Dependencies: The code gracefully handles cases where `openai` or
   `dashscope` might not be installed.

Env vars:
- DASHSCOPE_API_KEY: required
- DASHSCOPE_BASE_URL: optional (for openai-compatible mode)
- DASHSCOPE_MODEL: optional (default qwen-plus)
"""

from __future__ import annotations

import os
import logging
from typing import List, Dict, Optional

# Setup a logger for this module to see which channel is being used.
logger = logging.getLogger(__name__)


def _call_with_openai_sdk(
    messages: List[Dict[str, str]],
    api_key: str,
    model: str,
    base_url: str,
    temperature: float,
    max_tokens: int,
    timeout_sec: float,
) -> str:
    """Channel 1: Use OpenAI-compatible SDK."""
    try:
        from openai import OpenAI
    except ImportError:
        raise RuntimeError("openai package not installed, cannot use OpenAI-compatible channel")

    client = OpenAI(api_key=api_key, base_url=base_url)
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout_sec,
    )
    return resp.choices[0].message.content or ""


def _call_with_dashscope_sdk(
    messages: List[Dict[str, str]],
    api_key: str,
    model: str,
    temperature: float,
) -> str:
    """Channel 2: Use native DashScope SDK."""
    try:
        from dashscope import Generation
    except ImportError:
        raise RuntimeError("dashscope package not installed, cannot use native SDK channel")

    # Note: DashScope SDK does not have a direct timeout parameter in `call`.
    # Timeout needs to be handled by the caller if needed (e.g., with signal or threads).
    response = Generation.call(
        api_key=api_key,
        model=model,
        messages=messages,
        result_format="message",
        temperature=temperature,
    )

    if response.status_code == 200:
        return response.output.choices[0].message.content or ""
    else:
        raise RuntimeError(
            f"DashScope SDK error: code={response.code}, msg={response.message}"
        )


def qwen_chat(
    messages: List[Dict[str, str]],
    *,
    model: Optional[str] = None,
    temperature: float = 0.2,
    max_tokens: int = 1200,
    timeout_sec: float = 20.0,
) -> str:
    """Call Qwen chat completion with fallback and return text.

    Tries OpenAI-compatible SDK first, then falls back to native DashScope SDK.
    Raises exception on failure; caller should handle final fallback (e.g. to template).
    """

    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise RuntimeError("DASHSCOPE_API_KEY is not set")

    # --- Get shared configs ---
    final_model = model or os.getenv("DASHSCOPE_MODEL", "qwen-plus")

    # --- Channel 1: OpenAI-compatible (Primary) ---
    try:
        logger.info("Attempting call with OpenAI-compatible SDK...")
        base_url = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        return _call_with_openai_sdk(
            messages=messages,
            api_key=api_key,
            model=final_model,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_sec=timeout_sec,
        )
    except Exception as e1:
        logger.warning(f"OpenAI-compatible SDK failed: {e1}")

        # --- Channel 2: DashScope SDK (Fallback) ---
        try:
            logger.info("Falling back to native DashScope SDK...")
            return _call_with_dashscope_sdk(
                messages=messages,
                api_key=api_key,
                model=final_model,
                temperature=temperature,
            )
        except Exception as e2:
            logger.error(f"Native DashScope SDK also failed: {e2}")
            # Both channels failed, raise a final error for the caller to handle.
            raise RuntimeError(f"Both API channels failed. Primary error: {e1}; Fallback error: {e2}")
