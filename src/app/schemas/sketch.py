# app/schemas/sketch.py
from pydantic import BaseModel, Field
from typing import Optional, Any

# class SketchUploadRequest(BaseModel):
#     """上传草图时的请求体"""
#     description: str
#     image_base64: Optional[str] = None  # 草图图像（base64编码）

class SketchFileUploadResponse(BaseModel):
    message: str = Field(..., description="上传结果提示")
    file_path: str = Field(..., description="服务器保存路径")
    file_url: str = Field(..., description="可用于访问的静态URL")

class DrawingUploadRequest(BaseModel):
    """手绘草图上传请求"""
    image_base64: str = Field(..., description="Base64编码的PNG图像")
    elements: Optional[Any] = Field(None, description="Excalidraw元素数据")
    app_state: Optional[Any] = Field(None, description="Excalidraw应用状态")
    name: Optional[str] = Field("手绘草图", description="草图名称")
    description: Optional[str] = Field(None, description="草图描述")

class DrawingUploadResponse(BaseModel):
    """手绘草图上传响应"""
    sketch_id: int = Field(..., description="保存的草图ID")
    file_url: str = Field(..., description="图像访问URL")
    message: str = Field(..., description="提示信息")

class TikZGenerateResponse(BaseModel):
    """生成 TikZ 后的响应体"""
    task_id: str
    status: str  # queued / processing / success / failed
    tikz_code: Optional[str] = None
    preview_url: Optional[str] = None
    pdf_url: Optional[str] = None
    tex_url: Optional[str] = None
    model_name: Optional[str] = None
    model_params: Optional[dict] = Field(None, description="Snapshot of model and inference parameters used for this task")
    message: Optional[str] = None
    original_description: Optional[str] = Field(None, description="User provided description for the task")
    original_image_url: Optional[str] = Field(None, description="Static URL to the original uploaded sketch image")
    compile_log: Optional[str] = Field(None, description="Latest compile diagnostics (truncated)")
    dependency_missing: Optional[bool] = Field(None, description="Whether system LaTeX dependencies are missing")
    compile_error_type: Optional[str] = Field(None, description="Structured compile error category")
    compile_error_message: Optional[str] = Field(None, description="Short compile error message")
    compile_error_line_hint: Optional[str] = Field(None, description="Line hint extracted from LaTeX log")
    is_rework: Optional[bool] = Field(None, description="Whether this result comes from a rework task")
    rework_from_task_id: Optional[int] = Field(None, description="Origin task id if this is a rework")
    rework_reason_type: Optional[str] = Field(None, description="User-provided rework reason type")
    rework_reason_text: Optional[str] = Field(None, description="User-provided rework reason text")
    allow_major_changes: Optional[bool] = Field(None, description="Whether rework allows major structural changes")
    rework_attempt_index: Optional[int] = Field(None, description="Sequential index of this rework under the parent task")
    rework_max_attempts: Optional[int] = Field(None, description="User-defined cap on how many reworks are allowed for this parent task")

class HistoryItem(BaseModel):
    """用户历史记录条目"""
    id: int
    created_at: str
    description: str
    tikz_code: str
    preview_url: Optional[str] = None

class TaskStatusResponse(BaseModel):
    """任务状态查询响应体"""
    task_id: str = Field(..., description="任务ID")
    status: str = Field(..., description="任务当前状态：pending/running/completed/failed")
    progress: Optional[float] = Field(None, description="任务进度百分比（可选）")
    error_message: Optional[str] = Field(None, description="错误信息（仅失败时）")