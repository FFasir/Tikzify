#!/bin/bash

# TikZify 一键启动脚本
# 用于快速启动本地开发环境

set -e  # 遇到错误立即退出

echo "================================"
echo "TikZify 一键启动脚本"
echo "================================"
echo ""

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 兼容：不同平台/安装方式下命令名称可能不同
detect_python() {
    if command -v python3 &> /dev/null; then
        echo "python3"
    elif command -v python &> /dev/null; then
        echo "python"
    else
        echo ""
    fi
}

activate_venv() {
    # Linux/macOS: venv/bin/activate
    if [ -f "venv/bin/activate" ]; then
        # shellcheck disable=SC1091
        source "venv/bin/activate"
        return 0
    fi
    # Windows (Git Bash): venv/Scripts/activate
    if [ -f "venv/Scripts/activate" ]; then
        # shellcheck disable=SC1091
        source "venv/Scripts/activate"
        return 0
    fi
    echo -e "${RED}❌ 未找到虚拟环境激活脚本（venv/bin/activate 或 venv/Scripts/activate）${NC}"
    return 1
}

compose_up() {
    # Docker Compose v2: docker compose
    if docker compose version &> /dev/null; then
        docker compose up --build
        return
    fi
    # Docker Compose v1: docker-compose
    if command -v docker-compose &> /dev/null; then
        docker-compose up --build
        return
    fi
    echo -e "${RED}❌ 未找到 Docker Compose（请安装 docker compose 插件或 docker-compose）${NC}"
    exit 1
}

detect_conda() {
    if command -v conda &> /dev/null; then
        return 0
    fi
    return 1
}

in_conda_env() {
    # CONDA_PREFIX 在激活 conda 环境时会存在
    if [ -n "${CONDA_PREFIX:-}" ] || [ -n "${CONDA_DEFAULT_ENV:-}" ]; then
        return 0
    fi
    return 1
}

ensure_backend_env() {
    # 优先：如果当前已经激活 conda 环境，就直接用
    if in_conda_env; then
        BACKEND_RUN_PREFIX=()
        return 0
    fi

    # 次优：如果有 conda，但没激活，则提示输入 env 名，使用 conda run
    if detect_conda; then
        echo -e "${YELLOW}检测到 conda，但当前未激活环境。${NC}"
        read -p "请输入用于启动后端的 conda 环境名（例如 base 或 tikzify）：" CONDA_ENV_NAME
        if [ -z "${CONDA_ENV_NAME:-}" ]; then
            echo -e "${RED}❌ 未输入 conda 环境名${NC}"
            return 1
        fi
        BACKEND_RUN_PREFIX=(conda run -n "$CONDA_ENV_NAME" --no-capture-output)
        return 0
    fi

    # 兜底：没有 conda，则使用 venv
    BACKEND_RUN_PREFIX=()
    return 0
}

# 检查 src/.env 文件（可选）
# 在线模型 API Key 不再从 .env/环境变量读取；请在前端页面“API Key”中为当前账号配置。
if [ ! -f "src/.env" ]; then
    echo -e "${YELLOW}⚠️  提示: src/.env 文件不存在（可选）${NC}"
    echo "将创建一个空的 src/.env 作为占位（不包含任何 API Key）。"
    mkdir -p src
    cat > src/.env << 'EOF'
# TikZify backend config (optional)
# Online model API keys are configured per-user via the UI (/api-keys), not via env/.env.
EOF
fi

echo -e "${BLUE}选择启动方式：${NC}"
echo "1) Docker 方式（推荐，一键启动）"
echo "2) 本地开发方式（前端+后端分别启动）"
echo "3) 仅启动后端"
echo "4) 仅启动前端"
echo ""
read -p "请选择 (1-4): " choice

