"""模型配置模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, CheckConstraint, Index, Float
from sqlalchemy.sql import func
from app.models.base import Base


class ModelConfig(Base):
    """模型配置表模型"""
    __tablename__ = "model_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    # model_name: 必须与实际 API 调用时传入的 model 参数一致（例如 gpt-4o / claude-3-5-sonnet-20241022）
    model_name = Column(String(100), unique=True, nullable=False)

    # 明确模型提供方/类型：openai=GPT, anthropic=Claude, local=自建/本地（如 LLaVA）
    # 为了兼容历史数据库与无迁移场景，保持可空；业务层会在为空时根据 model_name 推断。
    provider = Column(String(20), nullable=True, default="openai", server_default="openai", index=True)

    # 前端展示用名称与说明（可选）
    display_name = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)

    # 常用推理参数：最大输出 token（可选；若未设置则由参数表或默认值兜底）
    max_tokens = Column(Integer, nullable=True)

    # 常用推理参数：采样温度（可选；若未设置则由参数表或默认值兜底）
    temperature = Column(Float, nullable=True)

    api_url = Column(String(255), nullable=False)
    # 不再支持“模型级”API Key：密钥仅从用户个人配置读取。
    # 该列仅为兼容历史数据库结构保留，并始终保持为空字符串。
    api_key_encrypted = Column(String(255), nullable=False, default="", server_default="")
    status = Column(
        String(20),
        nullable=False,
        default="disabled",
        server_default="disabled",
        index=True
    )
    priority = Column(Integer, nullable=False, default=5, server_default="5", index=True)
    test_status = Column(
        String(20),
        nullable=False,
        default="untested",
        server_default="untested"
    )
    test_log = Column(Text, nullable=True)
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
    
    # 约束
    __table_args__ = (
        CheckConstraint("status IN ('enabled', 'disabled')", name="check_model_config_status"),
        CheckConstraint("priority BETWEEN 1 AND 10", name="check_model_config_priority"),
        CheckConstraint("test_status IN ('untested', 'passed', 'failed')", name="check_model_config_test_status"),
        CheckConstraint("provider IN ('openai', 'anthropic', 'local')", name="check_model_config_provider"),
        Index("idx_model_configs_status", "status"),
        Index("idx_model_configs_priority", "priority"),
        Index("idx_model_configs_provider", "provider"),
    )
    
    def __repr__(self):
        return f"<ModelConfig(id={self.id}, model_name='{self.model_name}', status='{self.status}', priority={self.priority})>"

