"""AI 对话 API（Yuxi JWT 登录 + Agent 选择）"""
import time
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import httpx
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import get_current_user, require_admin
from app.models.user import User
from app.models.system_config import SystemConfig

logger = logging.getLogger("ischool.ai")
router = APIRouter()

# ── 配置读写 ──────────────────────────────────────────

CONFIG_KEYS = {
    "yuxi_base_url": "Yuxi 服务地址",
    "yuxi_username": "Yuxi 登录账号",
    "yuxi_password": "Yuxi 登录密码",
    "yuxi_agent_slug": "Yuxi Agent Slug",
}


def _get_config(db: Session) -> dict:
    rows = db.query(SystemConfig).filter(SystemConfig.config_key.in_(CONFIG_KEYS)).all()
    cfg = {r.config_key: r.config_value for r in rows}
    return {
        "yuxi_base_url": cfg.get("yuxi_base_url", ""),
        "yuxi_username": cfg.get("yuxi_username", ""),
        "yuxi_password": cfg.get("yuxi_password", ""),
        "yuxi_agent_slug": cfg.get("yuxi_agent_slug", ""),
    }


# ── JWT 缓存 ──────────────────────────────────────────

_jwt_token: Optional[str] = None
_jwt_expires: float = 0
_jwt_cache_key: str = ""


def _ensure_token(base_url: str, username: str, password: str) -> str:
    global _jwt_token, _jwt_expires, _jwt_cache_key
    cache_key = f"{base_url}|{username}|{password}"
    now = time.time()
    if _jwt_token and now < _jwt_expires - 60 and _jwt_cache_key == cache_key:
        return _jwt_token

    with httpx.Client(timeout=30) as client:
        resp = client.post(
            f"{base_url}/api/auth/token",
            data={"username": username, "password": password},
        )
        resp.raise_for_status()
        data = resp.json()
        _jwt_token = data["access_token"]
        _jwt_cache_key = cache_key
        _jwt_expires = now + 43200  # 12h 缓存
        logger.info("Yuxi JWT refreshed")
        return _jwt_token


def _headers(base_url: str, username: str, password: str) -> dict:
    return {
        "Authorization": f"Bearer {_ensure_token(base_url, username, password)}",
        "Content-Type": "application/json",
    }


# ── 运行时缓存（每次请求从 DB 读取后设置）────────────
_rt_base_url: str = ""
_rt_user: str = ""
_rt_pass: str = ""


def _h() -> dict:
    return _headers(_rt_base_url, _rt_user, _rt_pass)


# ── 配置管理（管理员）────────────────────────────────

class AIConfigUpdate(BaseModel):
    yuxi_base_url: str = ""
    yuxi_username: str = ""
    yuxi_password: str = ""
    yuxi_agent_slug: str = ""


