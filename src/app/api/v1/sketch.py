# app/api/v1/sketch.py

from fastapi import (
    APIRouter, UploadFile, File, Form, Depends, HTTPException, Body
)
from typing import Optional, Literal
from fastapi.responses import FileResponse
from app.services import file_service, tikz_service
from app.services.tikz_celery_task import generate_tikz_task
from app.database import AsyncSessionLocal
from app.models.generation import GenerationTask
from app.models.model_config import ModelConfig
from app.schemas.sketch import (
    SketchFileUploadResponse,
    TikZGenerateResponse,
    TaskStatusResponse,
    DrawingUploadRequest,
    DrawingUploadResponse
)
from pathlib import Path
import mimetypes
from app.core.security import get_current_user
from app.core.config import settings
import os

from app.core.logger import get_logger
from app.services.cleanup_service import delete_task_files, get_storage_usage
from sqlalchemy import select, desc
from app.models.sketch import Sketch
from app.models.generation import GenerationResult
from app.services.tikz_service import _safe_static_url
from app.services.compile_service import compile_tikz_to_pdf
from asyncio import to_thread
from sqlalchemy.exc import SQLAlchemyError
from pydantic import BaseModel
from typing import List
from datetime import datetime
import time
from datetime import timezone
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.utils.model_utils import infer_provider_from_model_name, normalize_model_name_for_provider

logger = get_logger("fastapi")

router = APIRouter(prefix="/sketch", tags=["Code Generation"])


def _normalize_openai_model_name(model_name: str) -> str:
    """与服务层保持一致的最小归一化：gpt5.1 -> gpt-5.1, gpt4o -> gpt-4o。"""
    if not model_name:
        return model_name
    name = str(model_name).strip()
    if name.startswith("openai-"):
        prefix = "openai-"
        inner = name[len(prefix):]
        inner_norm = _normalize_openai_model_name(inner)
        return prefix + inner_norm
    if name.startswith("gpt") and not name.startswith("gpt-"):
        if len(name) > 3 and name[3].isdigit():
            return "gpt-" + name[3:]
    return name


class AvailableModel(BaseModel):
    model_name: str
    display_name: Optional[str] = None
    description: Optional[str] = None


@router.get("/models", response_model=List[AvailableModel])
async def list_available_models(db: AsyncSession = Depends(get_db)):
    """获取可用的模型列表（仅返回 enabled 模型名，不暴露密钥等敏感信息）。

    该接口不要求登录；前端用于渲染“选择模型”下拉框。
    """
    stmt = (
        select(ModelConfig.model_name, ModelConfig.display_name, ModelConfig.description)
        .where(ModelConfig.status == "enabled")
        .order_by(ModelConfig.priority.desc(), ModelConfig.id)
    )
    res = await db.execute(stmt)
    rows = res.all()
    return [
        {"model_name": row[0], "display_name": row[1], "description": row[2]}
        for row in rows
    ]

# 任务列表项的响应模型
class TaskListItem(BaseModel):
    id: int
    status: str
    model_name: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
    preview_url: Optional[str]
    original_image_url: Optional[str]
    description: Optional[str]
    sketch_name: Optional[str] = None
    sketch_id: Optional[int] = None  # 关联的草图ID
    # 任务链追踪字段
    is_rework: bool = False
    rework_from_task_id: Optional[int] = None
    rework_attempt_index: Optional[int] = None
    rework_reason_type: Optional[str] = None

    class Config:
        orm_mode = True


class ReworkRequest(BaseModel):
    reason_type: Optional[Literal["compile_error", "layout_issue", "style_tuning", "missing_elements", "other"]] = None
    reason_text: Optional[str] = None
    allow_major_changes: bool = False
    max_rework_attempts: Optional[int] = None
    model_name: Optional[str] = None  # 允许重绘时更换模型


class RenameRequest(BaseModel):
    name: str


class TemplateTaskCreateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tikz_code: str


class RecompileRequest(BaseModel):
    tikz_code: str


def _extract_document_body(text: str) -> str:
    """If a full LaTeX document is provided, try to extract the body content.

    This keeps the compile wrapper in compile_service from nesting a document.
    """
    if not text:
        return ""
    s = str(text)
    lower = s.lower()
    begin = lower.find("\\begin{document}")
    end = lower.rfind("\\end{document}")
    if begin != -1 and end != -1 and end > begin:
        begin_len = len("\\begin{document}")
        return s[begin + begin_len:end].strip()
    return s.strip()

@router.get("/list/sketches")
async def list_user_sketches(user=Depends(get_current_user)):
    """
    获取当前用户的所有草图列表（包括手绘和上传的）
    """
    logger.info(f"用户 {user.id} 查询草图列表")
    
    try:
        async with AsyncSessionLocal() as session:
            stmt = select(Sketch).where(Sketch.user_id == user.id).order_by(desc(Sketch.created_at))
            result = await session.execute(stmt)
            sketches = result.scalars().all()
            
            return [
                {
                    "id": s.id,
                    "name": s.name,
                    "file_url": f"/static/uploads/{Path(s.file_path).name}" if s.file_path else None,
                    "file_type": s.file_type,
                    "file_size": s.file_size,
                    "upload_method": s.upload_method,
                    "created_at": s.created_at,
                    "is_annotated": s.is_annotated
                }
                for s in sketches
            ]
    except Exception as e:
        logger.error(f"查询草图列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")

