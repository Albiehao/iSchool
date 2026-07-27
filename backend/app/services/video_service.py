"""视频流服务"""
import asyncio
import base64
import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import uuid
from typing import List, Optional
from urllib.parse import quote, urljoin
import httpx
from fastapi import BackgroundTasks, HTTPException
from fastapi.responses import Response, FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.utils.file_utils import parse_range_header, get_video_mime_type
from app.utils.video_utils import generate_video_sprite, THUMBNAIL_DIR, TRANSCODE_DIR, _ensure_transcode_dir, get_chapter_thumbnail, generate_thumbnail_from_m3u8


def get_video_stream(
    db: Session,
    course_id: str,
    range_header: Optional[str] = None
) -> Response:
    """获取视频流响应（兼容旧数据）"""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    file_path = course.file_path
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="视频文件不存在")
    return _stream_file(file_path, course.file_name or "video.mp4", range_header)


def get_chapter_video_stream(
    db: Session,
    chapter_id: str,
    range_header: Optional[str] = None,
    background_tasks: Optional[BackgroundTasks] = None
) -> Response:
    """按章节 ID 获取视频流（支持本地文件和插件源视频）。"""
    chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    file_path = chapter.file_path

    # 插件源视频：解析 ref → resolve_media → 同步预转码整个 HLS 为单个 MP4 → 流式播放
    if file_path and file_path.startswith("plugin:"):
        try:
            ref_data = json.loads(file_path[7:])
        except (json.JSONDecodeError, IndexError):
            raise HTTPException(status_code=400, detail="插件引用数据损坏")
        if ref_data.get("source") != "plugin":
            raise HTTPException(status_code=400, detail="非法的插件引用")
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
        try:
            media, m3u8_text = plugin_service.resolve_media(db, binding, lesson, include_playlist=True)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"解析视频地址失败: {str(e)}")
        if not m3u8_text:
            raise HTTPException(status_code=502, detail="插件未返回 m3u8 内容")

        # 获取实际 CC m3u8 URL
        m3u8_url = _extract_m3u8_url(m3u8_text, media.url)
        if not m3u8_url:
            raise HTTPException(status_code=502, detail="无法解析 m3u8 URL")

        # 预转码：将整个 HLS 流同步转码为单个干净 MP4，先解析再播放
        _ensure_transcode_dir()
        cache_key = hashlib.md5(m3u8_url.encode()).hexdigest()
        cache_path = os.path.join(TRANSCODE_DIR, f"{cache_key}.mp4")

        if not os.path.exists(cache_path):
            # 下载原始 m3u8
            try:
                resp = httpx.get(m3u8_url, headers=_CC_HEADERS, timeout=15)
                resp.raise_for_status()
            except Exception as e:
                raise HTTPException(status_code=502, detail=f"获取 m3u8 失败: {str(e)}")

            abs_m3u8 = _make_m3u8_absolute(resp.text, m3u8_url)

            m3u8_tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".m3u8", delete=False, encoding="utf-8")
            m3u8_tmp.write(abs_m3u8)
            m3u8_path = m3u8_tmp.name
            m3u8_tmp.close()

            tmp_path = cache_path + ".tmp"
            cmd = [
                "ffmpeg", "-y", "-v", "quiet",
                "-allowed_extensions", "ALL",
                "-protocol_whitelist", "crypto,file,http,https,tcp,tls",
                "-i", m3u8_path,
                "-c", "copy",
                "-bsf:a", "aac_adtstoasc",
                "-f", "mp4",
                "-movflags", "faststart",
                tmp_path,
            ]
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                _, err = proc.communicate(timeout=600)
                if proc.returncode != 0:
                    raise HTTPException(status_code=502, detail=f"转码失败: {err.decode()[:200]}")
            except subprocess.TimeoutExpired:
                proc.kill()
                raise HTTPException(status_code=502, detail="转码超时")
            finally:
                try:
                    os.unlink(m3u8_path)
                except OSError:
                    pass

            if not (os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 0):
                raise HTTPException(status_code=502, detail="转码输出为空")
            os.rename(tmp_path, cache_path)

        # 后台预转码后续章节（当前播放时提前转码下一节）
        try:
            current_sort = chapter.sort_order or 0
            next_chapters = db.query(CourseChapter).filter(
                CourseChapter.course_id == chapter.course_id,
                CourseChapter.sort_order > current_sort,
                CourseChapter.file_path.startswith("plugin:")
            ).order_by(CourseChapter.sort_order).limit(3).all()
            for next_ch in next_chapters:
                try:
                    start_background_transcode(next_ch)
                except Exception:
                    continue
        except Exception:
            pass

        # 以文件流方式返回（含 Range 支持，浏览器可拖动进度条）
        return _stream_file(cache_path, chapter.file_name or "video.mp4", range_header)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="视频文件不存在")
    return _stream_file(file_path, chapter.file_name, range_header)


