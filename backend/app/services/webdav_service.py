"""WebDAV 源服务：CRUD + rclone 子进程管理

设计要点：
- 每个 WebDAVSource 对应一个独立的 rclone mount 子进程，挂到 /videos/<name>
- 用模块级 dict 记录活跃进程；退出时统一清理
- 密码用 rclone obscure 处理后入库，rclone 挂载时反向解码
- 挂载参数走命令行 flag（--webdav-url / --webdav-user / --webdav-pass 等），不依赖 rclone.conf
"""
import os
import shutil
import signal
import subprocess
import threading
import time
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.webdav_source import WebDAVSource
from app.schemas.webdav_source import WebDAVSourceCreate, WebDAVSourceUpdate


# 挂载根目录（容器内一般是 /videos）
def _mount_root() -> str:
    return os.environ.get("ISCHOOL_VIDEO_DIR", "/videos")


def _mount_point(name: str) -> str:
    return os.path.join(_mount_root(), name)


# 活跃子进程表：source_id -> Popen
_processes: Dict[str, subprocess.Popen] = {}
_lock = threading.RLock()

# _is_mountpoint 结果缓存（2 秒 TTL），避免高频读 /proc/mounts
_mount_cache: Dict[str, Tuple[float, bool]] = {}


# ---------------------------------------------------------------------------
# 底层 rclone 调用
# ---------------------------------------------------------------------------

def _rclone_available() -> bool:
    return shutil.which("rclone") is not None


def obscure_password(plain: str) -> str:
    """使用 rclone obscure 生成混淆密码字符串"""
    if not plain:
        return ""
    try:
        r = subprocess.run(
            ["rclone", "obscure", plain],
            capture_output=True, text=True, timeout=10, check=True
        )
        return r.stdout.strip()
    except Exception as e:
        raise RuntimeError(f"rclone obscure 失败: {e}")


def _build_rclone_env_and_args(source: WebDAVSource) -> Tuple[List[str], dict]:
    """构造 rclone mount 的 argv 和环境变量。

    走 env 变量传参而不是命令行 flag，避免明文（obscured 也算敏感）在
    `ps aux` 里可见。每个子进程一份独立环境，互不干扰。
    """
    mount_point = _mount_point(source.name)
    args = [
        "rclone", "mount",
        "webdav:",  # remote 名字随便起，参数全由 RCLONE_CONFIG_* 提供
        mount_point,
        "--allow-non-empty",
        "--dir-cache-time=1h",
        "--poll-interval=1m",
        "--vfs-cache-mode=full",
        "--vfs-cache-max-size=2G",
        "--vfs-cache-max-age=24h",
        "--buffer-size=32M",
        "--contimeout=15s",
        "--timeout=30s",
        "--umask=022",
        "--log-level=INFO",
    ]
    if source.read_only:
        args.append("--read-only")

    env = os.environ.copy()
    # rclone 支持通过 RCLONE_CONFIG_<REMOTE>_<KEY> 环境变量凭空创建 remote
    prefix = "RCLONE_CONFIG_WEBDAV_"
    env[prefix + "TYPE"] = "webdav"
    env[prefix + "URL"] = source.url
    env[prefix + "VENDOR"] = source.vendor or "other"
    if source.username:
        env[prefix + "USER"] = source.username
    if source.password_obscured:
        env[prefix + "PASS"] = source.password_obscured
    # 不使用磁盘配置文件
    env["RCLONE_CONFIG"] = "/dev/null" if os.name != "nt" else "NUL"

    return args, env


