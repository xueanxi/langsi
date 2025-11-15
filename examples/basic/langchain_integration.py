"""
Langfuse 与 LangChain v1.0.0 基本集成示例
=========================================

这个示例展示了如何在 LangChain v1.0.0 中集成 Langfuse 来追踪和监控 LLM 调用。
"""

import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langfuse.langchain import LangfuseHandler
from langfuse import Langfuse

# 配置 Langfuse
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "your-public-key")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "your-secret-key")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "http://localhost:3000")

# 初始化 Langfuse 客户端
langfuse = Langfuse(
    public_key=LANGFUSE_PUBLIC_KEY,
    secret_key=LANGFUSE_SECRET_KEY,
    host=LANGFUSE_HOST
)

def basic_langchain_integration():
    """
    基本的 LangChain 与 Langfuse 集成示例
    """
    print("🚀 开始基本集成示例...")
    
    # 1. 创建 Langfuse 回调处理器
    langfuse_handler = LangfuseHandler(
        public_key=LANGFUSE_PUBLIC_KEY,
        secret_key=LANGFUSE_SECRET_KEY,
        host=LANGFUSE_HOST
    )
    
    # 2. 创建 LLM 实例并添加回调
    llm = ChatOpenAI(
        model="gpt-3.5-turbo",
        temperature=0.7,
        callbacks=[langfuse_handler]
    )
    
    # 3. 创建提示模板
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个有用的AI助手。"),
        ("human", "请解释一下 {topic}，用简单易懂的语言。")
    ])
    
    # 4. 创建输出解析器
    output_parser = StrOutputParser()
    
    # 5. 创建链
    chain = prompt | llm | output_parser
    
    # 6. 执行链并追踪
    try:
        # 开始追踪
        with langfuse.trace() as trace:
            trace.update(
                name="LangChain Basic Example",
                input={"topic": "人工智能"},
                metadata={
                    "user_id": "user_123",
                    "session_id": "session_456",
                    "environment": "development"
                }
            )
            
            # 执行链
            result = chain.invoke({"topic": "人工智能"})
            
            # 更新追踪结果
            trace.update(
                output={"response": result},
                metadata={
                    "completion_tokens": len(result.split()),
                    "processing_time": "N/A"  # 实际项目中可以添加时间测量
                }
            )
            
            print(f"✅ 响应: {result}")
            print(f"🔗 Langfuse 追踪ID: {trace.id}")
            
    except Exception as e:
        print(f"❌ 错误: {e}")
        # 记录错误到 Langfuse
        langfuse.error(str(e), metadata={"component": "basic_integration"})

def advanced_langchain_integration():
    """
    高级 LangChain 与 Langfuse 集成示例
    """
    print("\n🔬 开始高级集成示例...")
    
    # 创建更复杂的链
    from langchain_core.tools import tool
    from langchain_core.runnables import RunnablePassthrough
    
    # 定义工具
    @tool
    def get_weather(city: str) -> str:
        """获取指定城市的天气信息"""
        # 模拟天气API调用
        weather_data = {
            "北京": "晴朗，15°C",
            "上海": "多云，18°C", 
            "广州": "小雨，22°C"
        }
        return weather_data.get(city, "未知城市")
    
    # 创建带工具的链
    tools = [get_weather]
    
    # 使用 Langfuse 追踪工具调用
    langfuse_handler = LangfuseHandler(
        public_key=LANGFUSE_PUBLIC_KEY,
        secret_key=LANGFUSE_SECRET_KEY,
        host=LANGFUSE_HOST
    )
    
    # 创建带有工具的 LLM
    llm_with_tools = ChatOpenAI(
        model="gpt-3.5-turbo",
        temperature=0.7,
        callbacks=[langfuse_handler]
    ).bind_tools(tools)
    
    # 创建提示模板
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个有用的AI助手，可以使用工具来获取信息。"),
        ("human", "{input}")
    ])
    
    # 创建链
    chain = prompt | llm_with_tools | StrOutputParser()
    
    try:
        with langfuse.trace() as trace:
            trace.update(
                name="LangChain Advanced Example",
                input={"input": "北京今天天气怎么样？"},
                metadata={
                    "user_id": "user_789",
                    "session_id": "session_101",
                    "chain_type": "tool_enhanced",
                    "tools_available": [tool.name for tool in tools]
                }
            )
            
            # 执行链
            result = chain.invoke({"input": "北京今天天气怎么样？"})
            
            trace.update(
                output={"response": result},
                metadata={
                    "tools_used": [get_weather.name],
                    "chain_complexity": "high"
                }
            )
            
            print(f"✅ 高级响应: {result}")
            print(f"🔗 Langfuse 追踪ID: {trace.id}")
            
    except Exception as e:
        print(f"❌ 错误: {e}")
        langfuse.error(str(e), metadata={"component": "advanced_integration"})

