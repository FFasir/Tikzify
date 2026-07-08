# app/services/user_service.py
from datetime import timedelta
from typing import Optional

from app.schemas.user import UserCreate, UserOut
from app.core.config import settings
from app.core.security import hash_password, verify_password, create_access_token
from app.database import AsyncSessionLocal
from app.models.user import User
from app.models.email_captcha import EmailCaptcha
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from datetime import datetime, timedelta, timezone
import secrets
import logging
from typing import Optional
import hashlib
import random


def _hash_captcha_code(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _generate_numeric_code(length: int = 6) -> str:
    return "".join(str(random.randint(0, 9)) for _ in range(length))


def _smtp_configured() -> bool:
    return bool(settings.SMTP_HOST and settings.SMTP_FROM)


def _send_email_smtp(to_email: str, subject: str, body: str) -> None:
    """Best-effort SMTP sender.

    If SMTP is not configured, caller should handle fallback behavior.
    """
    import smtplib
    from email.message import EmailMessage

    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    timeout = int(getattr(settings, "SMTP_TIMEOUT_SECONDS", 20) or 20)
    use_ssl = bool(getattr(settings, "SMTP_USE_SSL", False)) or int(settings.SMTP_PORT) == 465

    if use_ssl:
        server_ctx = smtplib.SMTP_SSL(settings.SMTP_HOST, int(settings.SMTP_PORT), timeout=timeout)
    else:
        server_ctx = smtplib.SMTP(settings.SMTP_HOST, int(settings.SMTP_PORT), timeout=timeout)

    with server_ctx as server:
        server.ehlo()
        # 587: STARTTLS；465: SSL 直连无需 STARTTLS
        if not use_ssl:
            try:
                server.starttls()
                server.ehlo()
            except Exception:
                # allow non-TLS SMTP if server doesn't support
                pass

        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)


async def send_registration_captcha(email: str) -> dict:
    """Send (or simulate sending) a registration captcha code to the email."""
    code = _generate_numeric_code(6)
    code_hash = _hash_captcha_code(code)
    expire_at = datetime.now(timezone.utc) + timedelta(minutes=settings.REGISTRATION_CAPTCHA_EXPIRE_MINUTES)

    async with AsyncSessionLocal() as session:
        # delete existing codes for this email/purpose
        stmt = select(EmailCaptcha).where(EmailCaptcha.email == email, EmailCaptcha.purpose == "register")
        res = await session.execute(stmt)
        for row in res.scalars().all():
            await session.delete(row)

        session.add(EmailCaptcha(email=email, purpose="register", code_hash=code_hash, expire_at=expire_at))
        await session.commit()

    subject = "TikZify 注册验证码"
    body = (
        f"您的 TikZify 注册验证码为：{code}\n\n"
        f"有效期：{settings.REGISTRATION_CAPTCHA_EXPIRE_MINUTES} 分钟。\n"
        "如非本人操作请忽略此邮件。"
    )

    # 真实发送：默认强制要求 SMTP 配置齐全
    if not _smtp_configured():
        if getattr(settings, "REGISTRATION_CAPTCHA_FORCE_SMTP", True):
            raise HTTPException(status_code=500, detail="SMTP 未配置，无法发送验证码")

        # 开发兜底：允许在 DEBUG 下返回验证码（仅当关闭强制开关）
        if getattr(settings, "DEBUG", False):
            logging.info("[DEBUG] registration captcha for %s: %s", email, code)
            return {"sent": True, "debug_code": code}

        raise HTTPException(status_code=500, detail="SMTP 未配置，无法发送验证码")

    try:
        _send_email_smtp(email, subject, body)
        return {"sent": True}
    except Exception as e:
        logging.exception("SMTP send failed: %s", e)
        raise HTTPException(status_code=502, detail="验证码邮件发送失败，请稍后重试")


async def verify_registration_captcha(email: str, captcha: str) -> None:
    """Verify captcha code for registration; raises HTTPException on failure."""
    code_hash = _hash_captcha_code((captcha or "").strip())

    async with AsyncSessionLocal() as session:
        stmt = select(EmailCaptcha).where(
            EmailCaptcha.email == email,
            EmailCaptcha.purpose == "register",
        )
        res = await session.execute(stmt)
        row = res.scalars().first()

        if not row:
            raise HTTPException(status_code=400, detail="验证码不存在或已过期")
        if row.expire_at <= datetime.now(timezone.utc):
            await session.delete(row)
            await session.commit()
            raise HTTPException(status_code=400, detail="验证码已过期")
        if row.code_hash != code_hash:
            raise HTTPException(status_code=400, detail="验证码错误")

        # one-time use
        await session.delete(row)
        await session.commit()


