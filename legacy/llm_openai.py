import json

# import dashscope
from openai import OpenAI
from llm_config import Qwen3
from tools import Tools

# dashscope.base_http_api_url = Qwen3.base_url
client = OpenAI(base_url=Qwen3.base_url, api_key=Qwen3.api_key)
tools = Tools()

"""TODO"""
"""Openai版本没用到先放这。"""


def LLM(content):
    messages = [
        {"role": "system", "content": "你是一个个人大模型助手，可以使用工具来帮助用户解决问题。\n/no_think"},
        {"role": "user", "content": content}
        ]

    # 轮数上限10次
    for _ in range(10):
        try:
            # 大模型参数设置，具体内容在llm_config.py
            response = client.chat.completions.create(
                model = Qwen3.model_name,
                messages = messages,
                tools = Tools.TOOL_LIST
            )
        except Exception as e:
            print(f"API调用失败:{e}")
            return

        # dashscope版本
        # if response.status_code != 200:
        #     print(f"Error: API call failed - {response.message}")
        #     return
        
        # 截取大模型回复的内容中的重点部分
        llm_message = response.choices[0].message
        messages.append(llm_message)

        # # 安全地获取 tool_calls - 使用字典方式
        # tool_calls = llm_message.get('tool_calls', None) if hasattr(llm_message, 'get') else None

        # messages.append({
        #     "role": llm_message.role,
        #     "content": llm_message.content if llm_message.content else " ",
        #     "tool_calls": tool_calls
        # })

        # 如果没有工具调用就打印大模型返回内容然后退出
        if not llm_message.tool_calls:
            if llm_message.content:
                print(llm_message.content)
            return
        
        # 按顺序调用需要的工具
        for tool_call in llm_message.tool_calls:
            function_name = tool_call.function.name
            # 提取对应工具调用相关的参数
            try:
                arguments = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                arguments = {}
            
            # print(arguments)

            # 调用对应的工具函数
            match function_name:
                case 'get_weather':
                    result = tools.get_weather(arguments["city"])
                
                case 'run_bash':
                    result = tools.run_bash(arguments["command"])

                case 'run_read':
                    result = tools.run_read(arguments["path"], arguments.get("limit"))

                case _:
                    result = f"错误：未知工具{function_name}"

            messages.append({
                        "role": "tool",
                        "content": str(result),
                        "tool_calls_id": tool_call.id
                    })
    print("达到最大轮数，已终止")