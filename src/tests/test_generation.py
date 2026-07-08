import requests

BASE_URL = "http://localhost:8000"

# 1. 登录获取 token（如果已经有用户）
def login(username: str, password: str) -> str:
    url = f"{BASE_URL}/api/v1/user/login"
    resp = requests.post(url, json={
        "username": username,
        "password": password,
    })
    resp.raise_for_status()
    data = resp.json()
    return data["access_token"]

# 2. 调用生成接口
def generate_tikz(token: str, image_path: str, description: str,
                  model_name: str = "gpt-5.1"):
    url = f"{BASE_URL}/api/v1/sketch/generate"
    headers = {
        "Authorization": f"Bearer {token}",
    }
    files = {
        "file": open(image_path, "rb"),
    }
    data = {
        "description": description,
        "model_name": model_name,
    }
    resp = requests.post(url, headers=headers, data=data, files=files)
    print("status code:", resp.status_code)
    print("response json:")
    print(resp.text)

if __name__ == "__main__":
    # 准备好一个测试账号和一张图片
    USERNAME = "lang"
    PASSWORD = "123aA@"
    IMAGE_PATH = r"D:\Projects\AI\TikZ-llava-1.5-7b\data\triangle.png"
    DESCRIPTION = "a"

    token = login(USERNAME, PASSWORD)
    generate_tikz(token, IMAGE_PATH, DESCRIPTION, model_name="gpt-5.1")