async def create_user(user: UserCreate) -> UserOut:
    """在数据库中创建用户并返回 UserOut（token 字段使用空字符串，access token 由上层生成）。"""
    async with AsyncSessionLocal() as session:
        # 检查用户名或邮箱是否存在
        stmt = select(User).where((User.username == user.username) | (User.email == user.email))
        res = await session.execute(stmt)
        existing = res.scalars().first()
        if existing:
            if existing.username == user.username:
                raise HTTPException(status_code=409, detail="用户名已存在")
            else:
                raise HTTPException(status_code=409, detail="邮箱已被注册")

        hashed_pw = hash_password(user.password)
        user_row = User(
            username=user.username,
            email=user.email,
            password_hash=hashed_pw,
        )
        session.add(user_row)

        try:
            await session.commit()
        except IntegrityError as e:
            # 兜底：在大小写/并发等场景下，预检查可能漏掉，最终会触发唯一约束
            await session.rollback()
            msg = str(e).lower()
            if 'username' in msg:
                raise HTTPException(status_code=409, detail="用户名已存在")
            if 'email' in msg:
                raise HTTPException(status_code=409, detail="邮箱已被注册")
            raise HTTPException(status_code=409, detail="用户名或邮箱已存在")

        await session.refresh(user_row)

        return UserOut(id=user_row.id, username=user_row.username, email=user_row.email, role=user_row.role, token="")


async def authenticate_user(username: str, password: str) -> Optional[User]:
    """从数据库验证用户名或邮箱/密码，返回 User 对象或 None。"""
    async with AsyncSessionLocal() as session:
        # 支持用户名或邮箱登录
        from sqlalchemy import or_
        stmt = select(User).where(
            or_(User.username == username, User.email == username)
        )
        res = await session.execute(stmt)
        user_row = res.scalars().first()
        if not user_row:
            return None
        if not verify_password(password, user_row.password_hash):
            return None
        return user_row


async def login_service(username: str, password: str):
    """登录逻辑：验证 -> 生成 token（返回 dict 供 API 直接返回）"""
    # 登录接口需要给出更明确的提示（配合前端展示位置）：
    # - 用户不存在 -> 提示“用户不存在”
    # - 密码错误   -> 提示“密码错误”
    async with AsyncSessionLocal() as session:
        from sqlalchemy import or_
        stmt = select(User).where(or_(User.username == username, User.email == username))
        res = await session.execute(stmt)
        user = res.scalars().first()

    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")

    if not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="密码错误")

    # 成功登录后更新最后登录时间（best-effort，不影响登录返回）
    try:
        async with AsyncSessionLocal() as session:
            stmt = select(User).where(User.id == user.id)
            res = await session.execute(stmt)
            user_row = res.scalars().first()
            if user_row is not None:
                user_row.last_login_at = datetime.now(timezone.utc)
                await session.commit()
    except Exception as e:
        logging.exception("Failed to update last_login_at: %s", e)

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.username}, expires_delta=access_token_expires)
    return {"access_token": access_token, "token_type": "bearer", "user": {"id": user.id, "username": user.username, "email": user.email, "role": user.role}}


