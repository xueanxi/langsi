"""
Langfuse 高级集成示例
===================

这个模块展示了 Langfuse 的高级功能，包括：
- 异步处理
- 代理模式
- 自定义指标
- 性能监控
- 批量操作
"""

import asyncio
import time
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import tool
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from langfuse.langchain import LangfuseHandler
from langfuse import Langfuse

# 导入配置模块
from langfuse_config import (
    initialize_langfuse, 
    get_langfuse_client, 
    get_langfuse_handler,
    LangfuseContext,
    with_langfuse_trace,
    langfuse_health_check
)

class LangfuseAdvancedIntegration:
    """Langfuse 高级集成类"""
    
    def __init__(self):
        self.langfuse_client = None
        self.langfuse_handler = None
        self._setup()
    
    def _setup(self):
        """设置 Langfuse"""
        try:
            manager = initialize_langfuse(debug=True)
            self.langfuse_client = manager.get_client()
            self.langfuse_handler = manager.get_handler()
            print("✅ Langfuse 高级集成初始化成功")
        except Exception as e:
            print(f"❌ Langfuse 初始化失败: {e}")
    
    @with_langfuse_trace("async_langchain_processing")
    async def async_langchain_processing(self, topics: List[str]) -> List[Dict]:
        """
        异步处理多个 LangChain 请求
        
        Args:
            topics: 主题列表
            
        Returns:
            处理结果列表
        """
        if not self.langfuse_handler:
            raise RuntimeError("Langfuse 未初始化")
        
        # 创建 LLM 实例
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.7,
            callbacks=[self.langfuse_handler]
        )
        
        # 创建提示模板
        prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个专业的AI技术顾问。"),
            ("human", "请用简洁的语言解释 {topic}，控制在50字以内。")
        ])
        
        output_parser = StrOutputParser()
        chain = prompt | llm | output_parser
        
        # 异步处理任务
        async def process_topic(topic: str) -> Dict:
            async with LangfuseContext(f"async_topic_{topic}") as trace:
                trace.update(input={"topic": topic})
                
                try:
                    # 模拟异步处理时间
                    await asyncio.sleep(0.1)
                    
                    result = await asyncio.to_thread(chain.invoke, {"topic": topic})
                    
                    trace.update(output={"response": result})
                    
                    return {
                        "topic": topic,
                        "response": result,
                        "success": True,
                        "timestamp": datetime.now().isoformat()
                    }
                    
                except Exception as e:
                    trace.update(metadata={"error": str(e)})
                    return {
                        "topic": topic,
                        "error": str(e),
                        "success": False,
                        "timestamp": datetime.now().isoformat()
                    }
        
        # 并发执行所有任务
        tasks = [process_topic(topic) for topic in topics]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                processed_results.append({
                    "error": str(result),
                    "success": False,
                    "timestamp": datetime.now().isoformat()
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    def proxy_pattern_example(self):
        """
        代理模式示例 - 包装 LangChain 调用
        """
        print("\n🔄 代理模式示例...")
        
        class LangChainProxy:
            """LangChain 代理类"""
            
            def __init__(self, llm, langfuse_handler):
                self.llm = llm
                self.langfuse_handler = langfuse_handler
                self.call_count = 0
            
            def invoke(self, input_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
                """代理调用方法"""
                self.call_count += 1
                
                with LangfuseContext(
                    f"proxy_invoke_{self.call_count}",
                    input=input_data,
                    metadata={
                        "proxy_mode": True,
                        "call_count": self.call_count,
                        "kwargs": kwargs
                    }
                ) as trace:
                    try:
                        start_time = time.time()
                        
                        # 执行实际的 LLM 调用
                        result = self.llm.invoke(input_data, **kwargs)
                        
                        end_time = time.time()
                        processing_time = end_time - start_time
                        
                        # 更新追踪信息
                        trace.update(
                            output={"response": str(result.content)[:1000]},
                            metadata={
                                "processing_time": processing_time,
                                "tokens_used": getattr(result, 'response_metadata', {}).get('token_usage', {}),
                                "success": True
                            }
                        )
                        
                        return {
                            "content": result.content,
                            "processing_time": processing_time,
                            "trace_id": trace.id,
                            "success": True
                        }
                        
                    except Exception as e:
                        trace.update(metadata={"error": str(e), "success": False})
                        return {
                            "error": str(e),
                            "trace_id": trace.id,
                            "success": False
                        }
        
        # 创建代理实例
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.7,
            callbacks=[self.langfuse_handler]
        )
        
        proxy = LangChainProxy(llm, self.langfuse_handler)
        
        # 测试代理调用
        test_inputs = [
            {"role": "user", "content": "什么是人工智能？"},
            {"role": "user", "content": "解释机器学习的基本概念"},
            {"role": "user", "content": "深度学习有什么特点？"}
        ]
        
        results = []
        for input_data in test_inputs:
            result = proxy.invoke(input_data)
            results.append(result)
            print(f"✅ 代理调用 {proxy.call_count}: {result.get('content', result.get('error', ''))[:50]}...")
        
        return results
    
    def custom_metrics_example(self):
        """
        自定义指标示例
        """
        print("\n📊 自定义指标示例...")
        
        # 创建自定义指标追踪
        with LangfuseContext("custom_metrics_demo") as trace:
            # 模拟不同的指标
            metrics = {
                "user_satisfaction": 4.5,
                "response_quality": 0.92,
                "processing_speed": 1.23,
                "error_rate": 0.05,
                "cost_per_request": 0.002
            }
            
            # 记录指标
            for metric_name, value in metrics.items():
                trace.update(
                    metadata={
                        f"metric_{metric_name}": value,
                        "metric_type": "performance",
                        "timestamp": datetime.now().isoformat()
                    }
                )
            
            # 模拟性能监控
            performance_data = {
                "cpu_usage": 45.2,
                "memory_usage": 67.8,
                "response_time_p95": 1.45,
                "response_time_p99": 2.87,
                "throughput": 125.6
            }
            
            trace.update(metadata=performance_data)
            
            print("✅ 自定义指标已记录到 Langfuse")
            return metrics
    
    def batch_operations_example(self):
        """
        批量操作示例
        """
        print("\n📦 批量操作示例...")
        
        # 创建批量处理追踪
        with LangfuseContext("batch_operations") as trace:
            trace.update(
                input={"operation_type": "batch_processing"},
                metadata={
                    "batch_id": f"batch_{int(time.time())}",
                    "total_items": 0,
                    "processed_items": 0,
                    "failed_items": 0
                }
            )
            
            # 模拟批量数据
            batch_data = [
                {"id": 1, "content": "分析市场趋势", "priority": "high"},
                {"id": 2, "content": "优化产品设计", "priority": "medium"},
                {"id": 3, "content": "改进用户体验", "priority": "high"},
                {"id": 4, "content": "更新技术文档", "priority": "low"},
                {"id": 5, "content": "部署新功能", "priority": "high"}
            ]
            
            trace.update(metadata={"total_items": len(batch_data)})
            
            # 批量处理
            results = []
            failed_count = 0
            
            for i, item in enumerate(batch_data):
                try:
                    # 模拟处理时间
                    time.sleep(0.1)
                    
                    # 模拟处理结果
                    result = {
                        "id": item["id"],
                        "status": "completed",
                        "processed_at": datetime.now().isoformat(),
                        "result": f"已处理: {item['content']}"
                    }
                    
                    results.append(result)
                    
                    # 更新进度
                    trace.update(
                        metadata={
                            "processed_items": i + 1,
                            "failed_items": failed_count,
                            "current_item": item["id"]
                        }
                    )
                    
                    print(f"✅ 处理项目 {item['id']}: {item['content']}")
                    
                except Exception as e:
                    failed_count += 1
                    error_result = {
                        "id": item["id"],
                        "status": "failed",
                        "error": str(e),
                        "processed_at": datetime.now().isoformat()
                    }
                    results.append(error_result)
                    
                    print(f"❌ 处理项目 {item['id']} 失败: {e}")
            
            # 最终更新
            trace.update(
                output={
                    "results": results,
                    "summary": {
                        "total": len(batch_data),
                        "successful": len(results) - failed_count,
                        "failed": failed_count,
                        "success_rate": (len(results) - failed_count) / len(batch_data)
                    }
                }
            )
            
            return results
    
    def performance_monitoring_example(self):
        """
        性能监控示例
        """
        print("\n⚡ 性能监控示例...")
        
        # 创建性能监控追踪
        with LangfuseContext("performance_monitoring") as trace:
            # 模拟性能测试
            performance_tests = []
            
            for i in range(5):
                test_start = time.time()
                
                try:
                    # 模拟 LLM 调用
                    llm = ChatOpenAI(
                        model="gpt-3.5-turbo",
                        temperature=0.7,
                        callbacks=[self.langfuse_handler]
                    )
                    
                    prompt = ChatPromptTemplate.from_messages([
                        ("human", f"这是第 {i+1} 次性能测试")
                    ])
                    
                    chain = prompt | llm | StrOutputParser()
                    result = chain.invoke({})
                    
                    test_end = time.time()
                    test_duration = test_end - test_start
                    
                    test_result = {
                        "test_id": i + 1,
                        "duration": test_duration,
                        "success": True,
                        "response_length": len(result),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    performance_tests.append(test_result)
                    
                    print(f"✅ 测试 {i+1}: {test_duration:.3f}s")
                    
                except Exception as e:
                    test_end = time.time()
                    test_duration = test_end - test_start
                    
                    test_result = {
                        "test_id": i + 1,
                        "duration": test_duration,
                        "success": False,
                        "error": str(e),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    performance_tests.append(test_result)
                    print(f"❌ 测试 {i+1} 失败: {e}")
            
            # 计算性能统计
            successful_tests = [t for t in performance_tests if t["success"]]
            if successful_tests:
                avg_duration = sum(t["duration"] for t in successful_tests) / len(successful_tests)
                min_duration = min(t["duration"] for t in successful_tests)
                max_duration = max(t["duration"] for t in successful_tests)
                
                performance_stats = {
                    "total_tests": len(performance_tests),
                    "successful_tests": len(successful_tests),
                    "success_rate": len(successful_tests) / len(performance_tests),
                    "avg_duration": avg_duration,
                    "min_duration": min_duration,
                    "max_duration": max_duration,
                    "all_tests": performance_tests
                }
                
                trace.update(
                    output={"performance_stats": performance_stats}
                )
                
                print(f"📊 性能统计:")
                print(f"   总测试数: {performance_stats['total_tests']}")
                print(f"   成功率: {performance_stats['success_rate']:.2%}")
                print(f"   平均耗时: {avg_duration:.3f}s")
                print(f"   最快耗时: {min_duration:.3f}s")
                print(f"   最慢耗时: {max_duration:.3f}s")
                
                return performance_stats
            
            return {"error": "没有成功的测试"}

def main():
    """主函数"""
    print("🚀 Langfuse 高级集成示例")
    print("=" * 40)
    
    # 健康检查
    health = langfuse_health_check()
    if health["status"] != "healthy":
        print(f"❌ Langfuse 健康检查失败: {health.get('error', 'Unknown error')}")
        return
    
    print(f"✅ Langfuse 健康检查通过 (响应时间: {health['response_time']}s)")
    
    # 创建高级集成实例
    integration = LangfuseAdvancedIntegration()
    
    try:
        # 异步处理示例
        print("\n🔄 异步处理示例...")
        topics = ["自然语言处理", "计算机视觉", "强化学习"]
        results = asyncio.run(integration.async_langchain_processing(topics))
        print(f"✅ 异步处理完成，处理了 {len(results)} 个主题")
        
        # 代理模式示例
        integration.proxy_pattern_example()
        
        # 自定义指标示例
        integration.custom_metrics_example()
        
        # 批量操作示例
        integration.batch_operations_example()
        
        # 性能监控示例
        integration.performance_monitoring_example()
        
        print("\n🎉 所有高级示例运行完成!")
        print("📊 请访问 Langfuse 控制台查看详细的追踪数据")
        
    except KeyboardInterrupt:
        print("\n⏹️  用户中断执行")
    except Exception as e:
        print(f"\n💥 意外错误: {e}")
        if integration.langfuse_client:
            integration.langfuse_client.error(
                str(e),
                metadata={"component": "advanced_integration_main"}
            )

if __name__ == "__main__":
    main()