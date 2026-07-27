"""学丞教育（ixuecheng.cn）网课插件

对接学丞晓艳课堂（ixuecheng.cn），支持两种课程类型：

**独立课程**（getMyCourseList → getDetail）
  - chapters[].lessons[].videoUrl → 直接返回视频地址
  - courseOperations[].videos[].path → getCatalogDetail 展开 → toResource 解析视频

**图书课程**（getMyBookList → book/detail → 获取图书内的课程）
  - courses[].videos[] 为目录 → getCatalogDetail 展开课时 → playVideo 获取 m3u8

四步流程：
    1. login()          账号密码 → POST /api/main/login/passwordLogin 拿 JWT
    2. fetch_catalog()  遍历独立课程 + 图书课程，合并为统一目录
    3. resolve_media()  根据 media_ref 的类型：直接 videoUrl 或 playVideo 端点

注意：
- getCatalogDetail 返回的课时不含 videoUrl，需通过 playVideo 端点获取 m3u8
- playVideo 返回 AES-128 加密的 HLS 流，播放器自动处理解密
- access_token 有效期约 24 小时，过期后框架自动重新登录
- 需要自定义请求头 X-App-ID / X-Auth-Timestamp / X-Auth-Source 等
"""
from __future__ import annotations

import json
import re
import uuid
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.plugins import (
    AuthSession,
    CatalogFetchError,
    ConfigField,
    CoursePlugin,
    MediaResolveError,
    MediaSource,
    PluginAuthError,
    PluginContext,
    PluginCredentials,
    PluginMetadata,
    RemoteCatalog,
    RemoteCourse,
    RemoteLesson,
    register_plugin,
)

_DEFAULT_BASE = "https://ixuecheng.cn"
_API_PREFIX = "/api/main"


def _make_custom_headers() -> Dict[str, str]:
    """生成学丞平台要求的自定义请求头（反爬虫校验）。

    前端 axios 拦截器在每个请求前自动注入这些头，缺少会导致 500/403。
    """
    ts = str(int(time.time() * 1000))
    rid = str(uuid.uuid4())
    bid = str(uuid.uuid4())
    return {
        "X-App-ID": "com.ixuechengpc",
        "X-Auth-Timestamp": ts,
        "X-Auth-Source": "4",
        "X-App-Version": "1.0.0",
        "X-App-channel": "pc",
        "X-Request-ID": f"pc-{ts}-{rid}",
        "X-USER-Rid": bid,
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
    }


