"""
模型参数配置模型
"""
from sqlalchemy import Column, Integer, String, Float, ForeignKey, CheckConstraint, Index
from sqlalchemy.orm import relationship
from app.models.base import Base


class ModelParameter(Base):
    """模型参数配置表模型"""
    __tablename__ = "model_parameters"
    
    id = Column(Integer, primary_key=True, index=True)
    model_config_id = Column(
        Integer,
        ForeignKey("model_configs.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    parameter_name = Column(String(50), nullable=False)
    parameter_value = Column(Float, nullable=False)
    parameter_type = Column(
        String(20),
        nullable=False,
        default="float",
        server_default="float"
    )
    description = Column(String(255), nullable=True)
    min_value = Column(Float, nullable=True)
    max_value = Column(Float, nullable=True)
    
    # 关系定义
    model_config = relationship("ModelConfig", backref="parameters")
    
    # 约束
    __table_args__ = (
        CheckConstraint(
            "parameter_type IN ('float', 'int', 'string')",
            name="check_parameter_type"
        ),
        Index("idx_model_parameters_model_config_id", "model_config_id"),
        Index("idx_model_parameters_name", "parameter_name"),
    )
    
    def __repr__(self):
        return f"<ModelParameter(id={self.id}, model_config_id={self.model_config_id}, parameter_name='{self.parameter_name}', parameter_value={self.parameter_value})>"

