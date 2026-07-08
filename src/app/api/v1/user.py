# app/api/v1/user.py

from fastapi import APIRouter, Depends, HTTPException
import logging
from app.core.config import settings
from app.schemas.user import UserCreate, RegisterResponse, UserLogin, UserOut
from app.schemas.user import CaptchaSendRequest, UserRegisterWithCaptcha
from app.schemas.user import PasswordResetRequest, PasswordResetConfirm
from app.schemas.user import PasswordChangeRequest
from app.schemas.user import ProviderKeyStatus, ProviderKeyUpsert
from app.core.security import get_current_user, create_access_token
from app.services.user_service import create_user, login_service
from app.services.user_service import send_registration_captcha, verify_registration_captcha
from app.services.user_service import request_password_reset, perform_password_reset
from app.services.user_service import change_password
from fastapi import Request

from sqlalchemy import select

from app.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user_provider_key import UserProviderKey
from app.utils.secret_crypto import encrypt_secret

router = APIRouter(prefix="/user", tags=["User"])

@router.post("/captcha/send")
async def send_register_captcha(payload: CaptchaSendRequest):
    """发送注册邮箱验证码（开发环境下可能直接返回 debug_code）。"""
    return await send_registration_captcha(payload.email)


@router.post("/register", response_model=RegisterResponse)
async def register(user: UserRegisterWithCaptcha):
    try:
        # 生产环境可强制要求验证码；开发/测试环境允许不带验证码直接注册
        if getattr(settings, "REGISTRATION_CAPTCHA_FORCE_SMTP", True) and not getattr(settings, "DEBUG", False):
            if not user.captcha:
                raise HTTPException(status_code=400, detail="请先获取邮箱验证码")

        if user.captcha:
            await verify_registration_captcha(user.email, user.captcha)

        created_user = await create_user(UserCreate(username=user.username, email=user.email, password=user.password))
        access_token = create_access_token(data={"sub": created_user.username})

        return RegisterResponse(
            user=created_user,
            access_token=access_token,
            token_type="bearer"
        )
    except ValueError as e:
        # 历史兼容：旧实现会抛 ValueError
        msg = str(e)
        if "已存在" in msg or "已被注册" in msg:
            raise HTTPException(status_code=409, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("Registration failed")
        if getattr(settings, 'DEBUG', False):
            raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Registration failed")

@router.post("/login")
async def login(user: UserLogin):
    """用户登录接口"""
    try:
        return await login_service(user.username, user.password)
    except HTTPException:
        # 重新抛出HTTP异常（如401）
        raise
    except Exception as e:
        logging.exception("Login failed")
        # 在开发模式下返回详细错误以便调试
        if getattr(settings, 'DEBUG', False):
            raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.get("/me", response_model=UserOut)
async def get_current_user_info(current_user=Depends(get_current_user)):
    """返回当前登录用户的信息（受保护，需要 Authorization header）。"""
    return current_user


@router.get("/info", response_model=UserOut)
async def get_user_info(current_user=Depends(get_current_user)):
    """兼容旧前端的别名端点，功能同 `/user/me`。"""
    return current_user


@router.post("/forgot")
async def forgot_password(payload: PasswordResetRequest, request: Request):
    """请求重置密码：生成令牌并（若配置）发送邮件。"""
    base_url = str(request.base_url).rstrip('/')
    res = await request_password_reset(payload.email, base_url=base_url)
    # 对外不要暴露邮箱是否存在；在 DEBUG 下返回 reset_link 便于开发
    return res


@router.post("/reset")
async def reset_password(payload: PasswordResetConfirm):
    """使用重置令牌设置新密码。"""
    success = await perform_password_reset(payload.token, payload.new_password)
    return {"success": success}


@router.post("/change-password")
async def change_password_endpoint(
    payload: PasswordChangeRequest,
    current_user=Depends(get_current_user),
):
    """已登录用户修改密码（受保护，需要 Authorization header）。"""
    success = await change_password(current_user, payload.old_password, payload.new_password)
    return {"success": success}


@router.get("/provider-keys", response_model=list[ProviderKeyStatus])
async def list_provider_keys(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return which provider keys are configured for current user (no key echo)."""

    stmt = select(UserProviderKey).where(UserProviderKey.user_id == int(current_user.id))
    res = await db.execute(stmt)
    rows = res.scalars().all()
    configured = {r.provider: bool((r.api_key_encrypted or "").strip()) for r in rows}
    return [
        {"provider": "openai", "configured": bool(configured.get("openai"))},
        {"provider": "anthropic", "configured": bool(configured.get("anthropic"))},
    ]


@router.put("/provider-keys")
async def upsert_provider_key(
    payload: ProviderKeyUpsert,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create/update a provider key for the current user."""

    provider = payload.provider
    api_key_enc = encrypt_secret(payload.api_key)

    stmt = select(UserProviderKey).where(
        UserProviderKey.user_id == int(current_user.id),
        UserProviderKey.provider == provider,
    )
    res = await db.execute(stmt)
    row = res.scalars().first()
    if row is None:
        row = UserProviderKey(user_id=int(current_user.id), provider=provider, api_key_encrypted=api_key_enc)
        db.add(row)
    else:
        row.api_key_encrypted = api_key_enc

    await db.commit()
    return {"success": True, "provider": provider}


@router.delete("/provider-keys/{provider}")
async def delete_provider_key(
    provider: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a provider key for the current user."""
    
    if provider not in ("openai", "anthropic"):
        raise HTTPException(status_code=400, detail="Invalid provider")

    stmt = select(UserProviderKey).where(
        UserProviderKey.user_id == int(current_user.id),
        UserProviderKey.provider == provider,
    )
    res = await db.execute(stmt)
    row = res.scalars().first()
    
    if row:
        await db.delete(row)
        await db.commit()
    
    return {"success": True, "provider": provider}