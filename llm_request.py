import json
import requests

from llm_config import Qwen3


def chat(messages, tools):
    """返回 {content, tool_calls, assistant_message}；失败返回 None。"""
    payload = {
        "model": Qwen3.model_name,
        "messages": messages,
        "tools": tools,
        "stream": False,
        "think": False,
    }

    try:
        r = requests.post(Qwen3.chat_url, json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()
    except requests.HTTPError as e:
        print(f"HTTP {e.response.status_code}: {e.response.text}")
        return None
    except Exception as e:
        print(f"Error: API call failed - {e}")
        return None

    message = data["message"]

    tool_calls = []
    for tc in message.get("tool_calls") or []:
        fn = tc.get("function", {})
        arguments = fn.get("arguments", {})
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                arguments = {}
        tool_calls.append({
            "id": tc.get("id", ""),
            "name": fn.get("name", ""),
            "arguments": arguments,
        })

    return {
        "content": message.get("content", ""),
        "tool_calls": tool_calls,
        "assistant_message": message,
    }