from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from jose.exceptions import ExpiredSignatureError
from app.core.config import settings
import logging
from passlib.context import CryptContext
from passlib.hash import sha256_crypt
from datetime import datetime, timedelta, timezone
from app.models.user import User
from sqlalchemy import select
import hashlib
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/user/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    """解析JWT，验证用户身份（异步，从数据库读取用户信息）。"""
    try:
        # 在 DEBUG 模式下记录接收到的 token 的前缀，便于定位认证问题（不要在生产中记录完整 token）
        if getattr(settings, 'DEBUG', False):
            try:
                logging.info("get_current_user called with token prefix: %s", (token or '')[:16])
            except Exception:
                pass
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token", headers={"X-Error-Type": "invalid_token"})

        stmt = select(User).where(User.username == username)
        res = await db.execute(stmt)
        user = res.scalars().first()

        if user is None:
            # token 中的 sub 找不到用户：按无效 token 处理
            raise HTTPException(status_code=401, detail="Invalid token", headers={"X-Error-Type": "invalid_token"})

        return user
    except ExpiredSignatureError as e:
        logging.exception("JWT expired: %s", e)
        raise HTTPException(status_code=401, detail="Token expired", headers={"X-Error-Type": "token_expired"})
    except JWTError as e:
        logging.exception("JWT decode/validation failed: %s", e)
        raise HTTPException(status_code=401, detail="Invalid token", headers={"X-Error-Type": "invalid_token"})


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# bcrypt 最大支持 72 字节，如果密码超过这个长度，先用 SHA-256 哈希
BCRYPT_MAX_BYTES = 72


def _preprocess_password(password: str) -> str:
    """
    预处理密码：如果密码字节长度超过 bcrypt 限制（72字节），
    先使用 SHA-256 哈希，将密码转换为固定长度的十六进制字符串（64个字符）。
    这样可以处理任意长度的密码，包括包含多字节字符的密码。
    """
    password_bytes = password.encode('utf-8')
    if len(password_bytes) > BCRYPT_MAX_BYTES:
        # 使用 SHA-256 哈希，将任意长度的密码转换为64个字符的十六进制字符串
        # 这个长度是固定的，不会超过72字节
        return hashlib.sha256(password_bytes).hexdigest()
    return password


# 加密密码
def hash_password(password: str):
    """
    哈希密码。如果密码字节长度超过72字节，会先使用SHA-256预处理。
    """
    preprocessed = _preprocess_password(password)
    try:
        return pwd_context.hash(preprocessed)
    except Exception as e:
        logging.exception("pwd_context.hash failed, falling back to sha256_crypt: %s", e)
        # 作为回退，使用 sha256_crypt 直接哈希（兼容性牺牲但能保证功能）
        return sha256_crypt.hash(preprocessed)


# 验证密码
def verify_password(plain_password: str, hashed_password: str):
    """
    验证密码。如果原始密码字节长度超过72字节，会先使用SHA-256预处理。
    """
    preprocessed = _preprocess_password(plain_password)
    try:
        return pwd_context.verify(preprocessed, hashed_password)
    except Exception as e:
        logging.exception("pwd_context.verify failed, trying sha256_crypt: %s", e)
        try:
            return sha256_crypt.verify(preprocessed, hashed_password)
        except Exception:
            return False


# 生成 JWT
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt
