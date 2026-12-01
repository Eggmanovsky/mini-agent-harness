import requests
import json
import subprocess
import os
from pathlib import Path

# 智能体工具注册
class Tools:

    TOOL_LIST = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "当你想查询指定城市的天气时非常有用。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市或县区，比如北京市、杭州市、余杭区等。"
                        }
                    }
                },
                "required": [
                    "city"
                ]
            }
        },

        {
            "type": "function",
            "function": {
                "name": "run_bash",
                "description": "用于在windows11系统中运行shell语句。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "需要运行的具体shell命令。"
                        }
                    }
                },
                "required": [
                    "command"
                ]
            }
        },

        {
            "type": "function",
            "function": {
                "name": "run_read",
                "description": "读取单个文件的内容。不能用于列目录；列目录请用 run_bash 执行 dir。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "目标文件路径"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "最多读取多少行，可选；不传则读全文"
                        }
                    }
                },
                "required": ["path"]
            }
        },

        {
            "type": "function",
            "function": {
                "name": "run_write",
                "description": "覆盖写入整个文件，如果不存在则创建新文件",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "要创建的文件路径"
                        },
                        "content": {
                            "type": "string",
                            "description": "具体要写入的内容"
                        }
                    }
                },
                "required": ["path", "content"]
            }
        },

        {
            "type": "function",
            "function": {
                "name": "run_edit",
                "description": "把文件里的第一处old_content改为new_content（不整篇覆写）。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "要创建的文件路径"
                        },
                        "old_content": {
                            "type": "string",
                            "description": "要被替换的旧内容"
                        },
                        "new_content":{
                            "type": "string",
                            "description": "要替换成的新内容"
                        }
                    }
                },
                "required": ["path", "old_content", "new_content"]
            }
        },
    ]
    
    WORKDIR = Path(__file__).resolve().parent / "HarnessWorkSpace"



    
    def safe_path(self, p):
        path = (self.WORKDIR / p).resolve()
        if not path.is_relative_to(self.WORKDIR):
            raise ValueError(f"路径超出工作路径:{path}")
        return path

    def get_weather(self, city):
        """获取指定城市的天气信息"""
        try:
            params = {'city': city}
            response = requests.get('https://uapis.cn/api/v1/misc/weather', params)
            return response.json()
        except:
            return "天气信息api调用错误"
        
    def run_bash(self, command):
        """运行shell命令"""
        try:
            dangerous = ["rm -rf /", "sudo", "shutdown", "reboot", "> /dev/"]
            if any(d in command for d in dangerous):
                return "错误：危险命令阻止！"
            try:
                r = subprocess.run(
                    command,
                    shell = True,
                    cwd = self.WORKDIR,
                    capture_output = True,
                    text = True,
                    timeout = 120
                    )
                result = (r.stdout + r.stderr).strip()
                return result[:5000] if result else "(无输出)"
            except subprocess.TimeoutExpired:
                return "Error: Timeout (120s)"
            except (FileNotFoundError, OSError) as e:
                return f"Error: {e}"

        except:
            return "命令行运行错误"
        
    def run_read(self, path, limit=None):
        """读取目标路径下的文件内容"""
        if limit is not None:
            try:
                limit = int(limit)
            except (TypeError, ValueError):
                limit = None
        try:
            fp = self.safe_path(path)
        except ValueError as e:
            return str(e)
        
        if fp.is_dir():
            return f"错误：{path} 是目录，不是文件。查看目录内容请用 run_bash 执行 dir。"

        try:
            text = fp.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return f"错误：{path} 不是 UTF-8 文本文件，读不了。"
        except OSError as e:
            return f"读取失败：{e}"

        lines = text.splitlines()
        if limit and limit < len(lines):
            lines = lines[:limit] + [f"...剩余{len(lines) - limit}行。"]
        return "\n".join(lines)[:50000]

    def run_write(self, path, content):
        """写入目标路径下的文件"""
        try:
            fp = self.safe_path(path)
        except ValueError as e:
            return str(e)
        
        try:
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content, encoding="utf-8")
            return f"已写入{len(content)}字的内容到{path}下"
        except Exception as e:
            return f"写入失败：{e}"
        
    def run_edit(self, path, old_content, new_content):
        """修改路径下目标路径下的内容为新内容"""
        try:
            fp = self.safe_path(path)
        except ValueError as e:
            return str(e)
        
        try:
            content = fp.read_text(encoding="utf-8")
            if old_content not in content:
                return f"错误：内容在{path}下未找到。"
            fp.write_text(content.replace(old_content, new_content, 1), encoding="utf-8")
            return f"已修改文件{path}"
        except Exception as e:
            return f"写入失败{e}"

class Todo:
    TOOL = {
        "type": "function",
        "function": {
            "name": "todo_write",
            "description": "创建或更新任务清单。多步骤任务开始前先列计划，每完成一步更新状态。",
            "parameters": {
                "type": "object",
                "properties": {
                    "todos": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "content": {"type": "string"},
                                "status": {"type": "string",
                                           "enum": ["pending", "in_progress", "completed"]}
                            },
                            "required": ["content", "status"]
                        }
                    }
                },
                "required": ["todos"]
            }
        }
    }

    def __init__(self, workdir):
        self.path = Path(workdir) / ".todo.json"

    def write(self, todos):
        clean = []
        for t in todos or []:
            if not isinstance(t, dict):
                continue
            content = str(t.get("content", "")).strip()
            if not content:
                continue
            status = t.get("status")
            if status not in ("pending", "in_progress", "completed"):
                status = "pending"          # 坏值兜底，别抛异常
            clean.append({"content": content, "status": status})

        self.path.write_text(
            json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return self.render(clean)

    def render(self, todos):
        marks = {"pending": "[ ]", "in_progress": "[>]", "completed": "[x]"}
        if not todos:
            return "(空清单)"
        return "\n".join(f"{marks[t['status']]} {t['content']}" for t in todos)