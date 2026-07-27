"""实时日志流捕获服务"""
import asyncio
import json
import logging
import sys
from collections import deque
from datetime import datetime

# 环形缓冲区：保留最近 500 条日志
MAX_LOG_ENTRIES = 500
log_buffer: deque[dict] = deque(maxlen=MAX_LOG_ENTRIES)

# SSE 订阅者队列
subscribers: list[asyncio.Queue] = []

# 原始 stdout/stderr，用于恢复
_original_stdout = sys.stdout
_original_stderr = sys.stderr

# 主事件循环引用（用于从后台线程安全推送）
_main_loop: asyncio.AbstractEventLoop | None = None


class StreamLogHandler(logging.Handler):
    """自定义日志处理器：同时写入环形缓冲区并推送 SSE 订阅者"""

    def __init__(self):
        super().__init__(logging.DEBUG)

    def emit(self, record):
        log_entry = self._format_entry(record)
        log_buffer.append(log_entry)
        # 通过主事件循环推送（线程安全）
        if _main_loop is not None:
            _main_loop.call_soon_threadsafe(self._push_to_subscribers, log_entry)

    def _push_to_subscribers(self, log_entry):
        """在主事件循环线程中执行推送"""
        dead = []
        for q in subscribers:
            try:
                q.put_nowait(log_entry)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            if q in subscribers:
                subscribers.remove(q)

    def _format_entry(self, record: logging.LogRecord) -> dict:
        return {
            "time": datetime.now().strftime("%H:%M:%S"),
            "level": record.levelname,
            "name": record.name,
            "message": record.getMessage(),
        }


_stdout_logger = logging.getLogger("stdout")
_stderr_logger = logging.getLogger("stderr")


class StdoutRedirector:
    """重定向 sys.stdout/sys.stderr 到 logging"""

    def __init__(self, logger: logging.Logger, original_stream):
        self.logger = logger
        self.original = original_stream
        self._buffer = ""

    def write(self, text: str):
        self.original.write(text)
        self._buffer += text
        if "\n" in self._buffer:
            lines = self._buffer.rstrip("\n").split("\n")
            for line in lines:
                stripped = line.rstrip()
                if stripped:
                    self.logger.info(stripped)
            self._buffer = ""

    def flush(self):
        self.original.flush()


def setup_log_stream():
    """初始化日志流捕获（在应用启动时调用）"""
    global _main_loop

    # 保存当前事件循环引用
    try:
        _main_loop = asyncio.get_running_loop()
    except RuntimeError:
        pass  # 启动阶段可能没有事件循环，subscribe() 时会补设
    # 1) 添加自定义处理器到根 logger
    handler = StreamLogHandler()
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    handler.setFormatter(formatter)
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(handler)

    # 2) 重定向 stdout/stderr 到 logging
    sys.stdout = StdoutRedirector(_stdout_logger, _original_stdout)
    sys.stderr = StdoutRedirector(_stderr_logger, _original_stderr)


def get_recent_logs() -> list[dict]:
    """获取最近的日志（用于客户端首次连接时加载）"""
    return list(log_buffer)


async def subscribe() -> asyncio.Queue:
    """订阅实时日志流，返回一个 asyncio.Queue"""
    global _main_loop
    if _main_loop is None:
        _main_loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue(maxsize=500)
    subscribers.append(queue)
    return queue


def unsubscribe(queue: asyncio.Queue):
    """取消订阅"""
    if queue in subscribers:
        subscribers.remove(queue)
