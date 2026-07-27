"""视频工具函数 - 使用 ffprobe/ffmpeg 提取元数据和生成缩略图"""
import os
import json
import subprocess
import shutil
import tempfile
import re
from typing import Optional, Tuple
from urllib.parse import urljoin

# 优先读环境变量 ISCHOOL_DATA_DIR（Docker 部署下指向 /data）
_DATA_DIR_ENV = os.environ.get("ISCHOOL_DATA_DIR")
if _DATA_DIR_ENV:
    THUMBNAIL_DIR = os.path.join(_DATA_DIR_ENV, "thumbnails")
    TRANSCODE_DIR = os.path.join(_DATA_DIR_ENV, "transcoded")
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    THUMBNAIL_DIR = os.path.join(_BASE_DIR, "data", "thumbnails")
    TRANSCODE_DIR = os.path.join(_BASE_DIR, "data", "transcoded")


def _find_ffmpeg_bin(name: str) -> Optional[str]:
    """查找 ffmpeg/ffprobe 可执行文件路径，同时兼容 Windows(.exe) 与 Linux/macOS"""
    # 同时尝试 “带 .exe” 和 “不带 .exe” 两种写法
    candidates = [name]
    base, ext = os.path.splitext(name)
    if ext.lower() == ".exe":
        candidates.append(base)  # Linux/macOS 无后缀
    else:
        candidates.append(name + ".exe")

    # 1. 检查系统 PATH
    for cand in candidates:
        path = shutil.which(cand)
        if path:
            return path

    # 2. 检查 winget 安装路径（仅 Windows）
    local_appdata = os.environ.get("LOCALAPPDATA", "")
    winget_patterns = [
        os.path.join(local_appdata, "Microsoft", "WinGet", "Packages"),
    ]
    for base_dir in winget_patterns:
        if os.path.isdir(base_dir):
            for root, dirs, files in os.walk(base_dir):
                for cand in candidates:
                    if cand in files:
                        return os.path.join(root, cand)

    # 3. 检查常见安装路径
    common_paths = [
        r"C:\ffmpeg\bin",
        r"C:\Program Files\ffmpeg\bin",
        os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "ffmpeg", "bin"),
        "/usr/bin",
        "/usr/local/bin",
    ]
    for p in common_paths:
        for cand in candidates:
            fp = os.path.join(p, cand)
            if os.path.isfile(fp):
                return fp

    return None


FFPROBE_PATH = _find_ffmpeg_bin("ffprobe.exe")
FFMPEG_PATH = _find_ffmpeg_bin("ffmpeg.exe")


def _ensure_thumbnail_dir():
    """确保缩略图目录存在"""
    os.makedirs(THUMBNAIL_DIR, exist_ok=True)


def _ensure_transcode_dir():
    """确保转码缓存目录存在"""
    os.makedirs(TRANSCODE_DIR, exist_ok=True)