async def request_password_reset(email: str, base_url: Optional[str] = None) -> dict:
    """为用户生成重置令牌并（尽可能）发送重置邮件。

    如果找不到用户，仍然返回成功以避免用户枚举（默认行为）。
    在未配置 SMTP 或处于 DEBUG 模式下，会在返回值中包含 `reset_link` 便于开发调试。
    
    如果配置 PASSWORD_RESET_CHECK_EMAIL_EXISTS=True，则会在邮箱不存在时返回 404 错误。
    """
    # 若非 DEBUG 且强制要求 SMTP，但 SMTP 未配置，则直接报错（不区分邮箱是否存在，避免枚举）
    if not getattr(settings, 'DEBUG', False) and getattr(settings, 'PASSWORD_RESET_FORCE_SMTP', True):
        if not _smtp_configured():
            raise HTTPException(status_code=500, detail="SMTP 未配置，无法发送重置邮件")

    async with AsyncSessionLocal() as session:
        stmt = select(User).where(User.email == email)
        res = await session.execute(stmt)
        user_row = res.scalars().first()

        # 根据配置决定是否验证邮箱存在性
        check_email_exists = getattr(settings, 'PASSWORD_RESET_CHECK_EMAIL_EXISTS', False)
        
        if not user_row:
            logging.info("Password reset requested for unknown email: %s", email)
            if check_email_exists:
                # 明确告知用户邮箱不存在（降低安全性，但提升用户体验）
                raise HTTPException(status_code=404, detail="该邮箱未注册")
            else:
                # 统一返回成功，避免暴露邮箱是否存在（安全最佳实践）
                return {"sent": True, "reset_link": None}

        # 初始化返回结果
        result = {"sent": True, "reset_link": None}

        token = secrets.token_urlsafe(48)
        # 确保列长度限制（models 使用 String(100)）
        token = token[:100]
        expire_at = datetime.now(timezone.utc) + timedelta(hours=1)

        user_row.reset_token = token
        user_row.token_expire_at = expire_at
        session.add(user_row)
        await session.commit()

        # 生成重置链接：优先使用 FRONTEND_BASE_URL，其次回退到传入的 base_url
        # 注意：前端实际页面路由是 /forgot-password
        reset_path = f"/forgot-password?token={token}"
        link_base = (getattr(settings, 'FRONTEND_BASE_URL', None) or base_url or "").rstrip('/')
        reset_link = f"{link_base}{reset_path}" if link_base else reset_path

        # DEBUG 下允许把链接回传，便于无 SMTP 的本地开发调试
        if getattr(settings, 'DEBUG', False):
            result["reset_link"] = reset_link

        # SMTP 未配置：DEBUG 已返回 reset_link；非 DEBUG 场景由函数开头的强制检查兜底
        if not _smtp_configured():
            logging.warning("[password-reset] SMTP not configured; cannot send reset email")
            return result

        subject = "TikZify 密码重置"
        body = (
            "我们收到了重置 TikZify 账户密码的请求。\n\n"
            f"请在 1 小时内打开以下链接重置密码：\n{reset_link}\n\n"
            f"如果无法点击链接，可在页面手动输入令牌：\n{token}\n\n"
            "如非本人操作请忽略此邮件。"
        )

        try:
            _send_email_smtp(user_row.email, subject, body)
        except Exception as e:
            # 为避免邮箱枚举，这里不向客户端暴露发送失败细节；仅记录日志
            logging.exception("[password-reset] SMTP send failed: %s", e)
        return result


async def perform_password_reset(token: str, new_password: str) -> bool:
    """使用重置令牌设置新密码，成功返回 True，失败抛出 HTTPException。"""
    async with AsyncSessionLocal() as session:
        stmt = select(User).where(User.reset_token == token, User.token_expire_at > datetime.now(timezone.utc))
        res = await session.execute(stmt)
        user_row = res.scalars().first()

        if not user_row:
            raise HTTPException(status_code=400, detail="重置令牌无效或已过期")

        hashed = hash_password(new_password)
        user_row.password_hash = hashed
        user_row.reset_token = None
        user_row.token_expire_at = None
        session.add(user_row)
        await session.commit()
        return True


async def change_password(current_user: User, old_password: str, new_password: str) -> bool:
    """已登录用户修改密码：校验旧密码后写入新密码哈希。"""
    if not current_user or not getattr(current_user, "id", None):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    if (old_password or "") == (new_password or ""):
        raise HTTPException(status_code=400, detail="新密码不能与旧密码相同")

    async with AsyncSessionLocal() as session:
        stmt = select(User).where(User.id == current_user.id)
        res = await session.execute(stmt)
        user_row = res.scalars().first()

        if not user_row:
            raise HTTPException(status_code=404, detail="User not found")

        if not verify_password(old_password, user_row.password_hash):
            raise HTTPException(status_code=400, detail="旧密码错误")

        user_row.password_hash = hash_password(new_password)
        session.add(user_row)
        await session.commit()
        return True