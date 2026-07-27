"""邮件发送服务 — 通过 SMTP 发送验证码（支持 IMAP 风格的配置）"""
import smtplib
import random
import string
from email.mime.text import MIMEText
from typing import Optional
from sqlalchemy.orm import Session

from app.models.system_config import SystemConfig

# ── 常用邮箱 IMAP/SMTP 预设 ──
EMAIL_PRESETS: dict[str, dict[str, str]] = {
    "QQ邮箱": {
        "imap_host": "imap.qq.com",
        "imap_port": "993",
        "imap_use_ssl": "true",
        "smtp_host": "smtp.qq.com",
        "smtp_port": "587",
        "smtp_use_tls": "true",
    },
    "163邮箱": {
        "imap_host": "imap.163.com",
        "imap_port": "993",
        "imap_use_ssl": "true",
        "smtp_host": "smtp.163.com",
        "smtp_port": "587",
        "smtp_use_tls": "true",
    },
    "126邮箱": {
        "imap_host": "imap.126.com",
        "imap_port": "993",
        "imap_use_ssl": "true",
        "smtp_host": "smtp.126.com",
        "smtp_port": "587",
        "smtp_use_tls": "true",
    },
    "Outlook": {
        "imap_host": "outlook.office365.com",
        "imap_port": "993",
        "imap_use_ssl": "true",
        "smtp_host": "smtp.office365.com",
        "smtp_port": "587",
        "smtp_use_tls": "true",
    },
    "Gmail": {
        "imap_host": "imap.gmail.com",
        "imap_port": "993",
        "imap_use_ssl": "true",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": "587",
        "smtp_use_tls": "true",
    },
}


def _get_email_config(db: Session) -> Optional[dict]:
    """从 system_config 获取邮箱配置（IMAP + SMTP），兼容旧 smtp_* 配置"""
    keys = [
        "imap_host", "imap_port", "imap_use_ssl",
        "smtp_host", "smtp_port", "smtp_use_tls",
        "email_username", "email_password", "email_from",
        # 旧版兼容
        "smtp_username", "smtp_password", "smtp_from_email",
    ]
    configs = db.query(SystemConfig).filter(SystemConfig.config_key.in_(keys)).all()
    result = {c.config_key: c.config_value for c in configs}

    smtp_host = result.get("smtp_host")
    username = result.get("email_username") or result.get("smtp_username") or ""
    password = result.get("email_password") or result.get("smtp_password") or ""
    from_email = result.get("email_from") or result.get("smtp_from_email") or username

    if not smtp_host or not username:
        return None

    return {
        "host": smtp_host,
        "port": int(result.get("smtp_port", 465)),
        "username": username,
        "password": password,
        "from_email": from_email,
        "use_tls": result.get("smtp_use_tls", "true").lower() == "true",
    }


def generate_code(length: int = 6) -> str:
    """生成纯数字验证码"""
    return "".join(random.choices(string.digits, k=length))


def send_verification_code(db: Session, to_email: str, code: str) -> tuple[bool, str]:
    """
    发送验证码邮件
    返回 (success, message)
    """
    config = _get_email_config(db)
    if not config:
        return False, "邮箱未配置，请在系统设置中配置发件邮箱"

    subject = "iSchool 在线课堂 - 邮箱验证"
    body = f"""<div style="font-family:sans-serif;max-width:480px;margin:0 auto;padding:24px">
  <h2 style="color:#333">邮箱验证</h2>
  <p>您的验证码为：</p>
  <div style="font-size:32px;letter-spacing:8px;font-weight:bold;color:#c96442;text-align:center;padding:16px;background:#f5f5f5;border-radius:8px;margin:16px 0">{code}</div>
  <p style="color:#999;font-size:13px">验证码 10 分钟内有效，请勿泄露给他人。</p>
</div>"""

    msg = MIMEText(body, "html", "utf-8")
    msg["Subject"] = subject
    msg["From"] = config["from_email"]
    msg["To"] = to_email

    try:
        # 端口 465 → SMTP_SSL（全程 SSL），其他端口 → SMTP + 可选 STARTTLS
        if config["port"] == 465:
            server = smtplib.SMTP_SSL(config["host"], config["port"], timeout=15)
        else:
            server = smtplib.SMTP(config["host"], config["port"], timeout=15)
            if config["use_tls"]:
                server.starttls()
        if config["username"] and config["password"]:
            server.login(config["username"], config["password"])
        server.sendmail(config["from_email"], [to_email], msg.as_string())
        server.quit()
        return True, "验证码已发送"
    except smtplib.SMTPAuthenticationError:
        return False, "邮箱认证失败，请检查邮箱账号或授权码"
    except smtplib.SMTPException as e:
        return False, f"邮件发送失败: {e}"
    except TimeoutError:
        return False, "连接超时，请检查 SMTP 服务器地址和端口是否正确"
    except Exception as e:
        return False, f"发送异常: {e}"


def email_config_exists(db: Session) -> bool:
    """检查是否已配置邮箱"""
    return _get_email_config(db) is not None
