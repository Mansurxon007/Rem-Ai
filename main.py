import os
import sys
import json
import time
import shutil
import subprocess
import ollama
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.syntax import Syntax
from rich.theme import Theme
from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.key_binding import KeyBindings

from config import OLLAMA_HOST, DEFAULT_MODEL, RECOMMENDED_MODELS, IS_WINDOWS
from agent import RemAgent

custom_theme = Theme({
    "info": "bold cyan",
    "warning": "bold yellow",
    "error": "bold red",
    "success": "bold green",
    "tool": "bold magenta",
})

console = Console(theme=custom_theme)

BANNER = """[bold cyan]
██████╗ ███████╗███╗   ███╗   █████╗ ██╗
██╔══██╗██╔════╝████╗ ████║  ██╔══██╗██║
██████╔╝█████╗  ██╔████╔██║  ███████║██║
██╔══██╗██╔══╝  ██║╚██╔╝██║  ██╔══██║██║
██║  ██║███████╗██║ ╚═╝ ██║  ██║  ██║██║
╚═╝  ╚═╝╚══════╝╚═╝     ╚═╝  ╚═╝  ╚═╝╚═╝
[/bold cyan]
[bold white]Offline AI Agent | Coding & Cybersecurity[/bold white]
[italic dim]Instant Stream Engine ({os_name})[/italic dim]
""".format(os_name="Windows" if IS_WINDOWS else "Linux/macOS")

def check_ollama_status(model_name: str) -> bool:
    try:
        client = ollama.Client(host=OLLAMA_HOST)
        models_res = client.list()
        installed_models = [m.get("model", "") for m in models_res.get("models", [])]
        
        console.print(f"[success]✔ Connected to Ollama at {OLLAMA_HOST}[/success]")

        if not IS_WINDOWS:
            possible_paths = [
                "/usr/local/lib/ollama/llama-server",
                "/usr/lib/ollama/llama-server",
                os.path.expanduser("~/.local/lib/ollama/llama-server")
            ]
            if not any(os.path.exists(p) for p in possible_paths):
                console.print("\n[bold warning]⚠ Diqqat: Ollama backend ('llama-server') topilmadi![/bold warning]")
                console.print("[info]Terminalda: [bold cyan]curl -fsSL https://ollama.com/install.sh | sudo sh[/bold cyan][/info]\n")
        
        matched = any(model_name in m for m in installed_models)
        if not matched:
            console.print(f"[warning]⚠ Model '{model_name}' is not downloaded yet.[/warning]")
            console.print(f"[info]Pulling model '{model_name}'...[/info]")
            try:
                client.pull(model_name)
                console.print(f"[success]✔ Successfully pulled '{model_name}'![/success]")
            except Exception as e:
                console.print(f"[error]Failed to pull model '{model_name}': {e}[/error]")
                console.print(f"[warning]Run `ollama pull {model_name}` manually.[/warning]")
        else:
            console.print(f"[success]✔ Active Model: '{model_name}' ready.[/success]")
        return True
    except Exception as e:
        console.print(f"[error]✖ Could not connect to Ollama service at {OLLAMA_HOST}[/error]")
        console.print(f"[warning]Error details: {e}[/warning]")
        console.print("[yellow]Hint: Ensure Ollama is running (`ollama serve`).[/yellow]")
        return False

def show_help():
    help_text = """
[bold underline]Rem-Ai Help & Commands:[/bold underline]

• [bold cyan]/help[/bold cyan]          : Show this help menu
• [bold cyan]/web[/bold cyan]           : Launch WOW Antigravity-style Web UI (with Ctrl+V image paste)
• [bold cyan]/image <path>[/bold cyan]  : Attach an image to your next message
• [bold cyan]/skills[/bold cyan]        : Show available Rem-Ai skills
• [bold cyan]/models[/bold cyan]        : Show installed and recommended models
• [bold cyan]/model <name>[/bold cyan]  : Switch active LLM model (e.g. `/model qwen2.5-coder:7b`)
• [bold cyan]/clear[/bold cyan]         : Clear agent chat history
• [bold cyan]/exit[/bold cyan] or [bold cyan]/quit[/bold cyan] : Exit Rem-Ai
"""
    console.print(Panel(help_text, title="Help Menu", border_style="cyan"))

