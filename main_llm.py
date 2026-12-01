from tools import Tools
from llm_request import chat
from tools import Todo

tools = Tools()
todo = Todo(tools.WORKDIR)

TOOL_LIST = Tools.TOOL_LIST + [Todo.TOOL]

MAX_TURNS = 10

history = [
    {"role": "system", "content":
     """
     你是一个个人大模型助手，可以使用工具来帮助用户解决问题。
     调用工具拿到结果后，再用结果完成下一步；写入文件的内容必须是已经获得的具体信息，不允许出现 <占位符> 之类的标记。
     """
    }]


def run_tool(name, arguments):
    match name:
        case "get_weather":
            return tools.get_weather(arguments.get("city", ""))
        case "run_bash":
            return tools.run_bash(arguments.get("command", ""))
        case "run_read":
            return tools.run_read(arguments.get("path", ""), arguments.get("limit"))
        case "run_write":
            return tools.run_write(arguments.get("path", ""), arguments.get("content", ""))
        case "run_edit":
            return tools.run_edit(arguments.get("path", ""), arguments.get("old_content", ""), arguments.get("new_content", ""))
        case "todo_write":
            return  todo.write(arguments.get("todos", []))
        case _:
            return f"错误：未知工具 {name}"

def LLM(messages):

    rounds_since_todo = 0

    for _ in range(MAX_TURNS):
        msgs = messages
        # 如果大于等于三轮没有更新todo，就进行系统提示
        if rounds_since_todo >= 3:
            msgs = messages + [{
                "role": "user",
                "content": "[系统提示]更新你的todo_write[/系统提示]"
            }]
            rounds_since_todo = 0

        used_todo = False
        out = chat(msgs, TOOL_LIST)
        if out is None:
            return

        messages.append(out["assistant_message"])

        if not out["tool_calls"]:
            print(out["content"])
            return

        for tc in out["tool_calls"]:
            if tc["name"] == "todo_write":
                used_todo = True
            result = run_tool(tc["name"], tc["arguments"])
            messages.append({
                "role": "tool",
                "content": str(result),
                "tool_name": tc["name"],
                })

        # 如果超过大于等于三轮没有写todo就注入提示
        rounds_since_todo = 0 if used_todo else rounds_since_todo + 1

    print("达到最大轮数，已停止")


if __name__ == "__main__":
    print("千问 Agent Loop - 输入 'exit' 退出")
    print("=" * 50)
    question = input("请输入问题：")
    while question != "exit":
        history.append({
            "role": "user",
            "content": question
            })
        LLM(history)
        question = input("请输入问题：")
    print("exit")