# Langfuse + LangChain v1.0.0 集成使用指南

## 概述

本指南展示了如何在 LangChain v1.0.0 中集成 Langfuse 来追踪和监控 LLM 调用。Langfuse 是一个开源的 LLM 应用可观测性平台，类似于 LangSmith，但更加轻量级和自托管友好。

## 快速开始

### 1. 环境准备

确保您已经部署了 Langfuse Docker 环境：

```bash
# 启动 Langfuse 服务
./start.sh

# 或者使用 Makefile
make start
```

### 2. 安装依赖

```bash
cd examples
pip install -r requirements.txt
```

### 3. 配置环境变量

创建 `.env` 文件：

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置您的 Langfuse 配置：

```bash
LANGFUSE_PUBLIC_KEY=your-public-key
LANGFUSE_SECRET_KEY=your-secret-key
LANGFUSE_HOST=http://localhost:3000

# OpenAI 配置 (可选)
OPENAI_API_KEY=your-openai-api-key
```

### 4. 运行基本示例

```bash
python basic/langchain_integration.py
```

## 示例结构

### basic/ - 基础集成示例

- `langchain_integration.py` - 基本的 LangChain 与 Langfuse 集成
- `langfuse_config.py` - 配置管理模块

### advanced/ - 高级集成示例

- `advanced_integration.py` - 高级功能展示
  - 异步处理
  - 代理模式
  - 自定义指标
  - 性能监控
  - 批量操作

### debugging/ - 调试和监控示例

- `debug_monitoring.py` - 调试和监控工具
  - 实时监控
  - 错误分析
  - 性能分析
  - 调试工作流

## 核心功能

### 1. 基本追踪

```python
from langfuse.langchain import LangfuseHandler
from langchain_openai import ChatOpenAI

# 创建处理器
handler = LangfuseHandler(
    public_key="your-public-key",
    secret_key="your-secret-key",
    host="http://localhost:3000"
)

# 创建 LLM 并添加回调
llm = ChatOpenAI(
    model="gpt-3.5-turbo",
    callbacks=[handler]
)

# 使用追踪
with langfuse.trace() as trace:
    trace.update(name="My LLM Call", input={"prompt": "Hello"})
    result = llm.invoke("Hello")
    trace.update(output={"response": result})
```

### 2. 配置管理

```python
from langfuse_config import initialize_langfuse, get_langfuse_handler

# 初始化
manager = initialize_langfuse()
handler = get_langfuse_handler()
```

### 3. 装饰器追踪

```python
from langfuse_config import with_langfuse_trace

@with_langfuse_trace("my_function")
def my_function():
    # 函数逻辑
    pass
```

### 4. 上下文管理器

```python
from langfuse_config import LangfuseContext

with LangfuseContext("my_operation") as trace:
    # 执行操作
    trace.update(input=data)
    result = process_data(data)
    trace.update(output=result)
```

## 高级功能

### 异步处理

```python
import asyncio
from langfuse_config import LangfuseContext

async def async_processing():
    async with LangfuseContext("async_operation") as trace:
        # 异步操作
        result = await some_async_function()
        trace.update(output=result)
```

### 代理模式

```python
class LangChainProxy:
    def __init__(self, llm, langfuse_handler):
        self.llm = llm
        self.handler = langfuse_handler
    
    def invoke(self, input_data):
        with LangfuseContext("proxy_call") as trace:
            result = self.llm.invoke(input_data)
            trace.update(output=result)
            return result
```

### 性能监控

```python
import time
from langfuse_config import LangfuseContext

def monitored_function():
    start_time = time.time()
    
    with LangfuseContext("monitored_operation") as trace:
        result = expensive_operation()
        
        trace.update(
            metadata={
                "processing_time": time.time() - start_time,
                "performance": "good"  # 自定义指标
            }
        )
        
        return result
```

## 调试和监控

### 实时监控

```python
from debugging.debug_monitoring import LangfuseDebugger

debugger = LangfuseDebugger()
debugger.real_time_monitor(duration_seconds=60)
```

### 性能分析

```python
debugger.performance_analysis()
```

### 错误分析

```python
debugger.error_analysis()
```

## 最佳实践

### 1. 环境配置

- 使用环境变量存储敏感信息
- 为不同环境（开发、测试、生产）使用不同的配置
- 定期轮换 API 密钥

### 2. 追踪命名

- 使用有意义的追踪名称
- 包含操作类型和上下文信息
- 保持命名一致性

### 3. 错误处理

- 总是使用 try-catch 包装关键操作
- 记录错误到 Langfuse
- 提供足够的错误上下文

### 4. 性能优化

- 避免在热路径中创建追踪对象
- 使用批量操作减少 API 调用
- 适当设置采样率

### 5. 数据隐私

- 不要在追踪中包含敏感信息
- 使用数据脱敏
- 遵守数据保护法规

## 故障排除

### 常见问题

1. **连接失败**
   - 检查 Langfuse 服务是否运行
   - 验证 API 密钥是否正确
   - 检查网络连接

2. **性能问题**
   - 减少追踪频率
   - 使用异步处理
   - 优化数据库查询

3. **内存使用**
   - 定期清理追踪对象
   - 使用弱引用
   - 监控内存使用

### 调试工具

```python
# 健康检查
from langfuse_config import langfuse_health_check
health = langfuse_health_check()

# 配置验证
from langfuse_config import validate_langfuse_config
config = validate_langfuse_config()
```

## 监控仪表板

访问 Langfuse 控制台查看：

- 追踪列表和详情
- 性能指标
- 错误分析
- 用户活动
- API 使用统计

默认访问地址：`http://localhost:3000`

## 扩展功能

### 自定义指标

```python
trace.update(metadata={
    "custom_metric_1": value1,
    "custom_metric_2": value2,
    "user_satisfaction": 4.5
})
```

### 批量操作

```python
for item in batch_data:
    with LangfuseContext(f"batch_item_{item.id}") as trace:
        result = process_item(item)
        trace.update(output=result)
```

### 异步监控

```python
import asyncio

async def async_monitoring():
    tasks = []
    for item in items:
        task = process_with_tracing(item)
        tasks.append(task)
    
    results = await asyncio.gather(*tasks)
    return results
```

## 支持和反馈

如果您在使用过程中遇到问题：

1. 检查 Langfuse 控制台的错误日志
2. 查看本指南的故障排除部分
3. 参考 Langfuse 官方文档
4. 在 GitHub 上提交 Issue

## 更新日志

- v1.0.0 - 初始版本，支持 LangChain v1.0.0
- v1.1.0 - 添加异步处理支持
- v1.2.0 - 增加调试和监控工具