def get_video_duration(file_path: str) -> float:
    """使用 ffprobe 获取视频时长（秒）"""
    if not FFPROBE_PATH:
        return 0
    try:
        cmd = [
            FFPROBE_PATH, "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            file_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=90, encoding='utf-8', errors='replace')
        if result.returncode == 0:
            data = json.loads(result.stdout)
            duration = float(data.get("format", {}).get("duration", 0))
            return round(duration, 1) if duration > 0 else 0
    except Exception:
        pass
    return 0


def generate_thumbnail(file_path: str, course_id: str, seek_seconds: float = 5) -> Optional[str]:
    """
    使用 ffmpeg 生成视频缩略图
    返回缩略图文件的相对路径
    """
    if not FFMPEG_PATH:
        return None
    _ensure_thumbnail_dir()
    thumb_filename = f"{course_id}.jpg"
    thumb_path = os.path.join(THUMBNAIL_DIR, thumb_filename)

    # 如果已存在则直接返回
    if os.path.exists(thumb_path):
        return f"/api/v1/thumbnails/{thumb_filename}"

    try:
        cmd = [
            FFMPEG_PATH, "-y",
            "-ss", str(seek_seconds),
            "-i", file_path,
            "-vframes", "1",
            "-q:v", "5",
            "-vf", "scale=320:-1",
            thumb_path
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=90, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            print(f"[thumbnail] ffmpeg失败: {result.stderr.strip()}")
            return None
        if os.path.exists(thumb_path):
            return f"/api/v1/thumbnails/{thumb_filename}"
    except Exception as e:
        print(f"[thumbnail] 生成异常: {e}")
    return None


def _get_chapter_thumb_path(chapter_id: str) -> str:
    return os.path.join(THUMBNAIL_DIR, f"{chapter_id}.jpg")


def _get_chapter_sprite_path(chapter_id: str) -> str:
    return os.path.join(THUMBNAIL_DIR, f"sprite_{chapter_id}.jpg")


def get_chapter_thumbnail(chapter_id: str) -> Optional[str]:
    """检查是否有缓存的章节缩略图，优先用独立缩略图，其次从雪碧图首帧提取。"""
    thumb_path = _get_chapter_thumb_path(chapter_id)
    if os.path.exists(thumb_path):
        return f"/api/v1/thumbnails/{chapter_id}.jpg"

    # 没有独立缩略图，试试从雪碧图第一帧提取
    sprite_path = _get_chapter_sprite_path(chapter_id)
    if os.path.exists(sprite_path):
        try:
            cmd = [
                FFMPEG_PATH, "-y", "-v", "quiet",
                "-i", sprite_path,
                "-vf", "crop=160:90:0:0,scale=320:-1",
                "-q:v", "2",
                thumb_path,
            ]
            subprocess.run(cmd, capture_output=True, timeout=15)
            if os.path.exists(thumb_path):
                return f"/api/v1/thumbnails/{chapter_id}.jpg"
        except Exception as e:
            print(f"[thumbnail] 从雪碧图提取失败: {e}")

    return None


def generate_thumbnail_from_m3u8(
    m3u8_url: str, chapter_id: str,
    seek_seconds: float = 5,
    headers: Optional[dict] = None,
) -> Optional[str]:
    """从 m3u8 URL 截取一帧作为章节缩略图。

    Args:
        m3u8_url: 播放列表 URL
        chapter_id: 章节 ID
        seek_seconds: 截图时间点（秒）
        headers: 额外请求头（防盗链源），None 时使用默认 _CC_HEADERS
    """
    if not FFMPEG_PATH:
        return None
    _ensure_thumbnail_dir()
    thumb_filename = f"{chapter_id}.jpg"
    thumb_path = os.path.join(THUMBNAIL_DIR, thumb_filename)

    if os.path.exists(thumb_path):
        return f"/api/v1/thumbnails/{thumb_filename}"

    # 下载并 absolutize m3u8
    import httpx as _httpx
    req_headers = headers if headers is not None else _CC_HEADERS
    try:
        resp = _httpx.get(m3u8_url, headers=req_headers, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print(f"[thumbnail] 获取 m3u8 失败: {e}")
        return None

    abs_m3u8 = _make_m3u8_absolute(resp.text, m3u8_url)
    m3u8_tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".m3u8", delete=False, encoding="utf-8")
    m3u8_tmp.write(abs_m3u8)
    m3u8_path = m3u8_tmp.name
    m3u8_tmp.close()

    try:
        cmd = [
            FFMPEG_PATH, "-y",
            "-ss", str(seek_seconds),
            "-protocol_whitelist", "crypto,file,http,https,tcp,tls",
            "-i", m3u8_path,
            "-vframes", "1",
            "-q:v", "2",
            "-vf", "scale=320:-1",
            thumb_path,
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=60, encoding='utf-8', errors='replace')
        if result.returncode != 0 or not os.path.exists(thumb_path):
            stderr_text = result.stderr.strip() if hasattr(result, 'stderr') and result.stderr else ""
            print(f"[thumbnail] url 截图失败: {stderr_text}")
            return None
        return f"/api/v1/thumbnails/{thumb_filename}"
    except Exception as e:
        print(f"[thumbnail] url 截图异常: {e}")
        return None
    finally:
        try:
            os.unlink(m3u8_path)
        except OSError:
            pass


def _make_m3u8_absolute(m3u8_text: str, base_url: str) -> str:
    """将 m3u8 中的相对 URL 全部转为绝对 URL。"""
    if not base_url:
        return m3u8_text
    base = base_url[:base_url.rfind("/") + 1]
    lines = m3u8_text.splitlines(keepends=True)
    result = []
    uri_pattern = re.compile(r'(URI=")([^"]+)(")')
    for line in lines:
        stripped = line.strip()
        if not stripped:
            result.append(line)
            continue
        if stripped.startswith("#"):
            def _abs_uri(m):
                uri = m.group(2)
                if not uri.startswith("http"):
                    uri = urljoin(base, uri)
                return m.group(1) + uri + m.group(3)
            new_line = uri_pattern.sub(_abs_uri, line)
            result.append(new_line if new_line.endswith("\n") else new_line + "\n")
        elif not stripped.startswith(("http://", "https://")):
            result.append(urljoin(base, stripped) + "\n")
        else:
            result.append(line if line.endswith("\n") else line + "\n")
    return "".join(result)


_CC_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15",
    "Referer": "https://p.bokecc.com/",
}


_PROXY_BASE = "http://127.0.0.1:8000"


def _proxy_url_for_ffmpeg(target_url: str, base_url: str, resource_type: str = "ts") -> str:
    """将目标 URL 转为经过后端代理的绝对 URL（供 ffmpeg 在容器内使用）。"""
    import base64
    if not target_url.startswith(("http://", "https://")):
        target_url = urljoin(base_url, target_url)
    encoded = base64.urlsafe_b64encode(target_url.encode()).decode()
    return f"{_PROXY_BASE}/api/v1/proxy/ts?url={encoded}&type={resource_type}"


def _rewrite_m3u8_for_ffmpeg(m3u8_text: str, base_url: str) -> str:
    """将 m3u8 中的 TS 分片重写为后端代理绝对 URL，密钥保留原始 URL（供 ffmpeg 使用）。

    CC 密钥服务器返回 32 字节非标密钥，ffmpeg 标准 AES-128 无法解密，
    因此密钥不做代理，让 ffmpeg 直连 CC hlskey 服务器（CORS 允许）。
    """
    if not base_url:
        return m3u8_text
    base = base_url[:base_url.rfind("/") + 1]
    lines = m3u8_text.splitlines(keepends=True)
    result = []
    uri_pattern = re.compile(r'(URI=")([^"]+)(")')
    for line in lines:
        stripped = line.strip()
        if not stripped:
            result.append(line)
            continue
        if stripped.startswith("#"):
            if "EXT-X-KEY" in stripped.upper():
                # 密钥 URL：不做代理，仅转为绝对 URL
                def _abs_uri(m):
                    uri = m.group(2)
                    if not uri.startswith("http"):
                        uri = urljoin(base, uri)
                    return m.group(1) + uri + m.group(3)
                new_line = uri_pattern.sub(_abs_uri, line)
            else:
                new_line = uri_pattern.sub(
                    lambda m: m.group(1) + _proxy_url_for_ffmpeg(m.group(2), base, "ts") + m.group(3),
                    line,
                )
            if not new_line.endswith("\n"):
                new_line += "\n"
            result.append(new_line)
        else:
            ts_url = stripped if stripped.startswith(("http://", "https://")) else urljoin(base, stripped)
            result.append(_proxy_url_for_ffmpeg(ts_url, base, "ts") + "\n")
    return "".join(result)


def generate_video_sprite(
    video_input: str,
    chapter_id: str,
    duration: float = 0,
    headers: Optional[dict] = None,
) -> Optional[str]:
    """
    为视频生成缩略图雪碧图（seek bar 预览用）。

    Args:
        video_input: 本地文件路径或 m3u8 URL
        chapter_id: 章节 ID（用作缓存文件名）
        duration: 视频时长（秒）
        headers: 额外 HTTP 请求头（用于 m3u8 防盗链源）

    Returns:
        雪碧图的 URL 路径，如 "/api/v1/thumbnails/sprite_xxx.jpg"，或 None
    """
    if not FFMPEG_PATH:
        return None

    _ensure_thumbnail_dir()
    sprite_filename = f"sprite_{chapter_id}.jpg"
    sprite_path = os.path.join(THUMBNAIL_DIR, sprite_filename)

    # 如果已缓存直接返回
    if os.path.exists(sprite_path):
        return f"/api/v1/thumbnails/{sprite_filename}"

    if duration <= 0:
        duration = 600  # 默认 10 分钟，避免除零

    # 计算缩略图数量：大致 1 张/5 秒，最多 100 张，最少 4 张
    thumb_count = min(100, max(4, int(duration / 5)))
    interval = duration / max(thumb_count, 1)
    cols = min(10, thumb_count)
    rows = (thumb_count + cols - 1) // cols

    cmd = [FFMPEG_PATH, "-y", "-v", "quiet"]

    cleanup_files = []
    is_http = video_input.startswith(("http://", "https://"))

    try:
        if is_http and video_input.endswith(".m3u8"):
            # m3u8 源：下载并用代理 URL 重写（通过后端 proxy/ts 绕过 CDN 防盗链）
            import httpx as _httpx
            import base64
            req_headers = headers or _CC_HEADERS
            resp = _httpx.get(video_input, headers=req_headers, timeout=15)
            resp.raise_for_status()

            # 重写 m3u8：TS 分片和 KEY 都指向后端代理
            proxy_m3u8 = _rewrite_m3u8_for_ffmpeg(resp.text, video_input)

            m3u8_tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".m3u8", delete=False, encoding="utf-8"
            )
            m3u8_tmp.write(proxy_m3u8)
            m3u8_path = m3u8_tmp.name
            m3u8_tmp.close()
            cleanup_files.append(m3u8_path)

            cmd.extend([
                "-protocol_whitelist", "crypto,file,http,https,tcp,tls",
                "-i", m3u8_path,
            ])
        else:
            cmd.extend(["-i", video_input])

        vf_filter = f"fps=1/{interval:.2f},scale=160:90,tile={cols}x{rows}"
        cmd.extend(["-vf", vf_filter, "-q:v", "2", "-sws_flags", "bilinear", sprite_path])

        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        _, stderr = process.communicate(timeout=180)

        if process.returncode != 0 or not os.path.exists(sprite_path):
            stderr_text = stderr.decode(errors="replace")[-300:]
            print(f"[sprite] ffmpeg 失败: {stderr_text}")
            return None

        return f"/api/v1/thumbnails/{sprite_filename}"
    except Exception as e:
        print(f"[sprite] 生成异常: {e}")
        return None
    finally:
        for p in cleanup_files:
            try:
                os.unlink(p)
            except OSError:
                pass


def get_video_metadata(file_path: str, course_id: str) -> dict:
    """
    获取视频元数据（时长+缩略图）
    返回: {"duration": float, "thumbnail_path": str|None}
    """
    duration = get_video_duration(file_path)
    thumbnail_path = generate_thumbnail(file_path, course_id, seek_seconds=max(5, duration * 0.1))
    return {
        "duration": duration,
        "thumbnail_path": thumbnail_path
    }
