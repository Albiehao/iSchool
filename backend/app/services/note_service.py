"""笔记服务"""
import os
import uuid
import tempfile
import subprocess
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.note import CourseNote
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.schemas.note import NoteCreate, NoteUpdate, NoteResponse
from app.utils.video_utils import _find_ffmpeg_bin

# 截图存储目录（优先读环境变量 ISCHOOL_DATA_DIR，Docker 下为 /data）
_DATA_DIR_ENV = os.environ.get("ISCHOOL_DATA_DIR")
if _DATA_DIR_ENV:
    SCREENSHOT_DIR = os.path.join(_DATA_DIR_ENV, "screenshots")
else:
    SCREENSHOT_DIR = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
        "data", "screenshots"
    )


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def get_notes(db: Session, course_id: str, user_id: str = None, chapter_id: str = None) -> List[NoteResponse]:
    """获取课程笔记，可按章节过滤"""
    q = db.query(CourseNote).filter(CourseNote.course_id == course_id)
    if user_id:
        q = q.filter(CourseNote.user_id == user_id)
    if chapter_id:
        q = q.filter(CourseNote.chapter_id == chapter_id)
    notes = q.order_by(CourseNote.timestamp.asc()).all()
    return [NoteResponse.model_validate(n) for n in notes]


def create_note(db: Session, data: NoteCreate, user_id: str = None) -> NoteResponse:
    """创建笔记"""
    course = db.query(Course).filter(Course.id == data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    note = CourseNote(
        id=str(uuid.uuid4()),
        course_id=data.course_id,
        chapter_id=data.chapter_id,
        user_id=user_id or "unknown",
        timestamp=data.timestamp,
        content=data.content,
        note_type=data.note_type,
        screenshot_path=data.screenshot_path,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return NoteResponse.model_validate(note)


def update_note(db: Session, note_id: str, data: NoteUpdate, user_id: str = None) -> NoteResponse:
    """更新笔记（只能编辑自己的）"""
    note = db.query(CourseNote).filter(CourseNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    if user_id and note.user_id != user_id:
        raise HTTPException(status_code=403, detail="不能编辑其他人的笔记")

    if data.content is not None:
        note.content = data.content
    if data.timestamp is not None:
        note.timestamp = data.timestamp
    note.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(note)
    return NoteResponse.model_validate(note)


def delete_note(db: Session, note_id: str, user_id: str = None):
    """删除笔记（只能删除自己的）"""
    note = db.query(CourseNote).filter(CourseNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    if user_id and note.user_id != user_id:
        raise HTTPException(status_code=403, detail="不能删除其他人的笔记")

    # 如果有截图文件也一并删除
    if note.screenshot_path and os.path.isfile(note.screenshot_path):
        try:
            os.remove(note.screenshot_path)
        except OSError:
            pass

    db.delete(note)
    db.commit()


def take_screenshot(db: Session, course_id: str, timestamp: float, content: str = "", chapter_id: str = None, user_id: str = None) -> NoteResponse:
    """截取视频指定时间帧并创建截图笔记（支持本地文件和插件源视频）"""
    file_path = None
    file_name = "video.mp4"

    if chapter_id:
        chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")
        file_path = chapter.file_path
        file_name = chapter.file_name or file_name
    else:
        course = db.query(Course).filter(Course.id == course_id).first()
        if not course:
            raise HTTPException(status_code=404, detail="课程不存在")
        file_path = course.file_path
        file_name = course.file_name or file_name

    ffmpeg = _find_ffmpeg_bin("ffmpeg.exe")
    if not ffmpeg:
        ffmpeg = _find_ffmpeg_bin("ffmpeg")
    if not ffmpeg:
        raise HTTPException(status_code=500, detail="未找到 ffmpeg，无法截图")

    _ensure_dir(SCREENSHOT_DIR)

    filename = f"{uuid.uuid4().hex}.jpg"
    output_path = os.path.join(SCREENSHOT_DIR, filename)

    # 插件源视频：解析 ref → resolve_media → 用 m3u8 URL 截图
    is_plugin = file_path and file_path.startswith("plugin:")
    cleanup_files = []

    try:
        if is_plugin:
            # 解析 plugin ref
            import json as _json
            try:
                ref_data = _json.loads(file_path[7:])
            except Exception:
                raise HTTPException(status_code=400, detail="插件引用数据损坏")

            from app.models.plugin_binding import PluginBinding
            from app.services import plugin_service
            from app.plugins import RemoteLesson

            binding = db.query(PluginBinding).filter(
                PluginBinding.id == ref_data["binding_id"]
            ).first()
            if not binding:
                raise HTTPException(status_code=404, detail="插件绑定不存在")

            lesson = RemoteLesson(
                external_id=ref_data.get("lesson_id", ""),
                title=ref_data.get("title", ""),
                media_ref=ref_data.get("media_ref", {}),
            )

            media, _ = plugin_service.resolve_media(db, binding, lesson, include_playlist=False)
            m3u8_url = media.url if media and media.url else None
            if not m3u8_url:
                raise HTTPException(status_code=502, detail="无法获取视频播放地址")

            # 下载 m3u8（带 CC 防盗链头）
            from app.utils.video_utils import _CC_HEADERS
            import httpx as _httpx
            resp = _httpx.get(m3u8_url, headers=_CC_HEADERS, timeout=30)
            resp.raise_for_status()
            m3u8_text = resp.text

            # 处理多码率播放列表：选择第一个单码率变体
            if "#EXT-X-STREAM-INF:" in m3u8_text:
                var_url = None
                for line in m3u8_text.splitlines():
                    s = line.strip()
                    if s and not s.startswith("#"):
                        var_url = s
                        break
                if var_url:
                    from urllib.parse import urljoin
                    if not var_url.startswith(("http://", "https://")):
                        var_url = urljoin(m3u8_url, var_url)
                    resp = _httpx.get(var_url, headers=_CC_HEADERS, timeout=30)
                    resp.raise_for_status()
                    m3u8_text = resp.text
                    m3u8_url = var_url

            # 将 m3u8 中的 TS/KEY URL 重写为后端代理地址（通过 proxy/ts 携带 CDN 防盗链头）
            from app.utils.video_utils import _rewrite_m3u8_for_ffmpeg
            proxy_m3u8 = _rewrite_m3u8_for_ffmpeg(m3u8_text, m3u8_url)

            # 解析代理后的 m3u8 找到目标 TS 分片和密钥，构建最小播放列表
            lines = proxy_m3u8.splitlines()
            key_line = None
            target_url = None
            accumulated = 0.0
            for i, line in enumerate(lines):
                s = line.strip()
                if s.startswith("#EXT-X-KEY:") and "URI=" in s:
                    key_line = s
                elif s.startswith("#EXTINF:"):
                    dur_str = s[len("#EXTINF:"):s.index(",")] if "," in s else s[len("#EXTINF:"):]
                    try:
                        duration = float(dur_str)
                    except ValueError:
                        duration = 2.0
                    seg_url = lines[i + 1].strip() if i + 1 < len(lines) else ""
                    if seg_url and not seg_url.startswith("#"):
                        if accumulated + duration > timestamp:
                            target_url = seg_url
                            break
                        accumulated += duration

            if not target_url:
                # 取最后一个分片
                for i, line in enumerate(lines):
                    s = line.strip()
                    if s.startswith("#EXTINF:") and i + 1 < len(lines):
                        seg_url = lines[i + 1].strip()
                        if seg_url and not seg_url.startswith("#"):
                            target_url = seg_url

            if not target_url:
                raise HTTPException(status_code=502, detail="无法定位视频分片")

            # 构建最小 m3u8（所有 URL 已走代理，无需额外防盗链头）
            minimal = [
                "#EXTM3U\n",
                "#EXT-X-VERSION:3\n",
                "#EXT-X-TARGETDURATION:10\n",
                "#EXT-X-MEDIA-SEQUENCE:0\n",
            ]
            if key_line:
                minimal.append(key_line + "\n")
            minimal.append("#EXTINF:10.000000,\n")
            minimal.append(target_url + "\n")
            minimal.append("#EXT-X-ENDLIST\n")

            m3u8_tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".m3u8", delete=False, encoding="utf-8"
            )
            m3u8_tmp.write("".join(minimal))
            m3u8_path = m3u8_tmp.name
            m3u8_tmp.close()
            cleanup_files.append(m3u8_path)

            cmd = [
                ffmpeg, "-y",
                "-ss", str(timestamp),
                "-protocol_whitelist", "crypto,file,http,https,tcp,tls",
                "-allowed_extensions", "ALL",
                "-allowed_segment_extensions", "ALL",
                "-i", m3u8_path,
                "-frames:v", "1",
                "-q:v", "2",
                "-pix_fmt", "yuvj420p",
                "-strict", "unofficial",
                output_path,
            ]
        else:
            # 本地文件
            if not file_path or not os.path.exists(file_path):
                raise HTTPException(status_code=400, detail=f"视频文件不存在: {file_path}")

            cmd = [
                ffmpeg, "-y",
                "-ss", str(timestamp),
                "-i", file_path,
                "-frames:v", "1",
                "-q:v", "2",
                output_path,
            ]

        result = subprocess.run(cmd, capture_output=True, timeout=180, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            err_msg = result.stderr.strip() or f"退出码 {result.returncode}"
            raise HTTPException(status_code=500, detail=f"截图失败: {err_msg}")
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail="截图超时")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"截图异常: {str(e)}")
    finally:
        for p in cleanup_files:
            try:
                os.unlink(p)
            except OSError:
                pass

    if not os.path.isfile(output_path):
        err_detail = result.stderr.strip()[-500:] if result and result.stderr else "未知错误"
        raise HTTPException(status_code=500, detail=f"截图失败: ffmpeg 未生成文件 ({err_detail})")

    if not content:
        content = f"截图 @{_format_timestamp(timestamp)}"

    note = CourseNote(
        id=str(uuid.uuid4()),
        course_id=course_id,
        chapter_id=chapter_id,
        user_id=user_id or "unknown",
        timestamp=timestamp,
        content=content,
        note_type="screenshot",
        screenshot_path=output_path,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return NoteResponse.model_validate(note)


def save_screenshot(
    db: Session, course_id: str, timestamp: float, image_bytes: bytes,
    content: str = "", chapter_id: str = None, user_id: str = None
) -> NoteResponse:
    """保存前端上传的截图（canvas 截图，无需 ffmpeg）"""
    _ensure_dir(SCREENSHOT_DIR)
    filename = f"{uuid.uuid4().hex}.jpg"
    output_path = os.path.join(SCREENSHOT_DIR, filename)

    with open(output_path, "wb") as f:
        f.write(image_bytes)

    if not content:
        content = f"截图 @{_format_timestamp(timestamp)}"

    note = CourseNote(
        id=str(uuid.uuid4()),
        course_id=course_id,
        chapter_id=chapter_id,
        user_id=user_id or "unknown",
        timestamp=timestamp,
        content=content,
        note_type="screenshot",
        screenshot_path=output_path,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return NoteResponse.model_validate(note)


def get_screenshot_file(note_id: str):
    """返回截图文件路径"""
    from app.core.database import SessionLocal
    db = SessionLocal()
    try:
        note = db.query(CourseNote).filter(CourseNote.id == note_id).first()
        if not note or not note.screenshot_path or not os.path.isfile(note.screenshot_path):
            raise HTTPException(status_code=404, detail="截图不存在")
        return note.screenshot_path
    finally:
        db.close()


def _format_timestamp(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