@router.get("/detail/{sketch_id}")
async def get_sketch_detail(sketch_id: int, user=Depends(get_current_user)):
    """
    获取单个草图的详细信息（包括图片URL和描述）
    """
    logger.info(f"用户 {user.id} 查询草图详情: {sketch_id}")
    
    try:
        async with AsyncSessionLocal() as session:
            from sqlalchemy.orm import selectinload
            from app.models.sketch import SketchDescription
            
            # 获取草图信息，预加载description关系
            stmt = select(Sketch).options(
                selectinload(Sketch.description)
            ).where(
                (Sketch.id == sketch_id) & (Sketch.user_id == user.id)
            )
            result = await session.execute(stmt)
            sketch = result.scalar_one_or_none()
            
            if not sketch:
                raise HTTPException(status_code=404, detail="草图不存在")
            
            # 获取描述信息（现在可以安全访问）
            description_content = None
            if sketch.description:
                description_content = sketch.description.content
            
            return {
                "id": sketch.id,
                "name": sketch.name,
                "file_url": f"/static/uploads/{Path(sketch.file_path).name}" if sketch.file_path else None,
                "file_type": sketch.file_type,
                "file_size": sketch.file_size,
                "upload_method": sketch.upload_method,
                "created_at": sketch.created_at,
                "is_annotated": sketch.is_annotated,
                "description": description_content
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询草图详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")

@router.put("/update/{sketch_id}/description")
async def update_sketch_description(
    sketch_id: int,
    description: str = Body(..., embed=True),
    user=Depends(get_current_user)
):
    """
    更新草图的描述信息
    """
    logger.info(f"用户 {user.id} 更新草图描述: {sketch_id}")
    
    try:
        async with AsyncSessionLocal() as session:
            from sqlalchemy.orm import selectinload
            from app.models.sketch import SketchDescription
            
            # 获取草图信息
            stmt = select(Sketch).options(
                selectinload(Sketch.description)
            ).where(
                (Sketch.id == sketch_id) & (Sketch.user_id == user.id)
            )
            result = await session.execute(stmt)
            sketch = result.scalar_one_or_none()
            
            if not sketch:
                raise HTTPException(status_code=404, detail="草图不存在")
            
            # 更新或创建描述
            if sketch.description:
                # 更新现有描述
                sketch.description.content = description
                logger.info(f"更新草图 {sketch_id} 的描述")
            else:
                # 创建新描述
                new_description = SketchDescription(
                    sketch_id=sketch_id,
                    content=description
                )
                session.add(new_description)
                logger.info(f"为草图 {sketch_id} 创建新描述")
            
            await session.commit()
            
            return {
                "success": True,
                "message": "描述已更新",
                "sketch_id": sketch_id
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新草图描述失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")

@router.post("/upload/file", response_model=SketchFileUploadResponse)
async def upload_sketch_file(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    user=Depends(get_current_user)
):
    """
    上传本地草图文件（支持 PNG/JPG）。
    - 前端以 multipart/form-data 上传。
    - 上传后自动创建 Sketch 记录到数据库
    """

    logger.info(f"用户 {user.id} 上传文件：{file.filename}")
    
    try:
        file_path, file_url = await file_service.save_upload_file(
            file,
            getattr(user, "id", 0),
            getattr(user, "username", None),
        )
        
        logger.info(f"上传成功: {file_path}")

        # 创建 Sketch 记录
        async with AsyncSessionLocal() as session:
            from app.models.sketch import Sketch
            import os
            
            fname = os.path.basename(file_url or file_path or file.filename or "sketch.png")
            ftype = fname.split('.')[-1] if '.' in fname else "png"
            try:
                file_path_obj = Path(settings.UPLOAD_DIR) / fname
                fsize = file_path_obj.stat().st_size if file_path_obj.exists() else 0
            except Exception:
                fsize = 0
            
            new_sketch = Sketch(
                user_id=getattr(user, "id", 0) or 0,
                name=fname,
                file_path=file_url or file_path or "",
                file_type=ftype,
                file_size=fsize,
                upload_method="local",
            )
            session.add(new_sketch)
            await session.commit()
            await session.refresh(new_sketch)
            logger.info(f"创建 Sketch 记录: {new_sketch.id}")

        return SketchFileUploadResponse(
            message="File upload successful",
            file_path=file_path,
            file_url=file_url
        )
    except Exception as e:
        logger.error(f"上传失败: {e}")
        raise HTTPException(status_code=500, detail=f"File upload failed: {e}")

@router.post("/generate", response_model=TikZGenerateResponse)
async def generate_tikz(
    description: str = Form(...),
    file: UploadFile = File(None),
    sketch_id: Optional[int] = Form(None),
    model_name: str = Form(..., description="使用的模型名称，例如 llava-1.5-7b"),
    user=Depends(get_current_user)
):
    """
    根据草图 + 文本描述生成 TikZ 代码
    支持两种方式：
    1. 上传新的图片文件 (file参数)
    2. 使用已保存的草图 (sketch_id参数)
    """
    logger.info(f"用户 {user.id} 提交生成任务，模型 {model_name}")   # ⭐
    desc_preview = description.replace("\n", " ")[:80]
    logger.info(f"描述内容: {desc_preview}...")   # ⭐ 日志不要太长

    # 若后台已配置启用模型列表，则只允许选择 enabled 的模型
    async with AsyncSessionLocal() as session:
        enabled_stmt = select(ModelConfig.model_name).where(ModelConfig.status == "enabled")
        enabled_res = await session.execute(enabled_stmt)
        enabled_names = {row[0] for row in enabled_res.all()}
        normalized_model_name = _normalize_openai_model_name(model_name)
        provider_guess = infer_provider_from_model_name(model_name)
        normalized_by_provider = normalize_model_name_for_provider(provider_guess, model_name)
        if (
            enabled_names
            and (model_name not in enabled_names)
            and (normalized_model_name not in enabled_names)
            and (normalized_by_provider not in enabled_names)
        ):
            raise HTTPException(status_code=400, detail="所选模型不可用或已停用")

    image_path = None
    image_url = None
    used_sketch_id = None
    
    # 如果指定了sketch_id，先验证并获取该草图
    if sketch_id:
        logger.info(f"用户使用已保存的草图: {sketch_id}")
        async with AsyncSessionLocal() as session:
            from app.models.sketch import Sketch
            
            stmt = select(Sketch).where(
                (Sketch.id == sketch_id) & (Sketch.user_id == user.id)
            )
            result = await session.execute(stmt)
            sketch = result.scalar_one_or_none()
            
            if not sketch:
                logger.error(f"草图 {sketch_id} 不存在或无权限访问")
                raise HTTPException(status_code=404, detail="草图不存在")
            
            image_url = f"/static/uploads/{Path(sketch.file_path).name}" if sketch.file_path else None
            image_path = sketch.file_path
            used_sketch_id = sketch_id
            logger.info(f"使用草图: {used_sketch_id}, 文件路径: {image_path}")
    
    # 如果有上传文件，先保存并创建或获取sketch记录
    elif file:
        logger.info(f"用户附带图片：{file.filename}")   # ⭐
        image_path, image_url = await file_service.save_upload_file(
            file,
            getattr(user, "id", 0),
            getattr(user, "username", None),
        )
        
        # 创建或查找sketch记录
        async with AsyncSessionLocal() as session:
            from app.models.sketch import Sketch
            import os
            
            # 查找是否已存在相同路径且属于当前用户的sketch
            stmt = select(Sketch).where(
                (Sketch.file_path == image_url) & (Sketch.user_id == user.id)
            )
            res = await session.execute(stmt)
            existing_sketch = res.scalars().first()
            
            if existing_sketch:
                used_sketch_id = existing_sketch.id
            else:
                # 创建新的sketch记录
                fname = os.path.basename(image_url or image_path or file.filename or "sketch.png")
                ftype = fname.split('.')[-1] if '.' in fname else "png"
                try:
                    file_path_obj = Path(settings.UPLOAD_DIR) / fname
                    fsize = file_path_obj.stat().st_size if file_path_obj.exists() else 0
                except Exception:
                    fsize = 0
                
                new_sketch = Sketch(
                    user_id=getattr(user, "id", 0) or 0,
                    name=fname,
                    file_path=image_url or image_path or "",
                    file_type=ftype,
                    file_size=fsize,
                    upload_method="local",
                )
                session.add(new_sketch)
                await session.commit()
                await session.refresh(new_sketch)
                used_sketch_id = new_sketch.id
                logger.info(f"创建sketch记录: {used_sketch_id}")

    # 1) 创建数据库任务（queued）并返回 task_id
    async with AsyncSessionLocal() as session:
        # 本地多模态模型推理耗时可能显著更长：为 llava 系列放宽超时，避免被默认 300s 标记为 timeout
        timeout_seconds = 300
        if "llava" in (model_name or "").lower():
            timeout_seconds = 7200

        task = GenerationTask(
            user_id=getattr(user, "id", 0) or 0,
            sketch_id=used_sketch_id,  # 可能为None（仅文本描述时）
            status="queued",
            progress=0,
            model_name=model_name,
            description=description,
            timeout=timeout_seconds,
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        task_id = task.id

    logger.info(f"任务创建成功，task_id={task.id}")   # ⭐

    # 2) 提交到 Celery 队列执行（需要 Redis 与 Celery worker）
    # 在 Windows 下请使用 --pool=solo 启动 worker
    try:
        generate_tikz_task.apply_async(
            args=[
                description,
                image_path,
                model_name,
                getattr(user, "id", 0) or 0,
                task_id,
            ],
            task_id=str(task_id),
        )
        logger.info(f"任务已提交到 Celery 队列，task_id={task_id}")   # ⭐
    except Exception as e:
        logger.error(f"提交 Celery 任务失败 task_id={task_id}: {e}")   # ⭐
        raise HTTPException(status_code=500, detail="Failed to submit task to Celery")

    return {
        "task_id": str(task_id),
        "status": "queued",
        "message": "Task submitted, check /sketch/{task_id}/status"
    }


@router.post("/template", response_model=TikZGenerateResponse)
async def create_task_from_template(
    payload: TemplateTaskCreateRequest,
    user=Depends(get_current_user),
):
    """Create a task from a provided TikZ template (examples library).

    This makes Examples behave like a special version of "My Sketches": click an example -> get a task.
    """
    tikz_input = (payload.tikz_code or "").strip()
    if not tikz_input:
        raise HTTPException(status_code=400, detail="tikz_code 不能为空")

    # Normalize: avoid nesting a full LaTeX document inside our wrapper.
    tikz_code = _extract_document_body(tikz_input)

    # Create task first so we can compile into task-specific folder.
    async with AsyncSessionLocal() as session:
        task = GenerationTask(
            user_id=getattr(user, "id", 0) or 0,
            sketch_id=None,
            status="processing",
            progress=0,
            model_name="template",
            description=(payload.title or payload.description or "示例模板"),
            timeout=300,
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        task.started_at = datetime.now(timezone.utc)
        await session.commit()

        task_id = int(task.id)

    # Compile synchronously (in thread pool) to produce preview/pdf.
    compile_result = await to_thread(
        compile_tikz_to_pdf,
        tikz_code,
        str(settings.OUTPUT_DIR),
        f"task_{task_id}",
    )

    compile_error_type = compile_result.get("error_type")
    compile_error_message = compile_result.get("error_message")
    compile_error_line_hint = compile_result.get("error_line_hint")
    dependency_missing = bool(compile_result.get("dependency_missing"))

    preview_path = compile_result.get("preview_svg_path") or compile_result.get("preview_png_path")
    pdf_path = compile_result.get("pdf_path")
    tex_path = compile_result.get("tex_path")
    compile_log = compile_result.get("log") or ""

    async with AsyncSessionLocal() as session:
        stmt = select(GenerationTask).where(GenerationTask.id == task_id)
        res = await session.execute(stmt)
        task_row = res.scalars().first()
        if not task_row:
            raise HTTPException(status_code=404, detail="Task not found")

        result = GenerationResult(
            task_id=task_row.id,
            tikz_code=tikz_code,
            tikz_version="template",
            compile_status=("success" if compile_result.get("success") else "failed"),
            compile_log=compile_log,
            compile_error_type=compile_error_type,
            compile_error_message=compile_error_message,
            compile_error_line_hint=compile_error_line_hint,
            post_process_status=(
                "success" if preview_path else ("partial" if compile_result.get("success") else "pending")
            ),
            post_process_log=(preview_path or ""),
        )
        if pdf_path:
            result.pdf_path = pdf_path

        session.add(result)

        task_row.progress = 100
        task_row.status = "success" if (compile_result.get("success") or dependency_missing) else "failed"
        task_row.completed_at = datetime.now(timezone.utc)
        if task_row.status == "failed" and not dependency_missing:
            hint_line = compile_error_message or tikz_service._first_nonempty_line(compile_log) or "Compilation failed"
            task_row.failed_reason = hint_line

        await session.commit()

    preview_url = _safe_static_url(preview_path) or _safe_static_url(pdf_path)
    pdf_url = _safe_static_url(pdf_path)
    tex_url = _safe_static_url(tex_path)

    status = "success" if (compile_result.get("success") or dependency_missing) else "failed"
    compile_log_summary = tikz_service._summarize_log(compile_log)
    hint_line = tikz_service._first_nonempty_line(compile_log) or "See compile_log for details"
    if compile_result.get("success"):
        response_message = "Template task created & compiled"
    elif dependency_missing:
        response_message = "Template task created, but LaTeX compiler is missing. Please install TeX Live/MiKTeX to get previews."
    else:
        response_message = f"Template compile failed: {hint_line}"

    return TikZGenerateResponse(
        task_id=str(task_id),
        tikz_code=tikz_code,
        preview_url=preview_url,
        pdf_url=pdf_url,
        tex_url=tex_url,
        status=status,
        model_name="template",
        model_params=None,
        message=response_message,
        original_description=(payload.description or payload.title),
        original_image_url=None,
        compile_log=compile_log_summary,
        dependency_missing=dependency_missing,
        compile_error_type=compile_error_type,
        compile_error_message=compile_error_message,
        compile_error_line_hint=compile_error_line_hint,
        is_rework=False,
        rework_from_task_id=None,
        rework_reason_type=None,
        rework_reason_text=None,
        allow_major_changes=False,
        rework_attempt_index=None,
        rework_max_attempts=None,
    )

@router.post("/upload/drawing", response_model=DrawingUploadResponse)
async def upload_drawing(
    request: DrawingUploadRequest,
    user=Depends(get_current_user)
):
    """
    保存手绘草图（来自 Excalidraw）
    """
    logger.info(f"用户 {user.id} 上传手绘草图: {request.name}")
    
    try:
        import base64
        import io
        from PIL import Image
        from datetime import datetime
        
        # 解码 base64 图像
        if ',' in request.image_base64:
            # 去除 data:image/png;base64, 前缀
            image_data = request.image_base64.split(',')[1]
        else:
            image_data = request.image_base64
            
        image_bytes = base64.b64decode(image_data)
        image = Image.open(io.BytesIO(image_bytes))
        
        # 生成唯一文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"drawing_{user.id}_{timestamp}.png"
        file_path = Path(settings.UPLOAD_DIR) / filename
        
        # 确保目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 保存图像
        image.save(file_path, "PNG")
        file_size = file_path.stat().st_size
        
        # 生成访问URL (直接用文件名构造)
        file_url = f"/static/uploads/{filename}"
        
        # 创建 Sketch 记录
        async with AsyncSessionLocal() as session:
            sketch = Sketch(
                user_id=user.id,
                name=request.name or "手绘草图",
                file_path=str(file_path),  # 使用文件系统路径
                file_type="png",
                file_size=file_size,
                upload_method="draw",
                is_annotated=False,
                draw_tools={
                    "elements": request.elements,
                    "appState": request.app_state
                } if request.elements else None
            )
            
            session.add(sketch)
            await session.flush()  # 刷新以获取sketch.id
            
            # 如果有描述，创建 SketchDescription 记录
            if request.description:
                from app.models.sketch import SketchDescription
                sketch_desc = SketchDescription(
                    sketch_id=sketch.id,
                    content=request.description
                )
                session.add(sketch_desc)
            
            await session.commit()
            await session.refresh(sketch)
            sketch_id = sketch.id
        
        logger.info(f"手绘草图保存成功: sketch_id={sketch_id}, file={filename}")
        
        return DrawingUploadResponse(
            sketch_id=sketch_id,
            file_url=file_url,
            message="手绘草图保存成功"
        )
        
    except Exception as e:
        logger.error(f"保存手绘草图失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存手绘草图失败: {str(e)}")

@router.get("/{task_id}/status", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    status = await tikz_service.get_task_status(task_id)

    logger.info(f"查询任务状态 task_id={task_id}")    # ⭐

    # 精细化 progress
    if status == "queued":
        progress = 0.0
    elif status == "processing":
        progress = 0.5
    elif status == "success":
        progress = 1.0
    else:  # failed / not_found
        progress = 0.0

    return TaskStatusResponse(
        task_id=task_id,
        status=status,
        progress=progress
    )

@router.get("/{task_id}/result", response_model=TikZGenerateResponse)
async def get_task_result(task_id: str):
    """
    获取生成结果（假定任务已完成）
    """
    logger.info(f"用户获取任务结果 task_id={task_id}")   # ⭐

    result = await tikz_service.get_generation_result(task_id)
    if result is None:
        logger.warning(f"任务结果不存在 task_id={task_id}")    # ⭐
        raise HTTPException(status_code=404, detail="Task not found")
    
    logger.info(f"返回任务结果 task_id={task_id}")     # ⭐
    return result


@router.post("/{task_id}/rework", response_model=TikZGenerateResponse)
async def rework_task(
    task_id: int,
    payload: ReworkRequest,
    user=Depends(get_current_user),
):
    """基于已有任务发起返工，允许用户提供返工原因和说明。"""

    logger.info(f"用户 {getattr(user, 'id', None)} 请求返工 task_id={task_id}")
    result = await tikz_service.rework_from_task(
        task_id=task_id,
        reason_type=payload.reason_type,
        reason_text=payload.reason_text,
        allow_major_changes=payload.allow_major_changes,
        max_rework_attempts=payload.max_rework_attempts,
        model_name=payload.model_name,
        user=user,
    )
    return result


@router.post("/{task_id}/recompile", response_model=TikZGenerateResponse)
async def recompile_task(
    task_id: int,
    payload: RecompileRequest,
    user=Depends(get_current_user),
):
    """对已有任务的 TikZ 代码进行重新编译。

    用于前端：用户在页面编辑生成的 TikZ 代码后，点击“重新编译”。
    该接口同步编译（线程池），并回写 generation_results / generation_tasks。
    """

    tikz_input = (payload.tikz_code or "").strip()
    if not tikz_input:
        raise HTTPException(status_code=400, detail="tikz_code 不能为空")

    tikz_code = _extract_document_body(tikz_input)

    # 先校验权限并将任务标记为 processing（避免前端误判为旧结果）
    async with AsyncSessionLocal() as session:
        stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        res = await session.execute(stmt)
        task_row = res.scalars().first()
        if not task_row:
            raise HTTPException(status_code=404, detail="Task not found")

        if getattr(user, "id", None) not in (task_row.user_id, None) and getattr(user, "is_superuser", False) is False:
            raise HTTPException(status_code=403, detail="Not allowed to recompile this task")

        task_row.status = "processing"
        task_row.progress = 0
        task_row.started_at = datetime.now(timezone.utc)
        task_row.completed_at = None
        task_row.failed_reason = None
        await session.commit()

    # 清理旧编译产物（同一 task 反复覆盖文件名很容易触发浏览器/代理缓存）
    try:
        delete_task_files(int(task_id))
    except Exception as e:
        logger.warning(f"清理旧编译产物失败 task_id={task_id}: {e}")

    # 每次重新编译使用全新输出目录（task_<id>_<ts>），确保预览 URL 变化并避免旧文件被复用
    unique_prefix = f"task_{task_id}_{int(time.time() * 1000)}"
    compile_result = await to_thread(
        compile_tikz_to_pdf,
        tikz_code,
        str(settings.OUTPUT_DIR),
        unique_prefix,
    )

    compile_error_type = compile_result.get("error_type")
    compile_error_message = compile_result.get("error_message")
    compile_error_line_hint = compile_result.get("error_line_hint")
    dependency_missing = bool(compile_result.get("dependency_missing"))

    preview_path = compile_result.get("preview_svg_path") or compile_result.get("preview_png_path")
    pdf_path = compile_result.get("pdf_path")
    compile_log = compile_result.get("log") or ""

    async with AsyncSessionLocal() as session:
        task_stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        task_res = await session.execute(task_stmt)
        task_row = task_res.scalars().first()
        if not task_row:
            raise HTTPException(status_code=404, detail="Task not found")

        if getattr(user, "id", None) not in (task_row.user_id, None) and getattr(user, "is_superuser", False) is False:
            raise HTTPException(status_code=403, detail="Not allowed to recompile this task")

        result_stmt = select(GenerationResult).where(GenerationResult.task_id == task_row.id)
        result_res = await session.execute(result_stmt)
        result_row = result_res.scalars().first()

        if not result_row:
            # 保护性创建：正常情况下 generate 任务会有 result
            result_row = GenerationResult(
                task_id=task_row.id,
                tikz_code=tikz_code,
                tikz_version=(task_row.model_name or "edited"),
            )
            session.add(result_row)
        else:
            result_row.tikz_code = tikz_code

        result_row.compile_status = ("success" if compile_result.get("success") else "failed")
        result_row.compile_log = compile_log
        result_row.compile_error_type = compile_error_type
        result_row.compile_error_message = compile_error_message
        result_row.compile_error_line_hint = compile_error_line_hint

        result_row.post_process_status = (
            "success" if preview_path else ("partial" if compile_result.get("success") else "pending")
        )
        result_row.post_process_log = (preview_path or "")

        if pdf_path:
            result_row.pdf_path = pdf_path

        task_row.progress = 100
        task_row.status = "success" if (compile_result.get("success") or dependency_missing) else "failed"
        task_row.completed_at = datetime.now(timezone.utc)
        if task_row.status == "failed" and not dependency_missing:
            hint_line = compile_error_message or tikz_service._first_nonempty_line(compile_log) or "Compilation failed"
            task_row.failed_reason = hint_line

        await session.commit()

    # 复用现有结果封装，保持返回结构与 /{task_id}/result 一致
    updated = await tikz_service.get_generation_result(str(task_id))
    if updated is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return updated

OUTPUT_DIR = settings.OUTPUT_DIR

@router.get("/download/{filename}", response_class=FileResponse)
async def download_sketch(filename: str, user=Depends(get_current_user)):
    
    logger.info(f"用户 {user.id} 下载文件 {filename}")    # ⭐
    
    safe_name = Path(filename).name
    file_path = settings.OUTPUT_DIR / safe_name

    if not file_path.exists():
        logger.error(f"文件不存在：{file_path}")           # ⭐
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=str(file_path),
        filename=safe_name,
    )

@router.get("/preview/{filename}", response_class=FileResponse)
async def preview_sketch(filename: str, user=Depends(get_current_user)):
    """预览草图文件，在浏览器中直接展示，而不是下载"""

    logger.info(f"用户 {user.id} 预览文件 {filename}")   # ⭐

    safe_name = Path(filename).name
    file_path = settings.OUTPUT_DIR / safe_name

    if not file_path.exists():
        logger.error(f"文件不存在：{file_path}")         # ⭐
        raise HTTPException(status_code=404, detail="File not found")

    # 自动识别 media type
    mime_type, _ = mimetypes.guess_type(str(file_path))
    if mime_type is None:
        mime_type = "application/octet-stream"

    # 不写 filename=，这样浏览器会自动预览
    return FileResponse(
        path=str(file_path),
        media_type=mime_type
    )


@router.delete("/{task_id}/cleanup")
async def cleanup_task(task_id: int, user=Depends(get_current_user)):
    """删除指定任务ID的所有编译文件（.tex, .pdf, .png, .log, .aux 等）"""
    logger.info(f"用户 {user.id} 请求清理任务 {task_id} 的文件")
    
    result = delete_task_files(task_id)
    
    logger.info(f"任务 {task_id} 清理完成：删除 {result['deleted_count']} 个文件，失败 {result['failed_count']} 个")
    
    return result


@router.delete("/item/{sketch_id}")
async def delete_sketch(sketch_id: int, user=Depends(get_current_user)):
    """删除指定草图（不包括关联的生成任务）"""
    logger.info(f"用户 {user.id} 请求删除草图 {sketch_id}")
    
    async with AsyncSessionLocal() as session:
        from app.models.sketch import Sketch
        
        # 验证草图是否属于当前用户
        stmt = select(Sketch).where(Sketch.id == int(sketch_id))
        res = await session.execute(stmt)
        sketch = res.scalars().first()
        
        if not sketch:
            raise HTTPException(status_code=404, detail="Sketch not found")
        
        if sketch.user_id != user.id:
            raise HTTPException(status_code=403, detail="Unauthorized: You can only delete your own sketches")
        
        # 删除草图文件
        files_deleted = 0
        if sketch.file_path:
            try:
                file_path = Path(settings.UPLOAD_DIR) / Path(sketch.file_path).name
                if file_path.exists():
                    file_path.unlink()
                    files_deleted += 1
                    logger.info(f"已删除草图文件: {file_path}")
            except Exception as e:
                logger.warning(f"删除草图文件失败: {e}")
        
        # 从数据库删除草图
        await session.delete(sketch)
        await session.commit()
        
        logger.info(f"草图 {sketch_id} 已删除")
        
        return {
            "success": True,
            "message": f"Sketch {sketch_id} deleted",
            "files_deleted": files_deleted
        }


@router.delete("/group/{sketch_id}")
async def delete_sketch_group(sketch_id: int, user=Depends(get_current_user)):
    """删除指定草图及其关联的所有生成任务（包含编译产物）。

    用于前端“删除分组”：保证删除彻底且避免前端多次请求导致的部分成功/误报失败。
    """
    logger.info(f"用户 {user.id} 请求删除草图分组 {sketch_id}")

    async with AsyncSessionLocal() as session:
        from app.models.sketch import Sketch

        # 1) 验证草图归属
        stmt = select(Sketch).where(Sketch.id == int(sketch_id))
        res = await session.execute(stmt)
        sketch = res.scalars().first()
        if not sketch:
            raise HTTPException(status_code=404, detail="Sketch not found")
        if sketch.user_id != user.id:
            raise HTTPException(status_code=403, detail="Unauthorized: You can only delete your own sketches")

        # 2) 删除该草图下的所有任务（先删任务，避免 sketch 删除触发级联后前端/后端再删任务出现 404）
        tasks_stmt = select(GenerationTask).where(
            (GenerationTask.user_id == user.id) & (GenerationTask.sketch_id == int(sketch_id))
        )
        tasks_res = await session.execute(tasks_stmt)
        tasks = tasks_res.scalars().all()

        tasks_deleted = 0
        files_deleted_total = 0
        for t in tasks:
            try:
                file_result = delete_task_files(t.id)
                if isinstance(file_result, dict):
                    files_deleted_total += int(file_result.get("deleted_count", 0) or 0)
            except Exception as e:
                logger.warning(f"删除任务文件失败 task_id={t.id}: {e}")

            try:
                await session.delete(t)
                tasks_deleted += 1
            except Exception as e:
                logger.error(f"删除任务记录失败 task_id={t.id}: {e}")
                raise HTTPException(status_code=500, detail=f"Failed to delete task {t.id}")

        # 3) 删除草图文件
        sketch_files_deleted = 0
        if sketch.file_path:
            try:
                file_path = Path(settings.UPLOAD_DIR) / Path(sketch.file_path).name
                if file_path.exists():
                    file_path.unlink()
                    sketch_files_deleted += 1
                    logger.info(f"已删除草图文件: {file_path}")
            except Exception as e:
                logger.warning(f"删除草图文件失败: {e}")

        # 4) 删除草图记录
        await session.delete(sketch)
        await session.commit()

        return {
            "success": True,
            "message": f"Sketch group {sketch_id} deleted",
            "tasks_deleted": tasks_deleted,
            "task_files_deleted": files_deleted_total,
            "sketch_files_deleted": sketch_files_deleted,
        }


@router.get("/storage/usage")
async def get_storage_info(user=Depends(get_current_user)):
    """获取输出目录的存储使用情况"""
    usage = get_storage_usage()
    return {
        "message": "Storage usage info",
        **usage
    }


@router.get("/list", response_model=List[TaskListItem])
async def get_user_tasks(
    model_name: Optional[str] = None,
    is_rework: Optional[bool] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    user=Depends(get_current_user),
):
    """获取当前用户的生成任务列表，支持按模型、返工标记、状态与时间范围过滤"""
    logger.info(f"用户 {user.id} 查询任务列表（过滤：model={model_name}, rework={is_rework}, status={status}）")
    
    async with AsyncSessionLocal() as session:
        stmt = select(GenerationTask).where(GenerationTask.user_id == user.id)
        # 过滤条件
        if model_name:
            stmt = stmt.where(GenerationTask.model_name == model_name)
        if is_rework is not None:
            stmt = stmt.where(GenerationTask.is_rework == bool(is_rework))
        if status:
            stmt = stmt.where(GenerationTask.status == status)
        # 时间范围过滤（字符串解析为日期）
        try:
            if date_from:
                df = datetime.fromisoformat(date_from)
                stmt = stmt.where(GenerationTask.created_at >= df)
            if date_to:
                dt = datetime.fromisoformat(date_to)
                stmt = stmt.where(GenerationTask.created_at <= dt)
        except Exception:
            pass
        stmt = stmt.order_by(desc(GenerationTask.created_at))
        
        res = await session.execute(stmt)
        tasks = res.scalars().all()
        
        task_ids = [t.id for t in tasks]
        sketch_ids = [t.sketch_id for t in tasks if t.sketch_id]

        preview_map = {}
        if task_ids:
            result_stmt = select(
                GenerationResult.task_id,
                GenerationResult.post_process_log,
                GenerationResult.pdf_path
            ).where(GenerationResult.task_id.in_(task_ids))
            result_res = await session.execute(result_stmt)
            for task_id, post_process_log, pdf_path in result_res.all():
                preview_path = post_process_log or pdf_path
                preview_map[task_id] = _safe_static_url(preview_path)

        sketch_map = {}
        sketch_name_map = {}
        if sketch_ids:
            sketch_stmt = select(Sketch.id, Sketch.file_path, Sketch.name).where(Sketch.id.in_(sketch_ids))
            sketch_res = await session.execute(sketch_stmt)
            for sid, file_path, name in sketch_res.all():
                sketch_map[sid] = _safe_static_url(file_path)
                sketch_name_map[sid] = name

        logger.info(f"用户 {user.id} 有 {len(tasks)} 个任务")

        enriched = []
        for t in tasks:
            enriched.append(
                TaskListItem(
                    id=t.id,
                    status=t.status,
                    model_name=t.model_name,
                    created_at=t.created_at,
                    completed_at=t.completed_at,
                    preview_url=preview_map.get(t.id),
                    original_image_url=sketch_map.get(t.sketch_id),
                    description=t.description,
                    sketch_name=sketch_name_map.get(t.sketch_id),
                    sketch_id=t.sketch_id,  # 关联的草图ID
                    # 任务链追踪字段
                    is_rework=bool(t.is_rework),
                    rework_from_task_id=t.rework_from_task_id,
                    rework_attempt_index=t.rework_attempt_index,
                    rework_reason_type=t.rework_reason_type,
                )
            )

        return enriched


@router.get("/{task_id}/chain", response_model=List[TaskListItem])
async def get_task_chain(task_id: int, user=Depends(get_current_user)):
    """获取任务链：包含原始任务及其所有重新生成版本，按时间排序"""
    async with AsyncSessionLocal() as session:
        # 1. 找到任务并验证权限
        stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        res = await session.execute(stmt)
        task = res.scalars().first()

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        if task.user_id != user.id:
            raise HTTPException(status_code=403, detail="Unauthorized")

        # 2. 找到根任务（沿着 rework_from_task_id 向上追溯）
        root_task = task
        visited = {task.id}
        while root_task.rework_from_task_id:
            parent_stmt = select(GenerationTask).where(GenerationTask.id == root_task.rework_from_task_id)
            parent_res = await session.execute(parent_stmt)
            parent = parent_res.scalars().first()
            if not parent or parent.id in visited:
                break
            visited.add(parent.id)
            root_task = parent

        # 3. 找到所有子任务（沿着 rework_from_task_id 向下查找）
        chain_tasks = [root_task]
        queue = [root_task.id]
        processed = {root_task.id}

        while queue:
            current_id = queue.pop(0)
            children_stmt = select(GenerationTask).where(
                GenerationTask.rework_from_task_id == current_id,
                GenerationTask.user_id == user.id
            )
            children_res = await session.execute(children_stmt)
            children = children_res.scalars().all()
            for child in children:
                if child.id not in processed:
                    processed.add(child.id)
                    chain_tasks.append(child)
                    queue.append(child.id)

        # 4. 按创建时间排序
        chain_tasks.sort(key=lambda t: t.created_at)

        # 5. 获取预览图和草图信息
        task_ids = [t.id for t in chain_tasks]
        sketch_ids = [t.sketch_id for t in chain_tasks if t.sketch_id]

        preview_map = {}
        if task_ids:
            result_stmt = select(
                GenerationResult.task_id,
                GenerationResult.post_process_log,
                GenerationResult.pdf_path
            ).where(GenerationResult.task_id.in_(task_ids))
            result_res = await session.execute(result_stmt)
            for tid, post_process_log, pdf_path in result_res.all():
                preview_path = post_process_log or pdf_path
                preview_map[tid] = _safe_static_url(preview_path)

        sketch_map = {}
        sketch_name_map = {}
        if sketch_ids:
            sketch_stmt = select(Sketch.id, Sketch.file_path, Sketch.name).where(Sketch.id.in_(sketch_ids))
            sketch_res = await session.execute(sketch_stmt)
            for sid, file_path, name in sketch_res.all():
                sketch_map[sid] = _safe_static_url(file_path)
                sketch_name_map[sid] = name

        # 6. 构建响应
        enriched = []
        for t in chain_tasks:
            enriched.append(
                TaskListItem(
                    id=t.id,
                    status=t.status,
                    model_name=t.model_name,
                    created_at=t.created_at,
                    completed_at=t.completed_at,
                    preview_url=preview_map.get(t.id),
                    original_image_url=sketch_map.get(t.sketch_id),
                    description=t.description,
                    sketch_name=sketch_name_map.get(t.sketch_id),
                    sketch_id=t.sketch_id,  # 关联的草图ID
                    is_rework=bool(t.is_rework),
                    rework_from_task_id=t.rework_from_task_id,
                    rework_attempt_index=t.rework_attempt_index,
                    rework_reason_type=t.rework_reason_type,
                )
            )

        return enriched


@router.get("/{task_id}/meta", response_model=TaskListItem)
async def get_task_meta(task_id: int, user=Depends(get_current_user)):
    """获取单个任务的元信息（用于前端预填，比如继续绘制）。"""
    async with AsyncSessionLocal() as session:
        stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        res = await session.execute(stmt)
        task = res.scalars().first()

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        if task.user_id != user.id:
            raise HTTPException(status_code=403, detail="Unauthorized: You can only access your own tasks")

        preview_url = None
        result_stmt = select(
            GenerationResult.post_process_log,
            GenerationResult.pdf_path,
        ).where(GenerationResult.task_id == task.id)
        result_res = await session.execute(result_stmt)
        row = result_res.first()
        if row:
            post_process_log, pdf_path = row
            preview_url = _safe_static_url(post_process_log or pdf_path)

        original_image_url = None
        sketch_name = None
        if task.sketch_id:
            sketch_stmt = select(Sketch.file_path, Sketch.name).where(Sketch.id == task.sketch_id)
            sketch_res = await session.execute(sketch_stmt)
            srow = sketch_res.first()
            if srow:
                file_path, name = srow
                original_image_url = _safe_static_url(file_path)
                sketch_name = name

        return TaskListItem(
            id=task.id,
            status=task.status,
            model_name=task.model_name,
            created_at=task.created_at,
            completed_at=task.completed_at,
            preview_url=preview_url,
            original_image_url=original_image_url,
            description=task.description,
            sketch_name=sketch_name,
            sketch_id=task.sketch_id,  # 关联的草图ID
        )


@router.delete("/{task_id}")
async def delete_task(task_id: int, user=Depends(get_current_user)):
    """删除指定任务（同时删除数据库记录和编译文件）"""
    logger.info(f"用户 {user.id} 请求删除任务 {task_id}")
    
    async with AsyncSessionLocal() as session:
        # 验证任务是否属于当前用户
        stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        res = await session.execute(stmt)
        task = res.scalars().first()
        
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        if task.user_id != user.id:
            raise HTTPException(status_code=403, detail="Unauthorized: You can only delete your own tasks")
        
        # 删除编译文件
        file_result = delete_task_files(task_id)
        
        # 从数据库删除任务及其关联的结果
        await session.delete(task)
        await session.commit()
        
        logger.info(f"任务 {task_id} 已删除，清理了 {file_result['deleted_count']} 个文件")
        
        return {
            "success": True,
            "message": f"Task {task_id} deleted successfully",
            "files_deleted": file_result['deleted_count']
        }


@router.put("/{task_id}/rename")
async def rename_task(task_id: int, payload: RenameRequest, user=Depends(get_current_user)):
    """重命名草图：更新关联 sketch 的 name 字段。"""
    logger.info(f"用户 {user.id} 请求重命名任务 {task_id} 为 {payload.name}")

    if not payload.name or not payload.name.strip():
        raise HTTPException(status_code=400, detail="名称不能为空")

    async with AsyncSessionLocal() as session:
        stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        res = await session.execute(stmt)
        task = res.scalars().first()

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        if task.user_id != user.id:
            raise HTTPException(status_code=403, detail="Unauthorized: You can only rename your own tasks")

        if not task.sketch_id:
            raise HTTPException(status_code=400, detail="Task has no associated sketch to rename")

        sketch_stmt = select(Sketch).where(Sketch.id == task.sketch_id)
        sketch_res = await session.execute(sketch_stmt)
        sketch = sketch_res.scalars().first()

        if not sketch:
            raise HTTPException(status_code=404, detail="Sketch not found")

        try:
            sketch.name = payload.name.strip()
            await session.commit()
            await session.refresh(sketch)
        except SQLAlchemyError as e:
            await session.rollback()
            logger.error(f"重命名失败 task_id={task_id}: {e}")
            raise HTTPException(status_code=500, detail="Rename failed")

    return {"success": True, "name": sketch.name}