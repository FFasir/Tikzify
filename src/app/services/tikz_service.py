# app/services/tikz_service.py
import os
import uuid
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from io import BytesIO
from pathlib import Path
import re
import asyncio
from PIL import Image
import json
from fastapi import HTTPException

from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
from app.database import AsyncSessionLocal
from app.models.generation import GenerationTask, GenerationResult
from app.models.model_config import ModelConfig
from app.models.model_parameter import ModelParameter
from app.models.user_provider_key import UserProviderKey
from app.models.sketch import Sketch
from app.schemas.sketch import TikZGenerateResponse
from app.ml.image_preprocess import preprocess_image
from app.ml.clients.llava import generate_llava_response
from app.ml.clients.openai import generate_openai_response
from app.ml.clients.claude import generate_claude_response
from app.services.compile_service import compile_tikz_to_pdf
from app.core.config import settings
from app.core.logger import get_logger
from app.utils.model_utils import infer_provider_from_model_name, normalize_model_name_for_provider
from app.utils.secret_crypto import decrypt_secret
logger = get_logger("service")


async def _get_user_provider_api_key(user_id: int | None, provider: str) -> str | None:
    if not user_id or provider not in ("openai", "anthropic"):
        return None
    try:
        async with AsyncSessionLocal() as session:
            stmt = select(UserProviderKey.api_key_encrypted).where(
                UserProviderKey.user_id == int(user_id),
                UserProviderKey.provider == provider,
            )
            res = await session.execute(stmt)
            stored = res.scalar()
        key = decrypt_secret(stored) if stored else ""
        return key.strip() or None
    except Exception:
        return None


def _normalize_openai_model_name(model_name: str) -> str:
    """将一些常见的 OpenAI 模型名写法归一化。

    例：
    - gpt5.1 -> gpt-5.1
    - gpt4o -> gpt-4o

    仅在明显属于 GPT 家族且缺少短横线时处理，避免误伤其他自定义模型名。
    """
    if not model_name:
        return model_name
    name = str(model_name).strip()

    # 支持 openai- 前缀（内部调用时会剥离该前缀）
    if name.startswith("openai-"):
        prefix = "openai-"
        inner = name[len(prefix):]
        inner_norm = _normalize_openai_model_name(inner)
        return prefix + inner_norm

    # gpt 开头且紧跟数字：插入短横线
    if name.startswith("gpt") and not name.startswith("gpt-"):
        if len(name) > 3 and name[3].isdigit():
            return "gpt-" + name[3:]
    return name


OUTPUT_ROOT = Path(settings.OUTPUT_DIR).resolve()
UPLOAD_ROOT = Path(settings.UPLOAD_DIR).resolve()
STATIC_ROOT = OUTPUT_ROOT.parent

OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
STATIC_ROOT.mkdir(parents=True, exist_ok=True)


def _utcnow_naive() -> datetime:
    # DB 里 started_at 是 timezone=True，但 SQLite/部分驱动常返回 naive；统一用 naive 进行比较
    return datetime.utcnow()


def _utcnow_aware() -> datetime:
    # 写入 timezone=True 列时使用时区感知的 UTC 时间，避免 DB 误把 naive 当本地时间。
    return datetime.now(timezone.utc)


