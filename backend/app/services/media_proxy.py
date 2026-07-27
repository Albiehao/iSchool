"""Shared HTTP connection pool for proxied HLS keys and media segments."""

from __future__ import annotations

import httpx


_client: httpx.AsyncClient | None = None


def get_media_proxy_client() -> httpx.AsyncClient:
    """Return the worker-local client used for all media proxy requests."""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=10.0, read=60.0, write=30.0, pool=10.0),
            limits=httpx.Limits(
                max_connections=100,
                max_keepalive_connections=30,
                keepalive_expiry=30.0,
            ),
            follow_redirects=True,
        )
    return _client


async def close_media_proxy_client() -> None:
    """Close the worker-local pool during application shutdown."""
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None