def get_chapter_sprite(db: Session, chapter_id: str) -> Optional[dict]:
    """获取章节视频的 seek bar 预览雪碧图元数据。

    本地文件直接生成，插件源视频先解析 media 获取 m3u8 URL 再生成。
    生成后会缓存，后续请求直接返回。

    Returns:
        dict {"url": str, "number": int, "column": int} 或 None
    """
    chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
    if not chapter:
        return None
    file_path = chapter.file_path
    duration = chapter.duration or 600

    # 计算雪碧图参数
    thumb_count = min(100, max(4, int(duration / 5)))
    cols = min(10, thumb_count)

    # 检查是否已缓存
    sprite_filename = f"sprite_{chapter_id}.jpg"
    sprite_path = os.path.join(THUMBNAIL_DIR, sprite_filename)

    if os.path.exists(sprite_path):
        return {
            "url": f"/api/v1/thumbnails/{sprite_filename}",
            "number": thumb_count,
            "column": cols,
        }

    # 插件源：解析 ref → resolve_media → 获取 m3u8 URL
    if file_path and file_path.startswith("plugin:"):
        try:
            ref_data = json.loads(file_path[7:])
        except (json.JSONDecodeError, IndexError):
            return None
        if ref_data.get("source") != "plugin":
            return None
        from app.models.plugin_binding import PluginBinding
        from app.services import plugin_service
        from app.plugins import RemoteLesson
        binding = db.query(PluginBinding).filter(
            PluginBinding.id == ref_data["binding_id"]
        ).first()
        if not binding:
            return None
        lesson = RemoteLesson(
            external_id=ref_data.get("lesson_id", ""),
            title=ref_data.get("title", ""),
            media_ref=ref_data.get("media_ref", {}),
        )
        try:
            media, m3u8_text = plugin_service.resolve_media(db, binding, lesson, include_playlist=True)
        except Exception:
            return None

        m3u8_url = _extract_m3u8_url(m3u8_text, media.url)
        if not m3u8_url:
            return None

        sprite_url = generate_video_sprite(m3u8_url, chapter_id, duration, headers=media.headers)
    elif file_path and os.path.exists(file_path):
        # 本地文件
        sprite_url = generate_video_sprite(file_path, chapter_id, duration)
    else:
        return None

    if not sprite_url:
        return None

    # 雪碧图生成成功后顺带生成章节缩略图（非阻塞，失败不影响雪碧图）
    try:
        get_chapter_thumbnail(chapter_id)
    except Exception:
        pass

    return {
        "url": sprite_url,
        "number": thumb_count,
        "column": cols,
    }


def _stream_file(file_path: str, file_name: str, range_header: Optional[str] = None) -> Response:
    """流式传输视频文件"""
    file_size = os.path.getsize(file_path)
    mime_type = get_video_mime_type(file_name)

    if range_header:
        start, end = parse_range_header(range_header, file_size)
        content_length = end - start + 1
        with open(file_path, 'rb') as f:
            f.seek(start)
            content = f.read(content_length)
        return Response(
            content=content,
            status_code=206,
            headers={
                'Content-Range': f'bytes {start}-{end}/{file_size}',
                'Accept-Ranges': 'bytes',
                'Content-Length': str(content_length),
                'Content-Type': mime_type,
            }
        )
    else:
        return FileResponse(
            path=file_path,
            media_type=mime_type,
            filename=file_name
        )


def get_video_info(db: Session, course_id: str) -> dict:
    """获取视频文件信息（兼容旧数据）"""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    file_path = course.file_path
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="视频文件不存在")
    file_size = os.path.getsize(file_path)
    mime_type = get_video_mime_type(course.file_name or "video.mp4")
    return {
        "file_path": file_path,
        "file_size": file_size,
        "mime_type": mime_type,
        "file_name": course.file_name
    }


