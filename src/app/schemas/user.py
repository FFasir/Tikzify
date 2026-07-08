from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
import re


class ProviderKeyStatus(BaseModel):
    provider: str = Field(..., pattern="^(openai|anthropic)$")
    configured: bool


class ProviderKeyUpsert(BaseModel):
    provider: str = Field(..., pattern="^(openai|anthropic)$")
    api_key: str = Field(..., min_length=1, max_length=4096)


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern=r'^[a-zA-Z0-9_]+$')
    email: EmailStr
    # 只在 schema 层限制长度，复杂度使用 Python 验证器检查（避免 pydantic-core 不支持的 lookaround）
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator('password')
    @classmethod
    def check_password_complexity(cls, v: str) -> str:
        """验证密码强度：长度至少 6 位，且至少包含 1 个字母"""
        if not isinstance(v, str):
            raise ValueError('密码必须为字符串')
        if len(v) < 6:
            raise ValueError('密码长度至少6位')
        # 使用 Python 的 re 检查，避免 pydantic-core 的正则引擎限制
        if not re.search(r'[a-zA-Z]', v):
            raise ValueError('密码至少包含1个字母')
        return v


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: Optional[str] = "user"
    token: Optional[str] = None

    class Config:
        orm_mode = True


class RegisterResponse(BaseModel):
    user: UserOut
    access_token: str
    token_type: str


class UserLogin(BaseModel):
    # 允许使用“用户名或邮箱”登录
    username: str = Field(..., min_length=3, max_length=100)
    # 登录时不强制再用复杂正则（保证兼容旧密码），仅要求非空且有限制长度
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator('username')
    @classmethod
    def check_username_or_email(cls, v: str) -> str:
      if not isinstance(v, str):
          raise ValueError('请输入用户名或邮箱')
      v = v.strip()
      if not v:
          raise ValueError('请输入用户名或邮箱')

      # 邮箱格式：宽松校验，避免过严导致合法邮箱被拒
      if '@' in v:
          if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", v):
              raise ValueError('请输入有效的邮箱地址')
          return v

      # 用户名：与注册一致的规则
      if not re.fullmatch(r"[a-zA-Z0-9_]{3,50}", v):
          raise ValueError('请输入有效的用户名（3-50位字母/数字/下划线）')
      return v


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=6, max_length=128)

    @field_validator('new_password')
    @classmethod
    def check_new_password(cls, v: str) -> str:
        # 与注册保持一致的规则：长度至少 6 位，且至少包含 1 个字母
        if not isinstance(v, str):
            raise ValueError('密码必须为字符串')
        if len(v) < 6:
            raise ValueError('密码长度至少6位')
        if not re.search(r'[a-zA-Z]', v):
            raise ValueError('密码至少包含1个字母')
        return v


class PasswordChangeRequest(BaseModel):
    old_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=6, max_length=128)

    @field_validator('new_password')
    @classmethod
    def check_new_password(cls, v: str) -> str:
        # 与重置密码保持一致的规则：长度至少 6 位，且至少包含 1 个字母
        if not isinstance(v, str):
            raise ValueError('密码必须为字符串')
        if len(v) < 6:
            raise ValueError('密码长度至少6位')
        if not re.search(r'[a-zA-Z]', v):
            raise ValueError('密码至少包含1个字母')
        return v


class CaptchaSendRequest(BaseModel):
    email: EmailStr


class UserRegisterWithCaptcha(UserCreate):
    captcha: Optional[str] = Field(default=None, min_length=4, max_length=12)