"""注册相关 Schema"""
from pydantic import BaseModel
from typing import Optional


class SendCodeRequest(BaseModel):
    email: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    email: str
    code: str
    display_name: Optional[str] = None


class RegisterResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserInfo"


# 延迟导入避免循环引用
from app.schemas.auth import UserInfo
RegisterResponse.model_rebuild()
