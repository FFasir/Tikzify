"""创建/提升管理员用户（脚本）。

注意：该脚本不会自动在生产环境运行；如需部署时自动创建管理员，
请使用环境变量 INIT_ADMIN_*（见 app/core/config.py）。
"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import AsyncSessionLocal
from app.services.admin_seed import ensure_admin_user


async def create_admin_user():
    """创建管理员用户（如已存在则确保 role=admin）。"""
    changed, action = await ensure_admin_user(
        AsyncSessionLocal,
        username="admin",
        email="2331425897@qq.com",
        password="Admin@123",
    )
    if changed:
        print(f"✅ 管理员已处理: {action}")
    else:
        print(f"ℹ️ 管理员无需变更: {action}")


async def list_users():
    """列出所有用户"""
    from sqlalchemy import select
    from app.models.user import User

    async with AsyncSessionLocal() as session:
        stmt = select(User).order_by(User.id)
        result = await session.execute(stmt)
        users = result.scalars().all()

        print("\n当前系统用户列表:")
        print("-" * 80)
        print(f"{'ID':<5} {'用户名':<20} {'邮箱':<30} {'角色':<10}")
        print("-" * 80)

        for user in users:
            print(f"{user.id:<5} {user.username:<20} {user.email:<30} {user.role:<10}")

        print("-" * 80)
        print(f"共 {len(users)} 个用户")


async def main():
    """主函数"""
    print("=" * 80)
    print("TikZify 管理员用户创建工具")
    print("=" * 80)
    
    await create_admin_user()
    await list_users()
    
    print("\n提示: 使用以下凭据登录管理后台:")
    print("  用户名: admin")
    print("  密码: Admin@123")
    print("  访问地址: http://localhost:3000/admin")


if __name__ == "__main__":
    asyncio.run(main())

