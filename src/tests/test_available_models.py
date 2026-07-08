"""\
可用模型列表接口测试

覆盖：管理员新增并启用模型后，前端下拉通过 /api/v1/sketch/models 看到新增项。
该接口应当不要求登录（仅返回模型名，不含敏感信息）。
"""

import pytest
from fastapi import status

from app.models.model_config import ModelConfig


@pytest.mark.unit
@pytest.mark.asyncio
class TestAvailableModels:
    async def test_list_available_models_public(self, client, async_session):
        # 准备：创建两条 enabled 模型，按 priority desc 返回
        m1 = ModelConfig(
            model_name="gpt5.1",
            api_url="https://api.openai.com/v1",
            status="enabled",
            priority=10,
        )
        m2 = ModelConfig(
            model_name="llava-1.5-7b",
            api_url="http://localhost:8001",
            status="enabled",
            priority=5,
        )
        async_session.add_all([m1, m2])
        await async_session.commit()

        resp = client.get("/api/v1/sketch/models")
        assert resp.status_code == status.HTTP_200_OK

        data = resp.json()
        assert isinstance(data, list)
        assert data[0]["model_name"] == "gpt5.1"
        assert {row["model_name"] for row in data} == {"gpt5.1", "llava-1.5-7b"}
