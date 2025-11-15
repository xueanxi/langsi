# Langfuse Docker 部署 Makefile

.PHONY: help start stop restart status logs health backup restore update cleanup test install-deps

# 默认目标
help:
	@echo "Langfuse Docker 部署管理"
	@echo "========================"
	@echo ""
	@echo "可用命令:"
	@echo "  install-deps    安装系统依赖 (Docker, Docker Compose)"
	@echo "  start          启动所有服务"
	@echo "  stop           停止所有服务"
	@echo "  restart        重启所有服务"
	@echo "  status         显示服务状态"
	@echo "  logs           查看所有服务日志"
	@echo "  logs-<service> 查看特定服务日志 (web, worker, postgres, etc.)"
	@echo "  health         执行健康检查"
	@echo "  backup         创建数据备份"
	@echo "  restore        恢复数据备份"
	@echo "  update         更新系统"
	@echo "  cleanup        清理系统"
	@echo "  test           运行系统测试"
	@echo "  shell-<service> 进入服务容器 shell"
	@echo ""
	@echo "示例:"
	@echo "  make start"
	@echo "  make logs-web"
	@echo "  make backup"
	@echo "  make shell-postgres"

# 安装系统依赖
install-deps:
	@echo "🔧 检查并安装系统依赖..."
	@command -v docker >/dev/null 2>&1 || { echo "❌ Docker 未安装，请手动安装 Docker"; exit 1; }
	@command -v docker-compose >/dev/null 2>&1 || { echo "❌ Docker Compose 未安装，请手动安装 Docker Compose"; exit 1; }
	@echo "✅ 系统依赖已安装"

# 启动服务
start: install-deps
	@echo "🚀 启动 Langfuse 服务..."
	@if [ ! -f ".env" ]; then \
		echo "📋 创建环境配置文件..."; \
		cp .env.example .env; \
		echo "⚠️  请编辑 .env 文件并设置关键配置"; \
	fi
	@chmod +x scripts/manage.sh
	@mkdir -p logs backups ssl
	@docker-compose up -d
	@echo "⏳ 等待服务启动..."
	@sleep 30
	@make status

# 停止服务
stop:
	@echo "🛑 停止 Langfuse 服务..."
	@docker-compose down

# 重启服务
restart:
	@echo "🔄 重启 Langfuse 服务..."
	@docker-compose restart
	@echo "⏳ 等待服务重启..."
	@sleep 15
	@make status

# 显示服务状态
status:
	@echo "📊 服务状态:"
	@docker-compose ps
	@echo ""
	@echo "💾 磁盘使用情况:"
	@docker system df
	@echo ""
	@echo "🏥 健康检查:"
	@docker-compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"

# 查看日志
logs:
	@echo "📜 查看服务日志 (按 Ctrl+C 退出):"
	@docker-compose logs -f --tail=50

# 查看特定服务日志
logs-%:
	@echo "📜 查看 $* 服务日志 (按 Ctrl+C 退出):"
	@docker-compose logs -f --tail=50 $*

# 健康检查
health:
	@echo "🏥 执行健康检查..."
	@./scripts/manage.sh health

# 创建备份
backup:
	@echo "💾 创建数据备份..."
	@./scripts/manage.sh backup

# 恢复备份
restore:
	@echo "📂 列出可用备份:"
	@ls -la backups/ 2>/dev/null || echo "没有找到备份文件"
	@echo ""
	@echo "使用方法: make restore FILE=backups/YYYYMMDD_HHMMSS/postgres_backup.sql"

# 更新系统
update:
	@echo "🔄 更新 Langfuse 系统..."
	@docker-compose pull
	@docker-compose up -d --build
	@echo "⏳ 等待更新完成..."
	@sleep 20
	@make health

# 清理系统
cleanup:
	@echo "🧹 清理系统..."
	@./scripts/manage.sh cleanup

