"""启航教育（iqihang.com）网课插件

对接考研启航（www.iqihang.com）的「我的课程」，实现四步流程：

    1. login()          账号密码 → /api/ark/sso/login 拿 JWT token；再用
                        /api/ark/web/v1/user/info 拿 userId（后续取流要用）
    2. fetch_catalog()  /user/course/course-list 拿到每门课的 enrollId 与
                        productCurriculumId → /course/catalog/{pcid} 拿目录树 →
                        遍历取每个视频课时的 vid
    3. resolve_media()  视频托管在 CC 视频(bokecc.com)：
                        GET p.bokecc.com/servlet/getvideofile
                        关键参数：siteid（课程视频的 CC 账号，常量）、
                        vc="{userId}:{enrollId}"、playtype=1；且请求必须带
                        白名单域的 Referer。响应为 JSONP，copies 里是多档
                        清晰度的可播 m3u8（已含 t/key 签名）。

以上链路已通过浏览器抓包 + 服务端 httpx 双重验证。
"""
from __future__ import annotations

import json
import logging
import re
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

# ── 常量（来自逆向确认） ───────────────────────────────────────
_DEFAULT_BASE = "https://www.iqihang.com"

# 课程视频所属的 CC 视频账号（siteid），硬编码在启航前端 learn.js 中，
# 对所有课程视频通用；注意不要用封面/预览视频的 siteid。
_CC_SITEID = "A183AC83A2983CCC"
_CC_GETVIDEOFILE = "https://p.bokecc.com/servlet/getvideofile"

# 伪装成浏览器的 UA（CC 视频侧对来源较敏感）
_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

# 视频清晰度：quality 值越大越清晰（40=超清/20=高清/10=清晰）
_QUALITY_OPTIONS = [
    {"label": "超清（1080P）", "value": "40"},
    {"label": "高清", "value": "20"},
    {"label": "清晰", "value": "10"},
]


