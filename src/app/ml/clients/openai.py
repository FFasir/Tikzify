"""OpenAI ChatGPT 同步客户端封装，兼容 openai>=1.0 SDK。"""
import base64
from io import BytesIO
from typing import Optional
from PIL import Image
from openai import OpenAI


_clients: dict[tuple[str, str | None], OpenAI] = {}


def _get_client(api_key: str | None = None, base_url: str | None = None) -> OpenAI:
    key = api_key
    if not key:
        raise RuntimeError("未配置 OpenAI API Key：请在个人设置中配置")

    cache_key = (key, base_url)
    cached = _clients.get(cache_key)
    if cached is not None:
        return cached

    if base_url:
        client = OpenAI(api_key=key, base_url=base_url)
    else:
        client = OpenAI(api_key=key)

    _clients[cache_key] = client
    return client


def _image_to_base64_str(image: Image.Image, max_size: int = 1024) -> str:
    """将PIL图片转换为base64字符串，并限制最大尺寸"""
    img = image.copy()
    # 保持宽高比缩放
    if img.width > max_size or img.height > max_size:
        img.thumbnail((max_size, max_size), Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def generate_openai_response(
    prompt: str,
    image: Optional[Image.Image] = None,
    model: str = "gpt-5.2",
    images: Optional[list[Image.Image]] = None,
    api_key: str | None = None,
    api_url: str | None = None,
    max_tokens: int = 2000,
    temperature: float = 0.2,
) -> str:
    """调用 OpenAI Chat API（支持Vision），返回模型生成的文本。

    注意：此函数为同步实现；若在异步代码中调用请用线程池（`asyncio.to_thread`）。
    如果提供了图片，会将其转为 base64 并作为 Vision API 格式发送。
    支持单图或多图场景，`images` 优先生效。
    """
    client = _get_client(api_key=api_key, base_url=api_url)

    system_msg = {
        "role": "system",
        "content": (
            "任务：根据输入草图生成 LaTeX TikZ 绘图代码。\n"
            "输出要求：\n"
            "- 仅输出从 \\begin{tikzpicture} 到 \\end{tikzpicture} 的内容\n"
            "- 不允许输出任何解释、注释或自然语言\n"
            "- 代码必须可被 pdflatex 正常编译\n"
            "绘图约束：\n"
            "- 使用标准 TikZ 语法\n"
            "- 优先使用相对坐标（如 +(dx,dy), ++(dx,dy)）组织结构\n"
            "- 仅可使用 TikZ 自带的常用库（如 arrows.meta, positioning, shapes）\n"
            "- 不使用未声明的宏或外部宏包"
        ),
    }

    # 对于支持视觉的模型，使用Vision API格式
    vision_models = [
        'gpt-5.2',
        'gpt-5.1',
        'gpt-4o',
        'gpt-4o-mini',
        'gpt-4-vision-preview',
        'gpt-4-turbo',
        'gpt-4o-2024-08-06',
        'gpt-4o-mini-2024-07-18',
    ]

    all_images: list[Image.Image] = []
    if images:
        all_images.extend([img for img in images if img is not None])
    elif image is not None:
        all_images.append(image)

    supports_vision = model in vision_models

    if all_images and supports_vision:
        user_content = [{"type": "text", "text": prompt}]
        for img in all_images:
            b64 = _image_to_base64_str(img)
            user_content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64}"}
            })

        user_msgs = [{
            "role": "user",
            "content": user_content
        }]
    else:
        user_msgs = [{"role": "user", "content": prompt}]
        if all_images and not supports_vision:
            user_msgs[0]["content"] += "\n\n注意：已提供图片但当前模型不支持视觉输入，请根据文字描述生成。"

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[system_msg] + user_msgs,
            max_completion_tokens=max_tokens,
            temperature=temperature,
        )
        choice = resp.choices[0]
        content = choice.message.content or ""
        
        # 清理输出，提取TikZ代码
        content = content.strip()
        # 如果包含markdown代码块，提取内容
        if "```" in content:
            lines = content.split("\n")
            in_code_block = False
            code_lines = []
            for line in lines:
                if line.strip().startswith("```"):
                    in_code_block = not in_code_block
                    continue
                if in_code_block:
                    code_lines.append(line)
            if code_lines:
                content = "\n".join(code_lines)
        
        return content.strip()
    except Exception as e:
        return f"OpenAI API 调用出错: {e}"
