-- 数据库迁移：为 generation_tasks 添加参数追溯字段
-- 
-- 使用方式：
--   1. 找到数据库文件（通常在 src/ 目录下的 app.db 或 tikzify.db）
--   2. 用 sqlite3 命令行或 DB Browser for SQLite 打开
--   3. 执行本脚本
--
-- 或者在命令行：
--   sqlite3 app.db < migrate_add_task_params.sql

-- 添加 model_config_id 列（可选外键，关联 model_configs.id）
ALTER TABLE generation_tasks ADD COLUMN model_config_id INTEGER;

-- 添加 parameters_json 列（存储参数快照 JSON）
ALTER TABLE generation_tasks ADD COLUMN parameters_json TEXT;

-- 创建 model_name 索引以优化按模型查询
CREATE INDEX IF NOT EXISTS idx_generation_tasks_model_name ON generation_tasks (model_name);

-- 完成提示
SELECT '迁移完成！已添加 model_config_id, parameters_json 列及 model_name 索引。' AS status;
