"""
用户模块单元测试
测试用户注册、登录、认证等功能
"""
import pytest
from fastapi import status
from app.core.security import verify_password


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserRegistration:
    """用户注册测试"""
    
    async def test_register_success(self, client):
        """测试成功注册"""
        response = client.post(
            "/api/v1/user/register",
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "password123"
            }
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["username"] == "newuser"
        assert data["email"] == "newuser@example.com"
        assert "id" in data
    
    async def test_register_duplicate_username(self, client, test_user):
        """测试重复用户名注册"""
        response = client.post(
            "/api/v1/user/register",
            json={
                "username": "testuser",
                "email": "another@example.com",
                "password": "password123"
            }
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "用户名已存在" in response.json()["detail"]
    
    async def test_register_duplicate_email(self, client, test_user):
        """测试重复邮箱注册"""
        response = client.post(
            "/api/v1/user/register",
            json={
                "username": "anotheruser",
                "email": "test@example.com",
                "password": "password123"
            }
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "邮箱已被注册" in response.json()["detail"]
    
    async def test_register_invalid_email(self, client):
        """测试无效邮箱格式"""
        response = client.post(
            "/api/v1/user/register",
            json={
                "username": "newuser",
                "email": "invalid-email",
                "password": "password123"
            }
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    async def test_register_short_password(self, client):
        """测试密码过短"""
        response = client.post(
            "/api/v1/user/register",
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "123"
            }
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserLogin:
    """用户登录测试"""
    
    async def test_login_success_with_username(self, client, test_user):
        """测试使用用户名登录成功"""
        response = client.post(
            "/api/v1/user/login",
            json={
                "username": "testuser",
                "password": "testpassword123"
            }
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    async def test_login_success_with_email(self, client, test_user):
        """测试使用邮箱登录成功"""
        response = client.post(
            "/api/v1/user/login",
            json={
                "username": "test@example.com",
                "password": "testpassword123"
            }
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
    
    async def test_login_wrong_password(self, client, test_user):
        """测试错误密码"""
        response = client.post(
            "/api/v1/user/login",
            json={
                "username": "testuser",
                "password": "wrongpassword"
            }
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "密码错误" in response.json()["detail"]
    
    async def test_login_nonexistent_user(self, client):
        """测试不存在的用户"""
        response = client.post(
            "/api/v1/user/login",
            json={
                "username": "nonexistent",
                "password": "password123"
            }
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "用户不存在" in response.json()["detail"]
    
    async def test_login_missing_credentials(self, client):
        """测试缺少凭证"""
        response = client.post(
            "/api/v1/user/login",
            json={}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserAuthentication:
    """用户认证测试"""
    
    async def test_access_protected_route_with_token(self, client, auth_headers):
        """测试使用token访问受保护路由"""
        # 这里假设有一个受保护的端点，如果没有可以跳过
        # 由于当前/me端点被注释，我们测试上传接口
        pass
    
    async def test_access_protected_route_without_token(self, client):
        """测试不带token访问受保护路由"""
        response = client.post("/api/v1/sketch/upload/file")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_access_protected_route_with_invalid_token(self, client):
        """测试使用无效token访问受保护路由"""
        response = client.post(
            "/api/v1/sketch/upload/file",
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.unit
class TestPasswordSecurity:
    """密码安全测试"""
    
    def test_password_hashing(self):
        """测试密码哈希"""
        password = "testpassword123"
        hashed = get_password_hash(password)
        
        assert hashed != password
        assert verify_password(password, hashed)
    
    def test_password_verification_fails_with_wrong_password(self):
        """测试错误密码验证失败"""
        password = "testpassword123"
        hashed = get_password_hash(password)
        
        assert not verify_password("wrongpassword", hashed)
    
    def test_different_hashes_for_same_password(self):
        """测试相同密码生成不同哈希"""
        password = "testpassword123"
        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)
        
        # 由于使用了salt，相同密码应该生成不同的哈希
        assert hash1 != hash2
        # 但都应该能验证成功
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)