def get_chapter_video_info(db: Session, chapter_id: str) -> dict:
    """获取章节视频文件信息（支持本地文件和插件源）。"""
    chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    file_path = chapter.file_path

    # 插件源
    if file_path and file_path.startswith("plugin:"):
        try:
            ref_data = json.loads(file_path[7:])
        except (json.JSONDecodeError, IndexError):
            raise HTTPException(status_code=400, detail="插件引用数据损坏")
        return {
            "file_path": file_path,
            "file_size": 0,
            "mime_type": "application/x-mpegurl",
            "file_name": chapter.file_name,
            "chapter_id": chapter.id,
            "chapter_name": chapter.name,
            "duration": chapter.duration,
            "source": "plugin",
        }

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="视频文件不存在")
    file_size = os.path.getsize(file_path)
    mime_type = get_video_mime_type(chapter.file_name)
    return {
        "file_path": file_path,
        "file_size": file_size,
        "mime_type": mime_type,
        "file_name": chapter.file_name,
        "chapter_id": chapter.id,
        "chapter_name": chapter.name,
        "duration": chapter.duration,
    }


def _proxy_url(target_url: str, base_url: str = "", resource_type: str = "ts") -> str:
    """将目标 URL 转为经过服务端代理的 URL。

    Args:
        resource_type: "ts" 分片, "key" 密钥
    """
    if not target_url.startswith(("http://", "https://")):
        target_url = urljoin(base_url, target_url)
    encoded = base64.urlsafe_b64encode(target_url.encode()).decode()
    return f"/api/v1/proxy/ts?url={encoded}&type={resource_type}"


def _absolutize_m3u8(m3u8_text: str, base_url: str) -> str:
    """将 m3u8 中的 TS 分片和密钥 URL 转为经过服务端代理的 URL。

    CC 视频的 ts 分片有行为检测（Referer 检查等），浏览器直连 CDN 会被拦截，
    因此将所有 ts 分片 URL 替换为经过我们后端代理的 URL。

    密钥 URL 也经过代理（学丞/启航的 CDN 可能无 CORS 头），
    但代理 URL 中追加 &info=XXX 参数，使 CC hls.js 的 z.deal 能从
    this.dul 中提取 info 参数来正确派生 dk。
    """
    if not base_url:
        return m3u8_text
    base = base_url[:base_url.rfind("/") + 1]
    lines = m3u8_text.splitlines(keepends=True)
    result = []
    uri_pattern = re.compile(r'(URI=")([^"]+)(")')
    info_pattern = re.compile(r'info=([a-zA-Z0-9]{16,32})')
    for line in lines:
        stripped = line.strip()
        if not stripped:
            result.append(line)
            continue
        if stripped.startswith("#"):
            if "EXT-X-KEY" in stripped.upper():
                # 密钥 URL：代理 + 追加 info 参数供 CC hls.js 派生 dk
                info_match = info_pattern.search(stripped)
                info_param = ("&info=" + info_match.group(1)) if info_match else ""
                def _wrap_key_uri(m, info=info_param):
                    return m.group(1) + _proxy_url(m.group(2), base_url, "key") + info + m.group(3)
                new_line = uri_pattern.sub(_wrap_key_uri, line)
            else:
                rtype = "ts"
                new_line = uri_pattern.sub(
                    lambda m: m.group(1) + _proxy_url(m.group(2), base_url, rtype) + m.group(3),
                    line,
                )
            result.append(new_line)
        else:
            ts_url = stripped if stripped.startswith(("http://", "https://")) else urljoin(base, stripped)
            result.append(_proxy_url(ts_url, resource_type="ts") + "\n")
    return "".join(result)


def _extract_m3u8_url(m3u8_text: str, media_url: str) -> Optional[str]:
    """从 resolve_media 返回的内容中提取实际的 m3u8 URL。

    resolve_media 返回的 m3u8_text 可能是原始 m3u8 内容，
    也可能是只包含一行 m3u8 URL。根据实际情况解析。
    """
    text = m3u8_text.strip()
    # 如果只有一行且是 URL，直接返回
    if text.startswith("http://") or text.startswith("https://"):
        return text
    # 否则从 media_url 取基础地址
    if media_url and (media_url.startswith("http://") or media_url.startswith("https://")):
        return media_url
    return None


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
            # 标签行中处理 URI
            def _abs_uri(m):
                uri = m.group(2)
                if not uri.startswith("http"):
                    uri = urljoin(base, uri)
                return m.group(1) + uri + m.group(3)
            new_line = uri_pattern.sub(_abs_uri, line)
            result.append(new_line if new_line.endswith("\n") else new_line + "\n")
        elif not stripped.startswith(("http://", "https://")):
            # 相对路径的 ts 分片
            result.append(urljoin(base, stripped) + "\n")
        else:
            result.append(line if line.endswith("\n") else line + "\n")
    return "".join(result)


