#!/bin/bash
set -e

# -----------------------------
# 1. 清理旧代理
# -----------------------------
unset http_proxy
unset https_proxy
unset ftp_proxy
unset all_proxy
unset no_proxy
echo "Cleared old proxy environment variables."

# -----------------------------
# 2. 设置新的代理
# -----------------------------
WIN_IP="10.68.117.254"
HTTP_PORT="7890"
SOCKS_PORT="7891"

export http_proxy="http://${WIN_IP}:${HTTP_PORT}"
export https_proxy="http://${WIN_IP}:${HTTP_PORT}"
export ftp_proxy="http://${WIN_IP}:${HTTP_PORT}"
export all_proxy="socks5://${WIN_IP}:${SOCKS_PORT}"
export no_proxy="localhost,127.0.0.1"

echo "Set new proxy environment variables:"
echo "HTTP_PROXY=$http_proxy"
echo "HTTPS_PROXY=$https_proxy"
echo "ALL_PROXY=$all_proxy"

# -----------------------------
# 3. 测试网络
# -----------------------------
echo "Testing network connectivity to Docker Hub..."
if curl -I https://hub.docker.com --max-time 10 >/dev/null 2>&1; then
    echo "Network test passed."
else
    echo "Network test failed. Check IP/port or VPN."
    exit 1
fi

# -----------------------------
# 4. 构建 Docker 镜像
# -----------------------------
echo "Building TikZify Docker image..."
docker-compose build

echo "Build finished. You can now run: docker-compose up"
