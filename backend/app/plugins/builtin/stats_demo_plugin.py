"""统计数据接入演示插件（Demo Study Stats）

这是一个「可运行的模板」，演示如何实现一个 DataPlugin 将外部学习统计数据
接入 iSchool 统计系统。它不连真实系统，而是用内存里的假数据展示
``sync_study_data`` 的返回格式与使用方式。

真实实现里通常长这样：:

    def sync_study_data(self, ctx, session, since=None):
        params = {}
        if since:
            params["after"] = since.isoformat()
        resp = ctx.get("/api/study-records", params=params)
        resp.raise_for_status()
        data = resp.json()
        records = []
        for item in data["items"]:
            records.append(ExternalStudyRecord(
                study_date=datetime.fromisoformat(item["date"]).date(),
                minutes_watched=item["minutes"],
                subject_name=item.get("subject"),
                course_name=item.get("course"),
            ))
        return ExternalStudyData(records=records, source="某学习平台")
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.plugins import (
    AuthSession,
    DataPlugin,
    ExternalStudyData,
    ExternalStudyRecord,
    PluginAuthError,
    PluginContext,
    PluginCredentials,
    PluginMetadata,
    register_plugin,
)


@register_plugin
class DemoStudyStatsPlugin(DataPlugin):
    """演示用统计数据接入插件。"""

    metadata = PluginMetadata(
        key="demo_study_stats",
        name="演示统计数据",
        version="1.0.0",
        author="iSchool",
        description="演示 DataPlugin 工作方式的示例插件（使用内存假数据，不连真实系统）",
        requires_credentials=False,  # 演示插件无需登录
        default_base_url=None,
        category="data",  # 标记为数据插件
        config_fields=[],
    )

    # ── 假数据：模拟从外部系统拉取的学习记录 ────────────────────
    _FAKE_RECORDS = [
        {"date": "2026-07-01", "minutes": 45, "subject": "计算机"},
        {"date": "2026-07-01", "minutes": 30, "subject": "英语"},
        {"date": "2026-07-02", "minutes": 60, "subject": "计算机"},
        {"date": "2026-07-02", "minutes": 20, "subject": "数学"},
        {"date": "2026-07-03", "minutes": 90, "subject": "计算机"},
        {"date": "2026-07-04", "minutes": 25, "subject": "英语"},
        {"date": "2026-07-05", "minutes": 50, "subject": "数学"},
        {"date": "2026-07-06", "minutes": 35, "subject": "计算机"},
        {"date": "2026-07-07", "minutes": 70, "subject": "英语"},
    ]

    def login(
        self, ctx: PluginContext, credentials: PluginCredentials
    ) -> AuthSession:
        """演示插件无需真实登录。"""
        return AuthSession(
            token="demo-token",
            expires_at=datetime.now(timezone.utc),
        )

    def sync_study_data(
        self,
        ctx: PluginContext,
        session: AuthSession,
        since: Optional[datetime] = None,
    ) -> ExternalStudyData:
        """返回假数据模拟外部学习记录。"""
        records = []
        for item in self._FAKE_RECORDS:
            rec_date = datetime.strptime(item["date"], "%Y-%m-%d").date()
            # 增量同步过滤
            if since and datetime.combine(rec_date, datetime.min.time(), tzinfo=timezone.utc) < since:
                continue
            records.append(
                ExternalStudyRecord(
                    study_date=rec_date,
                    minutes_watched=item["minutes"],
                    subject_name=item["subject"],
                )
            )
        return ExternalStudyData(
            records=records,
            source="演示数据（假数据）",
        )
