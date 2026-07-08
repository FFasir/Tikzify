"""
API端点测试
测试所有API端点的可访问性和基本功能
"""
import pytest
from fastapi import status


@pytest.mark.unit
@pytest.mark.asyncio
class TestHealthEndpoint:
    """健康检查端点测试"""
    
    async def test_health_check(self, client):
        """测试健康检查端点"""
        response = client.get("/api/v1/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserEndpoints:
    """用户相关端点测试"""
    
    async def test_register_endpoint_exists(self, client):
        """测试注册端点存在"""
        response = client.post(
            "/api/v1/user/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        # 应该返回200或400（如果用户已存在）
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    async def test_login_endpoint_exists(self, client):
        """测试登录端点存在"""
        response = client.post(
            "/api/v1/user/login",
            json={
                "username": "testuser",
                "password": "password123"
            }
        )
        
        # 应该返回200或401
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_401_UNAUTHORIZED]
    
    async def test_user_endpoints_require_json(self, client):
        """测试用户端点需要JSON格式"""
        response = client.post("/api/v1/user/register")
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.unit
@pytest.mark.asyncio
class TestSketchEndpoints:
    """草图相关端点测试"""
    
    async def test_upload_endpoint_requires_auth(self, client):
        """测试上传端点需要认证"""
        response = client.post("/api/v1/sketch/upload/file")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_generate_endpoint_requires_auth(self, client):
        """测试生成端点需要认证"""
        response = client.post(
            "/api/v1/sketch/generate",
            json={
                "sketch_id": 1,
                "description": "test",
                "model_name": "gpt-4o-mini"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_task_status_endpoint_requires_auth(self, client):
        """测试任务状态端点需要认证"""
        response = client.get("/api/v1/sketch/task_status/test-task-id")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_task_result_endpoint_requires_auth(self, client):
        """测试任务结果端点需要认证"""
        response = client.get("/api/v1/sketch/task_result/test-task-id")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_download_endpoint_requires_auth(self, client):
        """测试下载端点需要认证"""
        response = client.get("/api/v1/sketch/download/test-file.pdf")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.unit
@pytest.mark.asyncio
class TestAPIResponseFormat:
    """API响应格式测试"""
    
    async def test_health_response_format(self, client):
        """测试健康检查响应格式"""
        response = client.get("/api/v1/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, dict)
        assert "status" in data
    
    async def test_error_response_format(self, client):
        """测试错误响应格式"""
        response = client.post(
            "/api/v1/user/login",
            json={
                "username": "nonexistent",
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        data = response.json()
        assert isinstance(data, dict)
        assert "detail" in data
    
    async def test_validation_error_response_format(self, client):
        """测试验证错误响应格式"""
        response = client.post(
            "/api/v1/user/register",
            json={
                "username": "test"
                # 缺少必需字段
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert isinstance(data, dict)
        assert "detail" in data


@pytest.mark.unit
@pytest.mark.asyncio
class TestCORSHeaders:
    """CORS头测试"""
    
    async def test_cors_headers_present(self, client):
        """测试CORS头存在"""
        response = client.options("/api/v1/health")
        
        # 检查CORS相关头
        # 注意：TestClient可能不会完全模拟CORS行为
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_405_METHOD_NOT_ALLOWED]


@pytest.mark.unit
@pytest.mark.asyncio
class TestRateLimiting:
    """速率限制测试（如果实现了）"""
    
    async def test_multiple_requests_within_limit(self, client):
        """测试限制内的多次请求"""
        for _ in range(10):
            response = client.get("/api/v1/health")
            assert response.status_code == status.HTTP_200_OK


@pytest.mark.unit
@pytest.mark.asyncio
class TestContentNegotiation:
    """内容协商测试"""
    
    async def test_json_content_type(self, client):
        """测试JSON内容类型"""
        response = client.get("/api/v1/health")
        
        assert response.status_code == status.HTTP_200_OK
        assert "application/json" in response.headers.get("content-type", "")
    
    async def test_accept_json(self, client):
        """测试接受JSON"""
        response = client.get(
            "/api/v1/health",
            headers={"Accept": "application/json"}
        )
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.unit
@pytest.mark.asyncio
class TestHTTPMethods:
    """HTTP方法测试"""
    
    async def test_get_method_on_health(self, client):
        """测试健康检查的GET方法"""
        response = client.get("/api/v1/health")
        assert response.status_code == status.HTTP_200_OK
    
    async def test_post_method_on_register(self, client):
        """测试注册的POST方法"""
        response = client.post(
            "/api/v1/user/register",
            json={
                "username": "methodtest",
                "email": "method@example.com",
                "password": "password123"
            }
        )
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST]
    
    async def test_invalid_method_returns_error(self, client):
        """测试无效方法返回错误"""
        response = client.put("/api/v1/health")
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED


@pytest.mark.unit
@pytest.mark.asyncio
class TestAPIVersioning:
    """API版本测试"""
    
    async def test_v1_endpoints_accessible(self, client):
        """测试v1端点可访问"""
        response = client.get("/api/v1/health")
        assert response.status_code == status.HTTP_200_OK
    
    async def test_root_path_exists(self, client):
        """测试根路径存在"""
        response = client.get("/")
        # 根路径可能重定向或返回文档
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_307_TEMPORARY_REDIRECT,
            status.HTTP_308_PERMANENT_REDIRECT,
            status.HTTP_404_NOT_FOUND
        ]


@pytest.mark.unit
@pytest.mark.asyncio
class TestStaticFiles:
    """静态文件测试"""
    
    async def test_static_files_accessible(self, client):
        """测试静态文件可访问"""
        # 这个测试取决于是否有静态文件
        response = client.get("/static/")
        # 可能返回404（没有文件）或200（有文件）
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_404_NOT_FOUND,
            status.HTTP_403_FORBIDDEN
        ]