def _to_naive(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    try:
        return dt.replace(tzinfo=None)
    except Exception:
        return dt


def _to_aware(dt: datetime | None) -> datetime | None:
    """Convert naive datetime to UTC aware datetime, or return as-is if already aware."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        # Naive datetime, assume it's UTC
        return dt.replace(tzinfo=timezone.utc)
    return dt


async def mark_task_failed(task_id: int, reason: str, status: str = "failed") -> None:
    """最小兜底：把卡住/取消/异常的后台任务写回 DB，避免一直显示 processing。"""
    try:
        async with AsyncSessionLocal() as session:
            stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
            res = await session.execute(stmt)
            task_row = res.scalars().first()
            if not task_row:
                return
            if task_row.status in ("success", "failed", "timeout"):
                return
            task_row.status = status
            task_row.failed_reason = reason
            task_row.completed_at = _utcnow_aware()
            await session.commit()
    except Exception:
        logger.exception("Failed to mark task failed")


async def _maybe_mark_task_timeout(session, task: GenerationTask) -> None:
    if not task or task.status != "processing":
        return
    started = _to_aware(task.started_at)
    if not started:
        return
    timeout_seconds = int(getattr(task, "timeout", 300) or 300)
    if _utcnow_aware() - started <= timedelta(seconds=timeout_seconds):
        return
    task.status = "timeout"
    task.failed_reason = task.failed_reason or f"Task timed out after {timeout_seconds}s"
    task.completed_at = _utcnow_aware()
    await session.commit()


def _summarize_log(log: str | None, max_chars: int = 1600) -> str | None:
    if not log:
        return None
    cleaned = log.strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[:max_chars] + "\n... (truncated)"


def _first_nonempty_line(log: str | None) -> str | None:
    if not log:
        return None
    for line in log.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return None


def _extract_tikz_block(text: str | None) -> str:
    r"""从模型输出中提取 tikz 段落。

    优先抓取 \begin{tikzpicture} ... \end{tikzpicture}，若未找到则返回去首尾空白的原文本。
    """
    if not text:
        return ""
    pattern = r"\\begin\s*\{\s*tikzpicture\s*\}.*?\\end\s*\{\s*tikzpicture\s*\}"
    match = re.search(pattern, text, flags=re.S | re.I)
    if match:
        return match.group(0).strip()
    return text.strip()


def _normalize_tikzpicture_markers(text: str | None) -> str:
    if not text:
        return ""
    s = text.strip()
    # 匹配单个反斜杠：输入通常是 \begin{...}（文本里实际为 \begin）
    s = re.sub(r"\\begin\s*\{\s*tikzpicture\s*\}", r"\\begin{tikzpicture}", s, flags=re.I)
    s = re.sub(r"\\end\s*\{\s*tikzpicture\s*\}", r"\\end{tikzpicture}", s, flags=re.I)
    return s


def _ensure_tikzpicture_block_for_llava(text: str | None) -> str:
    """LLaVA 容错：如果像 TikZ 主体但缺环境，则包一层，避免直接 500。"""
    s = _normalize_tikzpicture_markers(text)
    if not s:
        return ""

    lower = s.lower()
    if "\\begin{tikzpicture}" in lower and "\\end{tikzpicture}" not in lower:
        return s.rstrip() + "\n\\end{tikzpicture}"
    if "\\begin{tikzpicture}" in lower and "\\end{tikzpicture}" in lower:
        return s

    # 仅在明显是 TikZ 主体时才包裹
    hints = ("\\draw", "\\node", "\\path", "\\fill", "\\shade", "\\clip", "\\foreach")
    if any(h in lower for h in hints):
        return "\\begin{tikzpicture}\n" + s.strip() + "\n\\end{tikzpicture}"

    # 最后兜底：只要有非空输出就包裹，避免直接 500；后续由编译阶段给出明确错误。
    return "\\begin{tikzpicture}\n" + s.strip() + "\n\\end{tikzpicture}"


def _tex_path_for_task(task_id: int) -> Path:
    return OUTPUT_ROOT / f"task_{task_id}.tex"


def _resolve_image_path(path_str: str | None) -> Path | None:
    if not path_str:
        return None
    
    logger.debug(f"Resolving image path for: {path_str}")

    candidates: list[Path] = []
    normalized = path_str.replace("\\", "/")
    if normalized.startswith("http://") or normalized.startswith("https://"):
        return None

    candidates.append(Path(normalized))
    if normalized.startswith("/static/"):
        candidates.append(STATIC_ROOT / normalized[len("/static/"):])
    if normalized.startswith("static/"):
        candidates.append(STATIC_ROOT / normalized[len("static/"):])
    if normalized.startswith("app/static/"):
        candidates.append(Path(normalized))

    stripped = normalized.lstrip("/")
    for base in (STATIC_ROOT, OUTPUT_ROOT, UPLOAD_ROOT, Path(settings.BASE_DIR)):
        candidates.append(base / stripped)

    for candidate in candidates:
        try:
            candidate_resolved = candidate.resolve()
        except Exception:
            continue
        if candidate_resolved.exists():
            logger.info(f"Resolved image path: {candidate_resolved}")
            return candidate_resolved
        
    logger.warning(f"Failed to resolve image path: {path_str}")
    return None


def _path_to_static_url(path_str: str | None) -> str | None:
    if not path_str:
        return None
    try:
        rel = Path(path_str).resolve().relative_to(STATIC_ROOT)
        return f"/static/{rel.as_posix()}"
    except Exception:
        return None


def _safe_static_url(path_str: str | None) -> str | None:
    """Return a browser-usable static URL; accept already-URL strings."""
    if not path_str:
        return None
    normalized = str(path_str)
    if normalized.startswith(('http://', 'https://')):
        return normalized
    if normalized.startswith('/static/'):
        return normalized
    return _path_to_static_url(normalized)


def _append_cache_bust(url: str | None, version: object | None) -> str | None:
    """Append a stable cache-busting query param.

    We use this to avoid stale previews when the underlying file path is stable
    (e.g. /static/outputs/task_123/main.svg overwritten on recompile).
    """
    if not url or not version:
        return url
    try:
        if hasattr(version, "timestamp"):
            v = int(version.timestamp() * 1000)
        else:
            v = int(version)
    except Exception:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}v={v}"


def _load_image_as_rgb(path_obj: Path | None) -> Image.Image | None:
    if not path_obj:
        return None
    try:
        resolved = path_obj.resolve()
        if not resolved.exists():
            logger.warning(f"Vision input path does not exist: {resolved}")
            return None

        suffix = resolved.suffix.lower()
        if suffix == ".svg":
            try:
                import cairosvg

                png_bytes = cairosvg.svg2png(url=resolved.as_posix())
                return Image.open(BytesIO(png_bytes)).convert("RGB")
            except Exception as e:
                logger.warning(f"Failed to render svg for vision input: {e}")
                return None

        if suffix == ".pdf":
            try:
                import fitz  # PyMuPDF

                doc = fitz.open(resolved.as_posix())
                page = doc.load_page(0)
                pix = page.get_pixmap(dpi=150)
                return Image.open(BytesIO(pix.tobytes("png"))).convert("RGB")
            except Exception as e:
                logger.warning(f"Failed to render pdf for vision input: {e}")
                return None

        return Image.open(resolved).convert("RGB")
    except Exception as e:
        logger.warning(f"Failed to load image for vision input: {e}")
        return None


def _build_rework_prompt(
    original_description: str | None,
    previous_tikz: str,
    compile_log: str | None,
    reason_type: str | None,
    reason_text: str | None,
    allow_major_changes: bool = False,
    image_compare_hint: str | None = None,
) -> str:
    description_part = original_description or "(无原始描述)"
    reason_part = reason_text.strip() if reason_text else "(无补充说明)"
    compile_part = _summarize_log(compile_log, max_chars=1200) if compile_log else "(无编译日志，可能编译成功但需质量返工)"

    strategies = {
        "compile_error": (
            "以最小改动修复编译错误，保留原有语义与布局；"
            "优先修复缺失包、未闭合环境、非法字符；"
            "不要输出日志或解释，只返回修正后的 tikzpicture。"
        ),
        "layout_issue": (
            "保持元素与连线关系不变，主要调整 positioning/matrix/chains 的相对布局、对齐与间距，"
            "避免随意改名或删除节点。"
        ),
        "style_tuning": (
            "优先通过 tikzset 样式调整颜色、线宽、线型、节点样式，"
            "避免移动节点位置，禁止大幅改写结构。"
        ),
        "missing_elements": (
            "在原有结构上补充缺失的节点/边/标注，保持现有元素与连接，"
            "新增内容需与原布局协调。"
        ),
        "other": (
            "根据用户补充说明优化，但仍需保持核心语义。"
        ),
    }

    strategy = strategies.get(reason_type or "other", strategies["other"])
    scope = "如有需要可适度调整结构" if allow_major_changes else "仅做必要修改，禁止大幅改写结构"

    image_compare_part = ""
    if image_compare_hint:
        image_compare_part = (
            "图像对比：已附带两张图（原始草图、上一版生成结果）。\n"
            f"{image_compare_hint}\n"
            "请先对比两张图的差异，再结合返工说明与文字描述修订 TikZ 代码，使生成结果更贴近目标。\n\n"
        )

    return (
        "你是一位精通 TikZ 的工程级绘图专家，现在需要基于已有代码做返工。\n"
        f"返工原因类型: {reason_type or 'other'}\n"
        f"用户补充说明: {reason_part}\n"
        f"原始文字描述: {description_part}\n"
        f"编译日志摘录(若有错误请据此修复):\n{compile_part}\n\n"
        f"{image_compare_part}"
        "上一版 TikZ 代码如下（请在此基础上返工）：\n"
        f"{previous_tikz}\n\n"
        f"返工策略: {strategy}\n"
        f"修改范围: {scope}\n"
        "请仅输出修订后的 \begin{tikzpicture}...\end{tikzpicture}，不要输出任何解释或日志。"
    )


# 主入口：草图 + 文本描述 + 模型名称 → TikZ 代码（并写入数据库）
async def generate_from_sketch(
    description: str,
    image_path:  str | None,
    model_name:  str,
    user,
    user_id: int | None = None,
    image_url: str | None = None,
    task_id_existing: int | None = None
) -> TikZGenerateResponse:
    task = None
    sketch_row = None
    original_image_path = image_url or image_path
    original_description = description
    task_uuid = str(uuid.uuid4())

    logger.info(
        f"Starting TikZ generation: model={model_name}, "
        f"user={getattr(user, 'id', None) or user_id}, "
        f"task_id={task_id_existing}"
    )

    # 1) 读取/准备图片（返回 PIL.Image）
    pil_image = None
    resolved_image_path = _resolve_image_path(image_path or image_url)
    if resolved_image_path and resolved_image_path.exists():
        logger.info(f"Loading image from: {resolved_image_path}")
        try:
            # 直接打开图片，不进行预处理（预处理会反转颜色，导致全白图）
            # 对于OpenAI Vision API，使用原始图片效果更好
            pil_image = Image.open(resolved_image_path).convert("RGB")
            # 限制图片大小，避免API限制
            max_size = 2048
            if pil_image.width > max_size or pil_image.height > max_size:
                pil_image.thumbnail((max_size, max_size), Image.LANCZOS)
            logger.info(f"Image loaded: {pil_image.size}, mode: {pil_image.mode}")
        except Exception as e:
            logger.error(f"Failed to load image: {e}")
            pil_image = Image.new("RGB", (1024, 1024), "white")
    else:
        logger.warning("No valid image found, using blank white canvas.")
        pil_image = Image.new("RGB", (1024, 1024), "white")

    # 2) 构造 prompt
    prompt = f"""
请根据以下输入生成一段可直接编译的 TikZ 代码。

输入包括：
1. 一张用户上传的草图（展示了大致的图形结构和布局）。
2. 一段文字描述，提供额外细节或补充说明。

生成要求：
- 只输出从 \\begin{{tikzpicture}} 到 \\end{{tikzpicture}} 的代码。
- 不输出解释、说明或 Markdown。
- 坐标布局应尽可能与草图一致，同时使整体比例合理、美观。
- 若草图信息不完整，可根据描述进行合理补全。

文字描述：
{description}
"""
    logger.debug(f"Prompt constructed, size={len(prompt)} chars")

    # 3) 在 DB 中创建任务记录（并创建关联的 sketch 行如果必要）。
    #    在提交任务后立即关闭 session 再执行耗时的推理与编译，避免长时间占用 DB 连接。
    async with AsyncSessionLocal() as session:

        # **Case A：Celery 调用 → task 已经在 API 中创建**
        if task_id_existing is not None:
            logger.info(f"Using existing task record: {task_id_existing}")

            stmt = select(GenerationTask).where(GenerationTask.id == int(task_id_existing))
            res = await session.execute(stmt)
            task = res.scalars().first()

            if not task:
                logger.error(f"Task not found in database: {task_id_existing}")
                raise HTTPException(status_code=404, detail="Task not found")

            original_description = task.description or original_description
            if task.sketch_id:
                sketch_stmt = select(Sketch).where(Sketch.id == task.sketch_id)
                sketch_res = await session.execute(sketch_stmt)
                sketch_row = sketch_res.scalars().first()
                if sketch_row and sketch_row.file_path:
                    original_image_path = sketch_row.file_path

            # 将任务置为 processing，并在缺失时补充参数快照
            try:
                default_params = {}
                if 'llava' in (model_name or '').lower():
                    default_params = {
                        "client": "llava",
                        "model": model_name,
                        "max_tokens": 1024,
                        "temperature": 0.2,
                        "repetition_penalty": 1.05,
                    }
                else:
                    model_arg = model_name.replace('openai-', '') if model_name.startswith('openai-') else model_name
                    default_params = {
                        "client": "openai",
                        "model": model_arg,
                        "max_completion_tokens": 2000,
                        "temperature": 0.2,
                    }
                if not getattr(task, 'parameters_json', None):
                    task.parameters_json = json.dumps(default_params, ensure_ascii=False)
            except Exception:
                pass
            # 将任务置为 processing
            task.status = "processing"
            task.started_at = _utcnow_aware()
            await session.commit()
            logger.info(f"Task {task.id} marked as 'processing'")

        else:
            logger.info("Creating new sketch & task records")
            # ------- Case B：API同步调用 → 自动创建 task & sketch -------
            # 先尝试查找 sketch
            if image_path or image_url:
                stmt = select(Sketch).where(Sketch.file_path == (image_url or image_path))
                res = await session.execute(stmt)
                sketch_row = res.scalars().first()

            if not sketch_row:
                # 创建 sketch 记录
                fname = os.path.basename(image_url or image_path or "")
                ftype = fname.split('.')[-1] if '.' in fname else "png"
                try:
                    fsize = resolved_image_path.stat().st_size if resolved_image_path else 0
                except Exception:
                    fsize = 0

                logger.info("Creating new sketch record")

                sketch_row = Sketch(
                    user_id=getattr(user, "id", None) or user_id or 0,
                    name=fname or f"blank_{task_uuid}.png",
                    file_path=image_url or image_path or "",
                    file_type=ftype,
                    file_size=fsize,
                    upload_method="local",
                )
                session.add(sketch_row)
                await session.commit()
                await session.refresh(sketch_row)

                if sketch_row.file_path:
                    original_image_path = sketch_row.file_path

            # 创建任务（包含参数快照）
            # 预先构造参数快照，便于后续追溯
            default_params = {}
            if 'llava' in (model_name or '').lower():
                default_params = {
                    "client": "llava",
                    "model": model_name,
                    "max_tokens": 1024,
                    "temperature": 0.2,
                    "repetition_penalty": 1.05,
                }
            else:
                # 视为 OpenAI/GPT 系列
                default_params = {
                    "client": "openai",
                    "model": (model_name.replace('openai-', '') if model_name.startswith('openai-') else model_name),
                    "max_completion_tokens": 2000,
                    "temperature": 0.2,
                    "supports_vision": bool(image_url or image_path),
                }

            task = GenerationTask(
                user_id=getattr(user, "id", None) or user_id or 0,
                sketch_id=sketch_row.id,
                status="queued",
                progress=0,
                model_name=model_name,
                parameters_json=json.dumps(default_params, ensure_ascii=False),
                description=description,
            )
            session.add(task)
            await session.commit()
            await session.refresh(task)

            original_description = task.description or original_description

            # 设置 processing
            task.status = "processing"
            task.started_at = _utcnow_aware()
            await session.commit()

            logger.info(f"New task created: {task.id}")

    # 4) 调用模型（在线程池执行同步推理函数），在外部会话中进行耗时操作
    from asyncio import to_thread
    tikz_code_raw = None
    try:
        logger.info(f"Calling model {model_name}")

        # 4.1) 读取 DB 模型配置（若存在），用于 provider 分发 + 参数注入
        provider_guess = infer_provider_from_model_name(model_name)
        lookup_name = normalize_model_name_for_provider(provider_guess, model_name) or model_name

        model_cfg: ModelConfig | None = None
        async with AsyncSessionLocal() as session:
            stmt = (
                select(ModelConfig)
                .options(selectinload(ModelConfig.parameters))
                .where(or_(ModelConfig.model_name == lookup_name, ModelConfig.model_name == model_name))
            )
            res = await session.execute(stmt)
            model_cfg = res.scalars().first()

        provider = (
            (getattr(model_cfg, "provider", None) or "").strip().lower()
            if model_cfg is not None
            else provider_guess
        ) or provider_guess
        provider = provider if provider in ("openai", "anthropic", "local") else provider_guess

        effective_name = (
            normalize_model_name_for_provider(provider, getattr(model_cfg, "model_name", None) if model_cfg else None)
            or normalize_model_name_for_provider(provider, model_name)
            or model_name
        )
        api_url = getattr(model_cfg, "api_url", None) if model_cfg else None

        caller_user_id = getattr(user, "id", None) or user_id
        api_key = await _get_user_provider_api_key(caller_user_id, provider)
        max_tokens = getattr(model_cfg, "max_tokens", None) if model_cfg else None
        temperature: float | None = getattr(model_cfg, "temperature", None) if model_cfg else None

        # 参数表兜底/覆盖（可选）
        params = getattr(model_cfg, "parameters", None) if model_cfg else None
        if params:
            for p in params:
                if not isinstance(p, ModelParameter):
                    continue
                name = (p.parameter_name or "").strip().lower()
                if name == "temperature":
                    try:
                        temperature = float(p.parameter_value)
                    except Exception:
                        pass
                if name in ("max_tokens", "max_completion_tokens"):
                    try:
                        max_tokens = int(p.parameter_value)
                    except Exception:
                        pass

        if provider == "local":
            if "llava" in (effective_name or "").lower():
                tikz_code_raw = await to_thread(
                    generate_llava_response,
                    prompt,
                    pil_image,
                    effective_name,
                    None,
                    int(max_tokens) if max_tokens else 1024,
                )
            else:
                logger.error(f"Unsupported local model: {effective_name}")
                raise HTTPException(status_code=400, detail=f"不支持的本地模型: {model_name}")
        elif provider == "anthropic":
            if not api_key:
                raise HTTPException(status_code=400, detail="未配置 Claude API Key：请在个人设置中配置 Anthropic Key")
            model_arg = effective_name
            if model_arg.startswith("anthropic-"):
                model_arg = model_arg.replace("anthropic-", "", 1)
            tikz_code_raw = await to_thread(
                generate_claude_response,
                prompt,
                pil_image,
                model_arg,
                None,
                api_key,
                api_url,
                int(max_tokens) if max_tokens else 4096,
                float(temperature) if temperature is not None else 0.0,
            )
        else:
            # openai
            if not api_key:
                raise HTTPException(status_code=400, detail="未配置 OpenAI API Key：请在个人设置中配置 OpenAI Key")
            model_arg = effective_name
            if model_arg.startswith("openai-"):
                model_arg = model_arg.replace("openai-", "", 1)
            tikz_code_raw = await to_thread(
                generate_openai_response,
                prompt,
                pil_image,
                model_arg,
                None,
                api_key,
                api_url,
                int(max_tokens) if max_tokens else 2000,
                float(temperature) if temperature is not None else 0.2,
            )

        # 提取并清理输出
        logger.info(f"Raw model response: {tikz_code_raw}")
        tikz_code_raw = _extract_tikz_block(tikz_code_raw)
        if 'llava' in (model_name or '').lower():
            tikz_code_raw = _ensure_tikzpicture_block_for_llava(tikz_code_raw)
        logger.info(f"Extracted TikZ block: {tikz_code_raw}")
        if not tikz_code_raw or "\\begin{tikzpicture}" not in tikz_code_raw.lower():
            logger.error("Model did not return a valid tikzpicture block")
            raise HTTPException(status_code=500, detail="模型未返回有效的 TikZ 代码，请重试或调整描述")
        lines = [l.strip() for l in (tikz_code_raw or '').splitlines() if l.strip()]
        tikz_code_clean = "\n".join(lines)
        logger.info("Model generated TikZ code successfully")

        # 5) 编译 TikZ 并写入结果（在线程池中执行编译以避免阻塞）
        logger.info("Compiling TikZ code...")
        compile_result = await to_thread(compile_tikz_to_pdf, tikz_code_clean, str(OUTPUT_ROOT), f"task_{task.id}")

        compile_error_type = compile_result.get('error_type')
        compile_error_message = compile_result.get('error_message')
        compile_error_line_hint = compile_result.get('error_line_hint')

        dependency_missing = bool(compile_result.get('dependency_missing'))
        tex_path = compile_result.get('tex_path') or str(_tex_path_for_task(task.id))
        # 写回数据库
        async with AsyncSessionLocal() as session:
            # 重新获取 task 确保 session 一致性
            stmt = select(GenerationTask).where(GenerationTask.id == task.id)
            res = await session.execute(stmt)
            task_row = res.scalars().first()

            if task_row and task_row.description:
                original_description = task_row.description
            if task_row and task_row.sketch_id:
                sketch_stmt = select(Sketch.file_path).where(Sketch.id == task_row.sketch_id)
                sketch_res = await session.execute(sketch_stmt)
                sketch_path = sketch_res.scalars().first()
                if sketch_path:
                    original_image_path = sketch_path

            preview_path = compile_result.get('preview_svg_path') or compile_result.get('preview_png_path')
            compile_log = compile_result.get('log') or ''
            result = GenerationResult(
                task_id=task_row.id,
                tikz_code=tikz_code_clean,
                tikz_version=model_name,
                compile_status=('success' if compile_result.get('success') else 'failed'),
                compile_log=compile_log,
                compile_error_type=compile_error_type,
                compile_error_message=compile_error_message,
                compile_error_line_hint=compile_error_line_hint,
                post_process_status='success' if preview_path else ('partial' if compile_result.get('success') else 'pending'),
                post_process_log=preview_path or ''
            )
            # 保存 pdf 路径和可能的预览路径
            if compile_result.get('pdf_path'):
                result.pdf_path = compile_result.get('pdf_path')

            session.add(result)

            # 更新 task 状态
            task_row.progress = 100
            task_row.status = 'success' if (compile_result.get('success') or dependency_missing) else 'failed'
            task_row.completed_at = _utcnow_aware()
            
            # 如果编译失败，记录错误原因（用于后续查询失败原因）
            if not compile_result.get('success') and not dependency_missing:
                hint_line = compile_error_message or _first_nonempty_line(compile_result.get('log')) or 'Compilation failed'
                task_row.failed_reason = hint_line
            
            await session.commit()

            logger.info(
                f"Task {task.id} finished with status={task_row.status} "
                f"(dependency_missing={dependency_missing})"
            )

        preview_url = _path_to_static_url(preview_path) or _path_to_static_url(compile_result.get('pdf_path'))
        pdf_url = _path_to_static_url(compile_result.get('pdf_path'))
        tex_url = _path_to_static_url(tex_path)
        original_image_url = _safe_static_url(original_image_path)
        status = 'success' if (compile_result.get('success') or dependency_missing) else 'failed'
        compile_log_summary = _summarize_log(compile_result.get('log'))
        hint_line = _first_nonempty_line(compile_result.get('log')) or 'See compile_log for details'
        if compile_result.get('success'):
            response_message = 'TikZ generation & compile succeeded'
        elif dependency_missing:
            response_message = 'TikZ generated, but LaTeX compiler is missing. Please install TeX Live/MiKTeX and retry for previews.'
        else:
            response_message = f'TikZ compile failed: {hint_line}'
        # 解析参数快照（若有）
        try:
            model_params = json.loads(task.parameters_json) if getattr(task, 'parameters_json', None) else None
        except Exception:
            model_params = None
        return TikZGenerateResponse(
            task_id=str(task.id),
            tikz_code=tikz_code_clean,
            preview_url=preview_url,
            pdf_url=pdf_url,
            tex_url=tex_url,
            status=status,
            model_name=model_name,
            model_params=model_params,
            message=response_message,
            original_description=original_description,
            original_image_url=original_image_url,
            compile_log=compile_log_summary,
            dependency_missing=dependency_missing,
            compile_error_type=compile_error_type,
            compile_error_message=compile_error_message,
            compile_error_line_hint=compile_error_line_hint,
            is_rework=bool(task_row.is_rework) if 'task_row' in locals() else False,
            rework_from_task_id=task_row.rework_from_task_id if 'task_row' in locals() else None,
            rework_reason_type=task_row.rework_reason_type if 'task_row' in locals() else None,
            rework_reason_text=task_row.rework_reason_text if 'task_row' in locals() else None,
            allow_major_changes=bool(task_row.allow_major_changes) if 'task_row' in locals() else False,
            rework_attempt_index=task_row.rework_attempt_index if 'task_row' in locals() else None,
            rework_max_attempts=task_row.rework_max_attempts if 'task_row' in locals() else None,
        )

    except Exception as e:
        logger.exception(f"Error during TikZ generation task={task_id_existing or task.id}: {e}")

        # 若在模型推理或编译期间出错，尝试在 DB 中标记 task 为失败并记录原因
        try:
            async with AsyncSessionLocal() as session:
                if task:
                    stmt = select(GenerationTask).where(GenerationTask.id == task.id)
                    res = await session.execute(stmt)
                    task_row = res.scalars().first()
                    if task_row:
                        task_row.status = 'failed'
                        task_row.failed_reason = str(e)
                        task_row.completed_at = _utcnow_aware()
                        await session.commit()
                        logger.error(f"Task {task.id} marked as failed due to exception")
        except Exception:
            logger.exception("Failed updating DB during exception handling")
            pass
        raise


async def get_task_status(task_id: str) -> str:
    async with AsyncSessionLocal() as session:
        stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        res = await session.execute(stmt)
        task = res.scalars().first()

        logger.info(f"Status query for task {task_id}: {task.status if task else 'not_found'}")

        if not task:
            return 'not_found'
        await _maybe_mark_task_timeout(session, task)
        return task.status


async def get_generation_result(task_id: str) -> TikZGenerateResponse | None:
    async with AsyncSessionLocal() as session:
        # 1) 获取任务
        stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        task_res = await session.execute(stmt)
        task = task_res.scalars().first()

        if not task:
            logger.warning(f"Result query: task {task_id} not found")
            return None  # 真正不存在 → 返回 None，让 router 返回 404

        # 如果任务卡在 processing 且超时，主动置为 timeout（避免前端一直显示处理中）
        await _maybe_mark_task_timeout(session, task)

        original_description = task.description
        original_image_url = None
        if task.sketch_id:
            sketch_stmt = select(Sketch.file_path).where(Sketch.id == task.sketch_id)
            sketch_res = await session.execute(sketch_stmt)
            file_path = sketch_res.scalars().first()
            if file_path:
                original_image_url = _safe_static_url(file_path)

        # 2) 若任务还在运行队列中（queued 或 processing）
        if task.status in ("queued", "processing"):
            logger.info(f"Task {task_id} still {task.status}")
            return TikZGenerateResponse(
                task_id=str(task.id),
                status=task.status,
                tikz_code=None,
                preview_url=None,
                pdf_url=None,
                model_name=None,
                model_params=None,
                tex_url=None,
                message="Task is still running...",
                original_description=original_description,
                original_image_url=original_image_url,
                compile_log=None,
                dependency_missing=False,
                is_rework=bool(task.is_rework),
                rework_from_task_id=task.rework_from_task_id,
                rework_reason_type=task.rework_reason_type,
                rework_reason_text=task.rework_reason_text,
                allow_major_changes=bool(task.allow_major_changes),
                rework_attempt_index=task.rework_attempt_index,
                rework_max_attempts=task.rework_max_attempts,
            )

        # 3) 若任务失败/超时但仍需返回信息
        if task.status in ("failed", "timeout"):
            logger.info(f"Task {task_id} failed")
            error_msg = task.failed_reason or "Task failed"
            compile_log_for_failed = None
            compile_error_type = None
            compile_error_message = None
            compile_error_line_hint = None
            tikz_code = None
            try:
                result_stmt = select(GenerationResult).where(GenerationResult.task_id == task.id)
                result_res = await session.execute(result_stmt)
                result = result_res.scalars().first()
                if result:
                    tikz_code = result.tikz_code
                    compile_error_type = result.compile_error_type
                    compile_error_message = result.compile_error_message
                    compile_error_line_hint = result.compile_error_line_hint
                    if result.compile_log:
                        compile_log_for_failed = _first_nonempty_line(result.compile_log) or result.compile_log[:200]
                        if compile_log_for_failed:
                            error_msg = compile_log_for_failed
            except Exception as e:
                logger.debug(f"Failed to fetch compile log for failed task: {e}")

            # 失败场景也返回参数快照以便排查
            try:
                model_params = json.loads(task.parameters_json) if getattr(task, 'parameters_json', None) else None
            except Exception:
                model_params = None
            return TikZGenerateResponse(
                task_id=str(task.id),
                status="failed",
                tikz_code=tikz_code,
                preview_url=None,
                pdf_url=None,
                model_name=task.model_name,
                model_params=model_params,
                tex_url=None,
                message=error_msg,
                original_description=original_description,
                original_image_url=original_image_url,
                compile_log=_summarize_log(compile_log_for_failed) if compile_log_for_failed else None,
                dependency_missing=False,
                compile_error_type=compile_error_type,
                compile_error_message=compile_error_message or error_msg,
                compile_error_line_hint=compile_error_line_hint,
                is_rework=bool(task.is_rework),
                rework_from_task_id=task.rework_from_task_id,
                rework_reason_type=task.rework_reason_type,
                rework_reason_text=task.rework_reason_text,
                allow_major_changes=bool(task.allow_major_changes),
                rework_attempt_index=task.rework_attempt_index,
                rework_max_attempts=task.rework_max_attempts,
            )

        # 4) 若任务成功，获取实际结果
        result_stmt = select(GenerationResult).where(GenerationResult.task_id == task.id)
        result_res = await session.execute(result_stmt)
        result = result_res.scalars().first()

        logger.info(f"Fetched result for task {task_id}")

        if not result:
            # 正常情况下不会发生，但仍做保护
            return TikZGenerateResponse(
                task_id=str(task.id),
                status="processing",
                tikz_code=None,
                preview_url=None,
                pdf_url=None,
                model_name=None,
                tex_url=None,
                message="Task result not ready yet",
                original_description=original_description,
                original_image_url=original_image_url,
                compile_log=None,
                dependency_missing=False
            )

        # 处理预览和路径
        preview_path = result.post_process_log or result.pdf_path
        preview_url = _path_to_static_url(preview_path)
        # 对 outputs 目录的预览加版本参数：重新编译会覆盖同一路径文件，避免浏览器缓存旧内容
        if preview_url and preview_url.startswith(("/static/output/", "/static/outputs/")):
            preview_url = _append_cache_bust(preview_url, task.completed_at or task.created_at)
        pdf_url = _path_to_static_url(result.pdf_path) if result.pdf_path else None
        tex_path = _tex_path_for_task(task.id)
        tex_url = _path_to_static_url(tex_path) if tex_path.exists() else None
        compile_log_summary = _summarize_log(result.compile_log)
        dependency_missing = result and result.compile_log and ('Missing TeX compiler' in result.compile_log)

        # 成功场景也返回参数快照
        try:
            model_params = json.loads(task.parameters_json) if getattr(task, 'parameters_json', None) else None
        except Exception:
            model_params = None
        return TikZGenerateResponse(
            task_id=str(task.id),
            status=task.status,
            tikz_code=result.tikz_code,
            preview_url=preview_url,
            pdf_url=pdf_url,
            model_name=result.tikz_version,
            model_params=model_params,
            tex_url=tex_url,
            message="OK",
            original_description=original_description,
            original_image_url=original_image_url,
            compile_log=compile_log_summary,
            dependency_missing=bool(dependency_missing),
            compile_error_type=result.compile_error_type,
            compile_error_message=result.compile_error_message,
            compile_error_line_hint=result.compile_error_line_hint,
            is_rework=bool(task.is_rework),
            rework_from_task_id=task.rework_from_task_id,
            rework_reason_type=task.rework_reason_type,
            rework_reason_text=task.rework_reason_text,
            allow_major_changes=bool(task.allow_major_changes),
            rework_attempt_index=task.rework_attempt_index,
            rework_max_attempts=task.rework_max_attempts,
        )


async def rework_from_task(
    task_id: int,
    reason_type: str | None,
    reason_text: str | None,
    allow_major_changes: bool,
    max_rework_attempts: int | None,
    model_name: str | None,
    user,
) -> TikZGenerateResponse:
    """Create a rework task based on an existing task and schedule execution."""

    async with AsyncSessionLocal() as session:
        stmt = select(GenerationTask).where(GenerationTask.id == int(task_id))
        task_res = await session.execute(stmt)
        parent_task = task_res.scalars().first()

        if not parent_task:
            raise HTTPException(status_code=404, detail="Task not found")

        if getattr(user, "id", None) not in (parent_task.user_id, None) and getattr(user, "is_superuser", False) is False:
            raise HTTPException(status_code=403, detail="Not allowed to rework this task")

        result_stmt = select(GenerationResult).where(GenerationResult.task_id == parent_task.id)
        result_res = await session.execute(result_stmt)
        parent_result = result_res.scalars().first()

        original_description = parent_task.description
        original_image_url = None
        if parent_task.sketch_id:
            sketch_stmt = select(Sketch.file_path).where(Sketch.id == parent_task.sketch_id)
            sketch_res = await session.execute(sketch_stmt)
            sketch_path = sketch_res.scalars().first()
            if sketch_path:
                original_image_url = _safe_static_url(sketch_path)

        if not parent_result or not parent_result.tikz_code:
            raise HTTPException(status_code=400, detail="No TikZ code available to rework")

        # 计算第几次返工
        rework_count_stmt = select(GenerationTask).where(GenerationTask.rework_from_task_id == parent_task.id)
        reworks_res = await session.execute(rework_count_stmt)
        existing_reworks = len(reworks_res.scalars().all())
        attempt_index = existing_reworks + 1

        # 若父任务设置了返工上限，超过则拒绝
        parent_max = parent_task.rework_max_attempts
        if parent_max is not None and existing_reworks >= parent_max:
            raise HTTPException(status_code=400, detail=f"Rework limit reached ({parent_max}) for this task")

        # 确定新的上限：请求体优先，其次继承父任务
        effective_max = max_rework_attempts if max_rework_attempts is not None else parent_max

        # 确定使用的模型：如果指定了新模型，使用新模型；否则继承父任务模型
        effective_model_name = model_name if model_name else parent_task.model_name

        # 返工任务参数快照（使用确定的模型）
        try:
            default_params = {}
            if 'llava' in (effective_model_name or '').lower():
                default_params = {
                    "client": "llava",
                    "model": effective_model_name,
                    "max_tokens": 1024,
                    "temperature": 0.2,
                    "repetition_penalty": 1.05,
                }
            else:
                default_params = {
                    "client": "openai",
                    "model": (effective_model_name.replace('openai-', '') if effective_model_name.startswith('openai-') else effective_model_name),
                    "max_completion_tokens": 2000,
                    "temperature": 0.2,
                }
        except Exception:
            default_params = {}

        new_task = GenerationTask(
            user_id=parent_task.user_id,
            sketch_id=parent_task.sketch_id,
            status="queued",
            progress=0,
            model_name=effective_model_name,
            parameters_json=json.dumps(default_params, ensure_ascii=False),
            description=parent_task.description,
            is_rework=True,
            rework_from_task_id=parent_task.id,
            rework_reason_type=reason_type,
            rework_reason_text=reason_text,
            allow_major_changes=allow_major_changes,
            rework_max_attempts=effective_max,
            rework_attempt_index=attempt_index,
        )
        session.add(new_task)
        await session.commit()
        await session.refresh(new_task)

    asyncio.create_task(
        _execute_rework_task(
            new_task_id=new_task.id,
            reason_type=reason_type,
            reason_text=reason_text,
            allow_major_changes=allow_major_changes,
            max_rework_attempts=max_rework_attempts,
        )
    )

    return TikZGenerateResponse(
        task_id=str(new_task.id),
        status="queued",
        tikz_code=parent_result.tikz_code,
        preview_url=None,
        pdf_url=None,
        model_name=parent_task.model_name,
        model_params=default_params or None,
        tex_url=None,
        message="Rework task submitted",
            original_description=original_description,
            original_image_url=original_image_url,
        compile_log=None,
        dependency_missing=False,
        is_rework=True,
        rework_from_task_id=parent_task.id,
        rework_reason_type=reason_type,
        rework_reason_text=reason_text,
        allow_major_changes=allow_major_changes,
        rework_attempt_index=attempt_index,
        rework_max_attempts=effective_max,
    )


async def _execute_rework_task(
    new_task_id: int,
    reason_type: str | None,
    reason_text: str | None,
    allow_major_changes: bool,
    max_rework_attempts: int | None,
):
    from asyncio import to_thread

    async with AsyncSessionLocal() as session:
        stmt = select(GenerationTask).where(GenerationTask.id == int(new_task_id))
        task_res = await session.execute(stmt)
        task = task_res.scalars().first()

        if not task:
            return

        # 获取父任务与结果
        parent_stmt = select(GenerationTask).where(GenerationTask.id == task.rework_from_task_id)
        parent_res = await session.execute(parent_stmt)
        parent_task = parent_res.scalars().first()

        result_stmt = select(GenerationResult).where(GenerationResult.task_id == task.rework_from_task_id)
        result_res = await session.execute(result_stmt)
        parent_result = result_res.scalars().first()

        sketch_path = None
        if task.sketch_id:
            sketch_stmt = select(Sketch).where(Sketch.id == task.sketch_id)
            sketch_res = await session.execute(sketch_stmt)
            sketch_row = sketch_res.scalars().first()
            sketch_path = sketch_row.file_path if sketch_row else None

        task.status = "processing"
        task.started_at = _utcnow_aware()
        await session.commit()

    original_image = _load_image_as_rgb(_resolve_image_path(sketch_path)) if sketch_path else None

    generated_image = None
    if parent_result:
        preview_candidate = parent_result.post_process_log or parent_result.pdf_path
        generated_image = _load_image_as_rgb(_resolve_image_path(preview_candidate))

    pil_image = original_image

    compile_error_type = None
    compile_error_message = None
    compile_error_line_hint = None
    dependency_missing = False

    try:
        model_arg = task.model_name
        use_image_diff = generated_image is not None and original_image is not None
        vision_images: list[Image.Image] = []
        if use_image_diff:
            vision_images = [img for img in (original_image, generated_image) if img is not None]
        elif original_image is not None:
            vision_images = [original_image]

        image_compare_hint = None
        if use_image_diff:
            image_compare_hint = (
                "第一张图是用户原始草图，第二张图是上一版生成结果。"
                "请优先基于两张图的差异和用户返工说明修改 TikZ 代码。"
            )
        rework_prompt = _build_rework_prompt(
            original_description=parent_task.description if parent_task else None,
            previous_tikz=parent_result.tikz_code if parent_result else "",
            compile_log=parent_result.compile_log if parent_result else None,
            reason_type=reason_type,
            reason_text=reason_text,
            allow_major_changes=allow_major_changes,
            image_compare_hint=image_compare_hint,
        )

        # 返工同样按模型配置分发（openai / anthropic / local）
        provider_guess = infer_provider_from_model_name(model_arg)
        lookup_name = normalize_model_name_for_provider(provider_guess, model_arg) or model_arg

        model_cfg: ModelConfig | None = None
        async with AsyncSessionLocal() as session:
            stmt = (
                select(ModelConfig)
                .options(selectinload(ModelConfig.parameters))
                .where(or_(ModelConfig.model_name == lookup_name, ModelConfig.model_name == model_arg))
            )
            res = await session.execute(stmt)
            model_cfg = res.scalars().first()

        provider = (
            (getattr(model_cfg, "provider", None) or "").strip().lower()
            if model_cfg is not None
            else provider_guess
        ) or provider_guess
        provider = provider if provider in ("openai", "anthropic", "local") else provider_guess

        effective_name = (
            normalize_model_name_for_provider(provider, getattr(model_cfg, "model_name", None) if model_cfg else None)
            or normalize_model_name_for_provider(provider, model_arg)
            or model_arg
        )
        api_url = getattr(model_cfg, "api_url", None) if model_cfg else None

        caller_user_id = getattr(task, "user_id", None)
        api_key = await _get_user_provider_api_key(caller_user_id, provider)
        max_tokens = getattr(model_cfg, "max_tokens", None) if model_cfg else None
        temperature: float | None = getattr(model_cfg, "temperature", None) if model_cfg else None

        params = getattr(model_cfg, "parameters", None) if model_cfg else None
        if params:
            for p in params:
                if not isinstance(p, ModelParameter):
                    continue
                name = (p.parameter_name or "").strip().lower()
                if name == "temperature":
                    try:
                        temperature = float(p.parameter_value)
                    except Exception:
                        pass
                if name in ("max_tokens", "max_completion_tokens"):
                    try:
                        max_tokens = int(p.parameter_value)
                    except Exception:
                        pass

        if provider == "local":
            if effective_name and ("llava" in (effective_name or "").lower()):
                # LLaVA 分支：支持单图/多图（由 client 内部拼接）
                tikz_code_raw = await to_thread(
                    generate_llava_response,
                    rework_prompt,
                    None,
                    effective_name,
                    vision_images if vision_images else None,
                    int(max_tokens) if max_tokens else 1024,
                )
            else:
                raise HTTPException(status_code=400, detail=f"不支持的本地模型: {model_arg}")
        elif provider == "anthropic":
            if not api_key:
                raise HTTPException(status_code=400, detail="未配置 Claude API Key：请在个人设置中配置 Anthropic Key")
            claude_model = effective_name
            if claude_model.startswith("anthropic-"):
                claude_model = claude_model.replace("anthropic-", "", 1)
            tikz_code_raw = await to_thread(
                generate_claude_response,
                rework_prompt,
                None,
                claude_model,
                vision_images if vision_images else None,
                api_key,
                api_url,
                int(max_tokens) if max_tokens else 4096,
                float(temperature) if temperature is not None else 0.0,
            )
        else:
            if not api_key:
                raise HTTPException(status_code=400, detail="未配置 OpenAI API Key：请在个人设置中配置 OpenAI Key")
            openai_model = effective_name
            if openai_model.startswith("openai-"):
                openai_model = openai_model.replace("openai-", "", 1)
            tikz_code_raw = await to_thread(
                generate_openai_response,
                rework_prompt,
                None,
                openai_model,
                vision_images if vision_images else None,
                api_key,
                api_url,
                int(max_tokens) if max_tokens else 2000,
                float(temperature) if temperature is not None else 0.2,
            )

        tikz_code_raw = _extract_tikz_block(tikz_code_raw)
        if model_arg and ('llava' in (model_arg or '').lower()):
            tikz_code_raw = _ensure_tikzpicture_block_for_llava(tikz_code_raw)
        lines = [l.strip() for l in (tikz_code_raw or '').splitlines() if l.strip()]
        tikz_code_clean = "\n".join(lines)

        compile_result = await to_thread(compile_tikz_to_pdf, tikz_code_clean, str(OUTPUT_ROOT), f"task_{task.id}")
        compile_error_type = compile_result.get('error_type')
        compile_error_message = compile_result.get('error_message')
        compile_error_line_hint = compile_result.get('error_line_hint')
        dependency_missing = bool(compile_result.get('dependency_missing'))

        preview_path = compile_result.get('preview_svg_path') or compile_result.get('preview_png_path')
        compile_log = compile_result.get('log') or ''

        async with AsyncSessionLocal() as session:
            stmt = select(GenerationTask).where(GenerationTask.id == int(task.id))
            task_res = await session.execute(stmt)
            task_row = task_res.scalars().first()

            result = GenerationResult(
                task_id=task_row.id,
                tikz_code=tikz_code_clean,
                tikz_version=model_arg,
                compile_status=('success' if compile_result.get('success') else 'failed'),
                compile_log=compile_log,
                compile_error_type=compile_error_type,
                compile_error_message=compile_error_message,
                compile_error_line_hint=compile_error_line_hint,
                post_process_status='success' if preview_path else ('partial' if compile_result.get('success') else 'pending'),
                post_process_log=preview_path or ''
            )
            if compile_result.get('pdf_path'):
                result.pdf_path = compile_result.get('pdf_path')

            session.add(result)

            task_row.progress = 100
            task_row.status = 'success' if (compile_result.get('success') or dependency_missing) else 'failed'
            task_row.completed_at = _utcnow_aware()
            if not compile_result.get('success') and not dependency_missing:
                task_row.failed_reason = compile_error_message or _first_nonempty_line(compile_log) or 'Compilation failed'

            await session.commit()

    except Exception as e:
        try:
            async with AsyncSessionLocal() as session:
                stmt = select(GenerationTask).where(GenerationTask.id == int(task.id))
                task_res = await session.execute(stmt)
                task_row = task_res.scalars().first()
                if task_row:
                    task_row.status = 'failed'
                    task_row.failed_reason = str(e)
                    task_row.completed_at = _utcnow_aware()
                    await session.commit()
        except Exception:
            logger.exception("Failed updating DB during rework exception")
        logger.exception(f"Rework task {task.id} failed: {e}")