@register_plugin
class IqihangPlugin(CoursePlugin):
    """启航教育网课插件。"""

    metadata = PluginMetadata(
        key="iqihang",
        name="启航教育",
        version="1.0.0",
        author="iSchool",
        description="考研启航（iqihang.com）「我的课程」视频源，支持账号密码登录并解析 CC 视频 m3u8。",
        homepage="https://www.iqihang.com",
        logo_url="https://image-prod.iqihang.com/project/ark-student-pc/favicon.ico",
        requires_credentials=True,
        default_base_url=_DEFAULT_BASE,
        config_fields=[
            ConfigField(
                key="quality",
                label="视频清晰度",
                type="select",
                required=False,
                default="40",
                help_text="优先选择的清晰度；若该档不存在则自动降级到最接近的可用清晰度。",
                options=_QUALITY_OPTIONS,
            ),
        ],
    )

    # ── 第 1 步：登录 ─────────────────────────────────────────
    def login(self, ctx: PluginContext, credentials: PluginCredentials) -> AuthSession:
        if not credentials.username or not credentials.password:
            raise PluginAuthError("请填写启航账号（手机号）与密码")

        payload = {
            "loginType": 2,        # 2 = 账号密码登录
            "clientType": 1,
            "registerPlatform": 2,
            "terminal": 4,
            "account": credentials.username,
            "password": credentials.password,
        }
        try:
            resp = ctx.post("/api/ark/sso/login", json=payload)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:  # noqa: BLE001
            raise PluginAuthError(f"登录请求失败：{e}") from e

        if data.get("code") != 0:
            raise PluginAuthError(data.get("msg") or data.get("message") or "账号或密码错误")

        token = (data.get("data") or {}).get("token")
        if not token:
            raise PluginAuthError("登录响应中未找到 token")

        auth_headers = {"Authorization": f"Bearer {token}"}

        # 取 userId —— 后续 CC 取流的 vc 参数需要 {userId}:{enrollId}
        user_id: Optional[Any] = None
        try:
            info = ctx.get("/api/ark/web/v1/user/info", headers=auth_headers)
            info.raise_for_status()
            user_id = (info.json().get("data") or {}).get("id")
        except Exception:  # noqa: BLE001 - userId 缺失将在取流阶段报错
            user_id = None

        if user_id is None:
            raise PluginAuthError("登录成功但无法获取用户信息（userId），无法解析视频")

        return AuthSession(
            token=token,
            headers=auth_headers,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
            raw={"user_id": user_id},
        )

    # ── 第 2 步：拉取并解析课程目录 ────────────────────────────
    def fetch_catalog(self, ctx: PluginContext, session: AuthSession) -> RemoteCatalog:
        try:
            resp = ctx.get(
                "/api/ark/web/v1/user/course/course-list",
                params={"isMarketingCourse": 0, "type": 1},
            )
            resp.raise_for_status()
            body = resp.json()
        except Exception as e:  # noqa: BLE001
            raise CatalogFetchError(f"获取课程列表失败：{e}") from e

        if body.get("code") != 0:
            raise CatalogFetchError(body.get("msg") or "获取课程列表失败")

        courses: List[RemoteCourse] = []
        for item in body.get("data") or []:
            pcid = item.get("productCurriculumId")
            enroll_id = item.get("id")
            if pcid is None or enroll_id is None:
                continue

            title = item.get("productName") or item.get("curriculumName") or f"课程{pcid}"
            cover = (
                item.get("coverPc")
                or item.get("cover")
                or item.get("productImg")
                or item.get("image")
            )

            lessons = self._fetch_course_lessons(ctx, pcid, enroll_id)
            courses.append(
                RemoteCourse(
                    external_id=str(pcid),
                    title=title,
                    description=item.get("introduction") or item.get("description"),
                    cover_url=cover,
                    lessons=lessons,
                    extra={"enroll_id": enroll_id, "product_curriculum_id": pcid},
                )
            )

        return RemoteCatalog(courses=courses)

    def _fetch_course_lessons(
        self, ctx: PluginContext, pcid: Any, enroll_id: Any
    ) -> List[RemoteLesson]:
        """拉取单门课的目录树，遍历出全部视频课时。"""
        try:
            resp = ctx.get(f"/api/ark/web/v1/course/catalog/{pcid}")
            resp.raise_for_status()
            body = resp.json()
        except Exception as e:  # noqa: BLE001
            raise CatalogFetchError(f"获取课程目录失败(pcid={pcid})：{e}") from e

        if body.get("code") != 0:
            raise CatalogFetchError(body.get("msg") or f"获取课程目录失败(pcid={pcid})")

        nodes = (body.get("data") or {}).get("courseNodes") or []
        self._dump_tree(nodes)  # DEBUG: print tree structure
        lessons: List[RemoteLesson] = []
        counter = {"n": 0}
        self._walk_nodes(nodes, enroll_id, lessons, counter)
        return lessons

    def _dump_tree(self, nodes: List[Dict], depth: int = 0) -> None:
        """DEBUG: 打印目录树结构到 stdout"""
        prefix = "  " * depth
        for node in nodes or []:
            nt = node.get("type")
            name = node.get("name", "")
            rcount = len(node.get("resourceList") or [])
            ccount = len(node.get("children") or [])
            rnames = [r.get("resourceName","") for r in (node.get("resourceList") or [])[:3]]
            if rnames:
                print(f"{prefix}[type={nt}] \"{name}\" resources={rcount} children={ccount} e.g. {rnames}")
            else:
                print(f"{prefix}[type={nt}] \"{name}\" resources={rcount} children={ccount}")
            self._dump_tree(node.get("children") or [], depth + 1)

    def _walk_nodes(
        self,
        nodes: List[Dict[str, Any]],
        enroll_id: Any,
        out: List[RemoteLesson],
        counter: Dict[str, int],
        path: Optional[List[str]] = None,
        group_name: str = "",
    ) -> None:
        """递归遍历目录树，保持完整的目录路径。

        启航 API 的节点约定：
          - type=1：目录节点（可多层嵌套，如 "线性代数" → "第1讲"）
          - type=2：资源节点，其 resourceList 中的视频资源转为课时

        每个课时在 extra 中保存：
          - group_title：所在讲次/分组名（兼容旧逻辑，供前端按组聚合）
          - node_path：从根到当前课时所在目录的完整路径列表
            例如 ["线性代数", "第1讲"] 表示该课时位于 线性代数 > 第1讲 目录下
        """
        path = path or []
        for node in nodes or []:
            node_type = node.get("type")
            node_name = node.get("name", "")
            # type=2 节点视为一个讲次，其下的资源都归属于这个讲次
            effective_group = node_name if node_type == 2 else group_name

            # 将当前 type=1 节点名称加入路径（type=2 节点不生成文件夹层级）
            # 这样 type=1 节点的 resourceList 视频属于该节点对应的目录层级，
            # type=1 节点的 children（子目录）也会继承此路径。
            effective_path = path + ([node_name] if node_type == 1 else [])

            for res in node.get("resourceList") or []:
                vid = res.get("vid")
                # resourceType=3 为视频；无 vid 的资源（讲义/习题等）跳过
                if not vid or (res.get("resourceType") not in (None, 3)):
                    continue
                out.append(
                    RemoteLesson(
                        external_id=str(res.get("resourceId") or vid),
                        title=res.get("resourceName") or node_name or "未命名课时",
                        order=counter["n"],
                        duration=_to_float(res.get("duration")),
                        media_ref={"vid": vid, "enroll_id": enroll_id},
                        extra={
                            "group_title": effective_group,
                            "node_path": list(effective_path),
                        },
                    )
                )
                counter["n"] += 1
            children = node.get("children")
            if children:
                self._walk_nodes(children, enroll_id, out, counter, effective_path, effective_group)

    # ── 第 3 步：解析课时得到 m3u8 地址 ────────────────────────
    def resolve_media(
        self, ctx: PluginContext, session: AuthSession, lesson: RemoteLesson
    ) -> MediaSource:
        vid = lesson.media_ref.get("vid")
        enroll_id = lesson.media_ref.get("enroll_id")
        user_id = session.raw.get("user_id")
        if not vid:
            raise MediaResolveError("课时缺少 vid，无法解析媒体")
        if user_id is None or enroll_id is None:
            raise MediaResolveError("缺少 userId/enrollId，无法构造取流参数（请重新登录）")

        referer = (ctx.base_url or (_DEFAULT_BASE + "/"))
        params = {
            "vid": vid,
            "siteid": _CC_SITEID,
            "version": 20140214,
            "hlssupport": 1,
            "vc": f"{user_id}:{enroll_id}",
            "playtype": 1,
            "callback": "cc_jsonp_callback",
            "mediatype": "undefined",
        }
        cc_headers = {"User-Agent": _BROWSER_UA, "Referer": referer}

        try:
            resp = ctx.get(_CC_GETVIDEOFILE, params=params, headers=cc_headers)
            resp.raise_for_status()
        except Exception as e:  # noqa: BLE001
            raise MediaResolveError(f"CC 取流请求失败：{e}") from e

        data = _parse_jsonp(resp.text)
        if not data:
            raise MediaResolveError("CC 取流响应解析失败（非预期的 JSONP 格式）")

        if data.get("status") != 1:
            raise MediaResolveError(
                f"CC 取流失败，status={data.get('status')}（视频可能未授权或参数错误）"
            )

        copies = data.get("copies") or []
        if not copies:
            raise MediaResolveError("CC 未返回任何可播地址（copies 为空）")

        chosen = _pick_copy(copies, str(ctx.config.get("quality", "40")))
        play_url = chosen.get("playurl")
        if not play_url:
            raise MediaResolveError("选中的清晰度缺少 playurl")

        return MediaSource(
            kind="m3u8",
            url=play_url,
            headers={"User-Agent": _BROWSER_UA, "Referer": referer},
            extra={
                "quality": chosen.get("quality"),
                "desp": chosen.get("desp"),
                "vid": vid,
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


def _parse_jsonp(text: str) -> Dict[str, Any]:
    """从 JSONP 响应（cb({...})）中抽取 JSON 对象。"""
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}


def _pick_copy(copies: List[Dict[str, Any]], preferred: str) -> Dict[str, Any]:
    """按偏好清晰度挑选 copy；不存在则降级到 quality 最接近的可用档。"""
    try:
        target = int(preferred)
    except (TypeError, ValueError):
        target = 40

    # 优先精确匹配
    for cp in copies:
        if str(cp.get("quality")) == str(target):
            return cp

    # 否则选 quality 与目标差值最小的（同差取更高清）
    def _q(cp: Dict[str, Any]) -> int:
        try:
            return int(cp.get("quality") or 0)
        except (TypeError, ValueError):
            return 0

    return min(copies, key=lambda cp: (abs(_q(cp) - target), -_q(cp)))