case $choice in
    1)
        echo ""
        echo -e "${GREEN}🐳 使用 Docker 启动...${NC}"
        echo ""
        
        # 检查 Docker
        if ! command -v docker &> /dev/null; then
            echo -e "${RED}❌ Docker 未安装${NC}"
            echo "请先安装 Docker: https://www.docker.com/get-started"
            exit 1
        fi
        
        echo "正在构建并启动容器..."
        compose_up
        ;;
        
    2)
        echo ""
        echo -e "${GREEN}🚀 启动本地开发环境...${NC}"
        echo ""
        
        # 检查 Python
        PYTHON_BIN=$(detect_python)
        if [ -z "$PYTHON_BIN" ]; then
            echo -e "${RED}❌ Python 未安装${NC}"
            exit 1
        fi
        
        # 检查 Node.js
        if ! command -v node &> /dev/null; then
            echo -e "${RED}❌ Node.js 未安装${NC}"
            exit 1
        fi
        
        # 安装后端依赖
        echo -e "${BLUE}📦 检查后端依赖...${NC}"
        cd src
        ensure_backend_env
        if [ ${#BACKEND_RUN_PREFIX[@]} -gt 0 ]; then
            "${BACKEND_RUN_PREFIX[@]}" python -m pip install -q -r requirements.txt
        elif in_conda_env; then
            python -m pip install -q -r requirements.txt
        else
            if [ ! -d "venv" ]; then
                echo "创建虚拟环境..."
                "$PYTHON_BIN" -m venv venv
            fi
            activate_venv
            python -m pip install -q -r requirements.txt
        fi
        cd ..
        
        # 安装前端依赖
        echo -e "${BLUE}📦 检查前端依赖...${NC}"
        cd frontend
        if [ ! -d "node_modules" ]; then
            echo "安装前端依赖（首次运行可能需要几分钟）..."
            npm install
        fi
        cd ..
        
        echo ""
        echo -e "${GREEN}✅ 准备完成！${NC}"
        echo ""
        echo "正在启动服务..."
        echo ""
        echo -e "${YELLOW}后端将在: http://localhost:8000${NC}"
        echo -e "${YELLOW}前端将在: http://localhost:5173${NC}"
        echo -e "${YELLOW}API文档: http://localhost:8000/docs${NC}"
        echo ""
        echo "按 Ctrl+C 停止所有服务"
        echo ""
        sleep 2
        
        # 启动后端（后台）
        cd src
        if [ ${#BACKEND_RUN_PREFIX[@]} -gt 0 ]; then
            "${BACKEND_RUN_PREFIX[@]}" python -m uvicorn app.main:app --reload --port 8000 &
        elif in_conda_env; then
            python -m uvicorn app.main:app --reload --port 8000 &
        else
            activate_venv
            python -m uvicorn app.main:app --reload --port 8000 &
        fi
        BACKEND_PID=$!
        cd ..
        
        # 等待后端启动
        echo "等待后端启动..."
        sleep 3
        
        # 启动前端（前台）
        cd frontend
        npm run dev &
        FRONTEND_PID=$!
        cd ..
        
        # 等待用户中断
        trap "echo ''; echo '正在停止服务...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
        
        wait
        ;;
        
    3)
        echo ""
        echo -e "${GREEN}🔧 仅启动后端...${NC}"
        echo ""
        
        cd src

        PYTHON_BIN=$(detect_python)
        if [ -z "$PYTHON_BIN" ]; then
            echo -e "${RED}❌ Python 未安装${NC}"
            exit 1
        fi
        
        # 检查并安装依赖（优先 conda，其次 venv）
        ensure_backend_env
        echo "安装依赖..."
        if [ ${#BACKEND_RUN_PREFIX[@]} -gt 0 ]; then
            "${BACKEND_RUN_PREFIX[@]}" python -m pip install -q -r requirements.txt
        elif in_conda_env; then
            python -m pip install -q -r requirements.txt
        else
            if [ ! -d "venv" ]; then
                echo "创建虚拟环境..."
                "$PYTHON_BIN" -m venv venv
            fi
            activate_venv
            python -m pip install -q -r requirements.txt
        fi
        
        echo ""
        echo -e "${GREEN}✅ 启动后端服务...${NC}"
        echo -e "${YELLOW}访问: http://localhost:8000${NC}"
        echo -e "${YELLOW}API文档: http://localhost:8000/docs${NC}"
        echo ""
        
        if [ ${#BACKEND_RUN_PREFIX[@]} -gt 0 ]; then
            "${BACKEND_RUN_PREFIX[@]}" python -m uvicorn app.main:app --reload --port 8000
        elif in_conda_env; then
            python -m uvicorn app.main:app --reload --port 8000
        else
            python -m uvicorn app.main:app --reload --port 8000
        fi
        ;;
        
    4)
        echo ""
        echo -e "${GREEN}🎨 仅启动前端...${NC}"
        echo ""
        
        cd frontend
        
        # 检查并安装依赖
        if [ ! -d "node_modules" ]; then
            echo "安装依赖（首次运行可能需要几分钟）..."
            npm install
        fi
        
        echo ""
        echo -e "${GREEN}✅ 启动前端服务...${NC}"
        echo -e "${YELLOW}访问: http://localhost:5173${NC}"
        echo ""
        echo -e "${YELLOW}注意: 确保后端服务已在 http://localhost:8000 运行${NC}"
        echo ""
        
        npm run dev
        ;;
        
    *)
        echo -e "${RED}无效的选择${NC}"
        exit 1
        ;;
esac
