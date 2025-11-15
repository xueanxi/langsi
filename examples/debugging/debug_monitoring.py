"""
Langfuse 调试和监控示例
====================

这个模块提供了 Langfuse 的调试和监控功能，包括：
- 实时监控
- 错误追踪
- 性能分析
- 调试工具
"""

import asyncio
import time
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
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

class LangfuseDebugger:
    """Langfuse 调试器"""
    
    def __init__(self):
        self.langfuse_client = None
        self.langfuse_handler = None
        self.logger = logging.getLogger(__name__)
        self.performance_data = []
        self.error_counts = {}
        self._setup()
    
    def _setup(self):
        """设置调试器"""
        try:
            manager = initialize_langfuse(debug=True)
            self.langfuse_client = manager.get_client()
            self.langfuse_handler = manager.get_handler()
            
            # 设置详细日志
            logging.basicConfig(
                level=logging.DEBUG,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            
            print("✅ Langfuse 调试器初始化成功")
        except Exception as e:
            print(f"❌ Langfuse 调试器初始化失败: {e}")
    
    def instrument_langchain(self, llm):
        """
        为 LangChain 添加调试 instrumentation
        
        Args:
            llm: LangChain LLM 实例
        """
        class DebuggingLLM:
            def __init__(self, original_llm, debugger):
                self.original_llm = original_llm
                self.debugger = debugger
                self.call_count = 0
            
            def invoke(self, input_data, **kwargs):
                self.call_count += 1
                call_id = f"call_{self.call_count}"
                
                start_time = time.time()
                
                with LangfuseContext(
                    f"debug_invoke_{call_id}",
                    input=input_data,
                    metadata={
                        "debug_mode": True,
                        "call_id": call_id,
                        "kwargs": kwargs,
                        "instrumentation": "debugging_llm"
                    }
                ) as trace:
                    try:
                        # 记录调用前状态
                        trace.update(metadata={
                            "pre_call_timestamp": datetime.now().isoformat(),
                            "input_size": len(str(input_data)),
                            "kwargs_count": len(kwargs)
                        })
                        
                        # 执行实际调用
                        result = self.original_llm.invoke(input_data, **kwargs)
                        
                        # 计算处理时间
                        end_time = time.time()
                        processing_time = end_time - start_time
                        
                        # 记录性能数据
                        self.debugger.performance_data.append({
                            "call_id": call_id,
                            "processing_time": processing_time,
                            "timestamp": datetime.now().isoformat(),
                            "success": True
                        })
                        
                        # 更新追踪
                        trace.update(
                            output={
                                "response": str(result.content)[:1000],
                                "processing_time": processing_time
                            },
                            metadata={
                                "post_call_timestamp": datetime.now().isoformat(),
                                "response_size": len(str(result.content)),
                                "success": True,
                                "performance_data": {
                                    "processing_time": processing_time,
                                    "tokens_used": getattr(result, 'response_metadata', {}).get('token_usage', {})
                                }
                            }
                        )
                        
                        self.logger.debug(f"调用 {call_id} 成功，耗时 {processing_time:.3f}s")
                        return result
                        
                    except Exception as e:
                        # 记录错误
                        end_time = time.time()
                        processing_time = end_time - start_time
                        
                        error_key = type(e).__name__
                        self.debugger.error_counts[error_key] = self.debugger.error_counts.get(error_key, 0) + 1
                        
                        # 记录错误性能数据
                        self.debugger.performance_data.append({
                            "call_id": call_id,
                            "processing_time": processing_time,
                            "timestamp": datetime.now().isoformat(),
                            "success": False,
                            "error": str(e)
                        })
                        
                        trace.update(
                            metadata={
                                "error": str(e),
                                "error_type": type(e).__name__,
                                "error_count": self.debugger.error_counts[error_key],
                                "success": False
                            }
                        )
                        
                        self.logger.error(f"调用 {call_id} 失败: {e}")
                        raise
        
        return DebuggingLLM(llm, self)
    
    def real_time_monitor(self, duration_seconds: int = 60):
        """
        实时监控模式
        
        Args:
            duration_seconds: 监控持续时间（秒）
        """
        print(f"\n🔍 开始实时监控 (持续 {duration_seconds} 秒)...")
        print("按 Ctrl+C 停止监控")
        
        start_time = time.time()
        call_count = 0
        
        try:
            while time.time() - start_time < duration_seconds:
                # 模拟一些调用
                call_count += 1
                
                # 创建监控追踪
                with LangfuseContext(
                    f"monitor_call_{call_count}",
                    metadata={
                        "monitor_mode": True,
                        "call_number": call_count,
                        "monitoring_duration": duration_seconds
                    }
                ) as trace:
                    try:
                        # 模拟处理时间
                        processing_time = 0.1 + (call_count % 5) * 0.05
                        time.sleep(processing_time)
                        
                        trace.update(
                            output={"status": "monitoring"},
                            metadata={
                                "processing_time": processing_time,
                                "monitor_status": "active",
                                "elapsed_time": time.time() - start_time
                            }
                        )
                        
                        # 打印实时状态
                        if call_count % 10 == 0:
                            print(f"📊 监控进度: {call_count} 次调用，"
                                  f"耗时 {time.time() - start_time:.1f}s")
                    
                    except Exception as e:
                        trace.update(metadata={"error": str(e)})
                        print(f"⚠️  监控调用 {call_count} 失败: {e}")
                
                time.sleep(1)  # 每秒一次调用
            
            print("✅ 实时监控完成")
            
        except KeyboardInterrupt:
            print("\n⏹️  用户停止监控")
    
    def error_analysis(self):
        """错误分析"""
        print("\n🚨 错误分析报告")
        print("=" * 30)
        
        if not self.error_counts:
            print("✅ 没有发现错误")
            return
        
        total_errors = sum(self.error_counts.values())
        print(f"总错误数: {total_errors}")
        print("\n错误类型分布:")
        
        for error_type, count in sorted(self.error_counts.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / total_errors) * 100
            print(f"  {error_type}: {count} 次 ({percentage:.1f}%)")
        
        # 记录分析结果到 Langfuse
        with LangfuseContext("error_analysis") as trace:
            trace.update(
                output={
                    "total_errors": total_errors,
                    "error_breakdown": self.error_counts
                },
                metadata={
                    "analysis_timestamp": datetime.now().isoformat(),
                    "error_rate": total_errors / max(len(self.performance_data), 1)
                }
            )
    
    def performance_analysis(self):
        """性能分析"""
        print("\n⚡ 性能分析报告")
        print("=" * 30)
        
        if not self.performance_data:
            print("没有性能数据")
            return
        
        successful_calls = [d for d in self.performance_data if d["success"]]
        failed_calls = [d for d in self.performance_data if not d["success"]]
        
        print(f"总调用数: {len(self.performance_data)}")
        print(f"成功调用: {len(successful_calls)}")
        print(f"失败调用: {len(failed_calls)}")
        
        if successful_calls:
            processing_times = [d["processing_time"] for d in successful_calls]
            
            stats = {
                "min": min(processing_times),
                "max": max(processing_times),
                "avg": sum(processing_times) / len(processing_times),
                "p95": sorted(processing_times)[int(len(processing_times) * 0.95)] if len(processing_times) > 20 else max(processing_times)
            }
            
            print(f"\n性能统计:")
            print(f"  最快: {stats['min']:.3f}s")
            print(f"  最慢: {stats['max']:.3f}s")
            print(f"  平均: {stats['avg']:.3f}s")
            print(f"  P95: {stats['p95']:.3f}s")
            
            # 记录性能分析到 Langfuse
            with LangfuseContext("performance_analysis") as trace:
                trace.update(
                    output={
                        "performance_stats": stats,
                        "total_calls": len(self.performance_data),
                        "success_rate": len(successful_calls) / len(self.performance_data)
                    },
                    metadata={
                        "analysis_timestamp": datetime.now().isoformat(),
                        "performance_data_points": len(self.performance_data)
                    }
                )
    
    def debug_workflow(self):
        """调试完整工作流"""
        print("\n🔧 调试完整工作流...")
        
        # 创建调试用的 LLM
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.7,
            callbacks=[self.langfuse_handler]
        )
        
        # 包装为调试版本
        debug_llm = self.instrument_langchain(llm)
        
        # 创建简单的链
        prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个调试助手。"),
            ("human", "请回答: {question}")
        ])
        
        chain = prompt | debug_llm | StrOutputParser()
        
        # 测试问题
        test_questions = [
            "什么是人工智能？",
            "解释机器学习",
            "深度学习的特点",
            "自然语言处理应用",
            "计算机视觉技术"
        ]
        
        print(f"开始调试 {len(test_questions)} 个问题...")
        
        for i, question in enumerate(test_questions, 1):
            try:
                print(f"\n🔍 调试问题 {i}: {question}")
                
                with LangfuseContext(
                    f"debug_workflow_question_{i}",
                    input={"question": question},
                    metadata={
                        "debug_workflow": True,
                        "question_number": i,
                        "total_questions": len(test_questions)
                    }
                ) as trace:
                    result = chain.invoke({"question": question})
                    
                    trace.update(
                        output={"response": result},
                        metadata={
                            "response_length": len(result),
                            "debug_workflow_success": True
                        }
                    )
                    
                    print(f"✅ 回答: {result[:100]}...")
                    
            except Exception as e:
                print(f"❌ 问题 {i} 失败: {e}")
        
        # 生成调试报告
        self.error_analysis()
        self.performance_analysis()

