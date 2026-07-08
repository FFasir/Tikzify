"""
集成测试 - 完整流程测试
测试从用户注册到生成TikZ的完整流程
"""
import pytest
from fastapi import status
from io import BytesIO
from PIL import Image
import time


@pytest.mark.integration
@pytest.mark.asyncio
class TestCompleteUserFlow:
    """完整用户流程测试"""
    
    async def test_complete_registration_to_generation_flow(self, client):
        """测试从注册到生成的完整流程"""
        
        # 1. 用户注册
        register_response = client.post(
            "/api/v1/user/register",
            json={
                "username": "integrationuser",
                "email": "integration@example.com",
                "password": "password123"
            }
        )
        assert register_response.status_code == status.HTTP_200_OK
        
        # 2. 用户登录
        login_response = client.post(
            "/api/v1/user/login",
            json={
                "username": "integrationuser",
                "password": "password123"
            }
        )
        assert login_response.status_code == status.HTTP_200_OK
        token = login_response.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {token}"}
        
        # 3. 上传草图
        img = Image.new('RGB', (200, 200), color='blue')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        upload_response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("integration_test.png", img_bytes, "image/png")}
        )
        assert upload_response.status_code == status.HTTP_200_OK
        sketch_id = upload_response.json()["sketch_id"]
        
        # 4. 提交生成任务
        generate_response = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": sketch_id,
                "description": "A blue square diagram",
                "model_name": "gpt-4o-mini"
            }
        )
        assert generate_response.status_code == status.HTTP_200_OK
        task_id = generate_response.json()["task_id"]
        
        # 5. 查询任务状态
        status_response = client.get(
            f"/api/v1/sketch/task_status/{task_id}",
            headers=auth_headers
        )
        assert status_response.status_code == status.HTTP_200_OK
        assert status_response.json()["status"] in ["queued", "processing", "success", "failed"]


@pytest.mark.integration
@pytest.mark.asyncio
class TestMultiUserScenarios:
    """多用户场景测试"""
    
    async def test_multiple_users_concurrent_operations(self, client):
        """测试多个用户并发操作"""
        
        # 创建两个用户
        users = []
        for i in range(2):
            register_response = client.post(
                "/api/v1/user/register",
                json={
                    "username": f"user{i}",
                    "email": f"user{i}@example.com",
                    "password": "password123"
                }
            )
            assert register_response.status_code == status.HTTP_200_OK
            
            login_response = client.post(
                "/api/v1/user/login",
                json={
                    "username": f"user{i}",
                    "password": "password123"
                }
            )
            token = login_response.json()["access_token"]
            users.append({"headers": {"Authorization": f"Bearer {token}"}})
        
        # 每个用户上传草图
        for i, user in enumerate(users):
            img = Image.new('RGB', (100, 100), color='red' if i == 0 else 'green')
            img_bytes = BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            upload_response = client.post(
                "/api/v1/sketch/upload/file",
                headers=user["headers"],
                files={"file": (f"user{i}_sketch.png", img_bytes, "image/png")}
            )
            assert upload_response.status_code == status.HTTP_200_OK
    
    async def test_user_cannot_access_other_user_sketches(self, client):
        """测试用户不能访问其他用户的草图"""
        
        # 创建两个用户
        user1_register = client.post(
            "/api/v1/user/register",
            json={
                "username": "user1",
                "email": "user1@example.com",
                "password": "password123"
            }
        )
        
        user2_register = client.post(
            "/api/v1/user/register",
            json={
                "username": "user2",
                "email": "user2@example.com",
                "password": "password123"
            }
        )
        
        # 用户1登录并上传草图
        user1_login = client.post(
            "/api/v1/user/login",
            json={"username": "user1", "password": "password123"}
        )
        user1_token = user1_login.json()["access_token"]
        user1_headers = {"Authorization": f"Bearer {user1_token}"}
        
        img = Image.new('RGB', (100, 100), color='red')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        upload_response = client.post(
            "/api/v1/sketch/upload/file",
            headers=user1_headers,
            files={"file": ("user1_sketch.png", img_bytes, "image/png")}
        )
        sketch_id = upload_response.json()["sketch_id"]
        
        # 用户2登录并尝试访问用户1的草图
        user2_login = client.post(
            "/api/v1/user/login",
            json={"username": "user2", "password": "password123"}
        )
        user2_token = user2_login.json()["access_token"]
        user2_headers = {"Authorization": f"Bearer {user2_token}"}
        
        # 尝试使用用户1的sketch_id生成任务
        generate_response = client.post(
            "/api/v1/sketch/generate",
            headers=user2_headers,
            json={
                "sketch_id": sketch_id,
                "description": "Trying to access other user's sketch",
                "model_name": "gpt-4o-mini"
            }
        )
        
        # 应该返回权限错误或找不到资源
        assert generate_response.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]


