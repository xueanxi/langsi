#!/bin/bash
# Langfuse Docker 部署管理脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# 检查依赖
check_dependencies() {
    log_step "检查系统依赖..."
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        exit 1
    fi
    
    log_info "依赖检查通过"
}

# 检查环境文件
check_env_file() {
    log_step "检查环境配置..."
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            log_warn ".env 文件不存在，正在从 .env.example 复制..."
            cp .env.example .env
            log_warn "请编辑 .env 文件并设置正确的配置值"
            log_warn "特别是 NEXTAUTH_SECRET 和 ENCRYPTION_KEY"
            exit 1
        else
            log_error ".env 文件和 .env.example 文件都不存在"
            exit 1
        fi
    fi
    
    log_info "环境配置文件检查通过"
}

# 创建必要的目录
create_directories() {
    log_step "创建必要的目录..."
    
    mkdir -p logs
    mkdir -p backups
    mkdir -p ssl
    
    # 设置权限
    chmod 755 logs backups ssl
    
    log_info "目录创建完成"
}

# 启动服务
start_services() {
    log_step "启动 Langfuse 服务..."
    
    # 拉取最新镜像
    docker-compose pull
    
    # 构建并启动服务
    docker-compose up -d --build
    
    log_info "服务启动中，请等待..."
    
    # 等待服务就绪
    wait_for_services
}

# 等待服务就绪
wait_for_services() {
    log_step "等待服务就绪..."
    
    local max_attempts=60
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if docker-compose ps | grep -q "Up (healthy)"; then
            log_info "所有服务已就绪"
            break
        fi
        
        log_info "等待服务启动... ($attempt/$max_attempts)"
        sleep 10
        attempt=$((attempt + 1))
    done
    
    if [ $attempt -gt $max_attempts ]; then
        log_error "服务启动超时，请检查日志"
        docker-compose logs
        exit 1
    fi
}

# 停止服务
stop_services() {
    log_step "停止 Langfuse 服务..."
    docker-compose down
    log_info "服务已停止"
}

# 重启服务
restart_services() {
    log_step "重启 Langfuse 服务..."
    docker-compose restart
    wait_for_services
}

# 查看状态
show_status() {
    log_step "服务状态:"
    docker-compose ps
    
    echo
    log_step "资源使用情况:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}"
}

# 查看日志
show_logs() {
    local service=${1:-""}
    
    if [ -n "$service" ]; then
        log_step "查看 $service 服务日志:"
        docker-compose logs -f --tail=100 "$service"
    else
        log_step "查看所有服务日志:"
        docker-compose logs -f --tail=100
    fi
}

# 健康检查
health_check() {
    log_step "执行健康检查..."
    
    local services=("postgres" "clickhouse" "redis" "minio" "web" "worker")
    local all_healthy=true
    
    for service in "${services[@]}"; do
        if docker-compose ps "$service" | grep -q "Up (healthy)"; then
            log_info "✓ $service: 健康"
        else
            log_error "✗ $service: 不健康"
            all_healthy=false
        fi
    done
    
    if [ "$all_healthy" = true ]; then
        log_info "所有服务健康状态良好"
        
        # 测试Web访问
        if curl -f -s http://localhost:3000/api/health > /dev/null; then
            log_info "✓ Web 应用响应正常"
        else
            log_warn "⚠ Web 应用响应异常"
        fi
    else
        log_error "部分服务不健康，请检查日志"
        return 1
    fi
}

# 备份数据
backup_data() {
    local backup_dir="backups/$(date +%Y%m%d_%H%M%S)"
    log_step "创建数据备份到 $backup_dir"
    
    mkdir -p "$backup_dir"
    
    # 备份 PostgreSQL
    log_info "备份 PostgreSQL 数据库..."
    docker-compose exec -T postgres pg_dump -U langfuse langfuse > "$backup_dir/postgres_backup.sql"
    
    # 备份 Redis
    log_info "备份 Redis 数据..."
    docker-compose exec -T redis redis-cli --rdb - > "$backup_dir/redis_backup.rdb"
    
    # 备份 MinIO 数据
    log_info "备份 MinIO 数据..."
    docker run --rm -v langfuse_minio_data:/data -v "$(pwd)/$backup_dir":/backup alpine tar czf /backup/minio_backup.tar.gz -C /data .
    
    log_info "备份完成: $backup_dir"
}

# 恢复数据
restore_data() {
    local backup_file=$1
    
    if [ -z "$backup_file" ]; then
        log_error "请指定备份文件路径"
        echo "可用备份:"
        ls -la backups/
        exit 1
    fi
    
    if [ ! -f "$backup_file" ]; then
        log_error "备份文件不存在: $backup_file"
        exit 1
    fi
    
    log_warn "这将覆盖当前数据，确定要继续吗? (y/N)"
    read -r response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        log_info "操作已取消"
        exit 0
    fi
    
    log_step "恢复数据从 $backup_file"
    
    # 停止应用服务
    docker-compose stop web worker
    
    # 恢复 PostgreSQL
    if [[ "$backup_file" == *.sql ]]; then
        log_info "恢复 PostgreSQL 数据库..."
        docker-compose exec -T postgres psql -U langfuse -d langfuse < "$backup_file"
    fi
    
    # 重启服务
    docker-compose start web worker
    
    log_info "数据恢复完成"
}

# 更新系统
update_system() {
    log_step "更新 Langfuse 系统..."
    
    # 拉取最新镜像
    docker-compose pull
    
    # 重新构建并启动
    docker-compose up -d --build
    
    log_info "系统更新完成"
}

# 清理系统
cleanup_system() {
    log_warn "这将删除所有未使用的 Docker 资源，确定要继续吗? (y/N)"
    read -r response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        log_info "操作已取消"
        exit 0
    fi
    
    log_step "清理系统..."
    
    # 停止并删除所有容器
    docker-compose down -v
    
    # 清理未使用的镜像
    docker image prune -f
    
    # 清理未使用的卷
    docker volume prune -f
    
    # 清理未使用的网络
    docker network prune -f
    
    log_info "系统清理完成"
}

# 显示帮助信息
show_help() {
    echo "Langfuse Docker 部署管理脚本"
    echo
    echo "用法: $0 [命令]"
    echo
    echo "命令:"
    echo "  start          启动所有服务"
    echo "  stop           停止所有服务"
    echo "  restart        重启所有服务"
    echo "  status         显示服务状态"
    echo "  logs [服务]    查看日志 (可选指定服务)"
    echo "  health         执行健康检查"
    echo "  backup         创建数据备份"
    echo "  restore <文件> 恢复数据备份"
    echo "  update         更新系统"
    echo "  cleanup        清理系统"
    echo "  help           显示此帮助信息"
    echo
    echo "示例:"
    echo "  $0 start"
    echo "  $0 logs web"
    echo "  $0 backup"
    echo "  $0 restore backups/20231201_120000/postgres_backup.sql"
}

# 主函数
main() {
    case "${1:-help}" in
        "start")
            check_dependencies
            check_env_file
            create_directories
            start_services
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            restart_services
            ;;
        "status")
            show_status
            ;;
        "logs")
            show_logs "$2"
            ;;
        "health")
            health_check
            ;;
        "backup")
            backup_data
            ;;
        "restore")
            restore_data "$2"
            ;;
        "update")
            update_system
            ;;
        "cleanup")
            cleanup_system
            ;;
        "help"|"--help"|"-h")
            show_help
            ;;
        *)
            log_error "未知命令: $1"
            show_help
            exit 1
            ;;
    esac
}

# 执行主函数
main "$@"