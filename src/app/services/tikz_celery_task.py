from app.celery_app import celery_app
from app.services.tikz_service import generate_from_sketch
from app.core.logger import get_logger
logger = get_logger("celery")

@celery_app.task(name="generate_tikz_task")
def generate_tikz_task(description, image_path, model_name, user_id, task_id):
    """
    Celery 调用任务（同步调用 async 代码）
    """
    logger.info(f"Start task {task_id}")

    import asyncio

    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        # Celery worker 没有 loop，需要新建
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    result = loop.run_until_complete(
        generate_from_sketch(
            description=description,
            image_path=image_path,
            model_name=model_name,
            user=None,  # Celery worker 无用户上下文
            user_id=user_id,
            task_id_existing=task_id,
            image_url=None,
        )
    )

    # Celery 默认用 JSON serializer；Pydantic 模型/自定义对象会导致 kombu EncodeError。
    # 这里强制转换为纯 dict（只包含 JSON 基本类型）。
    if hasattr(result, "model_dump"):
        return result.model_dump(mode="json")
    if hasattr(result, "dict"):
        return result.dict()
    return result