def batch_processing_example():
    """
    批量处理示例，展示如何追踪多个请求
    """
    print("\n📦 开始批量处理示例...")
    
    topics = ["机器学习", "深度学习", "自然语言处理", "计算机视觉"]
    
    langfuse_handler = LangfuseHandler(
        public_key=LANGFUSE_PUBLIC_KEY,
        secret_key=LANGFUSE_SECRET_KEY,
        host=LANGFUSE_HOST
    )
    
    llm = ChatOpenAI(
        model="gpt-3.5-turbo",
        temperature=0.7,
        callbacks=[langfuse_handler]
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个专业的AI技术专家。"),
        ("human", "简要介绍一下 {topic}，控制在100字以内。")
    ])
    
    output_parser = StrOutputParser()
    chain = prompt | llm | output_parser
    
    # 批量处理
    results = []
    
    with langfuse.trace() as trace:
        trace.update(
            name="LangChain Batch Processing",
            input={"topics": topics, "batch_size": len(topics)},
            metadata={
                "user_id": "user_batch",
                "processing_type": "batch",
                "total_topics": len(topics)
            }
        )
        
        for i, topic in enumerate(topics):
            try:
                result = chain.invoke({"topic": topic})
                results.append({"topic": topic, "response": result})
                
                # 更新进度
                trace.update(
                    metadata={
                        "completed_topics": i + 1,
                        "current_topic": topic
                    }
                )
                
                print(f"✅ 话题 {i+1}: {topic} -> {result[:50]}...")
                
            except Exception as e:
                print(f"❌ 处理话题 {topic} 时出错: {e}")
                langfuse.error(
                    f"Failed to process topic: {topic}",
                    metadata={"topic": topic, "error": str(e)}
                )
        
        # 最终更新
        trace.update(
            output={"results": results},
            metadata={
                "total_completed": len(results),
                "success_rate": len(results) / len(topics)
            }
        )
    
    print(f"✅ 批量处理完成，处理了 {len(results)} 个话题")

def error_handling_example():
    """
    错误处理示例，展示如何在出错时记录到 Langfuse
    """
    print("\n🚨 开始错误处理示例...")
    
    langfuse_handler = LangfuseHandler(
        public_key=LANGFUSE_PUBLIC_KEY,
        secret_key=LANGFUSE_SECRET_KEY,
        host=LANGFUSE_HOST
    )
    
    llm = ChatOpenAI(
        model="gpt-3.5-turbo",
        temperature=0.7,
        callbacks=[langfuse_handler]
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个有用的AI助手。"),
        ("human", "{question}")
    ])
    
    chain = prompt | llm | StrOutputParser()
    
    # 测试各种错误情况
    test_cases = [
        {"question": "正常问题", "should_fail": False},
        {"question": "", "should_fail": False},  # 空问题
        {"question": "x" * 10000, "should_fail": False},  # 超长问题
        {"question": None, "should_fail": True},  # None值
    ]
    
    for i, test_case in enumerate(test_cases):
        try:
            with langfuse.trace() as trace:
                trace.update(
                    name=f"Error Handling Test {i+1}",
                    input=test_case,
                    metadata={
                        "test_case": i + 1,
                        "should_fail": test_case["should_fail"],
                        "test_type": "error_handling"
                    }
                )
                
                if test_case["should_fail"]:
                    # 故意触发错误
                    raise ValueError(f"测试错误: {test_case}")
                
                result = chain.invoke(test_case)
                
                trace.update(
                    output={"response": result},
                    metadata={
                        "test_result": "success",
                        "response_length": len(result)
                    }
                )
                
                print(f"✅ 测试 {i+1} 成功: {result[:50]}...")
                
        except Exception as e:
            print(f"❌ 测试 {i+1} 失败: {e}")
            
            # 记录错误到 Langfuse
            langfuse.error(
                str(e),
                metadata={
                    "test_case": test_case,
                    "error_type": type(e).__name__,
                    "trace_id": trace.id if 'trace' in locals() else None
                }
            )

def main():
    """
    主函数，运行所有示例
    """
    print("🎯 Langfuse + LangChain v1.0.0 集成示例")
    print("=" * 50)
    
    # 检查环境变量
    if not all([LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY]):
        print("⚠️  请设置 LANGFUSE_PUBLIC_KEY 和 LANGFUSE_SECRET_KEY 环境变量")
        print("   或者在代码中直接替换这些值")
        return
    
    try:
        # 运行基本示例
        basic_langchain_integration()
        
        # 运行高级示例
        advanced_langchain_integration()
        
        # 运行批量处理示例
        batch_processing_example()
        
        # 运行错误处理示例
        error_handling_example()
        
        print("\n🎉 所有示例运行完成!")
        print("📊 请访问 Langfuse 控制台查看追踪结果:")
        print(f"   {LANGFUSE_HOST}")
        
    except KeyboardInterrupt:
        print("\n⏹️  用户中断执行")
    except Exception as e:
        print(f"\n💥 意外错误: {e}")
        langfuse.error(str(e), metadata={"main_function": True})

if __name__ == "__main__":
    main()