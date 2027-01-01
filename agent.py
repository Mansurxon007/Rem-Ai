import os
import json
import re
import sys
import base64
from typing import List, Dict, Any, Tuple, Generator, Optional
import ollama

from config import (
    OLLAMA_HOST,
    DEFAULT_MODEL,
    DEFAULT_NUM_THREADS,
    DEFAULT_NUM_CTX,
    DEFAULT_NUM_BATCH,
    IS_WINDOWS,
    get_system_prompt,
)
from tools import TOOLS_MAP, OLLAMA_TOOLS_SCHEMA

class RemAgent:
    def __init__(self, model_name: str = DEFAULT_MODEL):
        self.model_name = model_name
        self.client = ollama.Client(host=OLLAMA_HOST)
        self.history: List[Dict[str, Any]] = [
            {"role": "system", "content": get_system_prompt()}
        ]

    def set_model(self, model_name: str):
        self.model_name = model_name

    def clear_history(self):
        self.history = [{"role": "system", "content": get_system_prompt()}]

    def _execute_tool(self, tool_name: str, tool_args: Dict[str, Any]) -> str:
        if tool_name not in TOOLS_MAP:
            return f"Error: Unknown tool '{tool_name}'."
        try:
            func = TOOLS_MAP[tool_name]
            result = func(**tool_args)
            return str(result)
        except Exception as e:
            return f"Error executing tool '{tool_name}' with args {tool_args}: {str(e)}"

    def _parse_fallback_json_tool_call(self, text: str) -> List[Tuple[str, Dict[str, Any]]]:
        """Fallback JSON parser for tool calls (supports nested arguments)."""
        calls = []
        decoder = json.JSONDecoder()
        idx = 0
        while idx < len(text):
            brace_idx = text.find("{", idx)
            if brace_idx == -1:
                break
            try:
                data, end_idx = decoder.raw_decode(text, brace_idx)
                if isinstance(data, dict):
                    tool = data.get("name") or data.get("tool") or data.get("action")
                    args = data.get("arguments") or data.get("args") or data.get("action_input") or {}
                    if tool and isinstance(args, dict):
                        calls.append((tool, args))
                idx = end_idx
            except json.JSONDecodeError:
                idx = brace_idx + 1
        return calls

    def _encode_images(self, images: Optional[List[str]]) -> List[str]:
        encoded = []
        if not images:
            return encoded
        for img in images:
            if not img:
                continue
            if os.path.isfile(img):
                try:
                    with open(img, "rb") as f:
                        encoded.append(base64.b64encode(f.read()).decode("ascii"))
                except Exception:
                    pass
            else:
                b64 = img.split(",", 1)[1] if img.startswith("data:image") and "," in img else img
                encoded.append(b64)
        return encoded

    def step(
        self,
        user_input: str,
        images: Optional[List[str]] = None,
        tool_confirmation_callback=None,
        ask_user_callback=None,
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Processes user input with natural streaming response, vision images, and autonomous multi-turn tool execution.
        """
        user_msg: Dict[str, Any] = {"role": "user", "content": user_input}
        encoded_imgs = self._encode_images(images)
        if encoded_imgs:
            user_msg["images"] = encoded_imgs
        self.history.append(user_msg)

        for _ in range(20):
            supports_tools = "deepseek-r1" not in self.model_name.lower()
            try:
                chat_kwargs: Dict[str, Any] = {
                    "model": self.model_name,
                    "messages": self.history,
                    "stream": True,
                    "keep_alive": "24h",
                    "options": {
                        "temperature": 0.25,
                        "repeat_penalty": 1.15,
                        "repeat_last_n": 128,
                        "num_predict": 2048,
                        "num_ctx": DEFAULT_NUM_CTX,
                        "num_thread": DEFAULT_NUM_THREADS,
                        "num_batch": DEFAULT_NUM_BATCH,
                    },
                }
                if supports_tools:
                    chat_kwargs["tools"] = OLLAMA_TOOLS_SCHEMA
                stream = self.client.chat(**chat_kwargs)
            except Exception as e:
                err_msg = str(e)
                if encoded_imgs and ("image" in err_msg.lower() or "vision" in err_msg.lower() or "400" in err_msg):
                    user_msg.pop("images", None)
                    user_msg["content"] = (
                        f"{user_input}\n\n[Tizim eslatmasi: Hozirgi '{self.model_name}' modeli rasmni to'g'ridan-to'g'ri ko'ra olmaydi. "
                        "Rasm tahlili uchun vision model kerak: masalan `/model qwen2.5vl:7b` yoki `/model llama3.2-vision`.]"
                    )
                    encoded_imgs = []
                    yield {"type": "stream_chunk", "content": f"⚠ '{self.model_name}' vision model emas (rasm tahlili uchun `qwen2.5vl:7b` yoki `llama3.2-vision` tavsiya etiladi).\n\n"}
                    continue
                if "llama-server binary not found" in err_msg or "error starting llama-server" in err_msg:
                    install_hint = (
                        "Ollama-ni Windows uchun qayta o'rnating: https://ollama.com/download/windows"
                        if IS_WINDOWS
                        else "Terminalda: curl -fsSL https://ollama.com/install.sh | sudo sh"
                    )
                    formatted_err = f"Ollama backend ('llama-server') topilmadi.\n{install_hint}"
                    yield {"type": "error", "content": formatted_err}
                else:
                    yield {"type": "error", "content": f"Failed to connect to Ollama ({OLLAMA_HOST}): {err_msg}"}
                return

            full_content = ""
            tool_calls = []
            pending = ""
            in_hidden_block = False
            markers = ("```", '{"name"', '{"tool"', '{"action"')

            try:
                for chunk in stream:
                    msg_chunk = chunk.get("message", {})
                    chunk_content = msg_chunk.get("content", "")
                    chunk_tools = msg_chunk.get("tool_calls", [])

                    if chunk_content:
                        full_content += chunk_content
                        pending += chunk_content
                        if not in_hidden_block:
                            hit_idx = -1
                            for m in markers:
                                idx = pending.find(m)
                                if idx != -1 and (hit_idx == -1 or idx < hit_idx):
                                    hit_idx = idx
                            if hit_idx != -1:
                                if hit_idx > 0:
                                    yield {"type": "stream_chunk", "content": pending[:hit_idx]}
                                pending = pending[hit_idx:]
                                in_hidden_block = True
                            elif len(pending) > 12:
                                yield {"type": "stream_chunk", "content": pending[:-12]}
                                pending = pending[-12:]

                    if chunk_tools:
                        tool_calls.extend(chunk_tools)
            except KeyboardInterrupt:
                yield {"type": "stream_chunk", "content": "\n\n[Interrupted by user]"}
                return

            # Check fallback JSON tool calls if native tool_calls is empty
            if not tool_calls and full_content:
                fallback_calls = self._parse_fallback_json_tool_call(full_content)
                if fallback_calls:
                    tool_calls = [{"function": {"name": t, "arguments": a}} for t, a in fallback_calls]

            if not tool_calls and pending:
                yield {"type": "stream_chunk", "content": pending}

            assistant_msg: Dict[str, Any] = {"role": "assistant", "content": full_content}
            if tool_calls:
                assistant_msg["tool_calls"] = tool_calls
            self.history.append(assistant_msg)

            if not tool_calls:
                return

            # Execute tools and loop back so the model gives a natural final answer
            for tool_call in tool_calls:
                func_data = tool_call.get("function", {})
                tool_name = func_data.get("name")
                tool_args = func_data.get("arguments", {})

                if isinstance(tool_args, str):
                    try:
                        tool_args = json.loads(tool_args)
                    except Exception:
                        tool_args = {}

                yield {
                    "type": "tool_call",
                    "tool": tool_name,
                    "args": tool_args
                }

                if tool_name == "ask_user":
                    q = tool_args.get("question", "Tasdiqlaysizmi?")
                    opts = tool_args.get("options") or ["Ha", "Yo'q"]
                    if ask_user_callback:
                        tool_result = ask_user_callback(q, opts)
                    else:
                        tool_result = f"User prompt skipped (non-interactive): {q}"
                    yield {"type": "tool_result", "tool": tool_name, "result": tool_result}
                    self.history.append({"role": "tool", "content": tool_result})
                    continue

                if tool_confirmation_callback and tool_name == "run_command":
                    confirmed = tool_confirmation_callback(tool_name, tool_args)
                    if not confirmed:
                        tool_result = "Execution cancelled by user."
                        yield {"type": "tool_result", "tool": tool_name, "result": tool_result}
                        self.history.append({"role": "tool", "content": tool_result})
                        continue

                tool_result = self._execute_tool(tool_name, tool_args)
                yield {"type": "tool_result", "tool": tool_name, "result": tool_result}
                self.history.append({"role": "tool", "content": tool_result})
