# app/services/file_service.py
import uuid
from fastapi import UploadFile
from pathlib import Path
from datetime import datetime
import re

from app.core.config import settings


UPLOAD_DIR = Path(settings.UPLOAD_DIR)
STATIC_URL_PREFIX = "/static"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _sanitize_filename_part(text: str, max_len: int = 16) -> str:
    text = (text or '').strip()
    if not text:
        return ''
    # 仅保留英文/数字/下划线/短横线，避免路径/特殊字符问题
    text = re.sub(r"[^a-zA-Z0-9_-]+", "_", text)
    text = re.sub(r"_+", "_", text).strip('_')
    return text[:max_len]


async def save_upload_file(
    upload_file: UploadFile,
    user_id: int | None = None,
    username: str | None = None,
) -> tuple[str, str]:
    """保存上传文件，返回(物理路径, 可访问URL)。"""
    raw_ext = (upload_file.filename or "").split(".")[-1]
    file_ext = (raw_ext or "png").lower()
    if not re.fullmatch(r"[a-z0-9]{1,10}", file_ext):
        file_ext = "png"

    prefix = _sanitize_filename_part(username or "")
    if not prefix:
        prefix = f"u{user_id or 0}"

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    short_uid = uuid.uuid4().hex[:6]
    file_name = f"{prefix}_{timestamp}_{short_uid}.{file_ext}"
    file_path = UPLOAD_DIR / file_name

    content = await upload_file.read()
    file_path.write_bytes(content)

    url = f"{STATIC_URL_PREFIX}/uploads/{file_name}"
    return str(file_path), url