"""
生成任务和结果模型
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, CheckConstraint, Index, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base


class GenerationTask(Base):
    """生成任务表模型"""
    __tablename__ = "generation_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sketch_id = Column(Integer, ForeignKey("sketches.id", ondelete="CASCADE"), nullable=True, index=True)
    status = Column(
        String(20),
        nullable=False,
        default="queued",
        server_default="queued"
    )
    progress = Column(Integer, nullable=False, default=0, server_default="0")
    priority = Column(Integer, nullable=False, default=5, server_default="5")
    model_name = Column(String(50), nullable=True)
    # 可选：关联到模型配置，方便追溯到当时启用的API地址/密钥等
    model_config_id = Column(Integer, ForeignKey("model_configs.id", ondelete="SET NULL"), nullable=True, index=True)
    # 任务执行时使用的完整参数快照（JSON字符串），用于后续查询与结果追溯
    parameters_json = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    failed_reason = Column(Text, nullable=True)
    timeout = Column(Integer, nullable=False, default=300, server_default="300")
    is_rework = Column(Boolean, nullable=False, default=False, server_default="0")
    rework_from_task_id = Column(Integer, ForeignKey("generation_tasks.id", ondelete="SET NULL"), nullable=True)
    rework_reason_type = Column(String(50), nullable=True)
    rework_reason_text = Column(Text, nullable=True)
    allow_major_changes = Column(Boolean, nullable=False, default=False, server_default="0")
    rework_max_attempts = Column(Integer, nullable=True)
    rework_attempt_index = Column(Integer, nullable=True)
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )
    
    # 关系定义
    user = relationship("User", back_populates="generation_tasks")
    sketch = relationship("Sketch", back_populates="generation_tasks")
    parent_task = relationship(
        "GenerationTask",
        remote_side=[id],
        foreign_keys=[rework_from_task_id],
        uselist=False,
        post_update=True,
    )
    result = relationship("GenerationResult", back_populates="task", uselist=False, cascade="all, delete-orphan")
    user_histories = relationship("UserHistory", back_populates="task", cascade="all, delete-orphan")
    
    # 约束
    __table_args__ = (
        CheckConstraint("status IN ('queued', 'processing', 'success', 'failed', 'timeout')", name="check_task_status"),
        CheckConstraint("progress BETWEEN 0 AND 100", name="check_task_progress"),
        CheckConstraint("priority BETWEEN 1 AND 10", name="check_task_priority"),
        CheckConstraint("timeout > 0", name="check_task_timeout"),
        Index("idx_generation_tasks_user_id", "user_id"),
        Index("idx_generation_tasks_status", "status"),
        Index("idx_generation_tasks_sketch_id", "sketch_id"),
        Index("idx_generation_tasks_model_name", "model_name"),
    )
    
    def __repr__(self):
        return f"<GenerationTask(id={self.id}, user_id={self.user_id}, sketch_id={self.sketch_id}, status='{self.status}')>"


class GenerationResult(Base):
    """生成结果表模型"""
    __tablename__ = "generation_results"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(
        Integer,
        ForeignKey("generation_tasks.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True
    )
    tikz_code = Column(Text, nullable=False)
    tikz_version = Column(String(100), nullable=False, index=True)
    pdf_path = Column(String(255), nullable=True)
    compile_status = Column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending"
    )
    compile_log = Column(Text, nullable=True)
    compile_error_type = Column(String(50), nullable=True)
    compile_error_message = Column(Text, nullable=True)
    compile_error_line_hint = Column(Text, nullable=True)
    post_process_status = Column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending"
    )
    post_process_log = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    
    # 关系定义
    task = relationship("GenerationTask", back_populates="result")
    user_histories = relationship("UserHistory", back_populates="result", cascade="all, delete-orphan")
    
    # 约束
    __table_args__ = (
        CheckConstraint("compile_status IN ('pending', 'success', 'failed')", name="check_compile_status"),
        CheckConstraint("post_process_status IN ('pending', 'success', 'partial')", name="check_post_process_status"),
        Index("idx_generation_results_task_id", "task_id"),
        Index("idx_generation_results_tikz_version", "tikz_version"),
    )
    
    def __repr__(self):
        return f"<GenerationResult(id={self.id}, task_id={self.task_id}, tikz_version='{self.tikz_version}', compile_status='{self.compile_status}')>"
