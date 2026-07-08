"""
初始化数据库脚本
创建所有表结构
"""
import asyncio
import sys
from pathlib import Path
from typing import List, Dict

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models.base import Base
from sqlalchemy import select

from app.core.config import settings
from app.database import engine, AsyncSessionLocal
from app.models.model_config import ModelConfig
from app.services.admin_seed import ensure_admin_user


async def init_database():
    """初始化数据库，创建所有表"""
    print("=" * 80)
    print("TikZify 数据库初始化工具")
    print("=" * 80)
    print()
    
    try:
        # 创建所有表
        async with engine.begin() as conn:
            print("正在创建数据库表...")
            await conn.run_sync(Base.metadata.create_all)

        # 写入默认模型配置（默认停用；管理员可在后台启用/修改）
        # 注意：在线模型所需的 API Key 只能由用户在“API Key”页面按账号配置，
        # 这里不写入任何全局/占位 API Key。
        default_models: List[Dict] = [
            {
                "model_name": "gpt-5.2",
                "api_url": "https://api.openai.com/v1",
                "status": "disabled",
                "priority": 10,
            },
            {
                "model_name": "gpt-5.1",
                "api_url": "https://api.openai.com/v1",
                "status": "disabled",
                "priority": 9,
            },
            {
                "model_name": "gpt-4o",
                "api_url": "https://api.openai.com/v1",
                "status": "disabled",
                "priority": 8,
            },
            {
                "model_name": "gpt-4o-mini",
                "api_url": "https://api.openai.com/v1",
                "status": "disabled",
                "priority": 7,
            },
            {
                "model_name": "gpt-4-vision-preview",
                "api_url": "https://api.openai.com/v1",
                "status": "disabled",
                "priority": 6,
            },
            {
                "model_name": "gpt-4-turbo",
                "api_url": "https://api.openai.com/v1",
                "status": "disabled",
                "priority": 5,
            },
            {
                "model_name": "llava-1.5-7b",
                "api_url": "http://localhost:8001",
                "status": "disabled",
                "priority": 4,
            },
            {
                "model_name": "waleko/TikZ-llava-1.5-7b",
                "api_url": "http://localhost:8001",
                "status": "disabled",
                "priority": 3,
            },
        ]

        inserted = 0
        async with AsyncSessionLocal() as session:
            for item in default_models:
                stmt = select(ModelConfig.id).where(ModelConfig.model_name == item["model_name"]).limit(1)
                res = await session.execute(stmt)
                if res.first():
                    continue
                session.add(ModelConfig(**item))
                inserted += 1
            if inserted:
                await session.commit()
        
        print("✅ 数据库表创建成功！")
        if inserted:
            print(f"✅ 已写入默认模型配置 {inserted} 条（默认停用，可在后台启用）")
        else:
            print("ℹ️ 默认模型配置已存在，跳过写入")
        print()
        print("已创建的表：")
        print("-" * 80)
        for table_name in Base.metadata.tables.keys():
            print(f"  ✓ {table_name}")
        print("-" * 80)
        print()
        # Ensure an initial admin exists for fresh databases.
        # This script is an explicit operator action, so we allow a safe default password
        # (can be overridden via INIT_ADMIN_* env vars).
        init_admin_username = (getattr(settings, "INIT_ADMIN_USERNAME", None) or "admin")
        init_admin_email = (getattr(settings, "INIT_ADMIN_EMAIL", None) or "admin@tikzify.com")
        init_admin_password = (getattr(settings, "INIT_ADMIN_PASSWORD", None) or "Admin@123")
        changed, action = await ensure_admin_user(
            AsyncSessionLocal,
            username=str(init_admin_username),
            email=str(init_admin_email),
            password=str(init_admin_password),
        )
        if changed:
            print(f"✅ 已处理管理员用户: {action}")
            print(f"   用户名: {init_admin_username}")
            print(f"   邮箱: {init_admin_email}")
            print(f"   密码: {init_admin_password}")
        else:
            print(f"ℹ️ 管理员用户无需变更: {action}")

        print()
        print("提示：如需部署时自动创建管理员，请在环境变量设置：")
        print("  INIT_ADMIN_ENABLED=true")
        print("  INIT_ADMIN_USERNAME=admin")
        print("  INIT_ADMIN_EMAIL=admin@tikzify.com")
        print("  INIT_ADMIN_PASSWORD=<强密码>")
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(init_database())

