"""
用户历史记录模型
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, CheckConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base


class UserHistory(Base):
    """用户历史记录表模型"""
    __tablename__ = "user_histories"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(Integer, ForeignKey("generation_tasks.id", ondelete="CASCADE"), nullable=False)
    result_id = Column(Integer, ForeignKey("generation_results.id", ondelete="CASCADE"), nullable=False)
    operation_type = Column(String(20), nullable=False)
    operation_time = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True
    )
    share_target = Column(String(100), nullable=True)
    remark = Column(String(255), nullable=True)
    
    # 关系定义
    user = relationship("User", back_populates="user_histories")
    task = relationship("GenerationTask", back_populates="user_histories")
    result = relationship("GenerationResult", back_populates="user_histories")
    
    # 约束
    __table_args__ = (
        CheckConstraint("operation_type IN ('generate', 'download_tikz', 'download_pdf', 'share')", name="check_operation_type"),
        Index("idx_user_histories_user_id", "user_id"),
        Index("idx_user_histories_operation_type", "operation_type"),
        Index("idx_user_histories_operation_time", "operation_time"),
    )
    
    def __repr__(self):
        return f"<UserHistory(id={self.id}, user_id={self.user_id}, operation_type='{self.operation_type}', operation_time='{self.operation_time}')>"