class LangfuseMonitoringDashboard:
    """Langfuse 监控仪表板"""
    
    def __init__(self, langfuse_client: Optional[Langfuse] = None):
        self.client = langfuse_client or get_langfuse_client()
    
    async def get_recent_traces(self, limit: int = 10) -> List[Dict]:
        """获取最近的追踪"""
        if not self.client:
            return []
        
        try:
            # 这里应该调用 Langfuse API 获取追踪
            # 由于 API 可能变化，返回模拟数据
            return [
                {
                    "id": f"trace_{i}",
                    "name": f"Test Trace {i}",
                    "created_at": (datetime.now() - timedelta(minutes=i)).isoformat(),
                    "status": "success" if i % 4 != 0 else "error"
                }
                for i in range(limit)
            ]
        except Exception as e:
            print(f"获取追踪失败: {e}")
            return []
    
    def generate_monitoring_report(self) -> Dict[str, Any]:
        """生成监控报告"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "system_health": {},
            "performance_metrics": {},
            "error_summary": {},
            "recommendations": []
        }
        
        # 系统健康检查
        health = langfuse_health_check()
        report["system_health"] = health
        
        # 性能指标
        report["performance_metrics"] = {
            "response_time": health.get("response_time", 0),
            "connection_status": health.get("client_connected", False),
            "status": health.get("status", "unknown")
        }
        
        # 错误摘要
        report["error_summary"] = {
            "total_errors": 0,
            "error_rate": 0.0,
            "common_errors": []
        }
        
        # 建议
        if health.get("status") != "healthy":
            report["recommendations"].append("检查 Langfuse 服务状态")
        
        if health.get("response_time", 0) > 2.0:
            report["recommendations"].append("响应时间较长，考虑优化网络或服务配置")
        
        return report
    
    def print_dashboard(self):
        """打印监控仪表板"""
        print("\n📊 Langfuse 监控仪表板")
        print("=" * 40)
        
        report = self.generate_monitoring_report()
        
        # 系统健康
        print("\n🏥 系统健康:")
        health = report["system_health"]
        status_icon = "✅" if health.get("status") == "healthy" else "❌"
        print(f"  {status_icon} 状态: {health.get('status', 'unknown')}")
        print(f"  📡 连接: {'正常' if health.get('client_connected') else '异常'}")
        print(f"  ⏱️  响应时间: {health.get('response_time', 0):.3f}s")
        
        # 性能指标
        print("\n⚡ 性能指标:")
        perf = report["performance_metrics"]
        print(f"  📈 响应时间: {perf.get('response_time', 0):.3f}s")
        print(f"  🔗 连接状态: {'正常' if perf.get('connection_status') else '异常'}")
        
        # 错误摘要
        print("\n🚨 错误摘要:")
        errors = report["error_summary"]
        print(f"  总错误数: {errors.get('total_errors', 0)}")
        print(f"  错误率: {errors.get('error_rate', 0):.2%}")
        
        # 建议
        if report["recommendations"]:
            print("\n💡 建议:")
            for i, rec in enumerate(report["recommendations"], 1):
                print(f"  {i}. {rec}")
        else:
            print("\n✅ 系统运行正常")

def main():
    """主函数"""
    print("🔧 Langfuse 调试和监控示例")
    print("=" * 40)
    
    # 健康检查
    health = langfuse_health_check()
    if health["status"] != "healthy":
        print(f"❌ Langfuse 健康检查失败: {health.get('error', 'Unknown error')}")
        return
    
    print(f"✅ Langfuse 健康检查通过")
    
    # 创建调试器
    debugger = LangfuseDebugger()
    
    try:
        # 实时监控
        debugger.real_time_monitor(30)  # 30秒监控
        
        # 调试工作流
        debugger.debug_workflow()
        
        # 监控仪表板
        dashboard = LangfuseMonitoringDashboard()
        dashboard.print_dashboard()
        
        print("\n🎉 调试和监控示例完成!")
        print("📊 请访问 Langfuse 控制台查看详细的调试信息")
        
    except KeyboardInterrupt:
        print("\n⏹️  用户中断执行")
    except Exception as e:
        print(f"\n💥 意外错误: {e}")
        if debugger.langfuse_client:
            debugger.langfuse_client.error(
                str(e),
                metadata={"component": "debugging_main"}
            )

if __name__ == "__main__":
    main()