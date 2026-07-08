#!/bin/bash

# TikZify 监控脚本（小规模方案）

echo "=========================================="
echo "TikZify 系统监控 - $(date)"
echo "=========================================="

echo ""
echo "📊 Docker 容器状态:"
echo "=========================================="
docker-compose ps

echo ""
echo "💾 磁盘使用率:"
echo "=========================================="
df -h | grep -E "^/|Available"

echo ""
echo "🧠 内存使用率:"
echo "=========================================="
free -h

echo ""
echo "⚡ CPU 使用率:"
echo "=========================================="
top -bn1 | grep "Cpu(s)" | awk '{print "使用率: " $2}'

echo ""
echo "🗄️ 数据库连接数:"
echo "=========================================="
docker exec tikzify-db psql -U tikzgen -d tikzgen -c \
  "SELECT count(*) as connections FROM pg_stat_activity;" 2>/dev/null || echo "无法连接"

echo ""
echo "🔴 Redis 内存使用:"
echo "=========================================="
docker exec tikzify-redis redis-cli INFO memory 2>/dev/null | grep -E "used_memory_human|maxmemory_human" || echo "无法连接"

echo ""
echo "📝 最近错误日志:"
echo "=========================================="
docker-compose logs --tail=20 backend 2>/dev/null | grep -i error || echo "无错误"

echo ""
echo "⏱️ Celery 任务队列:"
echo "=========================================="
docker exec tikzify-celery celery -A app.celery_app inspect active 2>/dev/null || echo "无法连接"

echo ""
echo "✅ 健康检查:"
echo "=========================================="
curl -s http://localhost:8000/api/v1/health | python3 -m json.tool 2>/dev/null || echo "后端未响应"

echo ""
echo "=========================================="
echo "监控完成"
echo "=========================================="
