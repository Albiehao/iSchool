"""插件注册器与发现机制

- 插件用 :func:`register_plugin` 装饰器注册（推荐），或调用 :func:`register`。
- 应用启动时调用 :func:`discover_builtin` 自动导入 ``builtin`` 包下的所有插件模块，
  触发装饰器完成注册。
- 通过 :func:`get_plugin` 按 key 拿到「插件实例」，:func:`list_metadata` 列出全部。
- :func:`list_by_category` 按分类筛选。
"""
from __future__ import annotations

import importlib
import logging
import pkgutil
import re
import threading
from typing import Dict, List, Type

from .base import BasePlugin, PluginMetadata
from .contracts import PluginCategory
from .exceptions import PluginNotFoundError

logger = logging.getLogger("ischool.plugins")

_KEY_PATTERN = re.compile(r"^[a-z0-9_]+$")

# key -> 插件类
_REGISTRY: Dict[str, Type[BasePlugin]] = {}
_lock = threading.RLock()
_discovered = False


def register(plugin_cls: Type[BasePlugin]) -> Type[BasePlugin]:
    """注册一个插件类。校验 metadata 合法性与 key 唯一性。"""
    meta = getattr(plugin_cls, "metadata", None)
    if not isinstance(meta, PluginMetadata):
        raise TypeError(f"{plugin_cls.__name__} 必须定义 metadata: PluginMetadata")
    if not _KEY_PATTERN.match(meta.key):
        raise ValueError(f"插件 key '{meta.key}' 非法，仅允许小写字母/数字/下划线")

    with _lock:
        existing = _REGISTRY.get(meta.key)
        if existing is not None and existing is not plugin_cls:
            raise ValueError(f"插件 key '{meta.key}' 已被 {existing.__name__} 占用")
        _REGISTRY[meta.key] = plugin_cls
    logger.info("[plugins] registered: %s (%s) [%s]", meta.key, meta.name, meta.category.value)
    return plugin_cls


def register_plugin(plugin_cls: Type[BasePlugin]) -> Type[BasePlugin]:
    """装饰器写法：``@register_plugin``。"""
    return register(plugin_cls)


def get_plugin_class(key: str) -> Type[BasePlugin]:
    cls = _REGISTRY.get(key)  # GIL-safe: dict.get 是原子操作
    if cls is None:
        raise PluginNotFoundError(f"未找到插件: {key}")
    return cls


def get_plugin(key: str) -> BasePlugin:
    """按 key 返回插件实例（每次新建，插件本身应无状态）。"""
    return get_plugin_class(key)()


def has_plugin(key: str) -> bool:
    return key in _REGISTRY  # GIL-safe: in 运算符是原子操作


def list_metadata() -> List[PluginMetadata]:
    """列出所有已注册插件的元数据（按 key 排序）。"""
    items = list(_REGISTRY.values())  # GIL-safe: list(dict.values) 在赋值前完成快照
    return sorted((c.metadata for c in items), key=lambda m: m.key)


def list_by_category(category: PluginCategory) -> List[PluginMetadata]:
    """按分类列出插件元数据。"""
    items = list(_REGISTRY.values())  # GIL-safe
    return sorted(
        (c.metadata for c in items if c.metadata.category == category),
        key=lambda m: m.key,
    )


def discover_builtin(force: bool = False) -> int:
    """导入 ``app.plugins.builtin`` 包下的所有模块以触发注册。

    返回本次发现后已注册插件总数。幂等：默认只发现一次。
    """
    global _discovered
    with _lock:
        if _discovered and not force:
            return len(_REGISTRY)

    try:
        from . import builtin  # 延迟导入，避免循环依赖
    except Exception as e:  # noqa: BLE001
        logger.warning("[plugins] 无法导入 builtin 包: %s", e)
        with _lock:
            _discovered = True
        return len(_REGISTRY)

    for mod_info in pkgutil.iter_modules(builtin.__path__):
        name = mod_info.name
        if name.startswith("_"):
            continue
        full = f"{builtin.__name__}.{name}"
        try:
            importlib.import_module(full)
        except Exception as e:  # noqa: BLE001 - 单个插件损坏不应影响其他
            logger.error("[plugins] 加载插件模块失败 %s: %s", full, e)

    with _lock:
        _discovered = True
        count = len(_REGISTRY)
    logger.info("[plugins] discovery done, %d plugin(s) registered", count)
    return count
