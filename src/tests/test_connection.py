"""
简单的连接测试脚本
用于验证后端API是否正常工作
"""
import asyncio
import httpx
import sys

BASE_URL = "http://localhost:8000"

async def test_health():
    """测试健康检查端点"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/api/v1/health")
            print(f"✓ 健康检查: {response.status_code} - {response.json()}")
            return response.status_code == 200
        except Exception as e:
            print(f"✗ 健康检查失败: {e}")
            return False

async def test_register():
    """测试注册端点"""
    async with httpx.AsyncClient() as client:
        try:
            data = {
                "username": "testuser",
                "email": "test@example.com",
                "password": "Test123!@#"
            }
            response = await client.post(f"{BASE_URL}/api/v1/user/register", json=data)
            if response.status_code == 200:
                result = response.json()
                print(f"✓ 注册成功: {result.get('user', {}).get('username')}")
                return True
            else:
                print(f"✗ 注册失败: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"✗ 注册请求失败: {e}")
            return False

async def test_login():
    """测试登录端点"""
    async with httpx.AsyncClient() as client:
        try:
            data = {
                "username": "testuser",
                "password": "Test123!@#"
            }
            response = await client.post(f"{BASE_URL}/api/v1/user/login", json=data)
            if response.status_code == 200:
                result = response.json()
                print(f"✓ 登录成功: {result.get('user', {}).get('username')}")
                return True
            else:
                print(f"✗ 登录失败: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"✗ 登录请求失败: {e}")
            return False

async def main():
    print("=" * 50)
    print("后端连接测试")
    print("=" * 50)
    print(f"测试地址: {BASE_URL}")
    print()
    
    # 测试健康检查
    health_ok = await test_health()
    if not health_ok:
        print("\n❌ 后端服务可能未启动或无法连接")
        print("请确保后端服务正在运行: uvicorn app.main:app --reload")
        sys.exit(1)
    
    print()
    
    # 测试注册
    register_ok = await test_register()
    print()
    
    # 测试登录
    login_ok = await test_login()
    print()
    
    # 总结
    print("=" * 50)
    if health_ok and register_ok and login_ok:
        print("✓ 所有测试通过！")
    else:
        print("✗ 部分测试失败，请检查后端日志")
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(main())

