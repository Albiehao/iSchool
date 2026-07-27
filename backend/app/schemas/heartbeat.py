"""学习心跳 Schema"""
from pydantic import BaseModel


class HeartbeatRequest(BaseModel):
    """学习心跳请求"""
    subject_id: str