def resolve_chapter_m3u8_url(chapter) -> Optional[str]:
    """解析插件源 chapter 的 m3u8 URL，非插件源返回 None。"""
    import json
    fp = chapter.file_path
    if not fp or not fp.startswith("plugin:"):
        return None
    from app.services import plugin_service
    from app.plugins import RemoteLesson
    from app.models.plugin_binding import PluginBinding
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        ref_data = json.loads(fp[7:])
        binding = db.query(PluginBinding).filter(
            PluginBinding.id == ref_data["binding_id"]
        ).first()
        if not binding:
            return None
        lesson = RemoteLesson(
            external_id=ref_data.get("lesson_id", ""),
            title=ref_data.get("title", ""),
            media_ref=ref_data.get("media_ref", {}),
        )
        media, m3u8_text = plugin_service.resolve_media(db, binding, lesson, include_playlist=True)
        return _extract_m3u8_url(m3u8_text, media.url)
    except Exception:
        return None
    finally:
        db.close()


def start_background_transcode(chapter) -> Optional[bool]:
    """为章节启动后台转码。

    Returns:
        True: 已缓存
        None: 刚启动后台转码
        False: 失败（非插件源或解析失败）
    """
    m3u8_url = resolve_chapter_m3u8_url(chapter)
    if not m3u8_url:
        return False
    _ensure_transcode_dir()
    cache_key = hashlib.md5(m3u8_url.encode()).hexdigest()
    cache_path = os.path.join(TRANSCODE_DIR, f"{cache_key}.mp4")
    if os.path.exists(cache_path):
        return True  # 已缓存，视为成功
    t = threading.Thread(target=_background_full_transcode, args=(m3u8_url, cache_path), daemon=True)
    t.start()
    return None


def _background_full_transcode(m3u8_url: str, cache_path: str):
    """后台完整转码 CC HLS 为缓存 MP4。"""
    import httpx as _httpx
    try:
        resp = _httpx.get(m3u8_url, headers=_CC_HEADERS, timeout=15)
        resp.raise_for_status()
    except Exception:
        return

    abs_m3u8 = _make_m3u8_absolute(resp.text, m3u8_url)
    m3u8_tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".m3u8", delete=False, encoding="utf-8")
    m3u8_tmp.write(abs_m3u8)
    m3u8_path = m3u8_tmp.name
    m3u8_tmp.close()

    tmp_path = cache_path + ".tmp"
    cmd = [
        "ffmpeg", "-y", "-v", "quiet",
        "-allowed_extensions", "ALL",
        "-protocol_whitelist", "crypto,file,http,https,tcp,tls",
        "-i", m3u8_path,
        "-c", "copy",
        "-bsf:a", "aac_adtstoasc",
        "-f", "mp4",
        "-movflags", "faststart",
        tmp_path,
    ]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        proc.communicate(timeout=600)
    except Exception:
        pass
    finally:
        try:
            os.unlink(m3u8_path)
        except OSError:
            pass

    if os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 0:
        try:
            os.rename(tmp_path, cache_path)
        except OSError:
            pass


def _serve_growing_file(tmp_path: str, mime_type: str, filename: str,
                         range_header: Optional[str], ffmpeg_process,
                         cleanup_paths: List[str]) -> Response:
    """流式服务正在增长的碎片 MP4 文件。

    - 忽略 Range 头，统一返回 StreamingResponse（避免 416 导致无法播放）
    - 浏览器拖动进度条时，在已缓冲区域内可正常跳跃
    - 后台完整转码完成后，再次打开直接命中缓存（完美寻址）
    """
    # 等待 ffmpeg 写出足够文件头（最多 8s）
    for _ in range(80):
        try:
            sz = os.path.getsize(tmp_path)
            if sz > 1024:
                break
        except OSError:
            pass
        time.sleep(0.1)

    def _current_size():
        try:
            return os.path.getsize(tmp_path)
        except OSError:
            return 0

    async def generate():
        f = None
        try:
            f = open(tmp_path, 'rb')
            last_pos = 0
            while True:
                size = _current_size()
                if size > last_pos:
                    f.seek(last_pos)
                    chunk = f.read(size - last_pos)
                    if chunk:
                        yield chunk
                    last_pos = size

                if ffmpeg_process.poll() is not None:
                    size = _current_size()
                    if size > last_pos:
                        f.seek(last_pos)
                        remaining = f.read(size - last_pos)
                        if remaining:
                            yield remaining
                    break

                await asyncio.sleep(0.2)
        finally:
            if f:
                f.close()
            ffmpeg_process.kill()
            ffmpeg_process.wait()
            for p in cleanup_paths:
                try:
                    os.unlink(p)
                except OSError:
                    pass

    return StreamingResponse(generate(), media_type=mime_type)


