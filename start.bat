@echo off
REM Langfuse 快速启动脚本

cls
echo 🚀 Langfuse Docker 部署快速启动
echo ================================

REM 检查 Docker 和 Docker Compose
docker --version >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ Docker 未安装，请先安装 Docker
    pause
    exit /b 1
)

docker-compose --version >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ Docker Compose 未安装，请先安装 Docker Compose
    pause
    exit /b 1
)

REM 检查环境文件
if not exist .env (
    echo 📋 创建环境配置文件...
    copy .env.example .env
    echo ⚠️  请编辑 .env 文件并设置以下关键配置:
    echo    - NEXTAUTH_SECRET (必须设置)
    echo    - ENCRYPTION_KEY (必须设置)
    echo    - 数据库密码
    echo.
    echo 按任意键继续编辑 .env 文件...
    pause >nul
    
    REM 让用户编辑文件
    start notepad .env
    echo 请手动检查 .env 文件是否已正确编辑
    pause
)

echo 🔧 设置执行权限...
echo 在 Windows 系统中，脚本文件不需要设置执行权限

REM 创建必要目录
echo 📁 创建必要目录...
mkdir logs 2>nul
mkdir backups 2>nul
mkdir ssl 2>nul

echo 🐳 启动 Langfuse 服务...
docker-compose up -d

echo ⏳ 等待服务启动...
echo 等待 30 秒...
timeout /t 30 /nobreak >nul

echo 🔍 检查服务状态...
docker-compose ps

echo.
echo ✅ Langfuse 部署完成!
echo.
echo 🌐 访问地址:
echo    Web 应用: http://localhost:3000
echo    MinIO 控制台: http://localhost:9001
echo.
echo 📊 管理命令:
echo    查看状态: .\scripts\manage.sh status
echo    查看日志: .\scripts\manage.sh logs
echo    健康检查: .\scripts\manage.sh health
echo    停止服务: .\scripts\manage.sh stop
echo.
echo 🔐 默认登录信息:
echo    MinIO 用户名: minioadmin
echo    MinIO 密码: minioadmin123
echo.
echo 📖 详细文档请查看 README.md

pause