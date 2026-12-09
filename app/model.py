"""呼叫 LLM。支援兩個供應商，用 .env 的 LLM_PROVIDER 切換：
    ollama  本機 Ollama（預設模型 qwen3:4b-instruct）
    openai  OpenAI Responses API（預設模型 gpt-6-luna）

兩家「對話紀錄」與「工具結果交回」的格式不同，所以各自包成一個 Chat 類別，
agent.py 只用同一組方法：ask()、add_tool_call()、add_tool_result()。
"""
import json
import os

import requests
from dotenv import load_dotenv

load_dotenv()

LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "ollama")
TIMEOUT_SECONDS = 60


class OllamaChat:
    """Ollama /api/chat：對話紀錄是 messages list，工具結果用 role: tool 交回。"""

    url = os.environ.get("OLLAMA_URL", "http://localhost:11434")
    model = os.environ.get("LLM_MODEL", "qwen3:4b-instruct")

    def __init__(self, system, user):
        self.messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        self._count = 0

    def ask(self, tools):
        payload = {
            "model": self.model,
            "messages": self.messages,
            "stream": False,
            "options": {"temperature": 0.3},  # 降低隨機性，讓同一個問題的回答比較穩定
            "tools": [{"type": "function", "function": t} for t in tools],
        }
        response = requests.post(f"{self.url}/api/chat", json=payload, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        reply = response.json()["message"]
        self.messages.append(reply)
        calls = []
        for call in reply.get("tool_calls") or []:
            function = call.get("function", {})
            calls.append({"id": self._next_id(), "name": function.get("name", ""), "arguments": function.get("arguments") or {}})
        return {"text": reply.get("content", ""), "tool_calls": calls}

    def discard_last(self):
        """丟掉模型上一次的回覆（防呆用：模型沒搜尋就直接回答時）。"""
        self.messages.pop()

    def add_tool_call(self, name, arguments):
        """由程式代替模型送出一次工具呼叫（防呆用）。"""
        self.messages.append({"role": "assistant", "content": "", "tool_calls": [{"function": {"name": name, "arguments": arguments}}]})
        return self._next_id()

    def add_tool_result(self, call_id, name, output):
        self.messages.append({"role": "tool", "tool_name": name, "content": output})

    def _next_id(self):
        self._count += 1
        return f"call_{self._count}"


class OpenAIChat:
    """OpenAI Responses API：對話紀錄是 input items；工具呼叫是 function_call，結果用 function_call_output＋call_id 交回。
    store=False：請求內容不存在 OpenAI 端，所以每次都把整串 items 送回去。"""

    model = os.environ.get("LLM_MODEL", "gpt-6-luna")
    reasoning_effort = os.environ.get("LLM_REASONING_EFFORT", "low")

    def __init__(self, system, user):
        from openai import OpenAI  # 只有用 OpenAI 時才需要這個套件

        api_key = os.environ.get("OPENAI_API_KEY", "").strip()  # 去掉貼上時可能多帶的換行或空白
        self.client = OpenAI(api_key=api_key, timeout=TIMEOUT_SECONDS)
        self.instructions = system
        self.items = [{"role": "user", "content": user}]
        self._count = 0

    def ask(self, tools):
        response = self.client.responses.create(
            model=self.model,
            instructions=self.instructions,
            input=self.items,
            tools=[{"type": "function", **t} for t in tools],
            reasoning={"effort": self.reasoning_effort},
            store=False,
        )
        self.items += response.output  # 官方做法：整包 output（含推理項目）放回對話紀錄
        self._last_count = len(response.output)
        calls = [
            {"id": item.call_id, "name": item.name, "arguments": json.loads(item.arguments or "{}")}
            for item in response.output
            if item.type == "function_call"
        ]
        return {"text": response.output_text or "", "tool_calls": calls}

    def discard_last(self):
        del self.items[-self._last_count:]

    def add_tool_call(self, name, arguments):
        self._count += 1
        call_id = f"call_forced_{self._count}"
        self.items.append({"type": "function_call", "call_id": call_id, "name": name, "arguments": json.dumps(arguments, ensure_ascii=False)})
        return call_id

    def add_tool_result(self, call_id, name, output):
        self.items.append({"type": "function_call_output", "call_id": call_id, "output": output})


def new_chat(system, user):
    """依 LLM_PROVIDER 建立對話。"""
    if LLM_PROVIDER == "openai":
        return OpenAIChat(system, user)
    if LLM_PROVIDER == "ollama":
        return OllamaChat(system, user)
    raise ValueError(f"不支援的 LLM_PROVIDER：{LLM_PROVIDER}（可用 ollama、openai）")


def model_name():
    return OpenAIChat.model if LLM_PROVIDER == "openai" else OllamaChat.model