def show_models(agent: RemAgent):
    try:
        client = ollama.Client(host=OLLAMA_HOST)
        models_res = client.list()
        installed = [m.get("model", "") for m in models_res.get("models", [])]
        
        console.print("\n[bold cyan]Installed Local Models:[/bold cyan]")
        if installed:
            for m in installed:
                active = " [bold green](Active)[/bold green]" if agent.model_name in m else ""
                console.print(f"  • {m}{active}")
        else:
            console.print("  [dim]No models installed yet.[/dim]")

        console.print("\n[bold cyan]Recommended Low-Spec Models:[/bold cyan]")
        for m, desc in RECOMMENDED_MODELS.items():
            console.print(f"  • [bold yellow]{m:<20}[/bold yellow] : {desc}")
        console.print()
    except Exception as e:
        console.print(f"[error]Error fetching models: {e}[/error]")

def tool_confirmation_callback(tool_name: str, tool_args: dict) -> bool:
    cmd = tool_args.get("command", "")
    console.print(Panel(f"[warning]Command:[/warning] [bold white]{cmd}[/bold white]", title="⚠ Agent wants to run shell command", border_style="yellow"))
    return Confirm.ask("Do you want to allow Rem-Ai to run this command?", default=True)


def ask_user_callback(question: str, options: list) -> str:
    opts = options or ["Ha", "Yo'q"]
    lines = [f"[bold white]{question}[/bold white]\n"]
    for idx, opt in enumerate(opts, start=1):
        lines.append(f"  [bold cyan]{idx}.[/bold cyan] {opt}")
    console.print(Panel("\n".join(lines), title="❓ Rem-Ai tasdiqlash so'ramoqda", border_style="cyan"))
    ans = Prompt.ask("Tanlov raqami yoki javobingiz", default="1").strip()
    if ans.isdigit() and 1 <= int(ans) <= len(opts):
        return str(opts[int(ans) - 1])
    return ans


def _read_clipboard_text() -> str:
    try:
        if IS_WINDOWS:
            p = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard"], capture_output=True, text=True, timeout=2)
            return p.stdout.rstrip("\r\n") if p.returncode == 0 else ""
        for cmd in (["wl-paste", "--no-newline"], ["xclip", "-o", "-selection", "clipboard"], ["xsel", "-ob"]):
            if shutil.which(cmd[0]):
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
                if p.returncode == 0 and p.stdout:
                    return p.stdout
    except Exception:
        pass
    return ""


def _read_clipboard_image() -> str:
    try:
        out_path = f"/tmp/rem_ai_paste_{int(time.time() * 1000)}.png"
        if not IS_WINDOWS:
            if shutil.which("wl-paste"):
                t = subprocess.run(["wl-paste", "--list-types"], capture_output=True, text=True, timeout=2)
                if "image/png" in (t.stdout or ""):
                    p = subprocess.run(["wl-paste", "--type", "image/png"], capture_output=True, timeout=3)
                    if p.returncode == 0 and p.stdout:
                        with open(out_path, "wb") as f:
                            f.write(p.stdout)
                        return out_path
            if shutil.which("xclip"):
                t = subprocess.run(["xclip", "-selection", "clipboard", "-t", "TARGETS", "-o"], capture_output=True, text=True, timeout=2)
                if "image/png" in (t.stdout or ""):
                    p = subprocess.run(["xclip", "-selection", "clipboard", "-t", "image/png", "-o"], capture_output=True, timeout=3)
                    if p.returncode == 0 and p.stdout:
                        with open(out_path, "wb") as f:
                            f.write(p.stdout)
                        return out_path
    except Exception:
        pass
    return ""


