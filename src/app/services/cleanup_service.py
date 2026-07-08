"""
清理服务：用于清理特定任务生成的编译文件
"""
import logging
from pathlib import Path
from app.core.config import settings
from typing import List, Dict

logger = logging.getLogger(__name__)

OUTPUT_ROOT = Path(settings.OUTPUT_DIR).resolve()


def get_task_files(task_id: int) -> List[Path]:
    """获取特定任务相关的所有文件（包括 .tex, .pdf, .png, .log, .aux, 子目录等）"""
    files = []
    prefix = f"task_{task_id}"
    
    # 查找所有以 task_<id> 开头的文件和目录
    for item in OUTPUT_ROOT.iterdir():
        item_name = item.name
        # 匹配 task_30, task_30.tex, task_30.pdf 等
        if item_name.startswith(prefix):
            files.append(item)
    
    return files


def delete_task_files(task_id: int) -> Dict[str, any]:
    """删除特定任务的所有文件和目录，返回删除统计"""
    files_to_delete = get_task_files(task_id)
    
    deleted = []
    failed = []
    
    for item in files_to_delete:
        try:
            if item.is_dir():
                # 删除目录及其内容
                import shutil
                shutil.rmtree(item)
                deleted.append(str(item))
                logger.info(f"Deleted directory: {item}")
            else:
                # 删除文件
                item.unlink()
                deleted.append(str(item))
                logger.info(f"Deleted file: {item}")
        except Exception as e:
            failed.append({
                "path": str(item),
                "error": str(e)
            })
            logger.error(f"Failed to delete {item}: {e}")
    
    return {
        "task_id": task_id,
        "deleted_count": len(deleted),
        "deleted_files": deleted,
        "failed_count": len(failed),
        "failed_files": failed,
        "success": len(failed) == 0
    }


def cleanup_old_tasks(days: int = 30) -> Dict[str, any]:
    """清理指定天数前的任务文件（可选功能，暂不实现）"""
    pass


def get_storage_usage() -> Dict[str, any]:
    """获取输出目录的存储使用情况"""
    if not OUTPUT_ROOT.exists():
        return {"total_size_mb": 0, "file_count": 0}
    
    total_size = 0
    file_count = 0
    
    for item in OUTPUT_ROOT.rglob("*"):
        if item.is_file():
            total_size += item.stat().st_size
            file_count += 1
    
    return {
        "total_size_mb": round(total_size / (1024 * 1024), 2),
        "file_count": file_count
    }
