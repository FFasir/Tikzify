from PIL import Image, ImageOps
import io

def preprocess_image(image_bytes: bytes) -> Image.Image:
    """
    输入：原始图片 bytes
    输出：预处理后的 PIL Image（1024x1024，二值化，加白边）
    """
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = img.resize((1024, 1024), Image.LANCZOS)
    img = ImageOps.invert(img.convert("L"))
    img = img.point(lambda x: 0 if x < 128 else 255, '1')
    img = ImageOps.expand(img, border=80, fill='white')
    return img.convert("RGB")  # 转为 RGB 供 LLaVA 使用