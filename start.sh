#!/bin/bash
# Langfuse 快速启动脚本

set -e

echo "🚀 Langfuse Docker 部署快速启动"
echo "================================"

# 检查 Docker 和 Docker Compose
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装，请先安装 Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose 未安装，请先安装 Docker Compose"
    exit 1
fi

# 检查环境文件
if [ ! -f ".env" ]; then
    echo "📋 创建环境配置文件..."
    cp .env.example .env
    echo "⚠️  请编辑 .env 文件并设置以下关键配置:"
    echo "   - NEXTAUTH_SECRET (必须设置)"
    echo "   - ENCRYPTION_KEY (必须设置)"
    echo "   - 数据库密码"
    echo ""
    echo "按 Enter 键继续编辑 .env 文件..."
    read -p ""
    
    # 让用户编辑文件
    ${EDITOR:-nano} .env 2>/dev/null || echo "请手动编辑 .env 文件"
fi

echo "🔧 设置执行权限..."
chmod +x scripts/manage.sh

echo "📁 创建必要目录..."
mkdir -p logs backups ssl

echo "🐳 启动 Langfuse 服务..."
docker-compose up -d

echo "⏳ 等待服务启动..."
sleep 30

echo "🔍 检查服务状态..."
docker-compose ps

echo ""
echo "✅ Langfuse 部署完成!"
echo ""
echo "🌐 访问地址:"
echo "   Web 应用: http://localhost:3000"
echo "   MinIO 控制台: http://localhost:9001"
echo ""
echo "📊 管理命令:"
echo "   查看状态: ./scripts/manage.sh status"
echo "   查看日志: ./scripts/manage.sh logs"
echo "   健康检查: ./scripts/manage.sh health"
echo "   停止服务: ./scripts/manage.sh stop"
echo ""
echo "🔐 默认登录信息:"
echo "   MinIO 用户名: minioadmin"
echo "   MinIO 密码: minioadmin123"
echo ""
echo "📖 详细文档请查看 README.md"