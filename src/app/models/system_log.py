"""
系统日志模型
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, CheckConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base


class SystemLog(Base):
    """系统日志表模型"""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    operator_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    operator_role = Column(String(20), nullable=False, index=True)
    operation_type = Column(String(50), nullable=False, index=True)
    operation_content = Column(Text, nullable=False)
    ip_address = Column(String(50), nullable=True)
    device_info = Column(String(255), nullable=True)
    success = Column(Boolean, nullable=False, default=True, server_default="true")
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True
    )
    
    # 关系定义
    operator = relationship("User", back_populates="system_logs", foreign_keys=[operator_id])
    
    # 约束
    __table_args__ = (
        CheckConstraint("operator_role IN ('user', 'admin', 'system')", name="check_operator_role"),
        Index("idx_system_logs_operator_role", "operator_role"),
        Index("idx_system_logs_created_at", "created_at"),
        Index("idx_system_logs_operation_type", "operation_type"),
    )
    
    def __repr__(self):
        return f"<SystemLog(id={self.id}, operator_role='{self.operator_role}', operation_type='{self.operation_type}', success={self.success})>"

