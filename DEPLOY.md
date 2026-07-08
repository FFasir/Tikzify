# TikZify 华为云新加坡部署指南

## 🚀 快速开始

### 步骤 1：连接到服务器

```powershell
# Windows PowerShell
ssh -i C:\Users\shao\.ssh\tikzify-key.pem shao@你的服务器IP
```

### 步骤 2：在服务器上运行部署脚本

```bash
# 下载部署脚本
curl -O https://raw.githubusercontent.com/your-repo/tikzify/main/deploy-to-server.sh

# 或者手动创建
nano deploy-to-server.sh
# 粘贴脚本内容

# 给予执行权限
chmod +x deploy-to-server.sh

# 运行脚本
./deploy-to-server.sh
```

### 步骤 3：上传项目文件

在本地 PowerShell 执行：

```powershell
# 从本地上传项目到服务器
scp -i C:\Users\shao\.ssh\tikzify-key.pem -r "C:\Users\shao\Desktop\基于大模型的 TikZ 代码自动生成系统\TikZify" shao@你的服务器IP:/home/shao/

# 或使用 WinSCP 图形界面上传
```

### 步骤 4：配置环境变量

```bash
# 在服务器上编辑 .env
cd /home/shao/tikzify
nano src/.env

# 必须填写的配置：
# ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
# SECRET_KEY=已自动生成

# 按 Ctrl+X，然后 Y，回车保存
```

### 步骤 5：启动服务

```bash
cd /home/shao/tikzify

# 构建 Docker 镜像
docker-compose build

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
```

### 步骤 6：验证部署

```bash
# 检查健康状态
curl http://localhost:8000/api/v1/health

# 访问 API 文档
# 浏览器打开：http://你的服务器IP:8000/docs
```

## 📋 常用命令

```bash
# 查看所有容器
docker-compose ps

# 查看日志
docker-compose logs -f backend
docker-compose logs -f celery

# 重启服务
docker-compose restart

# 停止服务
docker-compose down

# 更新代码后重新部署
git pull
docker-compose build
docker-compose up -d

# 查看资源使用
docker stats
```

## 🔧 故障排查

### 服务无法启动

```bash
# 查看详细日志
docker-compose logs backend

# 检查端口占用
sudo netstat -tlnp | grep 8000

# 检查磁盘空间
df -h
```

### API 调用失败

```bash
# 检查环境变量
cat src/.env | grep API_KEY

# 测试 API 连接
docker exec tikzify-app curl https://api.anthropic.com/v1/health
```

### 内存不足

```bash
# 查看内存使用
free -h

# 重启占用内存多的服务
docker-compose restart celery
```

## 🌐 配置域名（可选）

```bash
# 安装 Nginx
sudo apt install nginx

# 配置反向代理
sudo nano /etc/nginx/sites-available/tikzify

# 添加配置...

# 启用 HTTPS
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```
