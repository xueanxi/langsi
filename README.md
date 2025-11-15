# Langfuse Docker 部署完整指南

## 📋 目录

- [概述](#概述)
- [系统要求](#系统要求)
- [快速部署](#快速部署)
- [详细部署步骤](#详细部署步骤)
- [配置说明](#配置说明)
- [LangChain v1.0.0 集成](#langchain-v100-集成)
- [监控和维护](#监控和维护)
- [故障排除](#故障排除)
- [性能优化](#性能优化)
- [安全配置](#安全配置)
- [备份和恢复](#备份和恢复)
- [生产环境部署](#生产环境部署)
- [常见问题](#常见问题)

## 概述

Langfuse 是一个开源的 LLM 应用可观测性平台，类似于 LangSmith，但更加轻量级和自托管友好。本指南提供了完整的 Docker 部署方案，确保与 LangChain v1.0.0 的兼容性。

### 主要特性

- 🔍 **完整的 LLM 追踪** - 追踪提示、响应、tokens 使用
- 📊 **性能监控** - 实时监控延迟、吞吐量、错误率
- 🚨 **错误追踪** - 自动捕获和分析错误
- 🔒 **数据安全** - 自托管，数据不离开您的环境
- ⚡ **高性能** - 优化的数据库和缓存配置
- 🔧 **易于部署** - 完整的 Docker Compose 方案

## 系统要求

### 最低要求

- **操作系统**: Linux, macOS, Windows 10+
- **Docker**: 20.10+
- **Docker Compose**: 2.0+
- **内存**: 4GB RAM
- **存储**: 20GB 可用空间
- **CPU**: 2 核心

### 推荐配置

- **内存**: 8GB+ RAM
- **存储**: 50GB+ SSD
- **CPU**: 4+ 核心
- **网络**: 稳定的互联网连接

### 端口要求

| 服务 | 端口 | 用途 |
|------|------|------|
| Web 应用 | 3000 | Langfuse Web 界面 |
| PostgreSQL | 5432 | 主数据库 |
| ClickHouse | 8123/9000 | 分析数据库 |
| Redis | 6379 | 缓存 |
| MinIO API | 9000 | 对象存储 API |
| MinIO Console | 9001 | 对象存储控制台 |
| Nginx | 80/443 | 反向代理 (可选) |

## 快速部署

### 一键启动

```bash
# 克隆项目或下载文件
# 进入项目目录
cd langfuse-docker

# 快速启动
./start.sh

# 或使用 Makefile
make start
```

### 验证部署

```bash
# 检查服务状态
make status

# 运行健康检查
make health

# 查看日志
make logs
```

访问 http://localhost:3000 查看 Langfuse 控制台。

## 详细部署步骤

### 步骤 1: 环境准备

#### 安装 Docker

**Ubuntu/Debian:**
```bash
# 更新包索引
sudo apt update

# 安装依赖
sudo apt install apt-transport-https ca-certificates curl gnupg lsb-release

# 添加 Docker 官方 GPG 密钥
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# 添加 Docker 仓库
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 安装 Docker
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io

# 启动 Docker
sudo systemctl start docker
sudo systemctl enable docker

# 添加用户到 docker 组
sudo usermod -aG docker $USER
```

**CentOS/RHEL:**
```bash
# 安装 Docker
sudo yum install -y yum-utils
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo yum install docker-ce docker-ce-cli containerd.io

# 启动 Docker
sudo systemctl start docker
sudo systemctl enable docker
```

**macOS:**
```bash
# 使用 Homebrew
brew install --cask docker

# 或下载 Docker Desktop
# https://www.docker.com/products/docker-desktop
```

#### 安装 Docker Compose

```bash
# 下载 Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose

# 设置执行权限
sudo chmod +x /usr/local/bin/docker-compose

# 验证安装
docker-compose --version
```

### 步骤 2: 下载部署文件

创建项目目录并下载所有必要的文件：

```bash
# 创建项目目录
mkdir langfuse-docker
cd langfuse-docker

# 下载或复制以下文件到目录中:
# - docker-compose.yml
# - .env.example
# - start.sh
# - Makefile
# - config/clickhouse-config.xml
# - config/redis.conf
# - config/nginx.conf
# - init-scripts/01-init-langfuse.sql
# - scripts/manage.sh
```

### 步骤 3: 配置环境变量

```bash
# 复制环境配置文件
cp .env.example .env

# 编辑配置文件
nano .env  # 或使用您喜欢的编辑器
```

**重要配置项:**

```bash
# 必须设置的安全密钥 (生成随机字符串)
NEXTAUTH_SECRET=your-super-secret-nextauth-key-32-chars-min
ENCRYPTION_KEY=your-32-character-encryption-key

# 数据库密码
POSTGRES_PASSWORD=your-secure-postgres-password
CLICKHOUSE_PASSWORD=your-secure-clickhouse-password
REDIS_PASSWORD=your-secure-redis-password

# MinIO 配置
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=your-secure-minio-password

# 应用配置
NEXTAUTH_URL=http://localhost:3000  # 生产环境改为您的域名
WEB_PORT=3000
```

### 步骤 4: 启动服务

```bash
# 方法 1: 使用启动脚本
chmod +x start.sh
./start.sh

# 方法 2: 使用 Makefile
make start

# 方法 3: 手动启动
docker-compose up -d
```

### 步骤 5: 验证部署

```bash
# 检查所有服务状态
docker-compose ps

# 查看服务日志
docker-compose logs -f

# 运行健康检查
make health
```

### 步骤 6: 访问控制台

打开浏览器访问: http://localhost:3000

**默认登录信息:**
- 用户名: 无需注册，直接使用
- MinIO 控制台: http://localhost:9001 (用户名: minioadmin, 密码: 在 .env 中设置)

## 配置说明

### 环境变量详解

#### 必需配置

| 变量名 | 描述 | 示例值 |
|--------|------|--------|
| `NEXTAUTH_SECRET` | NextAuth 密钥 (32+ 字符) | `your-secret-key-min-32-chars` |
| `ENCRYPTION_KEY` | 加密密钥 (32 字符) | `your-32-character-encryption-key` |
| `POSTGRES_PASSWORD` | PostgreSQL 密码 | `SecurePassword123!` |
| `CLICKHOUSE_PASSWORD` | ClickHouse 密码 | `SecureClickHouse123!` |
| `REDIS_PASSWORD` | Redis 密码 | `SecureRedis123!` |

#### 可选配置

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `WEB_PORT` | Web 应用端口 | `3000` |
| `POSTGRES_PORT` | PostgreSQL 端口 | `5432` |
| `CLICKHOUSE_HTTP_PORT` | ClickHouse HTTP 端口 | `8123` |
| `CLICKHOUSE_NATIVE_PORT` | ClickHouse 原生端口 | `9000` |
| `REDIS_PORT` | Redis 端口 | `6379` |
| `MINIO_API_PORT` | MinIO API 端口 | `9000` |
| `MINIO_CONSOLE_PORT` | MinIO 控制台端口 | `9001` |

#### 性能配置

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `WORKER_CONCURRENCY` | Worker 并发数 | `5` |
| `BATCH_SIZE` | 批处理大小 | `100` |
| `BATCH_TIMEOUT_MS` | 批处理超时 (毫秒) | `5000` |

### 配置文件说明

#### PostgreSQL 配置
- 位置: `init-scripts/01-init-langfuse.sql`
- 包含: 扩展安装、索引创建、性能优化函数

#### ClickHouse 配置
- 位置: `config/clickhouse-config.xml`
- 包含: 查询优化、内存管理、日志配置

#### Redis 配置
- 位置: `config/redis.conf`
- 包含: 持久化、内存管理、安全设置

#### Nginx 配置
- 位置: `config/nginx.conf`
- 包含: 反向代理、SSL、缓存、压缩

## LangChain v1.0.0 集成

### 基本集成

```python
from langfuse.langchain import LangfuseHandler
from langchain_openai import ChatOpenAI
from langfuse import Langfuse

# 初始化 Langfuse
langfuse = Langfuse(
    public_key="your-public-key",
    secret_key="your-secret-key", 
    host="http://localhost:3000"
)

# 创建处理器
handler = LangfuseHandler(
    public_key="your-public-key",
    secret_key="your-secret-key",
    host="http://localhost:3000"
)

# 创建 LLM
llm = ChatOpenAI(
    model="gpt-3.5-turbo",
    callbacks=[handler]
)

# 使用追踪
with langfuse.trace() as trace:
    trace.update(name="My LLM Call")
    result = llm.invoke("Hello")
    trace.update(output={"response": result})
```

### 高级集成

详细示例请参考 `examples/` 目录中的代码。

## 监控和维护

### 日常监控

```bash
# 检查服务状态
make status

# 查看资源使用
make monitor

# 健康检查
make health

# 查看错误日志
make logs | grep ERROR
```

### 性能监控

```bash
# 查看资源使用情况
docker stats

# 查看磁盘使用
docker system df

# 查看网络状态
docker network ls
```

### 日志管理

```bash
# 查看所有服务日志
make logs

# 查看特定服务日志
make logs-web
make logs-worker
make logs-postgres

# 清理旧日志
docker system prune
```

### 备份数据

```bash
# 创建完整备份
make backup

# 手动备份 PostgreSQL
docker-compose exec postgres pg_dump -U langfuse langfuse > backup.sql

# 备份 MinIO 数据
docker run --rm -v langfuse_minio_data:/data -v $(pwd):/backup alpine tar czf /backup/minio.tar.gz -C /data .
```

### 恢复数据

```bash
# 恢复 PostgreSQL
docker-compose exec -T postgres psql -U langfuse -d langfuse < backup.sql

# 恢复 MinIO 数据
docker run --rm -v langfuse_minio_data:/data -v $(pwd):/backup alpine tar xzf /backup/minio.tar.gz -C /data
```

## 故障排除

### 常见问题

#### 1. 服务启动失败

**症状**: 容器无法启动或立即退出

**解决方案**:
```bash
# 检查配置文件
docker-compose config

# 查看详细日志
docker-compose logs [service-name]

# 检查端口占用
netstat -tulpn | grep :3000

# 重启服务
docker-compose restart
```

#### 2. 数据库连接失败

**症状**: Web 应用无法连接数据库

**解决方案**:
```bash
# 检查数据库状态
docker-compose exec postgres pg_isready -U langfuse

# 检查网络连接
docker-compose exec web ping postgres

# 查看数据库日志
docker-compose logs postgres

# 重新初始化数据库
docker-compose down -v
docker-compose up -d postgres
```

#### 3. 内存不足

**症状**: 容器被 OOM Killer 终止

**解决方案**:
```bash
# 检查内存使用
docker stats

# 增加系统内存或减少容器内存限制
# 编辑 docker-compose.yml 中的 mem_limit 设置

# 清理未使用的镜像和容器
docker system prune -a
```

#### 4. 端口冲突

**症状**: 端口已被占用错误

**解决方案**:
```bash
# 查看端口占用
netstat -tulpn | grep :3000

# 停止冲突的服务
sudo systemctl stop apache2  # 示例

# 或修改 .env 中的端口配置
```

#### 5. 性能问题

**症状**: 响应缓慢或超时

**解决方案**:
```bash
# 检查系统资源
top
htop
df -h

# 检查数据库性能
docker-compose exec postgres psql -U langfuse -d langfuse -c "SELECT * FROM pg_stat_activity;"

# 优化配置
# - 增加内存限制
# - 调整并发设置
# - 启用查询缓存
```

### 调试工具

#### 进入容器调试

```bash
# 进入 PostgreSQL 容器
docker-compose exec postgres psql -U langfuse -d langfuse

# 进入 Redis 容器
docker-compose exec redis redis-cli

# 进入 Web 应用容器
docker-compose exec web /bin/bash

# 进入 ClickHouse 容器
docker-compose exec clickhouse clickhouse-client
```

#### 网络诊断

```bash
# 测试服务间连接
docker-compose exec web ping postgres
docker-compose exec web ping redis
docker-compose exec web ping clickhouse
docker-compose exec web ping minio

# 查看网络配置
docker network ls
docker network inspect langfuse-docker_langfuse-network
```

#### 性能分析

```bash
# 查看进程资源使用
docker-compose exec web top

# 查看磁盘 I/O
docker-compose exec postgres iostat

# 查看网络 I/O
docker-compose exec web iftop
```

## 性能优化

### 系统级优化

#### 1. 内核参数优化

```bash
# 编辑 /etc/sysctl.conf
echo 'vm.swappiness=10' >> /etc/sysctl.conf
echo 'vm.dirty_ratio=15' >> /etc/sysctl.conf
echo 'vm.dirty_background_ratio=5' >> /etc/sysctl.conf
echo 'net.core.somaxconn=65535' >> /etc/sysctl.conf

# 应用配置
sudo sysctl -p
```

#### 2. 文件系统优化

```bash
# 挂载选项优化 (对于生产环境)
# 在 /etc/fstab 中添加:
# /dev/sda1 / ext4 defaults,noatime,nodiratime,errors=remount-ro 0 1
```

#### 3. Docker 优化

```bash
# 编辑 /etc/docker/daemon.json
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  },
  "storage-driver": "overlay2",
  "default-ulimits": {
    "nofile": {
      "Hard": 64000,
      "Name": "nofile",
      "Soft": 64000
    }
  }
}

# 重启 Docker
sudo systemctl restart docker
```

### 应用级优化

#### 1. 数据库优化

**PostgreSQL 优化:**
```sql
-- 在 PostgreSQL 容器中执行
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET work_mem = '4MB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET effective_io_concurrency = 200;

SELECT pg_reload_conf();
```

**ClickHouse 优化:**
```xml
<!-- 在 config/clickhouse-config.xml 中 -->
<max_memory_usage>8589934592</max_memory_usage>
<max_memory_usage_for_user>4294967296</max_memory_usage_for_user>
<max_concurrent_queries>100</max_concurrent_queries>
```

#### 2. 缓存优化

**Redis 优化:**
```conf
# 在 config/redis.conf 中
maxmemory 512mb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
```

#### 3. 应用优化

**Worker 优化:**
```bash
# 在 .env 中调整
WORKER_CONCURRENCY=10
BATCH_SIZE=200
BATCH_TIMEOUT_MS=3000
```

### 监控和调优

#### 1. 性能指标监控

```bash
# 创建性能监控脚本
cat > monitor.sh << 'EOF'
#!/bin/bash
while true; do
    echo "=== $(date) ==="
    echo "CPU 使用率:"
    top -bn1 | grep "Cpu(s)" | awk '{print $2}' | awk -F'%' '{print $1}'
    echo "内存使用率:"
    free | grep Mem | awk '{printf("%.2f%%\n", $3/$2 * 100.0)}'
    echo "磁盘使用率:"
    df -h / | awk 'NR==2{printf "%s\n", $5}'
    echo "Docker 容器数:"
    docker ps -q | wc -l
    echo "=================="
    sleep 60
done
EOF

chmod +x monitor.sh
./monitor.sh
```

#### 2. 数据库性能调优

```bash
# PostgreSQL 性能分析
docker-compose exec postgres psql -U langfuse -d langfuse -c "
SELECT 
    query,
    calls,
    total_time,
    mean_time,
    rows
FROM pg_stat_statements 
ORDER BY total_time DESC 
LIMIT 10;
"

# 查看慢查询
docker-compose exec postgres psql -U langfuse -d langfuse -c "
SELECT query, mean_time, calls 
FROM pg_stat_statements 
WHERE mean_time > 100 
ORDER BY mean_time DESC;
"
```

#### 3. 内存优化

```bash
# 监控内存使用
watch -n 5 'docker stats --no-stream'

# 清理系统缓存
sync && echo 3 | sudo tee /proc/sys/vm/drop_caches

# 调整容器内存限制
# 编辑 docker-compose.yml
services:
  web:
    mem_limit: 2g
  worker:
    mem_limit: 1g
  postgres:
    mem_limit: 1g
  clickhouse:
    mem_limit: 2g
```

## 安全配置

### 网络安全

#### 1. 防火墙配置

```bash
# Ubuntu/Debian 使用 ufw
sudo ufw enable
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw allow 3000/tcp  # Langfuse (仅内部访问)

# CentOS/RHEL 使用 firewalld
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --permanent --add-service=ssh
sudo firewall-cmd --reload
```

#### 2. SSL/TLS 配置

```bash
# 生成自签名证书 (开发环境)
mkdir -p ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout ssl/key.pem \
    -out ssl/cert.pem \
    -subj "/C=CN/ST=State/L=City/O=Organization/CN=localhost"

# 或使用 Let's Encrypt (生产环境)
sudo apt install certbot
sudo certbot certonly --standalone -d your-domain.com
```

### 应用安全

#### 1. 环境变量安全

```bash
# 设置 .env 文件权限
chmod 600 .env

# 使用强密码生成器
openssl rand -base64 32  # 生成 32 字符密钥
openssl rand -hex 16     # 生成 16 字符十六进制密钥
```

#### 2. 数据库安全

```sql
-- 创建专用数据库用户
CREATE USER langfuse_app WITH PASSWORD 'secure_password';
GRANT CONNECT ON DATABASE langfuse TO langfuse_app;
GRANT USAGE ON SCHEMA public TO langfuse_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO langfuse_app;

-- 禁用超级用户访问
ALTER USER langfuse_app NOSUPERUSER NOCREATEDB NOCREATEROLE;
```

#### 3. Redis 安全

```conf
# 在 config/redis.conf 中
requirepass your_redis_password
rename-command FLUSHDB ""
rename-command FLUSHALL ""
rename-command KEYS ""
rename-command CONFIG ""
```

### 容器安全

#### 1. 非 root 用户

```yaml
# 在 docker-compose.yml 中
services:
  web:
    user: "1000:1000"
    read_only: true
    tmpfs:
      - /tmp
      - /var/run
```

#### 2. 资源限制

```yaml
# 在 docker-compose.yml 中
services:
  web:
    mem_limit: 2g
    cpu_limit: "2.0"
    mem_reservation: 1g
    cpu_reservation: "1.0"
```

#### 3. 安全扫描

```bash
# 使用 Trivy 扫描镜像
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
    -v $(pwd):/src \
    aquasec/trivy fs /src

# 使用 Docker Scout
docker scout cves langfuse/langfuse:latest
```

## 备份和恢复

### 自动备份

#### 1. 备份脚本

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/opt/langfuse-backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="$BACKUP_DIR/$DATE"

mkdir -p "$BACKUP_PATH"

# 备份 PostgreSQL
echo "备份 PostgreSQL..."
docker-compose exec -T postgres pg_dump -U langfuse langfuse > "$BACKUP_PATH/postgres.sql"

# 备份 Redis
echo "备份 Redis..."
docker-compose exec -T redis redis-cli --rdb - > "$BACKUP_PATH/redis.rdb"

# 备份 MinIO
echo "备份 MinIO..."
docker run --rm -v langfuse_minio_data:/data -v "$BACKUP_PATH":/backup \
    alpine tar czf /backup/minio.tar.gz -C /data .

# 备份配置文件
echo "备份配置文件..."
cp .env "$BACKUP_PATH/"
cp docker-compose.yml "$BACKUP_PATH/"
cp -r config/ "$BACKUP_PATH/"

# 清理旧备份 (保留 7 天)
find "$BACKUP_DIR" -type d -mtime +7 -exec rm -rf {} +

echo "备份完成: $BACKUP_PATH"
```

#### 2. 定时任务

```bash
# 添加到 crontab
crontab -e

# 每天凌晨 2 点备份
0 2 * * * /path/to/backup.sh >> /var/log/langfuse-backup.log 2>&1

# 每周日凌晨 3 点完整备份
0 3 * * 0 /path/to/backup.sh >> /var/log/langfuse-backup-full.log 2>&1
```

### 恢复流程

#### 1. 完整恢复

```bash
#!/bin/bash
# restore.sh

BACKUP_PATH=$1

if [ -z "$BACKUP_PATH" ]; then
    echo "用法: $0 <backup_directory>"
    echo "可用备份:"
    ls -la /opt/langfuse-backups/
    exit 1
fi

if [ ! -d "$BACKUP_PATH" ]; then
    echo "备份目录不存在: $BACKUP_PATH"
    exit 1
fi

echo "开始恢复从: $BACKUP_PATH"

# 停止应用服务
docker-compose stop web worker

# 恢复 PostgreSQL
echo "恢复 PostgreSQL..."
docker-compose exec -T postgres psql -U langfuse -d langfuse < "$BACKUP_PATH/postgres.sql"

# 恢复 Redis
echo "恢复 Redis..."
docker cp "$BACKUP_PATH/redis.rdb" langfuse-redis:/data/dump.rdb
docker-compose restart redis

# 恢复 MinIO
echo "恢复 MinIO..."
docker run --rm -v langfuse_minio_data:/data -v "$BACKUP_PATH":/backup \
    alpine tar xzf /backup/minio.tar.gz -C /data

# 恢复配置文件
echo "恢复配置文件..."
cp "$BACKUP_PATH/.env" ./
cp "$BACKUP_PATH/docker-compose.yml" ./

# 重启服务
docker-compose start web worker

echo "恢复完成"
```

#### 2. 部分恢复

```bash
# 仅恢复 PostgreSQL
docker-compose stop web worker
docker-compose exec -T postgres psql -U langfuse -d langfuse < backup.sql
docker-compose start web worker

# 仅恢复 MinIO
docker run --rm -v langfuse_minio_data:/data -v $(pwd):/backup \
    alpine tar xzf /backup/minio.tar.gz -C /data
```

### 灾难恢复

#### 1. 异地备份

```bash
# 同步到远程服务器
rsync -avz /opt/langfuse-backups/ user@backup-server:/backups/langfuse/

# 同步到云存储 (AWS S3 示例)
aws s3 sync /opt/langfuse-backups/ s3://your-backup-bucket/langfuse/

# 同步到对象存储 (阿里云 OSS 示例)
ossutil cp -r /opt/langfuse-backups/ oss://your-bucket/langfuse/
```

#### 2. 恢复测试

```bash
# 创建恢复测试脚本
cat > test-restore.sh << 'EOF'
#!/bin/bash
TEST_DIR="/tmp/langfuse-restore-test"
BACKUP_PATH=$1

# 创建测试环境
mkdir -p "$TEST_DIR"
cd "$TEST_DIR"

# 复制必要文件
cp -r /path/to/langfuse-docker/* .

# 恢复数据
./restore.sh "$BACKUP_PATH"

# 验证服务
sleep 30
curl -f http://localhost:3000/api/health

echo "恢复测试完成"
EOF

chmod +x test-restore.sh
```

## 生产环境部署

### 架构考虑

#### 1. 高可用性

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  postgres:
    deploy:
      replicas: 1
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
        reservations:
          memory: 1G
          cpus: '0.5'
  
  redis:
    deploy:
      replicas: 1
      restart_policy:
        condition: on-failure
      resources:
        limits:
          memory: 512M
          cpus: '0.5'
```

#### 2. 负载均衡

```nginx
# nginx-load-balancer.conf
upstream langfuse_backend {
    server langfuse-web-1:3000;
    server langfuse-web-2:3000;
    server langfuse-web-3:3000;
}

server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://langfuse_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### 3. 外部数据库

```yaml
# 使用外部 PostgreSQL
services:
  web:
    environment:
      DATABASE_URL: postgresql://user:pass@external-postgres:5432/langfuse
  
  worker:
    environment:
      DATABASE_URL: postgresql://user:pass@external-postgres:5432/langfuse

# 不包含 postgres 服务
# postgres:
#   移除整个 postgres 服务定义
```

### 监控和告警

#### 1. Prometheus 监控

```yaml
# monitoring/docker-compose.monitoring.yml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'

  grafana:
    image: grafana/grafana
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana

volumes:
  prometheus_data:
  grafana_data:
```

#### 2. 日志聚合

```yaml
# logging/docker-compose.logging.yml
version: '3.8'

services:
  elasticsearch:
    image: elasticsearch:7.17.0
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data

  kibana:
    image: kibana:7.17.0
    ports:
      - "5601:5601"
    depends_on:
      - elasticsearch

  logstash:
    image: logstash:7.17.0
    volumes:
      - ./logging/logstash.conf:/usr/share/logstash/pipeline/logstash.conf
    depends_on:
      - elasticsearch

volumes:
  elasticsearch_data:
```

### 部署脚本

#### 1. 生产部署脚本

```bash
#!/bin/bash
# deploy-production.sh

set -e

ENVIRONMENT=${1:-production}
BACKUP_BEFORE_DEPLOY=${2:-true}

echo "开始生产环境部署 (环境: $ENVIRONMENT)"

# 预部署检查
echo "执行预部署检查..."
./scripts/pre-deployment-check.sh

# 备份当前系统
if [ "$BACKUP_BEFORE_DEPLOY" = "true" ]; then
    echo "创建部署前备份..."
    ./scripts/backup.sh
fi

# 停止服务
echo "停止现有服务..."
docker-compose -f docker-compose.yml -f docker-compose.prod.yml down

# 更新代码
echo "更新代码..."
git pull origin main

# 更新镜像
echo "更新 Docker 镜像..."
docker-compose -f docker-compose.yml -f docker-compose.prod.yml pull

# 启动服务
echo "启动服务..."
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# 健康检查
echo "执行健康检查..."
./scripts/health-check.sh

# 部署后验证
echo "执行部署后验证..."
./scripts/post-deployment-verification.sh

echo "生产环境部署完成"
```

#### 2. 滚动更新脚本

```bash
#!/bin/bash
# rolling-update.sh

set -e

SERVICE=$1
if [ -z "$SERVICE" ]; then
    echo "用法: $0 <service-name>"
    exit 1
fi

echo "开始滚动更新服务: $SERVICE"

# 获取当前容器数量
REPLICAS=$(docker-compose ps -q $SERVICE | wc -l)
echo "当前副本数: $REPLICAS"

# 逐个更新容器
for i in $(seq 1 $REPLICAS); do
    echo "更新副本 $i/$REPLICAS"
    
    # 停止当前容器
    CONTAINER_ID=$(docker-compose ps -q $SERVICE | sed -n "${i}p")
    docker stop $CONTAINER_ID
    
    # 启动新容器
    docker-compose up -d $SERVICE
    
    # 等待新容器健康
    echo "等待新容器启动..."
    sleep 10
    
    # 健康检查
    if docker-compose ps $SERVICE | grep -q "Up (healthy)"; then
        echo "副本 $i 更新成功"
    else
        echo "副本 $i 更新失败，回滚..."
        docker-compose up -d $SERVICE
        exit 1
    fi
done

echo "滚动更新完成"
```

## 常见问题

### Q1: 如何更改 Langfuse 的数据保留期？

A: 编辑 `init-scripts/01-init-langfuse.sql` 中的 `cleanup_old_data()` 函数：

```sql
-- 修改这行来调整保留期 (当前是90天)
cutoff_date := NOW() - INTERVAL '90 days';
```

### Q2: 如何添加自定义指标？

A: 在代码中使用 `trace.update()` 添加自定义指标：

```python
trace.update(metadata={
    "custom_metric_1": value1,
    "user_satisfaction": 4.5,
    "processing_time": 1.23
})
```

### Q3: 如何优化大流量场景下的性能？

A: 实施以下优化：

1. **增加 Worker 并发数**：
   ```bash
   WORKER_CONCURRENCY=20
   ```

2. **使用外部数据库**：
   ```yaml
   # 配置外部 PostgreSQL 和 Redis
   ```

3. **启用查询缓存**：
   ```sql
   ALTER SYSTEM SET shared_buffers = '1GB';
   ```

### Q4: 如何监控 Langfuse 的性能？

A: 使用以下方法：

1. **内置监控**：
   ```bash
   make monitor
   ```

2. **自定义监控脚本**：
   ```bash
   ./scripts/performance-monitor.sh
   ```

3. **集成 Prometheus/Grafana**：
   ```yaml
   # 使用提供的 monitoring 配置
   ```

### Q5: 如何备份和恢复特定时间段的数据？

A: 使用 PostgreSQL 的时间点恢复：

```bash
# 创建时间点恢复
docker-compose exec postgres pg_dump -U langfuse \
    --where="created_at >= '2024-01-01' AND created_at < '2024-01-02'" \
    langfuse > backup_2024-01-01.sql
```

### Q6: 如何处理内存不足的问题？

A: 实施以下解决方案：

1. **增加系统内存**
2. **调整容器内存限制**：
   ```yaml
   mem_limit: 4g
   ```
3. **优化数据库配置**：
   ```sql
   ALTER SYSTEM SET work_mem = '16MB';
   ```
4. **启用交换分区**：
   ```bash
   sudo fallocate -l 2G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   ```

### Q7: 如何实现多环境部署？

A: 使用不同的配置文件：

```bash
# 开发环境
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# 测试环境  
docker-compose -f docker-compose.yml -f docker-compose.test.yml up -d

# 生产环境
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Q8: 如何集成现有的身份认证系统？

A: 配置 NextAuth 提供程序：

```javascript
// 在 web 应用中配置
NEXTAUTH_PROVIDERS=google,github,custom
NEXTAUTH_CUSTOM_CLIENT_ID=your-client-id
NEXTAUTH_CUSTOM_CLIENT_SECRET=your-client-secret
```

---

## 总结

本指南提供了 Langfuse Docker 部署的完整解决方案，包括：

✅ **完整的 Docker Compose 配置**
✅ **LangChain v1.0.0 集成示例**  
✅ **详细的配置说明**
✅ **监控和维护指南**
✅ **故障排除方案**
✅ **性能优化建议**
✅ **安全配置指南**
✅ **生产环境部署方案**

通过遵循本指南，您可以成功部署一个稳定、高性能的 Langfuse 环境，并实现对 LangChain v1.0.0 应用的完整可观测性。

如有问题，请参考故障排除部分或查看项目文档。