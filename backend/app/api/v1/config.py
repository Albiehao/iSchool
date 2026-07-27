"""系统配置 API 路由

注意：AI 聊天历史（chat_history_*）和 AI 配置（yuxi_*）虽然也存储在
SystemConfig 表里，但它们有专用 API（/ai/config, /ai/chat/history），
不会出现在通用配置列表中。
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import require_admin
from app.models.system_config import SystemConfig
from pydantic import BaseModel
from typing import Optional


class ConfigUpdate(BaseModel):
    config_value: str
    description: Optional[str] = None


router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/config", response_model=dict)
def list_configs(db: Session = Depends(get_db)):
    """获取系统配置（过滤掉 AI 聊天历史和 AI 配置等非公共项）"""
    configs = db.query(SystemConfig).order_by(SystemConfig.config_key).all()
    items = []
    for c in configs:
        # 跳过内部使用的配置（AI 聊天历史、AI 配置等）
        if c.config_key.startswith(("chat_history_", "yuxi_")):
            continue
        items.append({
            "id": c.id,
            "config_key": c.config_key,
            "config_value": c.config_value,
            "description": c.description,
        })
    return {"code": 200, "data": items}


@router.put("/config/{config_key}", response_model=dict)
def update_config(config_key: str, data: ConfigUpdate, db: Session = Depends(get_db)):
    """更新系统配置（不存在则自动创建）"""
    config = db.query(SystemConfig).filter(SystemConfig.config_key == config_key).first()
    if not config:
        config = SystemConfig(
            config_key=config_key,
            config_value=data.config_value,
            description=data.description or "",
        )
        db.add(config)
    else:
        config.config_value = data.config_value
        if data.description is not None:
            config.description = data.description
    db.commit()
    return {"code": 200, "message": "配置已更新"}


@router.delete("/config/{config_key}", response_model=dict)
def delete_config(config_key: str, db: Session = Depends(get_db)):
    """删除系统配置项（可用于清理遗留/废弃的配置）"""
    config = db.query(SystemConfig).filter(SystemConfig.config_key == config_key).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置项不存在")
    db.delete(config)
    db.commit()
    return {"code": 200, "message": "配置已删除"}
