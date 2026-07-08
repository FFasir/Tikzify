"""
管理员相关的 Pydantic Schema
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ========== 模型配置相关 ==========

class ModelParameterBase(BaseModel):
    """模型参数基础Schema"""
    parameter_name: str = Field(..., max_length=50, description="参数名称，如temperature、max_tokens")
    parameter_value: float = Field(..., description="参数值")
    parameter_type: str = Field(default="float", pattern="^(float|int|string)$", description="参数类型")
    description: Optional[str] = Field(None, max_length=255, description="参数说明")
    min_value: Optional[float] = Field(None, description="最小值")
    max_value: Optional[float] = Field(None, description="最大值")


class ModelParameterCreate(ModelParameterBase):
    """创建模型参数"""
    pass


class ModelParameterUpdate(BaseModel):
    """更新模型参数（所有字段可选）"""
    parameter_value: Optional[float] = None
    description: Optional[str] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None


class ModelParameterOut(ModelParameterBase):
    """模型参数输出"""
    id: int
    model_config_id: int

    class Config:
        from_attributes = True


class ModelConfigBase(BaseModel):
    """模型配置基础Schema"""
    # 注意：model_name 会被用于实际 API 调用时的 model 参数，必须与提供方要求一致。
    model_name: str = Field(..., max_length=100, description="模型调用名（与 API 调用时一致）")
    provider: str = Field(default="openai", pattern="^(openai|anthropic|local)$", description="模型类型：openai=GPT，anthropic=Claude，local=自建/本地")
    display_name: Optional[str] = Field(None, max_length=100, description="展示名称（可选，用于前端显示）")
    description: Optional[str] = Field(None, max_length=2000, description="额外描述（可选）")
    max_tokens: Optional[int] = Field(None, ge=1, le=200000, description="最大输出 token（可选）")
    temperature: Optional[float] = Field(None, ge=0, le=2, description="温度（可选，0~2）")
    api_url: str = Field(..., max_length=255, description="API地址")
    status: str = Field(default="disabled", pattern="^(enabled|disabled)$", description="启用状态")
    priority: int = Field(default=5, ge=1, le=10, description="优先级（1-10）")


class ModelConfigCreate(ModelConfigBase):
    """创建模型配置"""
    pass


class ModelConfigUpdate(BaseModel):
    """更新模型配置（所有字段可选）"""
    model_name: Optional[str] = Field(None, max_length=100)
    provider: Optional[str] = Field(None, pattern="^(openai|anthropic|local)$")
    display_name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=2000)
    max_tokens: Optional[int] = Field(None, ge=1, le=200000)
    temperature: Optional[float] = Field(None, ge=0, le=2)
    api_url: Optional[str] = Field(None, max_length=255)
    status: Optional[str] = Field(None, pattern="^(enabled|disabled)$")
    priority: Optional[int] = Field(None, ge=1, le=10)


class ModelConfigOut(ModelConfigBase):
    """模型配置输出"""
    id: int
    test_status: str
    test_log: Optional[str]
    created_at: datetime
    updated_at: datetime
    parameters: List[ModelParameterOut] = []

    class Config:
        from_attributes = True


class ModelConfigListOut(BaseModel):
    """模型配置列表输出（简化版）"""
    id: int
    model_name: str
    provider: Optional[str] = None
    display_name: Optional[str] = None
    description: Optional[str] = None
    status: str
    priority: int
    test_status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ========== 用户管理相关 ==========

class UserInfoOut(BaseModel):
    """用户信息输出（管理员视角）"""
    id: int
    username: str
    email: str
    role: str
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime]

    class Config:
        from_attributes = True


class UserRoleUpdate(BaseModel):
    """管理员更新用户角色"""
    role: str = Field(..., pattern="^(user|admin)$", description="用户角色")



