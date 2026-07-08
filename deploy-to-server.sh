#!/bin/bash

# TikZify 华为云新加坡部署脚本
# 适用于：s7.large.2 (2核 4GB)

set -e

echo "=========================================="
echo "TikZify 部署脚本 - 华为云新加坡"
echo "=========================================="

# 1. 更新系统
echo "[1/8] 更新系统..."
sudo apt-get update
sudo apt-get upgrade -y

# 2. 安装基础工具
echo "[2/8] 安装基础工具..."
sudo apt-get install -y curl wget git vim htop net-tools

# 3. 安装 Docker
echo "[3/8] 安装 Docker..."
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
    sudo usermod -aG docker $USER
    rm get-docker.sh
    echo "Docker 安装完成"
else
    echo "Docker 已安装，跳过"
fi

# 4. 安装 Docker Compose
echo "[4/8] 安装 Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    sudo curl -L "https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    echo "Docker Compose 安装完成"
else
    echo "Docker Compose 已安装，跳过"
fi

# 5. 克隆项目（需要先配置 GitHub）
echo "[5/8] 准备项目目录..."
cd /home/shao
if [ ! -d "tikzify" ]; then
    echo "请手动上传项目文件，或配置 Git"
    mkdir -p tikzify
else
    echo "项目目录已存在"
fi

# 6. 创建必要的目录
echo "[6/8] 创建必要的目录..."
cd /home/shao/tikzify
mkdir -p src/app/static/uploads
mkdir -p src/app/static/outputs
mkdir -p logs

# 7. 配置环境变量
echo "[7/8] 配置环境变量..."
if [ ! -f "src/.env" ]; then
    cat > src/.env << 'ENVEOF'
# 数据库配置
DATABASE_URL=postgresql+asyncpg://tikzgen:tikzgen_password@postgres:5432/tikzgen

# 密钥配置（需要修改）
SECRET_KEY=$(openssl rand -hex 32)
DEBUG=false
PROJECT_NAME=TikZify

# Celery & Redis
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/1

# AI API 密钥（必须填写）
ANTHROPIC_API_KEY=sk-ant-your-key-here

# 可选：其他 API
# OPENAI_API_KEY=sk-your-key-here
# GOOGLE_API_KEY=your-key-here
ENVEOF
    echo "✅ 环境变量文件已创建：src/.env"
    echo "⚠️  请编辑 src/.env 填写 API 密钥！"
else
    echo "环境变量文件已存在，跳过创建"
fi

# 8. 显示下一步
echo ""
echo "=========================================="
echo "✅ 基础环境准备完成！"
echo "=========================================="
echo ""
echo "接下来需要手动操作："
echo ""
echo "1. 上传项目文件到服务器"
echo "   scp -r -i ~/.ssh/tikzify-key.pem ./TikZify shao@服务器IP:/home/shao/tikzify"
echo ""
echo "2. 编辑环境变量"
echo "   nano /home/shao/tikzify/src/.env"
echo "   填写 ANTHROPIC_API_KEY"
echo ""
echo "3. 构建并启动服务"
echo "   cd /home/shao/tikzify"
echo "   docker-compose build"
echo "   docker-compose up -d"
echo ""
echo "4. 查看服务状态"
echo "   docker-compose ps"
echo "   docker-compose logs -f backend"
echo ""
