# TikZify Docker 部署指南

本文档介绍如何使用 Docker 部署 TikZify 应用。

## 前置要求

- Docker 20.10+
- Docker Compose 2.0+

如需使用在线模型，请在用户登录后通过前端页面 “API Key”（`/api-keys`）为当前账号配置密钥。

## 快速开始

### 1. 配置环境变量

创建并编辑 `src/.env` 文件，至少设置：
- `SECRET_KEY`: 随机生成的 32+ 字符密钥

说明：本项目不再通过系统环境变量或 `.env` 提供第三方模型的全局 API Key；在线模型密钥需在登录后通过 `/api-keys` 按账号配置。

生成随机密钥（PowerShell）：
```powershell
[Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Maximum 256 }))
```

### 2. 构建并启动

```bash
# 构建镜像（首次约需 20-30 分钟，下载 TeX Live）
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

### 3. 验证部署

等待容器启动（约 30 秒），然后测试：

```bash
# 健康检查
curl http://localhost:8000/api/v1/health

# 登录获取 token
curl -X POST "http://localhost:8000/api/v1/user/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"test1","password":"Aa1@aaaa"}'

# 生成 TikZ（使用上面返回的 token）
curl -X POST "http://localhost:8000/api/v1/sketch/generate" \
  -H "Authorization: Bearer <your-token>" \
  -F "description=简单的正弦函数图像" \
  -F "model_name=openai-gpt-4o-mini" \
  -F "file=@/path/to/image.png"
```

访问 API 文档：http://localhost:8000/docs

## 生产环境部署

### 方案 A: 使用 Docker Hub

```bash
# 1. 构建并打标签
docker build -t your-dockerhub-username/tikzify:latest .

# 2. 推送到 Docker Hub
docker login
docker push your-dockerhub-username/tikzify:latest

# 3. 在服务器上拉取运行
ssh user@your-server
docker pull your-dockerhub-username/tikzify:latest
docker run -d \
  --name tikzify \
  -p 8000:8000 \
  --env-file .env \
  -v /path/to/data:/app/data \
  -v /path/to/static:/app/static \
  --restart unless-stopped \
  your-dockerhub-username/tikzify:latest
```

### 方案 B: 直接在服务器构建

```bash
# 1. 上传代码到服务器
git clone your-repo
cd TikZify

# 2. 配置环境变量
mkdir -p src
touch src/.env
nano src/.env  # 编辑配置（至少设置 SECRET_KEY）

# 3. 启动
docker-compose up -d
```

### PostgreSQL（Docker 默认启用）

当前 `docker-compose.yml` 已默认包含 PostgreSQL 服务，并且后端容器会优先使用 Postgres（通过容器内环境变量覆盖 `src/.env` 里的 `DATABASE_URL`）。

默认数据库配置（可在 `docker-compose.yml` 修改）：
- user: `tikzgen`
- password: `tikzgen_password`
- db: `tikzgen`

如果你希望在 Docker 中仍然使用 SQLite：
- 删除/注释 `tikzify` 服务中的 `DATABASE_URL=postgresql+asyncpg://...`
- 并移除 `postgres` 服务

#### 从 SQLite 迁移到 PostgreSQL（可选）

如果你之前已经在本地 SQLite（例如 `src/dev.db`）里跑过，想把数据迁移到 Postgres：

1) 启动 Postgres（docker）：
```bash
docker-compose up -d postgres
```

2) 在 `src` 目录运行迁移脚本（宿主机运行，连到 localhost:5432）：
```powershell
cd src
python scripts/migrate_sqlite_to_postgres.py `
  --sqlite-url "sqlite:///./dev.db" `
  --postgres-url "postgresql+psycopg2://tikzgen:tikzgen_password@localhost:5432/tikzgen" `
  --mode replace
```

注意：云端部署默认不会对外暴露 Postgres 的 5432 端口；如需在宿主机直连数据库做迁移/调试，可临时在 `docker-compose.yml` 为 postgres 加回端口映射。

迁移完成后，启动后端容器即可使用 Postgres 数据。

### 配置 Nginx 反向代理

创建 `/etc/nginx/sites-available/tikzify`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    client_max_body_size 20M;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /path/to/TikZify/src/static/;
        expires 1d;
        add_header Cache-Control "public, immutable";
    }
}
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/tikzify /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

添加 HTTPS（推荐）：
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## 常用命令

```bash
# 查看运行状态
docker-compose ps

# 查看日志
docker-compose logs -f tikzify

# 重启服务
docker-compose restart

# 停止服务
docker-compose down

# 停止并删除数据卷
docker-compose down -v

# 进入容器调试
docker-compose exec tikzify bash

# 更新应用
git pull
docker-compose build
docker-compose up -d
```

## 性能优化

### 1. 减小镜像体积

生产环境可以使用精简的 TeX Live scheme：

修改 `Dockerfile`：
```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends \
    texlive-latex-base \
    texlive-latex-extra \
    texlive-pictures \
    poppler-utils \
    pdf2svg \
    && rm -rf /var/lib/apt/lists/*
```

镜像大小从 ~8GB 降至 ~2GB。

### 2. 启用多工作进程

修改 `Dockerfile` 的 CMD：
```dockerfile
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### 3. 添加缓存层

使用 Redis 缓存生成结果：
```yaml
services:
  redis:
    image: redis:7-alpine
    restart: unless-stopped
```

## 故障排查

### 容器启动失败

```bash
# 查看详细日志
docker-compose logs tikzify

# 检查环境变量
docker-compose exec tikzify env | grep API_KEY

# 测试 TeX 安装
docker-compose exec tikzify pdflatex --version
```

### 编译失败

```bash
# 进入容器检查 TeX
docker-compose exec tikzify bash
pdflatex --version
which pdftocairo
which pdf2svg

# 测试手动编译
cd /app/static/output
pdflatex task_1.tex
```

### 数据库问题

```bash
# SQLite 检查
docker-compose exec tikzify python -c "from app.database import engine; print(engine.url)"

# 如果使用 PostgreSQL，检查连接
docker-compose exec tikzify python -c "import asyncpg; print('OK')"
```

## 备份与恢复

### 备份

```bash
# 备份数据库和静态文件
tar -czf backup-$(date +%Y%m%d).tar.gz \
  src/dev.db \
  src/static/uploads \
  src/static/output

# 或者备份整个数据卷
docker run --rm \
  -v tikzify_postgres_data:/data \
  -v $(pwd):/backup \
  alpine tar -czf /backup/db-backup.tar.gz /data
```

### 恢复

```bash
# 解压备份
tar -xzf backup-20231202.tar.gz

# 重启服务
docker-compose restart
```

## 监控

使用 Docker stats 监控资源使用：
```bash
docker stats tikzify-app
```

集成 Prometheus + Grafana（可选）：
```yaml
services:
  prometheus:
    image: prom/prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    ports:
      - "9090:9090"
```

## 安全建议

1. **不要在生产环境使用 DEBUG=True**
2. **使用强密码和复杂的 SECRET_KEY**
3. **限制 API 访问频率**（可在 Nginx 配置 rate limiting）
4. **定期更新依赖**：`docker-compose build --no-cache`
5. **使用 HTTPS**（通过 Nginx + Certbot）
6. **限制容器资源**：
   ```yaml
   services:
     tikzify:
       deploy:
         resources:
           limits:
             cpus: '2'
             memory: 4G
   ```

## 许可证

参见主项目 README.md