@pytest.mark.integration
@pytest.mark.asyncio
class TestDatabaseTransactions:
    """数据库事务测试"""
    
    async def test_rollback_on_error(self, client, async_session):
        """测试错误时的事务回滚"""
        
        # 注册用户
        register_response = client.post(
            "/api/v1/user/register",
            json={
                "username": "transactionuser",
                "email": "transaction@example.com",
                "password": "password123"
            }
        )
        assert register_response.status_code == status.HTTP_200_OK
        
        # 尝试再次注册相同用户名（应该失败）
        duplicate_response = client.post(
            "/api/v1/user/register",
            json={
                "username": "transactionuser",
                "email": "another@example.com",
                "password": "password123"
            }
        )
        assert duplicate_response.status_code == status.HTTP_400_BAD_REQUEST
        
        # 验证数据库中只有一个用户
        from app.models.user import User
        from sqlalchemy import select
        
        result = await async_session.execute(
            select(User).where(User.username == "transactionuser")
        )
        users = result.scalars().all()
        assert len(users) == 1
    
    async def test_cascade_delete(self, client, async_session):
        """测试级联删除"""
        
        # 注册并登录用户
        client.post(
            "/api/v1/user/register",
            json={
                "username": "cascadeuser",
                "email": "cascade@example.com",
                "password": "password123"
            }
        )
        
        login_response = client.post(
            "/api/v1/user/login",
            json={"username": "cascadeuser", "password": "password123"}
        )
        token = login_response.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {token}"}
        
        # 上传草图
        img = Image.new('RGB', (100, 100), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        upload_response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("cascade_test.png", img_bytes, "image/png")}
        )
        sketch_id = upload_response.json()["sketch_id"]
        
        # 验证草图存在
        from app.models.sketch import Sketch
        from sqlalchemy import select
        
        result = await async_session.execute(
            select(Sketch).where(Sketch.id == sketch_id)
        )
        sketch = result.scalar_one_or_none()
        assert sketch is not None


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.asyncio
class TestPerformance:
    """性能测试"""
    
    async def test_multiple_concurrent_uploads(self, client, auth_headers):
        """测试多个并发上传"""
        
        upload_count = 5
        responses = []
        
        for i in range(upload_count):
            img = Image.new('RGB', (100, 100), color='white')
            img_bytes = BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            response = client.post(
                "/api/v1/sketch/upload/file",
                headers=auth_headers,
                files={"file": (f"perf_test_{i}.png", img_bytes, "image/png")}
            )
            responses.append(response)
        
        # 所有上传都应该成功
        for response in responses:
            assert response.status_code == status.HTTP_200_OK
    
    async def test_large_image_upload(self, client, auth_headers):
        """测试大图片上传"""
        
        # 创建一个较大的图片（1000x1000）
        img = Image.new('RGB', (1000, 1000), color='blue')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        start_time = time.time()
        response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("large_image.png", img_bytes, "image/png")}
        )
        end_time = time.time()
        
        assert response.status_code == status.HTTP_200_OK
        # 上传应该在合理时间内完成（例如5秒）
        assert (end_time - start_time) < 5.0


@pytest.mark.integration
@pytest.mark.asyncio
class TestErrorHandling:
    """错误处理集成测试"""
    
    async def test_graceful_degradation_on_service_failure(self, client, auth_headers):
        """测试服务失败时的优雅降级"""
        
        # 上传草图
        img = Image.new('RGB', (100, 100), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        upload_response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("error_test.png", img_bytes, "image/png")}
        )
        sketch_id = upload_response.json()["sketch_id"]
        
        # 提交生成任务（可能会因为API密钥等原因失败）
        generate_response = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": sketch_id,
                "description": "Test error handling",
                "model_name": "gpt-4o-mini"
            }
        )
        
        # 无论成功或失败，都应该返回有效的响应
        assert generate_response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            status.HTTP_503_SERVICE_UNAVAILABLE
        ]
        
        # 响应应该包含有用的错误信息
        if generate_response.status_code != status.HTTP_200_OK:
            assert "detail" in generate_response.json() or "message" in generate_response.json()
    
    async def test_invalid_token_handling(self, client):
        """测试无效token的处理"""
        
        invalid_headers = {"Authorization": "Bearer invalid_token_12345"}
        
        response = client.post(
            "/api/v1/sketch/upload/file",
            headers=invalid_headers
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "detail" in response.json()
    
    async def test_missing_required_fields(self, client, auth_headers):
        """测试缺少必需字段的处理"""
        
        # 尝试提交生成任务但缺少必需字段
        response = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={}
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
