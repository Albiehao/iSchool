"""文件工具函数"""
import os
from typing import Optional

# 支持的视频格式
SUPPORTED_VIDEO_FORMATS = {
    '.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'
}


def is_video_file(filename: str) -> bool:
    """判断是否为视频文件"""
    _, ext = os.path.splitext(filename)
    return ext.lower() in SUPPORTED_VIDEO_FORMATS


def get_video_mime_type(filename: str) -> str:
    """根据文件扩展名获取视频 MIME 类型"""
    mime_types = {
        '.mp4': 'video/mp4',
        '.avi': 'video/x-msvideo',
        '.mkv': 'video/x-matroska',
        '.mov': 'video/quicktime',
        '.wmv': 'video/x-ms-wmv',
        '.flv': 'video/x-flv',
        '.webm': 'video/webm',
    }
    _, ext = os.path.splitext(filename)
    return mime_types.get(ext.lower(), 'video/mp4')


def format_duration(seconds: float) -> str:
    """格式化时长（秒 -> HH:MM:SS）"""
    if seconds <= 0:
        return "00:00:00"
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def format_file_size(bytes_size: int) -> str:
    """格式化文件大小（字节 -> 可读格式）"""
    if bytes_size <= 0:
        return "0 B"
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size = float(bytes_size)
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    return f"{size:.2f} {units[unit_index]}"


def parse_range_header(range_header: str, file_size: int) -> tuple:
    """
    解析 HTTP Range 头
    返回 (start, end)
    """
    if not range_header or not range_header.startswith("bytes="):
        return 0, file_size - 1

    range_spec = range_header[6:]  # 去掉 "bytes="
    if "-" not in range_spec:
        return 0, file_size - 1

    parts = range_spec.split("-", 1)
    if parts[0]:
        start = int(parts[0])
        end = int(parts[1]) if parts[1] else file_size - 1
    else:
        # 后缀范围，如 bytes=-500
        suffix_length = int(parts[1])
        start = max(0, file_size - suffix_length)
        end = file_size - 1

    # 确保范围有效
    start = max(0, min(start, file_size - 1))
    end = max(start, min(end, file_size - 1))

    return start, end


def get_file_extension(filepath: str) -> Optional[str]:
    """获取文件扩展名（小写，包含点号）"""
    _, ext = os.path.splitext(filepath)
    return ext.lower() if ext else None


def get_filename_without_ext(filepath: str) -> str:
    """获取不含扩展名的文件名"""
    basename = os.path.basename(filepath)
    name, _ = os.path.splitext(basename)
    return name
