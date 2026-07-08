"""
用户表Repository - 用户相关的CRUD操作（异步版本）
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from datetime import datetime, timezone
from .base import BaseRepository


class UserRepository(BaseRepository):
    """用户表Repository"""
    
    def __init__(self, db: AsyncSession):
        # 延迟导入避免循环依赖
        from app.models.user import User
        super().__init__(User, db)
    
    async def get_by_username(self, username: str) -> Optional:
        """根据用户名查询用户"""
        result = await self.db.execute(
            select(self.model).where(self.model.username == username)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional:
        """根据邮箱查询用户"""
        result = await self.db.execute(
            select(self.model).where(self.model.email == email)
        )
        return result.scalar_one_or_none()
    
    async def get_by_username_or_email(self, username_or_email: str) -> Optional:
        """根据用户名或邮箱查询用户（用于登录）"""
        result = await self.db.execute(
            select(self.model).where(
                or_(
                    self.model.username == username_or_email,
                    self.model.email == username_or_email
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def get_by_role(self, role: str, skip: int = 0, limit: int = 100) -> List:
        """根据角色查询用户列表"""
        return await self.filter_by_with_pagination(
            skip=skip,
            limit=limit,
            order_by="created_at",
            order_desc=True,
            role=role
        )
    
    async def get_by_status(self, status: str, skip: int = 0, limit: int = 100) -> List:
        """根据状态查询用户列表"""
        return await self.filter_by_with_pagination(
            skip=skip,
            limit=limit,
            order_by="created_at",
            order_desc=True,
            status=status
        )
    
    async def update_last_login(self, user_id: int) -> Optional:
        """更新用户最后登录时间"""
        return await self.update(user_id, last_login_at=datetime.now(timezone.utc))
    
    async def update_password(self, user_id: int, password_hash: str) -> Optional:
        """更新用户密码"""
        return await self.update(user_id, password_hash=password_hash)
    
    async def set_reset_token(self, user_id: int, reset_token: str, expire_at: datetime) -> Optional:
        """设置密码重置令牌"""
        return await self.update(
            user_id,
            reset_token=reset_token,
            token_expire_at=expire_at
        )
    
    async def clear_reset_token(self, user_id: int) -> Optional:
        """清除密码重置令牌"""
        return await self.update(
            user_id,
            reset_token=None,
            token_expire_at=None
        )
    
    async def get_by_reset_token(self, reset_token: str) -> Optional:
        """根据重置令牌查询用户"""
        result = await self.db.execute(
            select(self.model).where(
                self.model.reset_token == reset_token,
                self.model.token_expire_at > datetime.now(timezone.utc)
            )
        )
        return result.scalar_one_or_none()
    
    async def update_role(self, user_id: int, role: str) -> Optional:
        """更新用户角色"""
        return await self.update(user_id, role=role)
    
    async def update_status(self, user_id: int, status: str) -> Optional:
        """更新用户状态"""
        return await self.update(user_id, status=status)
    
    async def search_users(self, keyword: str, skip: int = 0, limit: int = 100) -> List:
        """搜索用户（根据用户名或邮箱）"""
        query = select(self.model).where(
            or_(
                self.model.username.ilike(f"%{keyword}%"),
                self.model.email.ilike(f"%{keyword}%")
            )
        ).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

