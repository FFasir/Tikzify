"""
管理员API路由
提供模型管理、用户管理等管理员功能
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload
from typing import List
import logging

from app.dependencies import get_admin_user
from app.models.user import User
from app.models.model_config import ModelConfig
from app.models.model_parameter import ModelParameter
from app.schemas.admin import (
    ModelConfigCreate,
    ModelConfigUpdate,
    ModelConfigOut,
    ModelConfigListOut,
    ModelParameterCreate,
    ModelParameterUpdate,
    ModelParameterOut,
    UserInfoOut,
    UserRoleUpdate,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.utils.model_utils import infer_provider_from_model_name, normalize_model_name_for_provider

router = APIRouter(prefix="/admin", tags=["Admin"])


_ALLOWED_MODEL_PARAMETERS = {
    "max_tokens",
    "temperature",
}


# ========== 模型配置管理 ==========

@router.get("/models", response_model=List[ModelConfigListOut])
async def list_models(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=5000),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    获取所有模型配置列表（管理员）
    """
    total_stmt = select(func.count()).select_from(ModelConfig)
    total_res = await db.execute(total_stmt)
    total = int(total_res.scalar() or 0)

    stmt = (
        select(ModelConfig)
        .order_by(ModelConfig.priority.desc(), ModelConfig.id)
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    models = result.scalars().all()

    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Skip"] = str(skip)
    response.headers["X-Limit"] = str(limit)
    return models


@router.get("/models/{model_id}", response_model=ModelConfigOut)
async def get_model_detail(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    获取模型配置详情（包括参数）
    """
    stmt = select(ModelConfig).options(
        selectinload(ModelConfig.parameters)
    ).where(ModelConfig.id == model_id)
    result = await db.execute(stmt)
    model = result.scalars().first()

    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在")

    return model


@router.post("/models", response_model=ModelConfigOut)
async def create_model(
    model_data: ModelConfigCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    创建新的模型配置
    """
    payload = model_data.model_dump()
    provider = payload.get("provider") or infer_provider_from_model_name(payload.get("model_name"))
    payload["provider"] = provider
    payload["model_name"] = normalize_model_name_for_provider(provider, payload.get("model_name"))

    # 检查模型名称是否已存在（以归一化后的 model_name 为准）
    stmt = select(ModelConfig).where(ModelConfig.model_name == payload["model_name"])
    result = await db.execute(stmt)
    existing = result.scalars().first()

    if existing:
        raise HTTPException(status_code=400, detail="模型名称已存在")

    # 创建模型配置
    new_model = ModelConfig(**payload)
    db.add(new_model)
    await db.commit()
    await db.refresh(new_model)

    # 避免在响应序列化阶段触发 relationship 懒加载（Async 下会 MissingGreenlet）
    stmt = (
        select(ModelConfig)
        .options(selectinload(ModelConfig.parameters))
        .where(ModelConfig.id == new_model.id)
    )
    result = await db.execute(stmt)
    model = result.scalars().first()
    return model


@router.put("/models/{model_id}", response_model=ModelConfigOut)
async def update_model(
    model_id: int,
    model_data: ModelConfigUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    更新模型配置
    """
    stmt = select(ModelConfig).where(ModelConfig.id == model_id)
    result = await db.execute(stmt)
    model = result.scalars().first()

    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在")

    # 更新字段
    update_data = model_data.model_dump(exclude_unset=True)

    # 确定 provider（更新时允许先更新 provider 再更新 model_name）
    next_provider = update_data.get("provider") or model.provider or infer_provider_from_model_name(model.model_name)

    if "model_name" in update_data and update_data.get("model_name"):
        update_data["model_name"] = normalize_model_name_for_provider(next_provider, update_data.get("model_name"))

        # 如果改了 model_name，需要检查唯一性
        stmt = select(ModelConfig.id).where(ModelConfig.model_name == update_data["model_name"], ModelConfig.id != model_id)
        exist_res = await db.execute(stmt)
        if exist_res.first():
            raise HTTPException(status_code=400, detail="模型名称已存在")

    for field, value in update_data.items():
        setattr(model, field, value)

    await db.commit()
    await db.refresh(model)

    # 避免在响应序列化阶段触发 relationship 懒加载（Async 下会 MissingGreenlet）
    stmt = (
        select(ModelConfig)
        .options(selectinload(ModelConfig.parameters))
        .where(ModelConfig.id == model_id)
    )
    result = await db.execute(stmt)
    model_with_params = result.scalars().first()
    return model_with_params


@router.patch("/models/{model_id}/status")
async def toggle_model_status(
    model_id: int,
    status: str,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    启用/停用模型
    """
    if status not in ["enabled", "disabled"]:
        raise HTTPException(status_code=400, detail="状态值必须为 enabled 或 disabled")
    
    stmt = select(ModelConfig).where(ModelConfig.id == model_id)
    result = await db.execute(stmt)
    model = result.scalars().first()

    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在")

    model.status = status
    await db.commit()

    return {"success": True, "model_id": model_id, "status": status}


@router.delete("/models/{model_id}")
async def delete_model(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    删除模型配置
    """
    stmt = select(ModelConfig).where(ModelConfig.id == model_id)
    result = await db.execute(stmt)
    model = result.scalars().first()

    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在")

    # 先删除子表参数，避免 Async ORM 在删除父表时尝试将 FK 置空导致 NOT NULL 约束失败
    await db.execute(
        delete(ModelParameter).where(ModelParameter.model_config_id == model_id)
    )

    await db.delete(model)
    await db.commit()

    return {"success": True, "model_id": model_id}


# ========== 模型参数管理 ==========

@router.get("/models/{model_id}/parameters", response_model=List[ModelParameterOut])
async def list_model_parameters(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    获取模型的所有参数配置
    """
    # 先检查模型是否存在
    stmt = select(ModelConfig).where(ModelConfig.id == model_id)
    result = await db.execute(stmt)
    model = result.scalars().first()

    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在")

    # 获取参数列表
    stmt = select(ModelParameter).where(
        ModelParameter.model_config_id == model_id
    ).order_by(ModelParameter.id)
    result = await db.execute(stmt)
    parameters = result.scalars().all()

    return parameters


@router.post("/models/{model_id}/parameters", response_model=ModelParameterOut)
async def create_model_parameter(
    model_id: int,
    param_data: ModelParameterCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    为模型添加参数配置
    """
    # 检查模型是否存在
    stmt = select(ModelConfig).where(ModelConfig.id == model_id)
    result = await db.execute(stmt)
    model = result.scalars().first()

    if not model:
        raise HTTPException(status_code=404, detail="模型配置不存在")

    name = str(param_data.parameter_name or "").strip().lower()
    if name not in _ALLOWED_MODEL_PARAMETERS:
        raise HTTPException(status_code=400, detail="仅允许配置参数：max_tokens、temperature")

    # 检查参数名称是否已存在
    stmt = select(ModelParameter).where(
        ModelParameter.model_config_id == model_id,
        ModelParameter.parameter_name == name
    )
    result = await db.execute(stmt)
    existing = result.scalars().first()

    if existing:
        raise HTTPException(status_code=400, detail="该参数名称已存在")

    # 创建参数
    payload = param_data.model_dump()
    payload["parameter_name"] = name
    new_param = ModelParameter(model_config_id=model_id, **payload)
    db.add(new_param)
    await db.commit()
    await db.refresh(new_param)

    return new_param


@router.put("/models/{model_id}/parameters/{param_id}", response_model=ModelParameterOut)
async def update_model_parameter(
    model_id: int,
    param_id: int,
    param_data: ModelParameterUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    更新模型参数配置
    """
    stmt = select(ModelParameter).where(
        ModelParameter.id == param_id,
        ModelParameter.model_config_id == model_id
    )
    result = await db.execute(stmt)
    param = result.scalars().first()

    if not param:
        raise HTTPException(status_code=404, detail="参数配置不存在")

    name = str(param.parameter_name or "").strip().lower()
    if name not in _ALLOWED_MODEL_PARAMETERS:
        raise HTTPException(status_code=400, detail="该参数不允许修改（仅支持 max_tokens、temperature）")

    # 更新字段
    update_data = param_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(param, field, value)

    await db.commit()
    await db.refresh(param)

    return param


@router.delete("/models/{model_id}/parameters/{param_id}")
async def delete_model_parameter(
    model_id: int,
    param_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    删除模型参数配置
    """
    stmt = select(ModelParameter).where(
        ModelParameter.id == param_id,
        ModelParameter.model_config_id == model_id
    )
    result = await db.execute(stmt)
    param = result.scalars().first()

    if not param:
        raise HTTPException(status_code=404, detail="参数配置不存在")

    await db.delete(param)
    await db.commit()

    return {"success": True, "param_id": param_id}


# ========== 用户管理 ==========

@router.get("/users", response_model=List[UserInfoOut])
async def list_users(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=5000),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """
    获取所有用户列表（管理员）
    """
    total_stmt = select(func.count()).select_from(User)
    total_res = await db.execute(total_stmt)
    total = int(total_res.scalar() or 0)

    stmt = select(User).order_by(User.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    users = result.scalars().all()

    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Skip"] = str(skip)
    response.headers["X-Limit"] = str(limit)
    return users


@router.patch("/users/{user_id}/role", response_model=UserInfoOut)
async def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user)
):
    """更新用户角色（管理员）"""
    # 防止管理员误操作把自己降权导致无法进入后台
    if admin_user.id == user_id and payload.role != "admin":
        raise HTTPException(status_code=400, detail="不能修改自己的管理员角色")

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    user.role = payload.role
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/me")
async def get_admin_info(
    admin_user: User = Depends(get_admin_user)
):
    """
    获取当前管理员信息（用于验证管理员权限）
    """
    return {
        "id": admin_user.id,
        "username": admin_user.username,
        "email": admin_user.email,
        "role": admin_user.role
    }