# 运行系统测试
test:
	@echo "🧪 运行系统测试..."
	@echo "测试 Docker 连接..."
	@docker info > /dev/null
	@echo "✅ Docker 连接正常"
	@echo "测试 Docker Compose..."
	@docker-compose config > /dev/null
	@echo "✅ Docker Compose 配置正常"
	@echo "测试环境文件..."
	@test -f .env && echo "✅ 环境文件存在" || echo "❌ 环境文件缺失"
	@echo "测试端口可用性..."
	@netstat -ln | grep -q ":3000" && echo "⚠️  端口 3000 已被占用" || echo "✅ 端口 3000 可用"
	@echo "测试服务状态..."
	@if docker-compose ps | grep -q "Up"; then \
		echo "✅ 部分服务正在运行"; \
	else \
		echo "ℹ️  没有运行中的服务"; \
	fi

# 进入服务容器 shell
shell-%:
	@echo "🐚 进入 $* 容器..."
	@docker-compose exec $* /bin/bash

# 监控资源使用
monitor:
	@echo "📈 资源使用监控 (按 Ctrl+C 退出):"
	@watch -n 2 'docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}"'

# 查看配置
config:
	@echo "⚙️  当前配置:"
	@echo "Docker 版本:"
	@docker --version
	@echo "Docker Compose 版本:"
	@docker-compose --version
	@echo ""
	@echo "环境变量 (敏感信息已隐藏):"
	@grep -v -E "(PASSWORD|SECRET|KEY)" .env 2>/dev/null || echo "没有找到 .env 文件"

# 快速开发模式
dev:
	@echo "🛠️  启动开发模式..."
	@docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
	@echo "开发模式已启动"
	@echo "Web 应用: http://localhost:3000"
	@echo "API 文档: http://localhost:3000/api-docs"

# 生产模式
prod:
	@echo "🏭 启动生产模式..."
	@docker-compose --profile production up -d
	@echo "生产模式已启动"
	@echo "Web 应用: https://localhost (需要配置 SSL)"

# 卸载
uninstall:
	@echo "🗑️  卸载 Langfuse..."
	@echo "⚠️  这将删除所有容器和数据，确定要继续吗? (y/N)"
	@read -r response; \
	if [[ "$$response" =~ ^[Yy] ]]; then \
		docker-compose down -v --remove-orphans; \
		docker system prune -f; \
		echo "卸载完成"; \
	else \
		echo "取消卸载"; \
	fi

# 性能基准测试
benchmark:
	@echo "⚡ 运行性能基准测试..."
	@echo "测试数据库连接..."
	@time docker-compose exec -T postgres pg_isready -U langfuse
	@echo "测试 Redis 连接..."
	@time docker-compose exec -T redis redis-cli ping
	@echo "测试 ClickHouse 连接..."
	@time docker-compose exec -T clickhouse wget -q -O- http://localhost:8123/ping
	@echo "测试 Web 应用..."
	@time curl -s http://localhost:3000/api/health > /dev/null
	@echo "基准测试完成"

# 安全检查
security:
	@echo "🔒 执行安全检查..."
	@echo "检查容器漏洞..."
	@docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
		-v $$(pwd):/src \
		aquasec/trivy fs /src --format table || echo "Trivy 未安装，跳过容器扫描"
	@echo "检查环境变量安全性..."
	@if grep -q "PASSWORD.*=" .env | grep -v "^#"; then \
		echo "⚠️  发现明文密码，建议使用强密码"; \
	else \
		echo "✅ 密码配置检查通过"; \
	fi
	@echo "检查文件权限..."
	@ls -la .env 2>/dev/null | grep -q "^-rw-------" && echo "✅ .env 文件权限正确" || echo "⚠️  建议设置 .env 文件权限为 600"

# 性能优化建议
optimize:
	@echo "⚡ 性能优化建议:"
	@echo "1. 调整 Docker 资源限制:"
	@echo "   docker-compose.yml 中的 mem_limit 和 cpu_limit"
	@echo ""
	@echo "2. 优化数据库配置:"
	@echo "   - 增加 shared_buffers"
	@echo "   - 调整 work_mem"
	@echo "   - 启用查询缓存"
	@echo ""
	@echo "3. 配置 Redis 持久化:"
	@echo "   - 使用 AOF + RDB 组合"
	@echo "   - 调整 maxmemory-policy"
	@echo ""
	@echo "4. 启用 Nginx 缓存:"
	@echo "   - 静态资源缓存"
	@echo "   - Gzip 压缩"
	@echo ""
	@echo "5. 监控系统资源:"
	@echo "   make monitor"