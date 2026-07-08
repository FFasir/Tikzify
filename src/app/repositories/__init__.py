"""
Repository层 - 数据库CRUD操作封装（异步版本）
提供所有表的增删改查接口
"""

from .user_repo import UserRepository
from .sketch_repo import SketchRepository, SketchDescriptionRepository
from .generation_repo import GenerationTaskRepository, GenerationResultRepository
from .history_repo import UserHistoryRepository
from .announcement_repo import AnnouncementRepository
from .template_repo import TemplateRepository
from .model_config_repo import ModelConfigRepository
from .system_log_repo import SystemLogRepository
from .file_storage_repo import FileStorageRepository

__all__ = [
    "UserRepository",
    "SketchRepository",
    "SketchDescriptionRepository",
    "GenerationTaskRepository",
    "GenerationResultRepository",
    "UserHistoryRepository",
    "AnnouncementRepository",
    "TemplateRepository",
    "ModelConfigRepository",
    "SystemLogRepository",
    "FileStorageRepository",
]

