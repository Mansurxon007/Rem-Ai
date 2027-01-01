import json
import os
import sys
import threading
import uuid
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

import ollama

from agent import RemAgent
from config import DEFAULT_MODEL, OLLAMA_HOST, RECOMMENDED_MODELS

STATIC_DIR = Path(__file__).parent / "static"
AGENT_LOCK = threading.Lock()
AGENT_INSTANCE: Optional[RemAgent] = None
PENDING_PROMPTS: Dict[str, Dict[str, Any]] = {}


def get_agent() -> RemAgent:
    global AGENT_INSTANCE
    if AGENT_INSTANCE is None:
        AGENT_INSTANCE = RemAgent(model_name=DEFAULT_MODEL)
    return AGENT_INSTANCE


class RemWebHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_json(self, data: Any, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        if self.path == "/" or self.path == "/index.html":
            index_path = STATIC_DIR / "index.html"
            if not index_path.exists():
                self.send_error(HTTPStatus.NOT_FOUND, "UI not found")
                return
            data = index_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if self.path == "/api/status":
            agent = get_agent()
            installed = []
            ollama_ok = False
            try:
                client = ollama.Client(host=OLLAMA_HOST)
                res = client.list()
                installed = [m.get("model", "") for m in res.get("models", [])]
                ollama_ok = True
            except Exception:
                pass
            self._send_json({
                "ollama_ok": ollama_ok,
                "active_model": agent.model_name,
                "installed_models": installed,
                "recommended_models": list(RECOMMENDED_MODELS.keys()),
                "cwd": os.getcwd(),
                "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
            })
            return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path == "/api/model":
            data = self._read_json()
            model = str(data.get("model", "")).strip()
            if not model:
                self._send_json({"error": "Model name required"}, 400)
                return
            agent = get_agent()
            agent.set_model(model)
            self._send_json({"ok": True, "active_model": agent.model_name})
            return

        if self.path == "/api/clear":
            agent = get_agent()
            agent.clear_history()
            self._send_json({"ok": True})
            return

        if self.path == "/api/respond":
            data = self._read_json()
            pid = str(data.get("prompt_id", ""))
            ans = data.get("answer", "")
            entry = PENDING_PROMPTS.get(pid)
            if not entry:
                self._send_json({"error": "Prompt expired or not found"}, 404)
                return
            entry["answer"] = ans
            entry["event"].set()
            self._send_json({"ok": True})
            return

        if self.path == "/api/chat":
            data = self._read_json()
            message = str(data.get("message", "")).strip()
            images = data.get("images") or []
            if not message and not images:
                self._send_json({"error": "Empty message"}, 400)
                return

            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()

            def emit(payload: Dict[str, Any]) -> None:
                chunk = f"data: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")
                self.wfile.write(chunk)
                self.wfile.flush()

            def confirm_cb(tool_name: str, tool_args: dict) -> bool:
                pid = uuid.uuid4().hex[:12]
                ev = threading.Event()
                PENDING_PROMPTS[pid] = {"event": ev, "answer": "no"}
                emit({
                    "type": "confirm_command",
                    "prompt_id": pid,
                    "command": tool_args.get("command", ""),
                })
                ev.wait(timeout=300)
                ans = str(PENDING_PROMPTS.pop(pid, {}).get("answer", "no")).lower()
                return ans in ("yes", "true", "1", "ha", "allow")

            def ask_cb(question: str, options: list) -> str:
                pid = uuid.uuid4().hex[:12]
                ev = threading.Event()
                PENDING_PROMPTS[pid] = {"event": ev, "answer": ""}
                emit({
                    "type": "ask_user",
                    "prompt_id": pid,
                    "question": question,
                    "options": options or ["Ha", "Yo'q"],
                })
                ev.wait(timeout=300)
                ans = str(PENDING_PROMPTS.pop(pid, {}).get("answer", ""))
                return ans or "Javob berilmadi."

            agent = get_agent()
            with AGENT_LOCK:
                try:
                    for event in agent.step(
                        message or "Bu rasmni tahlil qil.",
                        images=images,
                        tool_confirmation_callback=confirm_cb,
                        ask_user_callback=ask_cb,
                    ):
                        emit(event)
                except BrokenPipeError:
                    pass
                except Exception as e:
                    try:
                        emit({"type": "error", "content": str(e)})
                    except Exception:
                        pass
            try:
                emit({"type": "done"})
            except Exception:
                pass
            return

        self.send_error(HTTPStatus.NOT_FOUND)


def start_web_ui(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer((host, port), RemWebHandler)
    url = f"http://{host}:{port}"
    print(f"Rem-Ai Web UI ishga tushdi: {url}")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nWeb UI to'xtatildi.")
        server.shutdown()


if __name__ == "__main__":
    p = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    start_web_ui(port=p)
