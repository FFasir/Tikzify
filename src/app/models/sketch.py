"""
草图模型
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, CheckConstraint, Index, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base


class Sketch(Base):
    """草图表模型"""
    __tablename__ = "sketches"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    file_path = Column(String(255), nullable=False, index=True)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False)
    upload_method = Column(String(20), nullable=False)
    is_annotated = Column(Boolean, nullable=False, default=False, server_default="false")
    draw_tools = Column(JSON, nullable=True)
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
    user = relationship("User", back_populates="sketches")
    description = relationship("SketchDescription", back_populates="sketch", uselist=False, cascade="all, delete-orphan")
    generation_tasks = relationship("GenerationTask", back_populates="sketch", cascade="all, delete-orphan")
    
    # 约束
    __table_args__ = (
        CheckConstraint("file_type IN ('png', 'jpg', 'jpeg', 'bmp')", name="check_sketch_file_type"),
        CheckConstraint("file_size > 0", name="check_sketch_file_size"),
        CheckConstraint("upload_method IN ('local', 'drag', 'paste', 'draw')", name="check_sketch_upload_method"),
        Index("idx_sketches_user_id", "user_id"),
        Index("idx_sketches_file_path", "file_path"),
    )
    
    def __repr__(self):
        return f"<Sketch(id={self.id}, name='{self.name}', user_id={self.user_id}, file_path='{self.file_path}')>"


class SketchDescription(Base):
    """草图描述表模型"""
    __tablename__ = "sketch_descriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    sketch_id = Column(
        Integer,
        ForeignKey("sketches.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True
    )
    content = Column(String, nullable=False)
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
    sketch = relationship("Sketch", back_populates="description")
    
    # 约束
    __table_args__ = (
        Index("idx_sketch_descriptions_sketch_id", "sketch_id"),
    )
    
    def __repr__(self):
        return f"<SketchDescription(id={self.id}, sketch_id={self.sketch_id}, content='{self.content[:50]}...')>"

