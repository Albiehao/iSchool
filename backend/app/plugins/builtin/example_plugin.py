"""示例插件（Demo LMS）

这是一个「可运行的模板」，演示如何实现一个三方网课插件。它不连真实
系统，而是用内存里的假数据展示四步流程与数据契约的填法。

复制本文件、改个 key、把假逻辑替换成真实的 HTTP 请求与 JSON 解析，
即可接入真实的三方网课系统。真实实现里通常长这样：

    def login(self, ctx, credentials):
        resp = ctx.post("/api/login", json={
            "username": credentials.username,
            "password": credentials.password,
        })
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise PluginAuthError(data.get("msg", "登录失败"))
        return AuthSession(
            token=data["data"]["token"],
            headers={"Authorization": f"Bearer {data['data']['token']}"},
            expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
        )
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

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

# ── 假数据：模拟三方系统返回的课程 JSON ────────────────────────
_FAKE_DB = {
    "demo": {  # 账号 demo 的课程
        "courses": [
            {
                "id": "c-101",
                "title": "Python 入门",
                "desc": "从零开始的 Python",
                "cover": "https://example.com/cover/101.jpg",
                "lessons": [
                    {"id": "l-1001", "title": "第1讲 环境搭建", "video": "v-1001", "dur": 720.0},
                    {"id": "l-1002", "title": "第2讲 变量与类型", "video": "v-1002", "dur": 810.0},
                ],
            },
            {
                "id": "c-102",
                "title": "数据结构",
                "desc": "常见数据结构与算法",
                "cover": None,
                "lessons": [
                    {"id": "l-2001", "title": "第1讲 数组与链表", "video": "v-2001", "dur": 900.0},
                ],
            },
        ]
    }
}


@register_plugin
class DemoLmsPlugin(CoursePlugin):
    """示例网课系统插件。"""

    metadata = PluginMetadata(
        key="demo_lms",
        name="示例网课系统",
        version="1.0.0",
        author="iSchool",
        description="用于演示插件框架的示例插件（使用内存假数据，不连真实系统）",
        homepage="https://example.com/docs/plugin",
        logo_url=None,  # 不提供则前端显示默认图标
        requires_credentials=True,
        default_base_url="https://demo-lms.example.com",
        # 除账号密码外，声明一个额外配置：清晰度选择
        config_fields=[
            ConfigField(
                key="quality",
                label="视频清晰度",
                type="select",
                required=False,
                default="hd",
                help_text="选择拉取的清晰度",
                options=[
                    {"label": "高清", "value": "hd"},
                    {"label": "标清", "value": "sd"},
                ],
            ),
        ],
    )

    # 第 1 步：登录 ───────────────────────────────────────────
    def login(self, ctx: PluginContext, credentials: PluginCredentials) -> AuthSession:
        # 真实实现：ctx.post(登录接口) 拿 token；这里用假校验
        if credentials.username not in _FAKE_DB or credentials.password != "123456":
            raise PluginAuthError("账号或密码错误（示例插件固定密码 123456）")
        token = f"demo-token-{credentials.username}"
        return AuthSession(
            token=token,
            headers={"Authorization": f"Bearer {token}"},
            expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
            raw={"username": credentials.username},
        )

    # 第 2 步：拉取并解析课程目录 ──────────────────────────────
    def fetch_catalog(self, ctx: PluginContext, session: AuthSession) -> RemoteCatalog:
        username = session.raw.get("username")
        record = _FAKE_DB.get(username)
        if record is None:
            raise CatalogFetchError("会话无效，请重新登录")
        courses = []
        for c in record["courses"]:
            lessons = [
                RemoteLesson(
                    external_id=le["id"],
                    title=le["title"],
                    order=idx,
                    duration=le.get("dur"),
                    # media_ref 存解析媒体所需的引用信息，由插件自定义
                    media_ref={"video_id": le["video"]},
                )
                for idx, le in enumerate(c["lessons"])
            ]
            courses.append(
                RemoteCourse(
                    external_id=c["id"],
                    title=c["title"],
                    description=c.get("desc"),
                    cover_url=c.get("cover"),
                    lessons=lessons,
                )
            )
        return RemoteCatalog(courses=courses)

    # 第 3 步：解析课时得到 m3u8 地址 ──────────────────────────
    def resolve_media(
        self, ctx: PluginContext, session: AuthSession, lesson: RemoteLesson
    ) -> MediaSource:
        video_id = lesson.media_ref.get("video_id")
        if not video_id:
            raise MediaResolveError("课时缺少 video_id，无法解析媒体")
        quality = ctx.config.get("quality", "hd")
        # 真实实现：ctx.get(播放接口, params={videoId, token}) 拿到 m3u8 地址
        m3u8_url = f"https://demo-lms.example.com/vod/{video_id}_{quality}.m3u8"
        return MediaSource(
            kind="m3u8",
            url=m3u8_url,
            headers={"Authorization": f"Bearer {session.token}"},
        )