def main():
    if "--web" in sys.argv:
        from web_ui import start_web_ui
        start_web_ui()
        return

    console.print(BANNER)

    active_model = DEFAULT_MODEL
    check_ollama_status(active_model)

    agent = RemAgent(model_name=active_model)
    pending_images = []
    kb = KeyBindings()

    @kb.add("c-v")
    def _(event):
        txt = _read_clipboard_text()
        if txt:
            event.current_buffer.insert_text(txt)
            return
        img_path = _read_clipboard_image()
        if img_path:
            pending_images.append(img_path)
            console.print(f"\n[success]🖼 Buferdan rasm biriktirildi: {img_path}[/success]")

    session = PromptSession(history=InMemoryHistory(), key_bindings=kb)

    console.print("\n[dim]Type [bold cyan]/help[/bold cyan] for commands, [bold cyan]/web[/bold cyan] for WOW Web UI, or [bold cyan]Ctrl+V[/bold cyan] to paste.[/dim]\n")

    while True:
        try:
            user_input = session.prompt("Rem-Ai > ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Exiting Rem-Ai. Goodbye![/yellow]")
            sys.exit(0)

        if not user_input:
            continue

        if user_input.startswith("/"):
            parts = user_input.split()
            cmd = parts[0].lower()

            if cmd in ["/exit", "/quit"]:
                console.print("[yellow]Exiting Rem-Ai. Goodbye![/yellow]")
                break
            elif cmd == "/help":
                show_help()
                continue
            elif cmd == "/models":
                show_models(agent)
                continue
            elif cmd == "/model":
                if len(parts) > 1:
                    new_model = parts[1]
                    agent.set_model(new_model)
                    console.print(f"[success]Switched active model to '{new_model}'[/success]")
                    check_ollama_status(new_model)
                else:
                    console.print("[warning]Usage: /model <model_name>[/warning]")
                continue
            elif cmd == "/clear":
                agent.clear_history()
                pending_images.clear()
                console.print("[success]Chat history cleared.[/success]")
                continue
            elif cmd == "/web":
                from web_ui import start_web_ui
                start_web_ui()
                continue
            elif cmd == "/skills":
                skills_dir = os.path.join(os.path.dirname(__file__), "skills")
                skills = [os.path.splitext(f)[0] for f in os.listdir(skills_dir) if f.endswith(".md")] if os.path.isdir(skills_dir) else []
                console.print(f"[info]Available Skills:[/info] {', '.join(sorted(skills))}")
                continue
            elif cmd == "/image":
                if len(parts) > 1:
                    img_p = os.path.expanduser(" ".join(parts[1:]))
                    if os.path.isfile(img_p):
                        pending_images.append(img_p)
                        console.print(f"[success]🖼 Rasm biriktirildi: {img_p}[/success]")
                    else:
                        console.print(f"[error]Fayl topilmadi: {img_p}[/error]")
                else:
                    console.print("[warning]Usage: /image <path_to_image>[/warning]")
                continue
            else:
                console.print(f"[error]Unknown command '{cmd}'. Type /help for assistance.[/error]")
                continue

        try:
            imgs_to_send = list(pending_images)
            pending_images.clear()
            generator = agent.step(
                user_input,
                images=imgs_to_send,
                tool_confirmation_callback=tool_confirmation_callback,
                ask_user_callback=ask_user_callback,
            )
            header_printed = False

            for event in generator:
                event_type = event.get("type")
                if event_type == "stream_chunk":
                    if not header_printed:
                        console.print("\n[bold cyan]Rem-Ai:[/bold cyan] ", end="")
                        header_printed = True
                    sys.stdout.write(event["content"])
                    sys.stdout.flush()
                elif event_type == "tool_call":
                    if header_printed:
                        sys.stdout.write("\n")
                        header_printed = False
                    tool = event['tool']
                    args = event['args']
                    target = args.get("path") or args.get("command") or args.get("directory") or args.get("src") or ""
                    label = f"{tool} -> {target}" if target else tool
                    console.print(f"\n[tool]🛠 {label}[/tool]")
                elif event_type == "tool_result":
                    res = event['result']
                    if "---DIFF---" in res and "---ENDDIFF---" in res:
                        summary, rest = res.split("---DIFF---\n", 1)
                        diff_body, _ = rest.split("\n---ENDDIFF---", 1)
                        console.print(f"[dim]↳ {summary.strip()}[/dim]")
                        console.print(Syntax(diff_body, "diff", theme="monokai", word_wrap=True))
                        console.print()
                    else:
                        preview = res.splitlines()[0][:140] if res else ""
                        console.print(f"[dim]↳ {preview}[/dim]\n")
                elif event_type == "error":
                    console.print(f"\n[error]Error: {event['content']}[/error]\n")

            if header_printed:
                sys.stdout.write("\n\n")
                sys.stdout.flush()

        except Exception as e:
            console.print(f"[error]Unexpected error: {str(e)}[/error]")

if __name__ == "__main__":
    main()
