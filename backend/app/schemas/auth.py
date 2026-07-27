"""认证 Schema"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class LoginRequest(BaseModel):
    email: str
    code: str = Field(pattern=r"^\d{6}$")


class PasswordLoginRequest(BaseModel):
    username: str
    password: str


class EmailCodeRequest(BaseModel):
    email: str


class ChangeEmailCodeRequest(BaseModel):
    email: str
    totp_code: str


class ChangeEmailRequest(BaseModel):
    new_email: str
    email_code: str = Field(pattern=r"^\d{6}$")
    current_password: str
    totp_code: str


class UserInfo(BaseModel):
    id: str
    username: str
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None
    email: Optional[str] = None
    email_verified: bool = False
    role: str
    is_active: bool
    totp_enabled: bool = False

    class Config:
        from_attributes = True


class GazeCalibrationUpdate(BaseModel):
    """目光校准数据"""
    data: Optional[str] = None  # JSON 字符串


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserInfo


class TotpSetupRequest(BaseModel):
    current_password: str


class TotpEnableRequest(BaseModel):
    code: str


class TotpDisableRequest(BaseModel):
    current_password: str
    code: str