@router.get("/ai/config", response_model=dict)
def get_ai_config(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    cfg = _get_config(db)
    # 不返回密码明文
    cfg["yuxi_password"] = "********" if cfg["yuxi_password"] else ""
    return {"code": 200, "data": cfg}


@router.put("/ai/config", response_model=dict)
def update_ai_config(
    data: AIConfigUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    for key in CONFIG_KEYS:
        if key not in data.model_fields_set:
            continue
        value = getattr(data, key, "")
        # 密码掩码保护：如果传过来的是 ******* 则不覆盖
        if key == "yuxi_password" and value == "********":
            continue
        config = db.query(SystemConfig).filter(SystemConfig.config_key == key).first()
        if config:
            config.config_value = value
        else:
            db.add(SystemConfig(config_key=key, config_value=value, description=CONFIG_KEYS[key]))
    db.commit()
    return {"code": 200, "message": "AI 配置已保存"}


# ── Agent 列表 ───────────────────────────────────────

@router.get("/ai/agents", response_model=dict)
def list_ai_agents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cfg = _get_config(db)
    if not cfg["yuxi_base_url"] or not cfg["yuxi_username"] or not cfg["yuxi_password"]:
        raise HTTPException(status_code=400, detail="请先配置 Yuxi 服务地址和登录账号")

    global _rt_base_url, _rt_user, _rt_pass
    _rt_base_url, _rt_user, _rt_pass = cfg["yuxi_base_url"].rstrip("/"), cfg["yuxi_username"], cfg["yuxi_password"]

    try:
        with httpx.Client(timeout=30) as client:
            resp = client.get(f"{_rt_base_url}/api/agent", headers=_h())
            resp.raise_for_status()
            agents = resp.json().get("agents", [])
            items = [{"slug": a["slug"], "name": a.get("name", a["slug"]), "description": a.get("description", "")} for a in agents]
            return {"code": 200, "data": {"items": items, "total": len(items)}}
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Yuxi 查询失败: {e.response.status_code}")
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail="无法连接到 Yuxi 服务")


# ── 对话历史存储（iSchool DB）────────────────────────

class HistorySaveRequest(BaseModel):
    course_id: str
    messages: list  # [{role, content}, ...]


@router.post("/ai/chat/history", response_model=dict)
def save_chat_history(
    data: HistorySaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """保存当前课程+用户的对话历史"""
    import json as _json
    key = f"chat_history_{current_user.id}_{data.course_id}"
    cfg = db.query(SystemConfig).filter(SystemConfig.config_key == key).first()
    val = _json.dumps(data.messages, ensure_ascii=False)
    if cfg:
        cfg.config_value = val
    else:
        db.add(SystemConfig(config_key=key, config_value=val, description="AI 对话历史"))
    db.commit()
    return {"code": 200, "message": "历史已保存"}


@router.get("/ai/chat/history", response_model=dict)
def get_chat_history(
    course_id: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """读取当前课程+用户的对话历史"""
    import json as _json
    if not course_id:
        raise HTTPException(status_code=400, detail="请指定 course_id")
    key = f"chat_history_{current_user.id}_{course_id}"
    cfg = db.query(SystemConfig).filter(SystemConfig.config_key == key).first()
    messages = []
    if cfg and cfg.config_value:
        try:
            messages = _json.loads(cfg.config_value)
        except _json.JSONDecodeError:
            pass
    return {"code": 200, "data": {"messages": messages}}


# ── AI 对话 ───────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None
    agent_slug: Optional[str] = None


@router.post("/ai/chat", response_model=dict)
async def ai_chat(
    data: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建对话（流式用后端代理，解决 CORS）"""
    if not data.message.strip():
        raise HTTPException(status_code=400, detail="消息不能为空")

    cfg = _get_config(db)
    if not cfg["yuxi_base_url"] or not cfg["yuxi_username"] or not cfg["yuxi_password"]:
        raise HTTPException(status_code=400, detail="AI 服务未配置")

    global _rt_base_url, _rt_user, _rt_pass
    _rt_base_url = cfg["yuxi_base_url"].rstrip("/")
    _rt_user = cfg["yuxi_username"]
    _rt_pass = cfg["yuxi_password"]
    slug = data.agent_slug or cfg["yuxi_agent_slug"]
    if not slug:
        raise HTTPException(status_code=400, detail="请先选择 AI 助手")

    from fastapi.responses import StreamingResponse
    import json as _json

    try:
        thread_id = data.thread_id or await _async_create_thread(slug)
        run_id = await _async_create_run(slug, thread_id, data.message)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Yuxi 错误: {e.response.status_code}")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Yuxi 服务超时")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"创建对话失败: {str(e)[:100]}")

    async def event_stream():
        """读取 Yuxi SSE，提取 messages 事件内容流式返回"""
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                async with client.stream(
                    "GET", f"{_rt_base_url}/api/agent/runs/{run_id}/events",
                    headers=_h(),
                ) as resp:
                    evt = ""
                    data_lines = []
                    async for line in resp.aiter_lines():
                        if line.startswith("event:"):
                            evt = line[6:].strip()
                        elif line.startswith("data:"):
                            data_lines.append(line[5:].strip())
                        elif line == "" and data_lines:
                            try:
                                d = _json.loads("\n".join(data_lines))
                                payload = d.get("payload", {})

                                # messages 事件：完整的 AI 回复
                                if evt == "messages":
                                    items = payload.get("items", [])
                                    for item in items:
                                        msg = item.get("response") or item.get("message") or item.get("content") or ""
                                        if msg:
                                            # 按字符拆小块，模拟流式
                                            chunk_size = 3
                                            for i in range(0, len(msg), chunk_size):
                                                yield f"data: {_json.dumps({'type': 'content', 'content': msg[i:i+chunk_size]}, ensure_ascii=False)}\n\n"

                                # end 事件
                                if evt == "end":
                                    yield f"data: {_json.dumps({'type': 'end', 'thread_id': thread_id}, ensure_ascii=False)}\n\n"
                                    return
                            except _json.JSONDecodeError:
                                pass
                            evt = ""
                            data_lines = []

                    yield f"data: {_json.dumps({'type': 'end', 'thread_id': thread_id}, ensure_ascii=False)}\n\n"
        except httpx.TimeoutException:
            yield f"data: {_json.dumps({'type': 'error', 'content': 'Yuxi 服务响应超时'}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {_json.dumps({'type': 'error', 'content': f'流式读取失败: {str(e)[:80]}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _async_create_thread(slug: str) -> str:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(f"{_rt_base_url}/api/chat/thread", headers=_h(),
            json={"agent_id": slug, "title": "iSchool AI", "metadata": {}})
        resp.raise_for_status()
        return resp.json()["id"]


async def _async_create_run(slug: str, thread_id: str, query: str) -> str:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(f"{_rt_base_url}/api/agent/runs", headers=_h(),
            json={"query": query, "agent_slug": slug, "agent_id": slug, "thread_id": thread_id, "meta": {"source": "ischool"}})
        resp.raise_for_status()
        return resp.json()["run_id"]
