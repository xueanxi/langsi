"""
Langfuse 配置管理模块
====================

这个模块提供了 Langfuse 的配置管理和初始化功能。
"""

import os
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
from langfuse import Langfuse
from langfuse.langchain import LangfuseHandler

@dataclass
class LangfuseConfig:
    """Langfuse 配置类"""
    public_key: str
    secret_key: str
    host: str = "http://localhost:3000"
    debug: bool = False
    timeout: int = 30
    max_retries: int = 3
    
    def __post_init__(self):
        """验证配置"""
        if not self.public_key:
            raise ValueError("public_key 不能为空")
        if not self.secret_key:
            raise ValueError("secret_key 不能为空")

class LangfuseManager:
    """Langfuse 管理器"""
    
    def __init__(self, config: LangfuseConfig):
        self.config = config
        self.client = None
        self.handler = None
        self._setup_logging()
    
    def _setup_logging(self):
        """设置日志"""
        level = logging.DEBUG if self.config.debug else logging.INFO
        logging.basicConfig(
            level=level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def initialize(self) -> bool:
        """初始化 Langfuse 客户端"""
        try:
            self.client = Langfuse(
                public_key=self.config.public_key,
                secret_key=self.config.secret_key,
                host=self.config.host,
                timeout=self.config.timeout,
                max_retries=self.config.max_retries
            )
            
            # 测试连接
            self.client.health()
            
            self.logger.info("Langfuse 客户端初始化成功")
            return True
            
        except Exception as e:
            self.logger.error(f"Langfuse 客户端初始化失败: {e}")
            return False
    
    def create_handler(self) -> Optional[LangfuseHandler]:
        """创建回调处理器"""
        if not self.client:
            self.logger.error("请先初始化客户端")
            return None
        
        try:
            self.handler = LangfuseHandler(
                public_key=self.config.public_key,
                secret_key=self.config.secret_key,
                host=self.config.host,
                timeout=self.config.timeout
            )
            
            self.logger.info("Langfuse 处理器创建成功")
            return self.handler
            
        except Exception as e:
            self.logger.error(f"Langfuse 处理器创建失败: {e}")
            return None
    
    def get_client(self) -> Optional[Langfuse]:
        """获取 Langfuse 客户端"""
        return self.client
    
    def get_handler(self) -> Optional[LangfuseHandler]:
        """获取 Langfuse 处理器"""
        return self.handler
    
    def create_trace(self, name: str, **kwargs) -> Any:
        """创建追踪"""
        if not self.client:
            self.logger.error("客户端未初始化")
            return None
        
        return self.client.trace(name=name, **kwargs)
    
    def log_error(self, error: str, metadata: Optional[Dict] = None):
        """记录错误"""
        if not self.client:
            self.logger.error("客户端未初始化")
            return
        
        try:
            self.client.error(error, metadata=metadata or {})
            self.logger.info("错误已记录到 Langfuse")
        except Exception as e:
            self.logger.error(f"记录错误失败: {e}")

# 全局管理器实例
_langfuse_manager: Optional[LangfuseManager] = None

def get_langfuse_manager() -> Optional[LangfuseManager]:
    """获取全局 Langfuse 管理器"""
    return _langfuse_manager

def initialize_langfuse(
    public_key: Optional[str] = None,
    secret_key: Optional[str] = None,
    host: Optional[str] = None,
    debug: bool = False
) -> LangfuseManager:
    """
    初始化 Langfuse
    
    Args:
        public_key: Langfuse 公钥
        secret_key: Langfuse 密钥
        host: Langfuse 主机地址
        debug: 是否启用调试模式
    
    Returns:
        LangfuseManager: 管理器实例
    """
    global _langfuse_manager
    
    # 从环境变量获取配置
    public_key = public_key or os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = secret_key or os.getenv("LANGFUSE_SECRET_KEY")
    host = host or os.getenv("LANGFUSE_HOST", "http://localhost:3000")
    
    if not public_key or not secret_key:
        raise ValueError(
            "请设置 LANGFUSE_PUBLIC_KEY 和 LANGFUSE_SECRET_KEY 环境变量"
            "或直接传入 public_key 和 secret_key 参数"
        )
    
    # 创建配置
    config = LangfuseConfig(
        public_key=public_key,
        secret_key=secret_key,
        host=host,
        debug=debug
    )
    
    # 创建管理器
    _langfuse_manager = LangfuseManager(config)
    
    # 初始化
    if not _langfuse_manager.initialize():
        raise RuntimeError("Langfuse 初始化失败")
    
    return _langfuse_manager

def get_langfuse_handler() -> Optional[LangfuseHandler]:
    """获取 Langfuse 处理器"""
    manager = get_langfuse_manager()
    if manager:
        return manager.get_handler()
    return None

def get_langfuse_client() -> Optional[Langfuse]:
    """获取 Langfuse 客户端"""
    manager = get_langfuse_manager()
    if manager:
        return manager.get_client()
    return None

def create_langfuse_trace(name: str, **kwargs) -> Any:
    """创建 Langfuse 追踪"""
    manager = get_langfuse_manager()
    if manager:
        return manager.create_trace(name, **kwargs)
    return None

def log_langfuse_error(error: str, metadata: Optional[Dict] = None):
    """记录 Langfuse 错误"""
    manager = get_langfuse_manager()
    if manager:
        manager.log_error(error, metadata)

# 装饰器函数
def with_langfuse_trace(name: str, **trace_kwargs):
    """
    装饰器：为函数添加 Langfuse 追踪
    
    Args:
        name: 追踪名称
        **trace_kwargs: 追踪参数
    
    Usage:
        @with_langfuse_trace("my_function")
        def my_function():
            pass
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            trace = create_langfuse_trace(name, **trace_kwargs)
            try:
                result = func(*args, **kwargs)
                if trace:
                    trace.update(output={"result": str(result)[:1000]})
                return result
            except Exception as e:
                if trace:
                    trace.update(metadata={"error": str(e), "error_type": type(e).__name__})
                log_langfuse_error(f"Function {func.__name__} failed: {e}")
                raise
        return wrapper
    return decorator

# 上下文管理器
class LangfuseContext:
    """
    Langfuse 上下文管理器
    
    Usage:
        with LangfuseContext("my_operation") as trace:
            # 执行操作
            trace.update(input={"data": "test"})
            result = some_operation()
            trace.update(output={"result": result})
    """
    
    def __init__(self, name: str, **kwargs):
        self.name = name
        self.kwargs = kwargs
        self.trace = None
    
    def __enter__(self):
        self.trace = create_langfuse_trace(self.name, **self.kwargs)
        return self.trace
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.trace:
            if exc_type:
                self.trace.update(
                    metadata={
                        "error": str(exc_val),
                        "error_type": exc_type.__name__,
                        "success": False
                    }
                )
                log_langfuse_error(f"Context {self.name} failed: {exc_val}")
            else:
                self.trace.update(metadata={"success": True})

# 配置验证函数
def validate_langfuse_config() -> Dict[str, Any]:
    """验证 Langfuse 配置"""
    config_status = {
        "public_key": bool(os.getenv("LANGFUSE_PUBLIC_KEY")),
        "secret_key": bool(os.getenv("LANGFUSE_SECRET_KEY")),
        "host": os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
        "client_initialized": False,
        "handler_created": False
    }
    
    try:
        manager = get_langfuse_manager()
        if manager:
            config_status["client_initialized"] = manager.get_client() is not None
            config_status["handler_created"] = manager.get_handler() is not None
    except:
        pass
    
    return config_status

# 健康检查函数
def langfuse_health_check() -> Dict[str, Any]:
    """Langfuse 健康检查"""
    health_status = {
        "status": "unknown",
        "client_connected": False,
        "response_time": None,
        "error": None
    }
    
    try:
        import time
        start_time = time.time()
        
        client = get_langfuse_client()
        if client:
            client.health()
            response_time = time.time() - start_time
            
            health_status.update({
                "status": "healthy",
                "client_connected": True,
                "response_time": round(response_time, 3)
            })
        else:
            health_status["error"] = "Client not initialized"
            
    except Exception as e:
        health_status.update({
            "status": "unhealthy",
            "error": str(e)
        })
    
    return health_status

if __name__ == "__main__":
    # 测试配置
    print("🔍 Langfuse 配置验证:")
    config = validate_langfuse_config()
    for key, value in config.items():
        status = "✅" if value else "❌"
        print(f"   {status} {key}: {value}")
    
    print("\n🏥 Langfuse 健康检查:")
    health = langfuse_health_check()
    for key, value in health.items():
        status = "✅" if (key == "status" and value == "healthy") or (key != "status" and value) else "❌"
        print(f"   {status} {key}: {value}")