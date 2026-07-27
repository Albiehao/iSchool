"""认证 API 路由"""
import os
import json
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db, DATA_DIR
from app.services.log_service import db_log
from app.core.auth import (
    create_access_token,
    verify_password,
    get_current_user,
    hash_password,
)
from app.models.user import User
from app.models.verification_code import EmailVerificationCode
from app.schemas.auth import (
    LoginRequest, LoginResponse, UserInfo, GazeCalibrationUpdate,
    TotpSetupRequest, TotpEnableRequest, TotpDisableRequest,
    PasswordLoginRequest, EmailCodeRequest, ChangeEmailCodeRequest, ChangeEmailRequest,
)
from app.schemas.user import ChangePasswordRequest
from app.core.crypto import encrypt, decrypt
from app.services import totp_service
from app.schemas.register import SendCodeRequest, RegisterRequest, RegisterResponse
from app.services.email_service import generate_code, send_verification_code

router = APIRouter(prefix="/auth", tags=["认证"])

AVATARS_DIR = os.path.join(DATA_DIR, "avatars")


def _create_email_code(db: Session, email: str, purpose: str) -> str:
    db.query(EmailVerificationCode).filter(
        EmailVerificationCode.email == email,
        EmailVerificationCode.purpose == purpose,
        EmailVerificationCode.used.is_(False),
    ).update({"used": True})
    code = generate_code(6)
    db.add(EmailVerificationCode(
        email=email,
        code=code,
        purpose=purpose,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    ))
    db.commit()
    return code


def _consume_email_code(
    db: Session, email: str, code: str, purpose: str,
) -> EmailVerificationCode | None:
    return db.query(EmailVerificationCode).filter(
        EmailVerificationCode.email == email,
        EmailVerificationCode.code == code,
        EmailVerificationCode.purpose == purpose,
        EmailVerificationCode.used.is_(False),
        EmailVerificationCode.expires_at > datetime.now(timezone.utc),
    ).order_by(EmailVerificationCode.created_at.desc()).first()


def _require_totp(user: User, code: str) -> None:
    if not user.totp_enabled or not user.totp_secret_encrypted:
        raise HTTPException(status_code=428, detail="请先绑定并启用手机令牌，再执行安全操作")
    secret = decrypt(user.totp_secret_encrypted)
    if not secret or not totp_service.verify_totp(secret, code):
        raise HTTPException(status_code=401, detail="手机令牌动态码无效")


@router.post("/login/send-code")
def send_login_code(req: EmailCodeRequest, db: Session = Depends(get_db)):
    """发送登录验证码；未知邮箱返回相同响应以防账号枚举。"""
    email = req.email.strip().lower()
    user = db.query(User).filter(
        User.email == email,
        User.email_verified.is_(True),
        User.is_active.is_(True),
    ).first()
    if user:
        code = _create_email_code(db, email, "login")
        success, message = send_verification_code(db, email, code)
        if not success:
            raise HTTPException(status_code=400, detail=message)
    return {"message": "如果该邮箱已绑定，验证码将发送到邮箱"}


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """使用已验证邮箱和一次性验证码登录。"""
    email = req.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.email_verified.is_(True)).first()
    code = _consume_email_code(db, email, req.code, "login")
    if not user or not code:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="邮箱或验证码无效")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用")
    code.used = True
    db.commit()
    token = create_access_token(user.id, user.role)
    db_log(db, level="INFO", category="AUTH", message=f"邮箱验证码登录: {user.username}", user_id=user.id)
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user=UserInfo.model_validate(user),
    )


