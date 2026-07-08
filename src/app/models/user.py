"""
用户模型
"""
from sqlalchemy import Column, Integer, String, DateTime, CheckConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base


class User(Base):
    """用户表模型"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(
        String(20),
        nullable=False,
        default="user",
        server_default="user"
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    reset_token = Column(String(100), nullable=True)
    token_expire_at = Column(DateTime(timezone=True), nullable=True)
    
    # 关系定义
    sketches = relationship("Sketch", back_populates="user", cascade="all, delete-orphan")
    generation_tasks = relationship("GenerationTask", back_populates="user", cascade="all, delete-orphan")
    user_histories = relationship("UserHistory", back_populates="user", cascade="all, delete-orphan")
    announcements = relationship("Announcement", back_populates="admin", foreign_keys="Announcement.admin_id")
    templates = relationship("Template", back_populates="admin", foreign_keys="Template.admin_id")
    system_logs = relationship("SystemLog", back_populates="operator", foreign_keys="SystemLog.operator_id")
    
    # 约束
    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="check_user_role"),
        Index("idx_users_username", "username"),
        Index("idx_users_role", "role"),
    )
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}', role='{self.role}')>"

