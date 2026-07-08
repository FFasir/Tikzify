
import os
from typing import Optional, Sequence

from PIL import Image
import torch
from transformers import AutoProcessor, LlavaForConditionalGeneration, pipeline

from app.core.logger import get_logger

logger = get_logger("llava")


# LLaVA family fixed prompt (English only)
LLaVA_TIKZ_PROMPT = "USER: <image>\nWrite down the TikZ code to draw the diagram shown in the image. ASSISTANT: "

# ==============================
# 模型路径优先级：环境变量 > 默认名称
# ==============================
MODEL_NAME: str = (
    os.getenv("LLaVA_MODEL_PATH")
    or os.getenv("LLaVA_MODEL_NAME")
    or "llava-hf/llava-1.5-7b-hf"
)

# 设备与精度
HAS_CUDA = torch.cuda.is_available()
DTYPE = torch.float16 if HAS_CUDA else torch.float32
DEVICE_MAP = "auto" if HAS_CUDA else None

# 全局变量：延迟加载的模型和处理器
processor = None
model = None

# TikZ-LLaVA（waleko/TikZ-llava-1.5-7b）使用 HF pipeline
tikz_pipe = None
tikz_pipe_model_id: str | None = None


def _is_tikz_llava_model_id(model_id: str | None) -> bool:
    if not model_id:
        return False
    lower = model_id.lower()
    return lower == "waleko/tikz-llava-1.5-7b" or "tikz-llava" in lower


def _extract_description_from_prompt(prompt: str) -> str:
    import re

    p = (prompt or "").strip()
    if not p:
        return ""
    m = re.search(r"文字描述：\s*(.*)\s*$", p, flags=re.S)
    if m:
        return m.group(1).strip()
    return p


def _load_tikz_llava_pipe(model_id: str):
    """延迟加载 TikZ-LLaVA pipeline（waleko/TikZ-llava-1.5-7b）。"""
    global tikz_pipe, tikz_pipe_model_id

    if tikz_pipe is not None and tikz_pipe_model_id == model_id:
        return

    logger.info(f"首次使用 TikZ-LLaVA pipeline，正在加载模型（{model_id}），请稍等...")
    device = 0 if HAS_CUDA else -1
    try:
        tikz_pipe = pipeline(
            "image-text-to-text",
            model=model_id,
            device=device,
            model_kwargs={"torch_dtype": DTYPE} if HAS_CUDA else None,
            trust_remote_code=True,
        )
    except TypeError:
        # 兼容部分 transformers 版本不接受 trust_remote_code/model_kwargs 的情况
        tikz_pipe = pipeline("image-text-to-text", model=model_id, device=device)
    tikz_pipe_model_id = model_id
    logger.info("TikZ-LLaVA pipeline 加载完成！")


def _generate_with_tikz_llava_pipe(prompt: str, vision_image: Image.Image, model_id: str) -> str:
    """用 waleko/TikZ-llava-1.5-7b pipeline 生成 TikZ。"""
    _load_tikz_llava_pipe(model_id)

    _ = prompt
    pipe_prompt = LLaVA_TIKZ_PROMPT

    out = tikz_pipe({"images": [vision_image], "text": pipe_prompt})
    generated = ""
    try:
        generated = (out or [{}])[0].get("generated_text", "")
    except Exception:
        generated = str(out)

    # 有些 pipeline 会把 prompt 也拼回 generated_text；尽量裁掉 ASSISTANT: 之前的内容
    if "ASSISTANT:" in generated:
        generated = generated.split("ASSISTANT:", 1)[-1]

    generated = _strip_code_fences(generated)
    generated = _ensure_tikzpicture_block(generated)
    return generated

