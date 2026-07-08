"""测试配置文件 - 提供测试fixtures和配置"""

import asyncio
import os
import sys
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


# 测试数据库URL
# 注意：不要用 SQLite 内存库（:memory:），因为 app/services 里会通过 AsyncSessionLocal
# 创建新的连接/会话，导致看不到 fixture 写入的数据。
_ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_TEST_DB_FILE = os.path.join(_ROOT_DIR, "tikzify_test.db").replace("\\", "/")
TEST_DATABASE_URL = f"sqlite+aiosqlite:///{_TEST_DB_FILE}"

# 必须在导入 settings/app 之前设置，否则应用 lifespan 会按默认配置尝试连接外部 DB。
os.environ.setdefault("DATABASE_URL", TEST_DATABASE_URL)

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import get_db
from app.main import app
from app.models.base import Base
from app.models.user import User
from app.core.security import hash_password


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def async_engine():
    """创建异步数据库引擎"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()

    # best-effort cleanup
    try:
        if os.path.exists(_TEST_DB_FILE):
            os.remove(_TEST_DB_FILE)
    except Exception:
        pass


@pytest_asyncio.fixture(scope="function")
async def async_session(async_engine) -> AsyncGenerator[AsyncSession, None]:
    """创建异步数据库会话"""
    async_session_maker = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with async_session_maker() as session:
        yield session


@pytest.fixture(scope="function")
def client(async_session) -> Generator:
    """创建测试客户端"""
    async def override_get_db():
        yield async_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(async_session: AsyncSession) -> User:
    """创建测试用户"""
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=hash_password("testpassword123"),
        role="user",
    )
    async_session.add(user)
    await async_session.commit()
    await async_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_admin(async_session: AsyncSession) -> User:
    """创建测试管理员"""
    admin = User(
        username="admin",
        email="admin@example.com",
        password_hash=hash_password("adminpassword123"),
        role="admin",
    )
    async_session.add(admin)
    await async_session.commit()
    await async_session.refresh(admin)
    return admin


@pytest.fixture
def auth_headers(client, test_user) -> dict:
    """获取认证头"""
    response = client.post(
        "/api/v1/user/login",
        json={
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client, test_admin) -> dict:
    """获取管理员认证头"""
    response = client.post(
        "/api/v1/user/login",
        json={
            "username": "admin",
            "password": "adminpassword123"
        }
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_image_file():
    """创建示例图片文件"""
    from io import BytesIO
    from PIL import Image
    
    # 创建一个简单的测试图片
    img = Image.new('RGB', (100, 100), color='white')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    return ("test_image.png", img_bytes, "image/png")


@pytest.fixture
def sample_tikz_code():
    """示例TikZ代码"""
    return r"""
\begin{tikzpicture}
\draw (0,0) -- (1,1);
\draw (0,1) -- (1,0);
\end{tikzpicture}
"""
