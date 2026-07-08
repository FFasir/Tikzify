# app/utils/file_utils.py
import os, uuid
from datetime import datetime

def generate_filename(prefix: str, ext: str = "png") -> str:
    """生成唯一文件名"""
    uid = uuid.uuid4().hex[:8]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}_{uid}.{ext}"

def ensure_dir(path: str):
    """保证目录存在"""
    os.makedirs(path, exist_ok=True)