def _load_llava_model():
    """延迟加载 LLaVA 模型（仅在第一次需要时加载）"""
    global processor, model
    
    if processor is not None and model is not None:
        logger.info("LLaVA 模型已加载，直接使用")
        return
    
    logger.info(f"首次使用 LLaVA，正在加载模型（{MODEL_NAME}），请稍等...")
    try:
        processor = AutoProcessor.from_pretrained(MODEL_NAME, trust_remote_code=True)
        model = LlavaForConditionalGeneration.from_pretrained(
            MODEL_NAME,
            torch_dtype=DTYPE,
            device_map=DEVICE_MAP,
            trust_remote_code=True,
        )
        model.eval()
        logger.info("LLaVA 模型加载完成！")
    except Exception as e:
        logger.error(f"LLaVA 模型加载失败: {e}")
        raise


def _combine_images_horizontally(images: Sequence[Image.Image], gap: int = 12) -> Image.Image:
    """将多张图横向拼接为一张图，便于单图多模态模型做对比。"""
    imgs = [img.convert("RGB") for img in images if img is not None]
    if not imgs:
        return Image.new("RGB", (1024, 1024), "white")
    if len(imgs) == 1:
        return imgs[0]

    # 统一高度，按比例缩放
    target_h = max(1, min(max(img.height for img in imgs), 1024))
    resized: list[Image.Image] = []
    for img in imgs:
        if img.height == target_h:
            resized.append(img)
            continue
        target_w = max(1, int(img.width * (target_h / img.height)))
        resized.append(img.resize((target_w, target_h), Image.LANCZOS))

    total_w = sum(img.width for img in resized) + gap * (len(resized) - 1)
    canvas = Image.new("RGB", (total_w, target_h), "white")
    x = 0
    for img in resized:
        canvas.paste(img, (x, 0))
        x += img.width + gap
    return canvas


def _strip_code_fences(text: str) -> str:
    """若模型输出包含 ``` 代码块，则提取代码块内容。"""
    content = (text or "").strip()
    if "```" not in content:
        return content
    lines = content.splitlines()
    in_block = False
    code_lines: list[str] = []
    for line in lines:
        if line.strip().startswith("```"):
            in_block = not in_block
            continue
        if in_block:
            code_lines.append(line)
    return "\n".join(code_lines).strip() if code_lines else content


def _normalize_tikzpicture_markers(text: str) -> str:
    """把各种变体的 tikzpicture 环境标记规范化为标准写法。

    LLaVA 有时会输出 `\\begin { tikzpicture }` / 大小写混用，导致上层提取失败。
    """
    import re

    s = (text or "").strip()
    if not s:
        return s

    s = re.sub(
        r"\\begin\s*\{\s*tikzpicture\s*\}",
        r"\\begin{tikzpicture}",
        s,
        flags=re.I,
    )
    s = re.sub(
        r"\\end\s*\{\s*tikzpicture\s*\}",
        r"\\end{tikzpicture}",
        s,
        flags=re.I,
    )
    return s


def _ensure_tikzpicture_block(text: str) -> str:
    """若输出像 TikZ 主体但缺少 tikzpicture 环境，则自动包裹。

    仅做非常保守的兜底：
    - 已经包含 begin/end 时不改
    - 不包含 begin 但包含常见 TikZ 指令时包裹
    """
    s = _normalize_tikzpicture_markers(text)
    if not s:
        return s

    lower = s.lower()
    has_begin = "\\begin{tikzpicture}" in lower
    has_end = "\\end{tikzpicture}" in lower

    if has_begin and not has_end:
        return s.rstrip() + "\n\\end{tikzpicture}"
    if has_begin and has_end:
        return s

    # 兜底：像 tikz 主体就包一层
    tikz_hints = ("\\draw", "\\node", "\\path", "\\fill", "\\shade", "\\clip", "\\foreach")
    if any(h in lower for h in tikz_hints):
        return "\\begin{tikzpicture}\n" + s.strip() + "\n\\end{tikzpicture}"

    return s

