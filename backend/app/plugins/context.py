"""插件运行上下文（PluginContext）

框架为每次插件操作创建一个上下文，内置一个可复用的 HTTP 客户端与
日志器，插件通过 ``ctx.http`` 发起请求，无需自己管理连接与超时。

用法（插件内部）::

    resp = ctx.get("/api/login", params={...})
    data = resp.json()

上下文是「一次性」的：一次登录+抓取+解析的调用链共享同一个 ctx，
用完由框架关闭（释放连接池）。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional
from urllib.parse import urljoin

import httpx

DEFAULT_TIMEOUT = 30.0
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36 iSchool-Plugin/1.0"
)


class PluginContext:
    """插件执行上下文：HTTP 客户端 + 配置 + 日志。"""

    def __init__(
        self,
        base_url: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
        timeout: float = DEFAULT_TIMEOUT,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self.base_url = (base_url or "").rstrip("/") + "/" if base_url else None
        self.config: Dict[str, Any] = dict(config or {})
        self.logger = logger or logging.getLogger("ischool.plugins")
        self.http = httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": DEFAULT_USER_AGENT},
        )

    # ── URL 处理 ────────────────────────────────────────────
    def url(self, path: str) -> str:
        """把相对路径拼到 base_url 上；已是绝对地址则原样返回。"""
        if path.startswith(("http://", "https://")):
            return path
        if not self.base_url:
            return path
        return urljoin(self.base_url, path.lstrip("/"))

    # ── 便捷请求方法 ─────────────────────────────────────────
    def request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        full = self.url(path)
        self.logger.debug("[plugin] %s %s", method, full)
        return self.http.request(method, full, **kwargs)

    def get(self, path: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", path, **kwargs)

    def apply_session(self, cookies: Dict[str, str], headers: Dict[str, str]) -> None:
        """把会话里的 cookie / header 设置到 http 客户端上，供后续请求自动携带。"""
        if cookies:
            for k, v in cookies.items():
                self.http.cookies.set(k, v)
        if headers:
            self.http.headers.update(headers)

    # ── 生命周期 ────────────────────────────────────────────
    def close(self) -> None:
        try:
            self.http.close()
        except Exception:  # noqa: BLE001 - 关闭失败不应影响主流程
            pass

    def __enter__(self) -> "PluginContext":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()