def _is_mountpoint(path: str) -> bool:
    """判断路径是否是活跃的挂载点（带 2 秒缓存）"""
    if not os.path.isdir(path):
        return False
    now = time.time()
    cached = _mount_cache.get(path)
    if cached and now - cached[0] < 2:
        return cached[1]
    try:
        with open("/proc/mounts", "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == path:
                    _mount_cache[path] = (now, True)
                    return True
    except Exception:
        pass
    try:
        result = os.path.ismount(path)
        _mount_cache[path] = (now, result)
        return result
    except Exception:
        return False


def _fusermount_unmount(path: str) -> None:
    """兜底卸载"""
    for cmd in (["fusermount", "-u", path], ["fusermount3", "-u", path], ["umount", path]):
        try:
            subprocess.run(cmd, capture_output=True, timeout=10)
            if not _is_mountpoint(path):
                return
        except FileNotFoundError:
            continue
        except Exception:
            continue


# ---------------------------------------------------------------------------
# mount / unmount
# ---------------------------------------------------------------------------

def mount_source(source: WebDAVSource, wait_seconds: int = 20) -> Tuple[bool, str]:
    """挂载单个源，返回 (成功, 错误信息或空)"""
    if not _rclone_available():
        return False, "rclone 未安装（容器内应内置）"

    mp = _mount_point(source.name)
    os.makedirs(mp, exist_ok=True)

    with _lock:
        # 已经挂着且进程存活 → 幂等
        proc = _processes.get(source.id)
        if proc and proc.poll() is None and _is_mountpoint(mp):
            return True, ""

        # 有僵尸进程 → 清掉
        if proc and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        _fusermount_unmount(mp)
        _processes.pop(source.id, None)

        args, env = _build_rclone_env_and_args(source)
        try:
            new_proc = subprocess.Popen(
                args,
                env=env,
                stdout=subprocess.DEVNULL,
                # Keep runtime rclone failures in the container log. A PIPE is
                # only read during startup failure below; once mounted it has
                # no consumer and can both hide errors and eventually block.
                stderr=None,
                start_new_session=True,  # 独立进程组便于整体信号
            )
        except Exception as e:
            return False, f"启动 rclone 失败: {e}"

        _processes[source.id] = new_proc

    # 等待 mountpoint 就绪
    for _ in range(wait_seconds * 2):  # 0.5s 步进
        if _is_mountpoint(mp):
            return True, ""
        if new_proc.poll() is not None:
            # 进程已退出，读 stderr 尾部
            try:
                err = new_proc.stderr.read().decode("utf-8", errors="replace") if new_proc.stderr else ""
            except Exception:
                err = ""
            err = (err or "").strip().splitlines()
            tail = "\n".join(err[-10:]) if err else "rclone 进程提前退出"
            with _lock:
                _processes.pop(source.id, None)
            return False, tail
        time.sleep(0.5)

    # 超时，进程仍活着但没就绪
    return False, f"挂载超时（{wait_seconds}s 内未就绪）"


def unmount_source(source_id: str, name: Optional[str] = None) -> None:
    """卸载单个源。name 用于兜底卸载挂载点，可从 DB 查也可传入"""
    with _lock:
        proc = _processes.pop(source_id, None)

    if proc and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=3)
            except Exception:
                pass

    if name:
        _fusermount_unmount(_mount_point(name))


def get_mount_status(source: WebDAVSource) -> Tuple[bool, bool, str]:
    """返回 (is_mounted, process_alive, mount_point)

    注意：_processes dict 的 get 在 CPython GIL 下是线程安全的，
    不需要 _lock。compound write 操作（mount/unmount）才需要锁。
    """
    mp = _mount_point(source.name)
    proc = _processes.get(source.id)
    alive = bool(proc and proc.poll() is None)
    return _is_mountpoint(mp), alive, mp


def test_connection(url: str, vendor: str, username: Optional[str], password_obscured: Optional[str]) -> Tuple[bool, str, List[str]]:
    """尝试用 rclone lsd 列出顶层目录，验证连通与凭据"""
    if not _rclone_available():
        return False, "rclone 未安装", []

    env = os.environ.copy()
    prefix = "RCLONE_CONFIG_TESTDAV_"
    env[prefix + "TYPE"] = "webdav"
    env[prefix + "URL"] = url
    env[prefix + "VENDOR"] = vendor or "other"
    if username:
        env[prefix + "USER"] = username
    if password_obscured:
        env[prefix + "PASS"] = password_obscured
    env["RCLONE_CONFIG"] = "/dev/null" if os.name != "nt" else "NUL"

    try:
        r = subprocess.run(
            ["rclone", "lsd", "testdav:", "--max-depth", "1", "--contimeout", "10s", "--timeout", "15s"],
            env=env, capture_output=True, text=True, timeout=25
        )
    except subprocess.TimeoutExpired:
        return False, "连接超时", []
    except Exception as e:
        return False, f"执行失败: {e}", []

    if r.returncode != 0:
        msg = (r.stderr or r.stdout or "").strip().splitlines()
        tail = "\n".join(msg[-6:]) if msg else f"exit={r.returncode}"
        return False, tail, []

    entries: List[str] = []
    for line in r.stdout.splitlines()[:20]:
        # rclone lsd 输出：`  -1 2024-01-01 00:00:00        -1 folder`
        parts = line.split(None, 4)
        if parts:
            entries.append(parts[-1])
    return True, "连接成功", entries


