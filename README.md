# TikZify 本地运行指南

本指南涵盖后端（FastAPI + Uvicorn）与前端（Vue 3）在本地的启动步骤，以及必备依赖说明。请按顺序执行，确保后端先于前端启动。

## 环境准备

- Python 3.11+（建议）
- Node.js 18+（建议）
- TeX 发行版：`pdflatex` 可用（TeX Live / MiKTeX）
- 预览工具：`pdftocairo`（Poppler），或可选 `pdf2svg`
- Redis（可选，用于 Celery 异步任务；未开启 Celery 时可忽略）

## 后端启动（FastAPI）

```powershell
cd d:\Projects\educoder\TikZify\src

# 1) 创建并激活虚拟环境
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2) 安装依赖
pip install --upgrade pip
pip install -r requirements.txt

# 3) 配置环境变量（可选，将其写入 .env）
# setx DATABASE_URL "sqlite+aiosqlite:///./tikzify.db"  # 默认已在 config 中

# 4) 启动后端（开发模式热重载）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

说明与注意：

- 默认使用 SQLite，文件位于 `src/tikzify.db`。切换到 PostgreSQL 时修改 `DATABASE_URL`。
- 静态文件目录：`src/app/static/uploads`（上传）、`src/app/static/output`（编译输出）。
- **项目已启用 Celery 异步任务队列**，需要先启动 Redis 和 Celery Worker（见下方 Celery 启动步骤）。
- 编译 TikZ 需要系统已安装 `pdflatex`；SVG 预览优先使用 `pdftocairo`。

## Celery 异步任务启动（必需）

项目使用 Celery + Redis 进行后台任务管理，需按以下顺序启动：

### 1. 启动 Redis（Docker 方式，推荐）

```powershell
# 拉取并启动 Redis 容器（数据持久化到命名卷）
docker run -d --name redis -p 6379:6379 -v tikzify-redis:/data redis:7-alpine

# 验证 Redis 运行正常
docker exec -it redis redis-cli ping  # 预期返回 PONG
```

**备选方案（WSL Ubuntu）：**
```bash
sudo apt update && sudo apt install -y redis-server
sudo service redis-server start
redis-cli ping
```

### 2. 配置 Redis 连接（可选）

默认已在 `src/app/core/config.py` 配置 `localhost:6379`，如需修改可在 `src/.env` 添加：

```env
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1
```

### 3. 启动 Celery Worker（Windows 必须使用 --pool=solo）

```powershell
# 进入 src 目录并激活虚拟环境
cd d:\Projects\educoder\TikZify\src
.venv\Scripts\Activate.ps1

# 启动 Celery Worker（保持此终端运行）
celery -A app.celery_app worker --loglevel=info --pool=solo
```

**注意：**
- Windows 平台必须使用 `--pool=solo` 参数。
- 必须在 `src` 目录下运行，确保能导入 `app` 模块。
- Worker 启动后会显示已注册的任务列表，包括 `generate_tikz_task`。

### 4. 启动后端 API（新终端）

```powershell
cd d:\Projects\educoder\TikZify\src
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Celery 常用命令

```powershell
# 查看 Redis 容器状态
docker ps

# 查看 Redis 日志
docker logs -f redis

# 停止/启动/重启 Redis
docker stop redis
docker start redis
docker restart redis

# 停止 Celery Worker（前台运行时按 Ctrl+C）
# 后台运行时使用 Stop-Job（如使用 Start-Job 启动）
```

## 前端启动（Vue 3）

```powershell
cd d:\Projects\educoder\TikZify\frontend

# 1) 安装依赖
npm install

# 2) 启动开发服务器
npm run dev

# 访问地址
# http://localhost:3000
```

API 地址配置：

- 默认指向 `http://localhost:8000/api/v1`。如需修改，在 `frontend/.env` 添加：

```
VUE_APP_API_BASE_URL=http://localhost:8000/api/v1
```

## 常见问题排查

- `pdflatex` 未找到：请安装 TeX Live 或 MiKTeX，并确保其 `bin` 目录在 PATH。
- SVG 预览缺失：安装 Poppler（提供 `pdftocairo`）。
- 在线模型调用失败：请先在前端页面 “API Key” 中为当前账号配置密钥（`/api-keys`）。
- 登录/注册接口报错：检查后端是否在 8000 端口运行，或前端 `.env` 中的 API 地址是否正确。

## 目录速览

- `src/`：后端代码（FastAPI）
- `frontend/`：前端代码（Vue 3）
- `docker-compose.yml` / `Dockerfile`：容器化配置