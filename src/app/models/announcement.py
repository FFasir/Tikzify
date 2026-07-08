"""
公告模型
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, CheckConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base


class Announcement(Base):
    """公告表模型"""
    __tablename__ = "announcements"
    
    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=False)
    title = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)
    is_pinned = Column(Boolean, nullable=False, default=False, server_default="false", index=True)
    status = Column(
        String(20),
        nullable=False,
        default="active",
        server_default="active",
        index=True
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )
    
    # 关系定义
    admin = relationship("User", back_populates="announcements", foreign_keys=[admin_id])
    
    # 约束
    __table_args__ = (
        CheckConstraint("status IN ('active', 'inactive')", name="check_announcement_status"),
        Index("idx_announcements_is_pinned", "is_pinned"),
        Index("idx_announcements_status", "status"),
        Index("idx_announcements_created_at", "created_at"),
    )
    
    def __repr__(self):
        return f"<Announcement(id={self.id}, title='{self.title}', status='{self.status}', is_pinned={self.is_pinned})>"