@register_plugin
class IxuechengPlugin(CoursePlugin):
    """学丞教育网课插件。"""

    metadata = PluginMetadata(
        key="ixuecheng",
        name="学丞教育",
        version="1.0.0",
        author="iSchool",
        description="学丞晓艳课堂（ixuecheng.cn）网课与图书配套视频，支持账号密码登录。",
        homepage="https://ixuecheng.cn",
        logo_url="https://ixuecheng.cn/assets/login_logo-N9TZktB1.png",
        requires_credentials=True,
        default_base_url=_DEFAULT_BASE,
        config_fields=[
            ConfigField(
                key="quality",
                label="视频清晰度",
                type="select",
                required=False,
                default="1",
                help_text="选择拉取的视频清晰度，较高的清晰度需要更好的网络带宽",
                options=[
                    {"label": "480p (标清)", "value": "1"},
                    {"label": "720p (高清)", "value": "2"},
                    {"label": "1080p (超清)", "value": "3"},
                ],
            ),
        ],
    )

    # ── 生命周期：每次操作前预热自定义请求头 ──────────────────
    def setup(self, ctx: PluginContext) -> None:
        # 学丞 API 的所有请求都需要自定义 X-* 请求头
        ctx.apply_session(cookies={}, headers=_make_custom_headers())

    # ── 第 1 步：登录 ─────────────────────────────────────────
    def login(self, ctx: PluginContext, credentials: PluginCredentials) -> AuthSession:
        if not credentials.username or not credentials.password:
            raise PluginAuthError("请填写学丞平台账号（手机号）与密码")

        # 注意：必须是 form-urlencoded，字段名为 username（不是 phone）
        payload = {
            "username": credentials.username,
            "password": credentials.password,
        }
        try:
            resp = ctx.post(f"{_API_PREFIX}/login/passwordLogin", data=payload)
            resp.raise_for_status()
            body = resp.json()
        except Exception as e:
            raise PluginAuthError(f"登录请求失败：{e}") from e

        if not body.get("success"):
            msg = body.get("errorMsg") or "账号或密码错误"
            raise PluginAuthError(msg)

        data = body.get("data") or {}
        token = data.get("token") or data.get("accessToken")
        if not token:
            raise PluginAuthError("登录响应中未找到 token")

        # 解码 JWT 获取精确过期时间
        expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
        try:
            payload_part = token.split(".")[1]
            padded = payload_part + "=" * (4 - len(payload_part) % 4)
            decoded = json.loads(
                __import__("base64").urlsafe_b64decode(padded).decode("utf-8")
            )
            exp_ts = decoded.get("exp")
            if exp_ts:
                expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc)
        except Exception:
            pass

        customer_id = data.get("customerId") or ""

        return AuthSession(
            token=token,
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent": _make_custom_headers()["User-Agent"],
            },
            expires_at=expires_at,
            raw={
                "customer_id": customer_id,
                "refresh_token": data.get("refreshToken", ""),
            },
        )

    # ── 第 2 步：拉取并解析课程目录 ────────────────────────────
    def fetch_catalog(self, ctx: PluginContext, session: AuthSession) -> RemoteCatalog:
        """合并独立课程与图书课程，返回统一目录。"""
        result: List[RemoteCourse] = []

        # 1. 独立课程（getMyCourseList）
        for item in self._fetch_course_list(ctx):
            course_id = item.get("courseId")
            if not course_id:
                continue

            title = item.get("name") or f"课程{course_id}"
            cover = item.get("coverImage") or item.get("detailMainImageUrl") or ""

            teachers = item.get("teachers") or []
            teacher_names = [t.get("name", "") for t in teachers if t.get("name")]
            desc_parts = []
            if teacher_names:
                desc_parts.append(f"讲师：{'、'.join(teacher_names)}")
            if item.get("expiryTimeDate"):
                desc_parts.append(f"有效至：{item['expiryTimeDate']}")
            description = "；".join(desc_parts) if desc_parts else None

            lessons = self._fetch_course_lessons(ctx, course_id, book_id="")
            result.append(
                RemoteCourse(
                    external_id=str(course_id),
                    title=title,
                    description=description,
                    cover_url=cover,
                    lessons=lessons,
                    extra={"course_id": course_id, "course_type": "standalone"},
                )
            )

        # 2. 图书课程（getMyBookList → book/detail → 展开）
        for book in self._fetch_book_list(ctx):
            book_id = book.get("bookId")
            if not book_id:
                continue
            book_name = book.get("bookName") or f"图书{book_id}"
            book_cover = book.get("coverImageUrl") or ""
            book_detail = self._fetch_book_detail(ctx, book_id)

            for bc in (book_detail.get("courses") or []):
                cid = bc.get("courseId")
                if not cid:
                    continue
                course_name = bc.get("courseName") or bc.get("alias") or f"课程{cid}"
                catalogs = bc.get("videos") or []
                lessons: List[RemoteLesson] = []
                order = 0

                for cat in catalogs:
                    cat_id = cat.get("id")
                    cat_title = cat.get("title", "")
                    cat_path = cat.get("path", "")
                    if not cat_id or not cat_path:
                        continue

                    catalog_lessons = self._fetch_catalog_detail(
                        ctx, cat_path, book_id, cid, cat_id
                    )
                    for cl in catalog_lessons:
                        cl.order = order
                        cl.extra.setdefault("node_path", []).append(cat_title)
                        cl.extra["group_title"] = cat_title
                        order += 1
                    lessons.extend(catalog_lessons)

                result.append(
                    RemoteCourse(
                        external_id=f"book_{book_id}_{cid}",
                        title=f"{book_name} - {course_name}",
                        cover_url=book_cover,
                        lessons=lessons,
                        extra={
                            "course_id": cid,
                            "book_id": book_id,
                            "course_type": "book",
                        },
                    )
                )

        return RemoteCatalog(courses=result)

    def _fetch_course_list(self, ctx: PluginContext) -> List[Dict[str, Any]]:
        """获取我的课程列表（支持分页）。"""
        all_courses: List[Dict[str, Any]] = []
        page = 1
        page_size = 50

        while True:
            try:
                resp = ctx.get(
                    f"{_API_PREFIX}/course/getMyCourseList",
                    params={"page": page, "size": page_size},
                )
                resp.raise_for_status()
                body = resp.json()
            except Exception as e:
                raise CatalogFetchError(f"获取课程列表失败（第{page}页）：{e}") from e

            if not body.get("success"):
                raise CatalogFetchError(body.get("errorMsg") or "获取课程列表失败")

            data = body.get("data") or {}
            rows = data.get("rows") or []
            all_courses.extend(rows)

            total = data.get("total", 0)
            if page * page_size >= total:
                break
            page += 1

        return all_courses

    def _fetch_course_lessons(
        self, ctx: PluginContext, course_id: str, book_id: str = ""
    ) -> List[RemoteLesson]:
        """获取单门课程的章节与课时，合并两种课时来源。

        1. chapters[].lessons[].videoUrl → 直接有视频地址的课时
        2. courseOperations[].videos[] → 目录型课时，需 getCatalogDetail 展开
        """
        try:
            resp = ctx.get(
                f"{_API_PREFIX}/course/getDetail",
                params={"courseId": course_id},
            )
            resp.raise_for_status()
            body = resp.json()
        except Exception as e:
            raise CatalogFetchError(
                f"获取课程详情失败(courseId={course_id})：{e}"
            ) from e

        if not body.get("success"):
            raise CatalogFetchError(
                body.get("errorMsg") or f"获取课程详情失败(courseId={course_id})"
            )

        data = body.get("data") or {}
        lessons: List[RemoteLesson] = []
        order_counter = 0

        # ── 来源 1：chapters[].lessons[].videoUrl ──────────────
        for chapter in data.get("chapters") or []:
            chapter_name = chapter.get("chapterName", "")
            chapter_lessons = chapter.get("lessons") or []

            for lesson_item in chapter_lessons:
                lesson_id = lesson_item.get("lessonId")
                video_url = lesson_item.get("videoUrl", "")

                if not lesson_id:
                    continue
                lesson_title = lesson_item.get("lessonName") or "未命名课时"
                duration = _to_float(lesson_item.get("duration"))

                lessons.append(
                    RemoteLesson(
                        external_id=str(lesson_id),
                        title=lesson_title,
                        order=order_counter,
                        duration=duration,
                        media_ref={
                            "video_url": video_url,
                            "course_id": course_id,
                        },
                        extra={
                            "chapter_name": chapter_name,
                            "node_path": [chapter_name] if chapter_name else [],
                            "group_title": chapter_name,
                        },
                    )
                )
                order_counter += 1

        # ── 来源 2：courseOperations[].videos[]（目录，需展开） ──
        for op in data.get("courseOperations") or []:
            cat_title = op.get("name", "")
            for v in op.get("videos") or []:
                cat_id = v.get("id")
                cat_path = v.get("path", "")
                if not cat_id or not cat_path:
                    continue

                catalog_lessons = self._fetch_catalog_detail(
                    ctx, cat_path, book_id, course_id, cat_id
                )
                for cl in catalog_lessons:
                    cl.order = order_counter
                    cl.extra.setdefault("node_path", []).append(cat_title)
                    cl.extra["group_title"] = cat_title
                    order_counter += 1
                lessons.extend(catalog_lessons)

        return lessons

    # ── 图书相关方法 ──────────────────────────────────────────
    def _fetch_book_list(self, ctx: PluginContext) -> List[Dict[str, Any]]:
        """获取我的图书列表（支持分页）。"""
        all_books: List[Dict[str, Any]] = []
        page = 1
        page_size = 50

        while True:
            try:
                resp = ctx.get(
                    f"{_API_PREFIX}/book/getMyBookList",
                    params={"page": page, "size": page_size},
                )
                resp.raise_for_status()
                body = resp.json()
            except Exception as e:
                raise CatalogFetchError(f"获取图书列表失败（第{page}页）：{e}") from e

            if not body.get("success"):
                raise CatalogFetchError(body.get("errorMsg") or "获取图书列表失败")

            rows = (body.get("data") or {}).get("rows") or []
            all_books.extend(rows)

            total = (body.get("data") or {}).get("total", 0)
            if page * page_size >= total:
                break
            page += 1

        return all_books

    def _fetch_book_detail(self, ctx: PluginContext, book_id: str) -> Dict[str, Any]:
        """获取图书详情，内含 courses[].videos[] 目录结构。"""
        try:
            resp = ctx.get(
                f"{_API_PREFIX}/book/detail",
                params={"bookId": book_id},
            )
            resp.raise_for_status()
            body = resp.json()
        except Exception as e:
            raise CatalogFetchError(f"获取图书详情失败(bookId={book_id})：{e}") from e

        if not body.get("success"):
            raise CatalogFetchError(
                body.get("errorMsg") or f"获取图书详情失败(bookId={book_id})"
            )

        return body.get("data") or {}

    def _fetch_catalog_detail(
        self,
        ctx: PluginContext,
        path: str,
        book_id: str,
        course_id: str,
        catalog_id: str,
    ) -> List[RemoteLesson]:
        """通过 getCatalogDetail 展开某个目录，返回课时列表。

        getCatalogDetail 的 data 返回一个课时数组（不是对象！），
        每个课时没有 videoUrl，需在 resolve_media 中通过 playVideo
        端点获取 AES-128 加密的 m3u8。
        """
        try:
            resp = ctx.get(f"{_API_PREFIX}/book/getCatalogDetail", params={
                "path": path,
                "bookId": book_id or "",
                "courseId": course_id,
                "catalogId": catalog_id,
            })
            resp.raise_for_status()
            body = resp.json()
        except Exception as e:
            raise CatalogFetchError(
                f"获取目录详情失败(path={path})：{e}"
            ) from e

        if not body.get("success"):
            raise CatalogFetchError(
                body.get("errorMsg") or f"获取目录详情失败(path={path})"
            )

        items = body.get("data") or []
        if not isinstance(items, list):
            return []

        lessons: List[RemoteLesson] = []
        for item in items:
            if item.get("type") != "3":
                continue  # 只保留视频类型

            rid = item.get("id", "")
            if not rid:
                continue

            title = item.get("title") or "未命名"
            duration = _parse_duration(item.get("videoDuration", ""))

            lessons.append(
                RemoteLesson(
                    external_id=rid,
                    title=title,
                    duration=duration,
                    media_ref={
                        "resource_id": rid,
                        "book_id": item.get("bookId", book_id),
                        "course_id": item.get("courseId", course_id),
                    },
                    extra={
                        "video_cover": item.get("videoCoverImg", ""),
                        "video_size": item.get("videoSize", ""),
                    },
                )
            )

        return lessons

    # ── 第 3 步：解析课时得到视频地址 ──────────────────────────
    def resolve_media(
        self, ctx: PluginContext, session: AuthSession, lesson: RemoteLesson
    ) -> MediaSource:
        # 情形 A：直接有 video_url（来自 chapters[].lessons[].videoUrl）
        video_url = lesson.media_ref.get("video_url", "")
        if video_url:
            return self._build_media_source(video_url, lesson)

        # 情形 B：通过 playVideo 获取 m3u8（来自 getCatalogDetail 的课时）
        resource_id = lesson.media_ref.get("resource_id")
        if resource_id:
            return self._resolve_via_playvideo(ctx, session, lesson)

        raise MediaResolveError(f"课时[{lesson.title}]缺少 videoUrl 和 resourceId，无法解析")

    def _resolve_via_playvideo(
        self, ctx: PluginContext, session: AuthSession, lesson: RemoteLesson
    ) -> MediaSource:
        """通过 playVideo 端点获取 AES-128 加密的 m3u8 播放列表。

        playVideo 返回纯 m3u8 文本，框架的 fetch_playlist 会 GET 该 URL
        并返回文本给播放器，播放器自动处理 AES-128 解密。
        """
        resource_id = lesson.media_ref.get("resource_id", "")
        course_id = lesson.media_ref.get("course_id", "")
        book_id = lesson.media_ref.get("book_id", "")
        token = session.token or ""
        # 读取插件配置中的清晰度（插件标准），默认 1=480p
        play_quality = self._get_quality(ctx) if hasattr(self, '_get_quality') else ctx.config.get("quality", "1")

        play_url = (
            f"https://api.ixuecheng.cn/resource/playVideo"
            f"?resourceId={resource_id}"
            f"&courseId={course_id}"
            f"&bookId={book_id}"
            f"&token={token}"
            f"&type={play_quality}"
        )

        return MediaSource(
            kind="m3u8",
            url=play_url,
            headers={
                "User-Agent": _make_custom_headers()["User-Agent"],
                "Referer": _DEFAULT_BASE + "/",
            },
        )

    def _build_media_source(
        self, video_url: str, lesson: RemoteLesson
    ) -> MediaSource:
        """统一构建 MediaSource（用于直接 video_url 的课时）。"""
        if not video_url.startswith(("http://", "https://")):
            video_url = _DEFAULT_BASE.rstrip("/") + "/" + video_url.lstrip("/")

        kind: str = "m3u8"
        if ".mp4" in video_url.lower():
            kind = "mp4"
        elif video_url.lower().startswith(("rtmp://", "rtsp://")):
            kind = "other"

        return MediaSource(
            kind=kind,
            url=video_url,
            headers={
                "User-Agent": _make_custom_headers()["User-Agent"],
                "Referer": _DEFAULT_BASE + "/",
            },
            extra={
                "resource_id": lesson.media_ref.get("resource_id", ""),
                "course_id": lesson.media_ref.get("course_id", ""),
            },
        )


# ── 辅助函数 ──────────────────────────────────────────────────
def _to_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_duration(duration_str: str) -> Optional[float]:
    """解析 "MM:SS" 格式时长为秒数。"""
    if not duration_str or not isinstance(duration_str, str):
        return None
    try:
        parts = duration_str.strip().split(":")
        if len(parts) == 2:
            return int(parts[0]) * 60 + int(parts[1])
        elif len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    except (ValueError, IndexError):
        pass
    return None
