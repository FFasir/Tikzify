# app/utils/image.py
import base64
from io import BytesIO
from PIL import Image

def image_to_base64(image_path: str) -> str:
    """图片文件 → base64字符串"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def base64_to_image(base64_str: str) -> Image.Image:
    """base64字符串 → PIL图片"""
    return Image.open(BytesIO(base64.b64decode(base64_str)))

def compress_image(image_path: str, quality: int = 80) -> str:
    """压缩图片质量，返回压缩后路径"""
    img = Image.open(image_path)
    output_path = image_path.replace(".png", "_small.png")
    img.save(output_path, optimize=True, quality=quality)
    return output_path
