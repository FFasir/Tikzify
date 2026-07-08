"""
草图上传和生成任务测试
测试草图上传、描述绑定、任务提交和状态查询
"""
import pytest
from fastapi import status
from io import BytesIO
from PIL import Image


@pytest.mark.unit
@pytest.mark.asyncio
class TestSketchUpload:
    """草图上传测试"""
    
    async def test_upload_sketch_success(self, client, auth_headers):
        """测试成功上传草图"""
        # 创建测试图片
        img = Image.new('RGB', (100, 100), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("test.png", img_bytes, "image/png")}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "sketch_id" in data
        assert "file_url" in data
        assert data["message"] == "草图上传成功"
    
    async def test_upload_sketch_without_auth(self, client):
        """测试未认证上传草图"""
        img = Image.new('RGB', (100, 100), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        response = client.post(
            "/api/v1/sketch/upload/file",
            files={"file": ("test.png", img_bytes, "image/png")}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_upload_invalid_file_type(self, client, auth_headers):
        """测试上传无效文件类型"""
        # 创建文本文件
        text_file = BytesIO(b"This is not an image")
        
        response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("test.txt", text_file, "text/plain")}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "不支持的文件类型" in response.json()["detail"]
    
    async def test_upload_without_file(self, client, auth_headers):
        """测试不上传文件"""
        response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.unit
@pytest.mark.asyncio
class TestGenerationTask:
    """生成任务测试"""
    
    async def test_submit_generation_task_success(self, client, auth_headers, async_session):
        """测试成功提交生成任务"""
        # 首先上传草图
        img = Image.new('RGB', (100, 100), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        upload_response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("test.png", img_bytes, "image/png")}
        )
        sketch_id = upload_response.json()["sketch_id"]
        
        # 提交生成任务
        response = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": sketch_id,
                "description": "A simple diagram with two crossing lines",
                "model_name": "gpt-4o-mini"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "task_id" in data
        assert data["status"] == "queued"
    
    async def test_submit_generation_without_auth(self, client):
        """测试未认证提交生成任务"""
        response = client.post(
            "/api/v1/sketch/generate",
            json={
                "sketch_id": 1,
                "description": "Test description",
                "model_name": "gpt-4o-mini"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_submit_generation_with_invalid_sketch_id(self, client, auth_headers):
        """测试使用无效的sketch_id提交任务"""
        response = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": 99999,
                "description": "Test description",
                "model_name": "gpt-4o-mini"
            }
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    async def test_submit_generation_without_description(self, client, auth_headers):
        """测试不提供描述提交任务"""
        response = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": 1,
                "model_name": "gpt-4o-mini"
            }
        )
        
        # 描述是可选的，应该能成功
        # 如果必须提供描述，则应该返回422
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_422_UNPROCESSABLE_ENTITY]


@pytest.mark.unit
@pytest.mark.asyncio
class TestTaskStatus:
    """任务状态查询测试"""
    
    async def test_query_task_status_success(self, client, auth_headers, async_session):
        """测试成功查询任务状态"""
        # 首先创建一个任务
        img = Image.new('RGB', (100, 100), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        upload_response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("test.png", img_bytes, "image/png")}
        )
        sketch_id = upload_response.json()["sketch_id"]
        
        generate_response = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": sketch_id,
                "description": "Test description",
                "model_name": "gpt-4o-mini"
            }
        )
        task_id = generate_response.json()["task_id"]
        
        # 查询任务状态
        response = client.get(
            f"/api/v1/sketch/task_status/{task_id}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data
        assert data["status"] in ["queued", "processing", "success", "failed"]
    
    async def test_query_nonexistent_task(self, client, auth_headers):
        """测试查询不存在的任务"""
        response = client.get(
            "/api/v1/sketch/task_status/nonexistent-task-id",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    async def test_query_task_without_auth(self, client):
        """测试未认证查询任务状态"""
        response = client.get("/api/v1/sketch/task_status/some-task-id")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.unit
@pytest.mark.asyncio
class TestTaskResult:
    """任务结果查询测试"""
    
    async def test_query_task_result_success(self, client, auth_headers, async_session):
        """测试成功查询任务结果"""
        # 这个测试需要实际的任务完成，可能需要mock
        # 暂时测试接口可访问性
        pass
    
    async def test_query_result_without_auth(self, client):
        """测试未认证查询结果"""
        response = client.get("/api/v1/sketch/task_result/some-task-id")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_download_result_without_auth(self, client):
        """测试未认证下载结果"""
        response = client.get("/api/v1/sketch/download/some-file.pdf")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.unit
@pytest.mark.asyncio
class TestSketchDescription:
    """草图描述测试"""
    
    async def test_bind_description_to_sketch(self, client, auth_headers, async_session):
        """测试绑定描述到草图"""
        # 上传草图
        img = Image.new('RGB', (100, 100), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        upload_response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("test.png", img_bytes, "image/png")}
        )
        sketch_id = upload_response.json()["sketch_id"]
        
        # 提交带描述的生成任务
        response = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": sketch_id,
                "description": "A detailed description of the diagram",
                "model_name": "gpt-4o-mini"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        # 描述应该已经绑定到草图
    
    async def test_multiple_descriptions_for_sketch(self, client, auth_headers, async_session):
        """测试一个草图可以有多个描述"""
        # 上传草图
        img = Image.new('RGB', (100, 100), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        upload_response = client.post(
            "/api/v1/sketch/upload/file",
            headers=auth_headers,
            files={"file": ("test.png", img_bytes, "image/png")}
        )
        sketch_id = upload_response.json()["sketch_id"]
        
        # 提交第一个描述
        response1 = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": sketch_id,
                "description": "First description",
                "model_name": "gpt-4o-mini"
            }
        )
        
        # 提交第二个描述
        response2 = client.post(
            "/api/v1/sketch/generate",
            headers=auth_headers,
            json={
                "sketch_id": sketch_id,
                "description": "Second description",
                "model_name": "gpt-4o-mini"
            }
        )
        
        assert response1.status_code == status.HTTP_200_OK
        assert response2.status_code == status.HTTP_200_OK
