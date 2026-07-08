"""
数据库迁移脚本：为 generation_tasks 表添加参数追溯字段

新增字段：
- model_config_id: 可选外键，关联到 model_configs.id
- parameters_json: 文本字段，存储生成时的参数快照（JSON格式）

同时创建 model_name 索引以优化查询性能。

运行方式：
    python scripts/migrate_add_task_params.py
"""
import sys
import asyncio
from pathlib import Path

# 确保可以导入 app 模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import engine
from sqlalchemy import text


async def run_migration():
    """执行迁移：添加新列与索引"""
    async with engine.begin() as conn:
        print("开始迁移：为 generation_tasks 添加 model_config_id 和 parameters_json 字段...")
        
        # 1. 检查列是否已存在（SQLite 不支持 IF NOT EXISTS，需要手动检查）
        result = await conn.execute(text("PRAGMA table_info(generation_tasks)"))
        columns = [row[1] for row in result.fetchall()]
        
        # 2. 添加 model_config_id 列（如果不存在）
        if 'model_config_id' not in columns:
            print("  - 添加 model_config_id 列...")
            await conn.execute(text(
                "ALTER TABLE generation_tasks ADD COLUMN model_config_id INTEGER"
            ))
            print("    ✓ model_config_id 列添加成功")
        else:
            print("  - model_config_id 列已存在，跳过")
        
        # 3. 添加 parameters_json 列（如果不存在）
        if 'parameters_json' not in columns:
            print("  - 添加 parameters_json 列...")
            await conn.execute(text(
                "ALTER TABLE generation_tasks ADD COLUMN parameters_json TEXT"
            ))
            print("    ✓ parameters_json 列添加成功")
        else:
            print("  - parameters_json 列已存在，跳过")
        
        # 4. 创建 model_name 索引（如果不存在）
        # 检查索引是否存在
        index_result = await conn.execute(text(
            "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='generation_tasks'"
        ))
        existing_indexes = [row[0] for row in index_result.fetchall()]
        
        if 'idx_generation_tasks_model_name' not in existing_indexes:
            print("  - 创建 idx_generation_tasks_model_name 索引...")
            await conn.execute(text(
                "CREATE INDEX idx_generation_tasks_model_name ON generation_tasks (model_name)"
            ))
            print("    ✓ 索引创建成功")
        else:
            print("  - idx_generation_tasks_model_name 索引已存在，跳过")
        
        print("\n迁移完成！")
        print("提示：重启 uvicorn 服务以应用更改。")


if __name__ == "__main__":
    asyncio.run(run_migration())
