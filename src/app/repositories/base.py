"""
Repository基类 - 提供通用的CRUD操作（异步版本）
"""
from typing import Generic, TypeVar, Type, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc, asc, func
from sqlalchemy.orm import selectinload
from datetime import datetime

ModelType = TypeVar("ModelType")


class BaseRepository(Generic[ModelType]):
    """Repository基类，提供通用的CRUD操作（异步版本）"""
    
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        """
        初始化Repository
        
        Args:
            model: SQLAlchemy模型类
            db: 异步数据库会话
        """
        self.model = model
        self.db = db
    
    async def create(self, **kwargs) -> ModelType:
        """
        创建新记录
        
        Args:
            **kwargs: 模型字段的键值对
            
        Returns:
            创建的模型实例
        """
        instance = self.model(**kwargs)
        self.db.add(instance)
        await self.db.commit()
        await self.db.refresh(instance)
        return instance
    
    async def get_by_id(self, id: int) -> Optional[ModelType]:
        """
        根据ID查询记录
        
        Args:
            id: 记录ID
            
        Returns:
            模型实例或None
        """
        result = await self.db.execute(
            select(self.model).where(self.model.id == id)
        )
        return result.scalar_one_or_none()
    
    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        order_by: Optional[str] = None,
        order_desc: bool = True
    ) -> List[ModelType]:
        """
        查询所有记录（分页）
        
        Args:
            skip: 跳过的记录数
            limit: 返回的最大记录数
            order_by: 排序字段名
            order_desc: 是否降序
            
        Returns:
            模型实例列表
        """
        query = select(self.model)
        
        if order_by:
            order_field = getattr(self.model, order_by, None)
            if order_field:
                query = query.order_by(desc(order_field) if order_desc else asc(order_field))
        
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update(self, id: int, **kwargs) -> Optional[ModelType]:
        """
        更新记录
        
        Args:
            id: 记录ID
            **kwargs: 要更新的字段键值对
            
        Returns:
            更新后的模型实例或None
        """
        instance = await self.get_by_id(id)
        if not instance:
            return None
        
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        
        await self.db.commit()
        await self.db.refresh(instance)
        return instance
    
    async def delete(self, id: int) -> bool:
        """
        删除记录
        
        Args:
            id: 记录ID
            
        Returns:
            是否删除成功
        """
        instance = await self.get_by_id(id)
        if not instance:
            return False
        
        await self.db.delete(instance)
        await self.db.commit()
        return True
    
    async def count(self, **filters) -> int:
        """
        统计符合条件的记录数
        
        Args:
            **filters: 过滤条件
            
        Returns:
            记录数
        """
        query = select(func.count()).select_from(self.model)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def filter_by(self, **filters) -> List[ModelType]:
        """
        根据条件过滤记录
        
        Args:
            **filters: 过滤条件
            
        Returns:
            符合条件的模型实例列表
        """
        query = select(self.model)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def filter_by_with_pagination(
        self,
        skip: int = 0,
        limit: int = 100,
        order_by: Optional[str] = None,
        order_desc: bool = True,
        **filters
    ) -> List[ModelType]:
        """
        根据条件过滤记录（分页）
        
        Args:
            skip: 跳过的记录数
            limit: 返回的最大记录数
            order_by: 排序字段名
            order_desc: 是否降序
            **filters: 过滤条件
            
        Returns:
            符合条件的模型实例列表
        """
        query = select(self.model)
        
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        
        if order_by:
            order_field = getattr(self.model, order_by, None)
            if order_field:
                query = query.order_by(desc(order_field) if order_desc else asc(order_field))
        
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

