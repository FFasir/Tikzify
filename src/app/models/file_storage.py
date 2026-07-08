"""
文件存储模型
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, CheckConstraint, Index
from sqlalchemy.sql import func
from app.models.base import Base


class FileStorage(Base):
    """文件存储表模型"""
    __tablename__ = "file_storages"
    
    id = Column(Integer, primary_key=True, index=True)
    file_path = Column(String(255), unique=True, nullable=False)
    file_name = Column(String(100), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False)
    entity_type = Column(String(20), nullable=False)
    entity_id = Column(Integer, nullable=False)
    is_temporary = Column(Boolean, nullable=False, default=False, server_default="false", index=True)
    expired_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    
    # 约束
    __table_args__ = (
        CheckConstraint("file_type IN ('sketch', 'pdf', 'svg', 'template')", name="check_file_type"),
        CheckConstraint("file_size > 0", name="check_file_size"),
        CheckConstraint("entity_type IN ('sketch', 'generation', 'template')", name="check_entity_type"),
        Index("idx_file_storages_entity", "entity_type", "entity_id"),
        Index("idx_file_storages_is_temporary", "is_temporary"),
        Index("idx_file_storages_expired_at", "expired_at"),
    )
    
    def __repr__(self):
        return f"<FileStorage(id={self.id}, file_path='{self.file_path}', file_type='{self.file_type}', is_temporary={self.is_temporary})>"