# 使用 LLaVA 多模态模型，根据草图(图片) + 文本提示生成 TikZ 代码
def generate_llava_response(
    prompt: str,
    image: Optional[Image.Image] = None,
    model_name: Optional[str] = None,
    images: Optional[Sequence[Image.Image]] = None,
    max_tokens: int = 1024,
) -> str:
    """生成 LLaVA 响应（会在第一次调用时自动加载模型）。

    为了与 OpenAI 客户端调用保持一致：
    - 支持 `image` 单图和 `images` 多图输入（多图会被拼接为一张图）。
    - 返回尽量只包含模型新生成内容（不夹带 prompt），便于上层统一提取 tikzpicture。

    参数：
        prompt: 文本提示
        image: 单张 PIL Image
        model_name: 兼容参数（当前本地 LLaVA 仅使用环境变量指定模型路径）
        images: 多张 PIL Image（会拼接）
        max_tokens: 最大生成 token 数
    """
    try:
        # 统一图像输入
        if images:
            vision_image = _combine_images_horizontally([img for img in images if img is not None])
        else:
            vision_image = image.convert("RGB") if image is not None else Image.new("RGB", (1024, 1024), "white")

        # TikZ-LLaVA（waleko/TikZ-llava-1.5-7b）走 pipeline 路径；不影响现有 LLaVAForConditionalGeneration 路径
        if _is_tikz_llava_model_id(model_name):
            result = _generate_with_tikz_llava_pipe(prompt, vision_image, model_name)
            logger.info(f"TikZ-LLaVA 生成完成，响应长度: {len(result)}")
            return result or "% TikZ-LLaVA 生成失败：没有生成内容"

        # 其他 LLaVA 仍按原逻辑：第一次调用时加载模型
        _load_llava_model()

        _ = model_name  # 兼容保留：当前不基于 model_name 切换本地权重

        logger.info(f"使用 LLaVA 生成响应")

        # 固定提示词：按用户要求，不拼接中文/其它内容
        user_message = LLaVA_TIKZ_PROMPT

        # 优先用 text+image 直接推理，失败则回退 chat template
        inputs = None
        try:
            inputs = processor(images=vision_image, text=user_message, return_tensors="pt")
        except Exception as e:
            logger.warning(f"Direct text+image failed, fallback to chat template: {e}")
            try:
                chat_text = processor.apply_chat_template(
                    [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": user_message}]}],
                    add_generation_prompt=True,
                    tokenize=False,
                )
                inputs = processor(images=vision_image, text=chat_text, return_tensors="pt")
            except Exception as e2:
                logger.error(f"Chat template also failed: {e2}")
                raise

        if HAS_CUDA:
            inputs = {k: v.to(model.device) for k, v in inputs.items()}

        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                do_sample=False,
                temperature=0.2,
                repetition_penalty=1.05,
                eos_token_id=processor.tokenizer.eos_token_id,
                pad_token_id=processor.tokenizer.pad_token_id,
                use_cache=True,
            )

        # 只解码新生成部分，避免把 prompt/模板一并解码出来（与 GPT 路径返回更一致）
        try:
            input_len = int(inputs.get("input_ids").shape[-1]) if inputs.get("input_ids") is not None else 0
        except Exception:
            input_len = 0

        gen_ids = output_ids[0][input_len:] if input_len > 0 else output_ids[0]
        response = processor.decode(gen_ids, skip_special_tokens=True)

        # 清理响应：去掉代码围栏等，并规范化 tikzpicture 标记，避免上层误判“无效 TikZ”。
        result = _strip_code_fences(response)
        result = _ensure_tikzpicture_block(result)
        logger.info(f"LLaVA 生成完成，响应长度: {len(result)}")
        
        if not result:
            logger.warning("LLaVA 生成了空响应")
            return "% LLaVA 生成失败：没有生成内容"
        
        return result

    except Exception as e:
        logger.error(f"LLaVA 模型推理出错: {str(e)}")
        return f"LLaVA 推理出错: {str(e)}"
