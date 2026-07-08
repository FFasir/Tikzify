"""
模板模型
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, CheckConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base


class Template(Base):
    """模板表模型"""
    __tablename__ = "templates"
    
    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=False)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    tikz_code = Column(Text, nullable=False)
    scenario = Column(String(50), nullable=True, index=True)
    status = Column(
        String(20),
        nullable=False,
        default="enabled",
        server_default="enabled",
        index=True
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
    
    # 关系定义
    admin = relationship("User", back_populates="templates", foreign_keys=[admin_id])
    
    # 约束
    __table_args__ = (
        CheckConstraint("status IN ('enabled', 'disabled')", name="check_template_status"),
        Index("idx_templates_scenario", "scenario"),
        Index("idx_templates_status", "status"),
    )
    
    def __repr__(self):
        return f"<Template(id={self.id}, name='{self.name}', scenario='{self.scenario}', status='{self.status}')>"