# ---------------------------------------------------------------------------
# 生命周期钩子
# ---------------------------------------------------------------------------

def mount_all_enabled_on_startup() -> None:
    """FastAPI 启动时被调用：挂载所有 enabled 源"""
    if not _rclone_available():
        print("[webdav] rclone 未安装，跳过自动挂载")
        return
    db = SessionLocal()
    try:
        sources = db.query(WebDAVSource).filter(WebDAVSource.is_enabled == True).all()  # noqa: E712
        if not sources:
            print("[webdav] 无启用的源，跳过自动挂载")
            return
        for s in sources:
            ok, err = mount_source(s, wait_seconds=30)
            if ok:
                if s.last_mount_error:
                    s.last_mount_error = None
                    db.add(s)
                print(f"[webdav] 挂载成功: {s.name} -> {_mount_point(s.name)}")
            else:
                s.last_mount_error = err
                db.add(s)
                print(f"[webdav] 挂载失败: {s.name} ({err})")
        db.commit()
    finally:
        db.close()


def unmount_all_on_shutdown() -> None:
    """FastAPI 关闭时被调用：卸载所有活跃源"""
    with _lock:
        items = list(_processes.items())
    for source_id, proc in items:
        try:
            proc.terminate()
        except Exception:
            pass
    # 兜底：所有 /videos/* 子目录卸载
    root = _mount_root()
    if os.path.isdir(root):
        for name in os.listdir(root):
            path = os.path.join(root, name)
            if os.path.isdir(path):
                _fusermount_unmount(path)


# ---------------------------------------------------------------------------
# CRUD 服务
# ---------------------------------------------------------------------------

def list_sources(db: Session) -> List[WebDAVSource]:
    return db.query(WebDAVSource).order_by(WebDAVSource.created_at.asc()).all()


def get_source(db: Session, source_id: str) -> Optional[WebDAVSource]:
    return db.query(WebDAVSource).filter(WebDAVSource.id == source_id).first()


def get_source_by_name(db: Session, name: str) -> Optional[WebDAVSource]:
    return db.query(WebDAVSource).filter(WebDAVSource.name == name).first()


def create_source(db: Session, data: WebDAVSourceCreate) -> WebDAVSource:
    if get_source_by_name(db, data.name):
        raise ValueError(f"名称 '{data.name}' 已存在")
    pw_obs = obscure_password(data.password) if data.password else None
    src = WebDAVSource(
        name=data.name,
        display_name=data.display_name,
        url=data.url,
        vendor=data.vendor or "other",
        username=data.username or None,
        password_obscured=pw_obs,
        read_only=data.read_only,
        is_enabled=data.is_enabled,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


def update_source(db: Session, source_id: str, data: WebDAVSourceUpdate) -> Optional[WebDAVSource]:
    src = get_source(db, source_id)
    if not src:
        return None
    payload = data.model_dump(exclude_unset=True)
    # 密码特殊处理：None=不变；空串=清空；非空=重新 obscure
    if "password" in payload:
        pw = payload.pop("password")
        if pw is None:
            pass
        elif pw == "":
            src.password_obscured = None
        else:
            src.password_obscured = obscure_password(pw)
    for k, v in payload.items():
        setattr(src, k, v)
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


def delete_source(db: Session, source_id: str) -> bool:
    src = get_source(db, source_id)
    if not src:
        return False
    name = src.name
    unmount_source(source_id, name=name)
    db.delete(src)
    db.commit()
    # 清理空挂载点目录
    mp = _mount_point(name)
    try:
        if os.path.isdir(mp) and not os.listdir(mp):
            os.rmdir(mp)
    except Exception:
        pass
    return True


def to_response_dict(src: WebDAVSource) -> dict:
    """转成 WebDAVSourceResponse 需要的字典（含运行时字段）"""
    is_mounted, alive, mp = get_mount_status(src)
    return {
        "id": src.id,
        "name": src.name,
        "display_name": src.display_name,
        "url": src.url,
        "vendor": src.vendor or "other",
        "username": src.username,
        "has_password": bool(src.password_obscured),
        "read_only": bool(src.read_only),
        "is_enabled": bool(src.is_enabled),
        "last_mount_error": src.last_mount_error,
        "mount_point": mp,
        "is_mounted": is_mounted,
        "process_alive": alive,
        "created_at": src.created_at,
        "updated_at": src.updated_at,
    }
