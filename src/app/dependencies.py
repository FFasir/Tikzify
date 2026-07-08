"""
依赖函数：用于路由的权限控制
"""
from fastapi import Depends, HTTPException
from app.core.security import get_current_user
from app.models.user import User


async def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    """
    管理员权限依赖：验证当前用户是否为管理员
    用于保护管理员专用路由
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="需要管理员权限才能访问此资源"
        )
    return current_user

