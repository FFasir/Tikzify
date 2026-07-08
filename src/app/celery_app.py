from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "tikz_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.services.tikz_celery_task"],  # 确保任务模块被 worker 发现
)

celery_app.conf.worker_prefetch_multiplier = 1
celery_app.conf.task_acks_late = True
celery_app.conf.broker_connection_retry_on_startup = True
