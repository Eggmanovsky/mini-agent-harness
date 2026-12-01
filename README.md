# Mini Agent Harness（学习实现）

一个跟着开源教程亲手敲出来的 **LLM Agent 最小实现**：一个循环、一组工具、一段持久对话。
默认接本地 **Ollama + qwen3:8b**，不联网、不花钱。

> **声明**：本项目是个人学习实现，参照 [shareAI-lab/learn-claude-code](https://github.com/shareAI-lab/learn-claude-code)的课程结构与思路完成，并非原创框架。文末「与原教程的差异」列出了我在此基础上改动的部分。

---

## 它能做什么

在命令行里和模型连续对话，模型会自己决定调用哪个工具、执行、看结果、再决定下一步：

```
你 > 北京今天天气怎么样？
  [get_weather] → 北京市 晴 15℃ ...
助手 > 北京今天晴，15 摄氏度，北风 5-6 级，湿度 14%。

你 > 把它写进 weather.txt
  [run_write] → 已写入 42 字的内容到 weather.txt 下
助手 > 已经写入 weather.txt。

你 > 读一下确认
  [run_read] → 北京今天天气晴...
```

第二句里的“它”能对上第一句的结果——说明对话历史是跨轮累积的，不是每问一次从零开始。

---

## 快速开始

### 1. 准备模型

```bash
ollama pull qwen3:8b
ollama serve
```

第一条命令下载模型（约 5 GB），第二条启动服务（默认 `127.0.0.1:11434`）。

> 首次调用会加载模型，可能要几十秒，之后恢复正常速度。

### 2. 运行

```bash
python main_llm.py
```

输入问题回车即可，输入 `exit` 退出。

> 环境依赖：Python 3.10+、`requests`。不需要 OpenAI / Anthropic 的 SDK。

### 3. 换个模型

改 `llm_config.py` 一行：

```python
class Qwen3:
    chat_url = "http://127.0.0.1:11434/api/chat"
    model_name = "qwen3:8b"        # ← 换成 ollama list 里的任意模型
```

---

## 目录结构

```
main_llm.py      入口：REPL、agent loop、工具分发
llm_request.py   与模型通信：发请求 + 归一化返回（换模型只改这里）
tools.py         工具注册与实现（Tools）+ 任务清单（Todo）
llm_config.py    模型地址与名称
HarnessWorkSpace/  智能体的工作目录（工具只能读写这里）
legacy/          早期尝试的存档，不参与运行
```

只有 4 个源文件，没有框架、没有依赖注入，读一遍就能看懂全貌。

> **关于 `legacy/`**
>
> 里面是开发早期的 **OpenAI 兼容层**尝试（`llm_openai.py`）。当时想用 `openai` SDK 对接 Ollama 的 `/v1` 端点，以为能少写点解析代码；后来发现该端点不支持工具调用（详见「踩坑记录」第 1 条），才改为原生 `/api/chat`。
>
> **该目录不参与运行，仅作过程存档**。里面的代码引用的是已改名的字段，直接执行会报错。

---

## 工具

| 工具 | 作用 |
|---|---|
| `get_weather` | 查询城市天气 |
| `run_bash` | 在工作目录内执行 shell 命令 |
| `run_read` | 读取单个文件（支持限制行数） |
| `run_write` | 覆盖写入整个文件 |
| `run_edit` | 替换文件中的第一处指定文本 |
| `todo_write` | 创建或更新任务清单（写入 `.todo.json`） |

**设计约定**：工具**永远返回字符串，不抛异常**。出错时把错误当成结果喂回模型，让它自己换一条路——比如把目录误传给 `run_read`，它会收到“这是目录，请用 run_bash 执行 dir”，下一轮就自己改对了。

所有文件操作都经过 `safe_path()` 校验，只能落在 `HarnessWorkSpace/` 内。

---

## 实现要点

**Agent Loop**：消息累积 → 调模型 → 有工具调用就执行并回填 → 没有就结束。单次回答最多 10 轮，防止死循环。

**记忆**：`history` 在 REPL 外层创建，跨用户提问持续累积。

**Todo 提醒**：连续 3 轮未更新清单时注入一次提示。提示通过**临时副本**发送，不写进 history，避免污染上下文。

**返回归一化**：`llm_request.chat()` 把不同 provider 的返回统一成 `{content, tool_calls, assistant_message}`，上层只认这三个字段。

---

## 已知限制

- **没有上下文压缩**：`history` 只增不减，长对话最终会超出模型上下文（这正是教程 s06 要解决的问题）；
- **bash 没有沙箱**：只做了几个危险命令的字符串黑名单，绕过 `safe_path` 直接访问外部路径是可行的；
- **单会话**：没有持久化，退出即丢失；
- **只有一个 provider 实现**：目前只写了 Ollama 版本，换模型需要新增一个 `llm_request` 的实现。

---

## 与原教程的差异

| 方面 | 原教程 | 本项目 |
|---|---|---|
| 模型 | Anthropic API / DashScope | 本地 Ollama + qwen3:8b（原生 `/api/chat`） |
| 消息回填 | `role: "user"` + `tool_result` 块 | `role: "tool"` + `tool_name` |
| 工作区 | 无路径约束 | `safe_path()` 限制在 `HarnessWorkSpace/` |
| Todo 提醒 | 拼在 tool_result 里 | 临时副本注入，不进历史 |
| 工具异常 | 直接抛出 | 全部转为返回错误文本 |

---

## 许可

代码遵循 MIT 许可；原始课程与思路来自 [shareAI-lab/learn-claude-code](https://github.com/shareAI-lab/learn-claude-code)。
