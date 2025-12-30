"""LLM integration helpers (sidecar).

Design principles:
- Safe-by-default: no secrets in code; reads keys from env vars only.
- Non-invasive: core quant logic should work without this package.
- Graceful degradation: caller can disable LLM or fallback on failure.
"""