@router.post("/password-login", response_model=LoginResponse)
def password_login(req: PasswordLoginRequest, db: Session = Depends(get_db)):
    """使用账号密码登录。手机令牌只用于修改密码、换绑邮箱等高风险操作。"""
    user = db.query(User).filter(User.username == req.username.strip()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用")
    token = create_access_token(user.id, user.role)
    db_log(db, level="INFO", category="AUTH", message=f"账号密码登录: {user.username}", user_id=user.id)
    return LoginResponse(access_token=token, token_type="bearer", user=UserInfo.model_validate(user))


@router.get("/totp/status")
def get_totp_status(current_user: User = Depends(get_current_user)):
    """获取当前用户的手机令牌状态。"""
    remaining = 0
    if current_user.totp_recovery_codes:
        try:
            remaining = len(json.loads(current_user.totp_recovery_codes))
        except (TypeError, json.JSONDecodeError):
            remaining = 0
    return {
        "enabled": bool(current_user.totp_enabled),
        "pending_setup": bool(current_user.totp_secret_encrypted and not current_user.totp_enabled),
        "remaining_recovery_codes": remaining,
    }


@router.post("/totp/setup")
def setup_totp(
    req: TotpSetupRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """生成待确认的 TOTP 密钥和二维码。"""
    if current_user.totp_enabled:
        raise HTTPException(status_code=409, detail="手机令牌已启用，请先停用后再重新绑定")
    if not verify_password(req.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="当前密码不正确")

    secret = totp_service.generate_secret()
    uri = totp_service.build_provisioning_uri(secret, current_user.username)
    current_user.totp_secret_encrypted = encrypt(secret)
    current_user.totp_enabled = False
    current_user.totp_recovery_codes = None
    db.commit()
    return {
        "secret": secret,
        "provisioning_uri": uri,
        "qr_code_data_url": totp_service.provisioning_qr_data_url(uri),
    }


@router.post("/totp/enable")
def enable_totp(
    req: TotpEnableRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """验证首个动态码并正式启用手机令牌。"""
    if current_user.totp_enabled:
        raise HTTPException(status_code=409, detail="手机令牌已经启用")
    secret = decrypt(current_user.totp_secret_encrypted or "")
    if not secret:
        raise HTTPException(status_code=400, detail="请先生成绑定二维码")
    if not totp_service.verify_totp(secret, req.code):
        raise HTTPException(status_code=400, detail="动态码无效，请检查手机时间后重试")

    recovery_codes = totp_service.generate_recovery_codes()
    current_user.totp_enabled = True
    current_user.totp_recovery_codes = totp_service.serialize_recovery_codes(recovery_codes)
    db.commit()
    db_log(
        db,
        level="INFO",
        category="AUTH",
        message=f"用户启用手机令牌: {current_user.username}",
        user_id=current_user.id,
    )
    return {"enabled": True, "recovery_codes": recovery_codes}


@router.delete("/totp")
def disable_totp(
    req: TotpDisableRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """使用密码和动态码（或恢复码）停用手机令牌。"""
    if not current_user.totp_enabled:
        raise HTTPException(status_code=409, detail="手机令牌尚未启用")
    if not verify_password(req.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="当前密码不正确")

    secret = decrypt(current_user.totp_secret_encrypted or "")
    valid = bool(secret) and totp_service.verify_totp(secret, req.code)
    if not valid:
        valid, _ = totp_service.consume_recovery_code(current_user.totp_recovery_codes, req.code)
    if not valid:
        raise HTTPException(status_code=400, detail="动态码或恢复码无效")

    current_user.totp_enabled = False
    current_user.totp_secret_encrypted = None
    current_user.totp_recovery_codes = None
    db.commit()
    db_log(
        db,
        level="WARNING",
        category="AUTH",
        message=f"用户停用手机令牌: {current_user.username}",
        user_id=current_user.id,
    )
    return {"enabled": False}


@router.post("/send-code")
def send_code(req: SendCodeRequest, db: Session = Depends(get_db)):
    """发送邮箱验证码"""
    email = req.email.strip().lower()
    if not email:
        raise HTTPException(status_code=400, detail="邮箱不能为空")

    # 检查邮箱是否已被注册
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=409, detail="该邮箱已被注册")

    # 生成验证码（6位数字）
    code = generate_code(6)

    # 标记旧验证码为已使用
    db.query(EmailVerificationCode).filter(
        EmailVerificationCode.email == email,
        EmailVerificationCode.purpose == "register",
        EmailVerificationCode.used.is_(False),
    ).update({"used": True})
    db.commit()

    # 保存新验证码（10分钟有效）
    vc = EmailVerificationCode(
        email=email,
        code=code,
        purpose="register",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    db.add(vc)
    db.commit()

    # 发送邮件
    success, msg = send_verification_code(db, email, code)
    if not success:
        raise HTTPException(status_code=400, detail=msg)

    return {"message": msg}


@router.post("/register", response_model=RegisterResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    """邮箱验证码注册"""
    email = req.email.strip().lower()
    username = req.username.strip()

    if not username:
        raise HTTPException(status_code=400, detail="用户名不能为空")
    if len(username) < 2:
        raise HTTPException(status_code=400, detail="用户名至少2个字符")

    # 检查用户名
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        raise HTTPException(status_code=409, detail="用户名已存在")

    # 检查邮箱
    existing_email = db.query(User).filter(User.email == email).first()
    if existing_email:
        raise HTTPException(status_code=409, detail="该邮箱已被注册")

    # 验证验证码
    now = datetime.now(timezone.utc)
    vc = db.query(EmailVerificationCode).filter(
        EmailVerificationCode.email == email,
        EmailVerificationCode.code == req.code,
        EmailVerificationCode.purpose == "register",
        EmailVerificationCode.used.is_(False),
        EmailVerificationCode.expires_at > now,
    ).order_by(EmailVerificationCode.created_at.desc()).first()

    if not vc:
        raise HTTPException(status_code=400, detail="验证码无效或已过期")

    # 标记验证码已使用
    vc.used = True

    # 创建用户
    from app.services import user_service
    from app.schemas.user import UserCreate
    create_data = UserCreate(
        username=username,
        password=req.password,
        display_name=req.display_name or username,
        email=email,
        role="user",
    )
    user = user_service.create_user(db, create_data)
    user.email_verified = True
    db.commit()

    # 签发 token
    token = create_access_token(user.id, user.role)
    return RegisterResponse(
        access_token=token,
        token_type="bearer",
        user=UserInfo.model_validate(user),
    )


@router.get("/me", response_model=UserInfo)
def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return UserInfo.model_validate(current_user)


@router.get("/gaze-calibration")
def get_gaze_calibration(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取当前用户的注视校准数据"""
    user = db.query(User).filter(User.id == current_user.id).first()
    if not user or not user.gaze_calibration:
        return {"data": None}
    return {"data": user.gaze_calibration}


@router.put("/gaze-calibration")
def save_gaze_calibration(
    body: GazeCalibrationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """保存当前用户的注视校准数据"""
    user = db.query(User).filter(User.id == current_user.id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    user.gaze_calibration = body.data
    db.commit()
    return {"status": "ok"}


@router.put("/password")
def change_password(
    req: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """修改当前用户密码"""
    if not verify_password(req.old_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="原密码不正确")
    _require_totp(current_user, req.totp_code)
    current_user.password_hash = hash_password(req.new_password)
    db.commit()
    db_log(
        db, level="WARNING", category="AUTH",
        message=f"用户修改密码: {current_user.username}", user_id=current_user.id,
    )
    return {"message": "密码已修改"}


@router.post("/email/send-code")
def send_change_email_code(
    req: ChangeEmailCodeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """通过 TOTP 后向待绑定的新邮箱发送验证码。"""
    _require_totp(current_user, req.totp_code)
    email = req.email.strip().lower()
    if db.query(User).filter(User.email == email, User.id != current_user.id).first():
        raise HTTPException(status_code=409, detail="该邮箱已被其他账号绑定")
    code = _create_email_code(db, email, "change_email")
    success, message = send_verification_code(db, email, code)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {"message": message}


@router.put("/email")
def change_email(
    req: ChangeEmailRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """使用密码、TOTP 和新邮箱验证码换绑邮箱。"""
    email = req.new_email.strip().lower()
    if not verify_password(req.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="当前密码不正确")
    _require_totp(current_user, req.totp_code)
    if db.query(User).filter(User.email == email, User.id != current_user.id).first():
        raise HTTPException(status_code=409, detail="该邮箱已被其他账号绑定")
    verification = _consume_email_code(db, email, req.email_code, "change_email")
    if not verification:
        raise HTTPException(status_code=400, detail="新邮箱验证码无效或已过期")
    verification.used = True
    current_user.email = email
    current_user.email_verified = True
    db.commit()
    db_log(
        db, level="WARNING", category="AUTH",
        message=f"用户换绑邮箱: {current_user.username}", user_id=current_user.id,
    )
    return {"message": "邮箱已换绑", "email": email}


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """上传当前用户头像"""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    os.makedirs(AVATARS_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or ".jpg")[1] or ".jpg"
    avatar_filename = f"{current_user.id}{ext}"
    avatar_path = os.path.join(AVATARS_DIR, avatar_filename)

    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="头像大小不能超过 5MB")

    # 删除旧头像文件（不同后缀）
    for old_ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
        old_path = os.path.join(AVATARS_DIR, f"{current_user.id}{old_ext}")
        if old_path != avatar_path and os.path.exists(old_path):
            os.remove(old_path)

    with open(avatar_path, "wb") as f:
        f.write(contents)

    avatar_url = f"/api/v1/auth/user-avatars/{avatar_filename}"
    current_user.avatar_url = avatar_url
    db.commit()

    return {"code": 200, "message": "头像上传成功", "data": {"avatar_url": avatar_url}}


@router.get("/user-avatars/{filename}")
def get_user_avatar(filename: str):
    """获取用户头像文件（无需认证）"""
    avatar_path = os.path.join(AVATARS_DIR, filename)
    if os.path.exists(avatar_path):
        return FileResponse(avatar_path)
    raise HTTPException(status_code=404, detail="头像不存在")


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """上传当前用户头像"""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    os.makedirs(AVATARS_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or ".jpg")[1] or ".jpg"
    avatar_filename = f"{current_user.id}{ext}"
    avatar_path = os.path.join(AVATARS_DIR, avatar_filename)

    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="头像大小不能超过 5MB")

    # 删除旧头像文件（不同后缀）
    for old_ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
        old_path = os.path.join(AVATARS_DIR, f"{current_user.id}{old_ext}")
        if old_path != avatar_path and os.path.exists(old_path):
            os.remove(old_path)

    with open(avatar_path, "wb") as f:
        f.write(contents)

    avatar_url = f"/api/v1/auth/user-avatars/{avatar_filename}"
    current_user.avatar_url = avatar_url
    db.commit()

    return {"code": 200, "message": "头像上传成功", "data": {"avatar_url": avatar_url}}


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """上传当前用户头像"""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    os.makedirs(AVATARS_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or ".jpg")[1] or ".jpg"
    avatar_filename = f"{current_user.id}{ext}"
    avatar_path = os.path.join(AVATARS_DIR, avatar_filename)

    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="头像大小不能超过 5MB")

    # 删除旧头像文件（不同后缀）
    for old_ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
        old_path = os.path.join(AVATARS_DIR, f"{current_user.id}{old_ext}")
        if old_path != avatar_path and os.path.exists(old_path):
            os.remove(old_path)

    with open(avatar_path, "wb") as f:
        f.write(contents)

    avatar_url = f"/api/v1/auth/user-avatars/{avatar_filename}"
    current_user.avatar_url = avatar_url
    db.commit()

    return {"code": 200, "message": "头像上传成功", "data": {"avatar_url": avatar_url}}


@router.get("/user-avatars/{filename}")
def get_user_avatar(filename: str):
    """获取用户头像文件（无需认证）"""
    avatar_path = os.path.join(AVATARS_DIR, filename)
    if os.path.exists(avatar_path):
        return FileResponse(avatar_path)
    raise HTTPException(status_code=404, detail="头像不存在")
