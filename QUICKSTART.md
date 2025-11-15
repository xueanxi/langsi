# Langfuse Docker 部署快速指南

## 🚀 5分钟快速启动

### 前提条件
- Docker 20.10+
- Docker Compose 2.0+
- 4GB+ RAM
- 20GB+ 可用空间

### 快速部署

```bash
# 1. 下载所有文件到目录
mkdir langfuse-docker && cd langfuse-docker

# 2. 复制所有提供的文件到目录

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，设置必需的密钥

# 4. 启动服务
./start.sh
# 或
make start

# 5. 访问控制台
# 打开浏览器访问: http://localhost:3000
```

## 📋 必需配置

编辑 `.env` 文件，设置以下必需项：

```bash
# 安全密钥 (必须设置，32+ 字符)
NEXTAUTH_SECRET=your-super-secret-nextauth-key-min-32-chars
ENCRYPTION_KEY=your-32-character-encryption-key

# 数据库密码
POSTGRES_PASSWORD=your-secure-password
CLICKHOUSE_PASSWORD=your-secure-password
REDIS_PASSWORD=your-secure-password

# MinIO 配置
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=your-secure-minio-password
```

## 🔧 常用命令

```bash
# 启动服务
make start

# 停止服务
make stop

# 查看状态
make status

# 查看日志
make logs

# 健康检查
make health

# 创建备份
make backup

# 更新系统
make update
```

## 📊 服务端口

| 服务 | 端口 | 访问地址 |
|------|------|----------|
| Langfuse Web | 3000 | http://localhost:3000 |
| MinIO 控制台 | 9001 | http://localhost:9001 |
| PostgreSQL | 5432 | 内部访问 |
| Redis | 6379 | 内部访问 |
| ClickHouse | 8123 | 内部访问 |

## 🔗 LangChain 集成

### 基本用法

```python
from langfuse.langchain import LangfuseHandler
from langchain_openai import ChatOpenAI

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
    result = llm.invoke("Hello")
    trace.update(output={"response": result})
```

## 🆘 故障排除

### 服务无法启动
```bash
# 检查配置
docker-compose config

# 查看日志
docker-compose logs [service-name]

# 重启服务
docker-compose restart
```

### 端口占用
```bash
# 检查端口占用
netstat -tulpn | grep :3000

# 修改 .env 中的端口配置
WEB_PORT=3001
```

### 内存不足
```bash
# 检查内存使用
docker stats

# 清理系统
docker system prune
```

## 📚 详细文档

完整文档请查看 [README.md](README.md)，包含：
- 详细部署步骤
- 配置说明
- 监控和维护
- 性能优化
- 安全配置
- 生产环境部署

## 🆘 获取帮助

- 查看日志: `make logs`
- 健康检查: `make health`
- 性能监控: `make monitor`
- 备份数据: `make backup`

## ✅ 验证部署

部署完成后，访问 http://localhost:3000，应该能看到 Langfuse 控制台。

运行集成测试：
```bash
cd examples
pip install -r requirements.txt
python basic/langchain_integration.py
```

---

**🎉 恭喜！您的 Langfuse 环境已准备就绪！**