def _stream_hls_transcoded(m3u8_url: str, filename: str, range_header: Optional[str] = None, background_tasks: Optional[BackgroundTasks] = None) -> Response:
    """返回 CC HLS 视频流。

    已缓存 → 完整 MP4（FileResponse，完美进度条 + 全范围寻址）
    未缓存 → 碎片 MP4 写临时文件 + Range 支持 + 后台完整转码
    """
    import httpx as _httpx

    _ensure_transcode_dir()
    cache_key = hashlib.md5(m3u8_url.encode()).hexdigest()
    cache_path = os.path.join(TRANSCODE_DIR, f"{cache_key}.mp4")

    # 已缓存 → 完整 MP4
    if os.path.exists(cache_path):
        mime_type = get_video_mime_type(filename)
        return FileResponse(
            path=cache_path,
            media_type=mime_type,
            filename=filename,
            headers={"Access-Control-Allow-Origin": "*"},
        )

    # --- 首次访问：后台完整转码 + 碎片 MP4 临时文件流式播放 ---
    t = threading.Thread(target=_background_full_transcode, args=(m3u8_url, cache_path), daemon=True)
    t.start()

    try:
        resp = _httpx.get(m3u8_url, headers=_CC_HEADERS, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"获取 m3u8 失败: {str(e)}")

    abs_m3u8 = _make_m3u8_absolute(resp.text, m3u8_url)

    m3u8_tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".m3u8", delete=False, encoding="utf-8")
    m3u8_tmp.write(abs_m3u8)
    m3u8_path = m3u8_tmp.name
    m3u8_tmp.close()

    # 唯一临时流式输出文件
    stream_id = uuid.uuid4().hex[:12]
    stream_path = os.path.join(TRANSCODE_DIR, f"stream_{stream_id}.mp4")

    cmd = [
        "ffmpeg", "-y", "-v", "quiet",
        "-allowed_extensions", "ALL",
        "-protocol_whitelist", "crypto,file,http,https,tcp,tls",
        "-i", m3u8_path,
        "-c", "copy",
        "-bsf:a", "aac_adtstoasc",
        "-f", "mp4",
        "-movflags", "frag_keyframe+empty_moov+default_base_moof",
        stream_path,
    ]

    process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    mime_type = get_video_mime_type(filename)
    return _serve_growing_file(stream_path, mime_type, filename, range_header, process, [m3u8_path, stream_path])


def get_chapter_proxied_playlist(db: Session, course_id: str, chapter_id: str, quality: int = 0) -> Optional[str]:
    """获取插件源章节的代理 HLS 播放列表。

    Args:
        quality: 0=多码率主播放列表, 1=480p, 2=720p, 3=1080p
    """
    chapter = db.query(CourseChapter).filter(CourseChapter.id == chapter_id).first()
    if not chapter:
        return None
    fp = chapter.file_path
    if not fp or not fp.startswith("plugin:"):
        return None
    import json
    from app.models.plugin_binding import PluginBinding
    from app.services import plugin_service
    from app.plugins import RemoteLesson

    try:
        ref_data = json.loads(fp[7:])
        binding = db.query(PluginBinding).filter(
            PluginBinding.id == ref_data["binding_id"]
        ).first()
        if not binding:
            return None
        lesson = RemoteLesson(
            external_id=ref_data.get("lesson_id", ""),
            title=ref_data.get("title", ""),
            media_ref=ref_data.get("media_ref", {}),
        )

        if quality == 0:
            # ── 单码率播放列表（使用插件配置的默认清晰度） ──
            # 不传 config_override，让插件使用用户配置的清晰度
            pass  # 走下面的 resolve_media 逻辑

        # ── 单码率代理播放列表 ──
        # iSchool quality: 0=默认(插件配置), 1=480p, 2=720p, 3=1080p
        # CC 插件 quality: 10=清晰, 20=高清, 40=超清（越大越清晰）
        _QUALITY_MAP = {0: None, 1: "10", 2: "20", 3: "40"}
        cc_quality = _QUALITY_MAP.get(quality)
        config_override = {"quality": cc_quality} if cc_quality else None

        media, m3u8_text = plugin_service.resolve_media(
            db, binding, lesson,
            include_playlist=True,
            config_override=config_override or None,
        )

        m3u8_url = _extract_m3u8_url(m3u8_text, media.url)
        if not m3u8_url:
            return None
        return _absolutize_m3u8(m3u8_text, m3u8_url)
    except Exception:
        return None

_CC_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/18.0 Safari/605.1.15"
    ),
    "Referer": "https://p.bokecc.com/",
}