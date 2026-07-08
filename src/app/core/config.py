from pydantic_settings import BaseSettings
from pathlib import Path


_SRC_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

class Settings(BaseSettings):
    PROJECT_NAME: str = "TikZ Generator"
    DEBUG: bool = True

    SECRET_KEY: str = "your_secret_key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 7天（避免长时间任务执行期间token过期）

    # 注册邮箱验证码
    REGISTRATION_CAPTCHA_EXPIRE_MINUTES: int = 10

    # 是否强制使用 SMTP 真实发送注册验证码。
    # - True：未配置 SMTP 或发送失败将报错
    # - False：允许在 DEBUG 下返回验证码用于开发
    REGISTRATION_CAPTCHA_FORCE_SMTP: bool = True

    # SMTP
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    # 465 通常是 SMTP over SSL；587 通常是 STARTTLS
    SMTP_USE_SSL: bool = False
    SMTP_TIMEOUT_SECONDS: int = 20
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM: str | None = None

    # 前端地址（用于生成邮件里的重置链接）。
    # 例如开发环境："http://localhost:3000"；生产环境："https://your-domain.com"
    FRONTEND_BASE_URL: str | None = None

    # 忘记密码邮件是否强制要求 SMTP。
    # - True：未配置 SMTP 则接口返回 500（不区分邮箱是否存在）
    # - False：在未配置 SMTP 时仅在 DEBUG 下返回 reset_link 用于开发调试
    PASSWORD_RESET_FORCE_SMTP: bool = True

    # 忘记密码时是否验证邮箱存在性并给出明确提示。
    # - False（推荐）：统一返回成功，避免用户枚举攻击（安全最佳实践）
    # - True：邮箱不存在时返回 404 错误，用户体验更好但安全性降低
    PASSWORD_RESET_CHECK_EMAIL_EXISTS: bool = False

    # 注意：本项目的模型调用密钥仅允许从“用户个人 API Key 配置”读取（user_provider_keys）。
    # 不再支持通过环境变量/.env 注入 OpenAI/Anthropic 等在线模型 API Key。

    # 数据库
    # 使用异步驱动：PostgreSQL用asyncpg，SQLite用aiosqlite
    # 默认使用SQLite（开发环境），生产环境可改为PostgreSQL
    DATABASE_URL: str = "sqlite+aiosqlite:///./tikzify.db"

    # Optional admin seeding on startup (recommended for first-time deployments).
    # To enable, set INIT_ADMIN_ENABLED=true and provide INIT_ADMIN_PASSWORD.
    INIT_ADMIN_ENABLED: bool = False
    INIT_ADMIN_USERNAME: str = "admin"
    INIT_ADMIN_EMAIL: str = "admin@tikzify.com"
    INIT_ADMIN_PASSWORD: str | None = None

    model_config = {
        # 固定读取 src/.env，避免根目录 .env 意外覆盖、以及同名变量在多个 .env 中重复定义
        "env_file": str(_SRC_ENV_FILE),
        "env_file_encoding": "utf-8",
        # 兼容历史/遗留环境变量：多余的 env 配置将被忽略。
        # （项目已改为仅从用户个人 API Key 配置读取在线模型密钥。）
        "extra": "ignore",
    }
    
    BASE_DIR: Path = Path(__file__).resolve().parents[1]

    #文件路径
    UPLOAD_DIR: Path = BASE_DIR / "static" / "uploads"
    OUTPUT_DIR: Path = BASE_DIR / "static" / "output"
    LOG_DIR: Path = BASE_DIR / "logs"

    # Celery
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/1"

settings = Settings()