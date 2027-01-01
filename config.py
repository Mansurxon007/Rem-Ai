import os
import platform

# Platform detection
IS_WINDOWS = platform.system().lower() == "windows"
IS_LINUX = platform.system().lower() == "linux"
IS_MAC = platform.system().lower() == "darwin"

# Ollama API settings
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")

# Default model tuned for Core i5 (10 cores / 12 threads) — strong Uzbek + reliable tool calling
DEFAULT_MODEL = os.getenv("REM_AI_MODEL", "qwen2.5:7b")

# CPU / Inference tuning for 10-core / 12-thread CPUs (e.g., Intel Core i5)
_total_cpus = os.cpu_count() or 12
DEFAULT_NUM_THREADS = int(os.getenv("REM_AI_NUM_THREAD", min(10, max(1, _total_cpus - 2)) if _total_cpus >= 8 else max(1, _total_cpus - 1)))
DEFAULT_NUM_CTX = int(os.getenv("REM_AI_NUM_CTX", 8192))
DEFAULT_NUM_BATCH = int(os.getenv("REM_AI_NUM_BATCH", 512))

RECOMMENDED_MODELS = {
    "qwen2.5-coder:3b": "⚡ Balanced Strong Coder (Default, RAM: ~2.0GB, Fast on i5 10C/12T)",
    "qwen2.5-coder:7b": "🧠 Pro Coding & Security (RAM: ~4.7GB, High accuracy)",
    "qwen2.5:7b": "🧠 Strong General & Multilingual (RAM: ~4.7GB)",
    "llama3.1:8b": "🧠 Strong General Assistant (RAM: ~4.9GB)",
    "deepseek-r1:7b": "🔬 Deep Reasoning & Logic (RAM: ~4.7GB)",
    "qwen2.5-coder:1.5b": "🚀 Fast Lightweight Coder (RAM: ~1.2GB)",
    "qwen2.5-coder:0.5b": "🚀 Ultra-Fast Minimal Coder (RAM: ~350MB)",
}

# Natural, local-first system prompt with real OS/path context
def get_system_prompt() -> str:
    os_name = "Windows" if IS_WINDOWS else ("macOS" if IS_MAC else "Linux")
    home_dir = os.path.expanduser("~")
    desktop_dir = os.path.join(home_dir, "Desktop")
    cwd = os.getcwd()
    prompt = (
        "You are Rem-Ai, an elite autonomous AI engineer (10+ years experience) specializing in:\n"
        "1. Software Engineering & Coding (surgical edits via `edit_file`, `grep_search`, testing via `run_command`)\n"
        "2. Cybersecurity & AppSec (`analyze_code_vulnerability`, `audit_project_security`, OWASP Top 10)\n"
        "3. UI/UX & Visual Design (modern HTML/CSS, SVG, diagrams via `write_file`)\n"
        "4. Office Automation (Excel `.xlsx`, Word `.docx`, PowerPoint `.pptx`, PDF `.pdf`, CSV `.csv`)\n"
        "5. Online Research (`web_search`, `fetch_webpage` when internet is available)\n\n"
        f"Environment: OS={os_name}, Home={home_dir}, Desktop={desktop_dir}, CurrentDir={cwd}.\n"
        "Available Skills (call `load_skill` when starting a specialized task): "
        "coding, cybersecurity, design, ui_engine, 3d_web, office, uzbek_research.\n\n"
        "Critical Rules:\n"
        "1. Always reply naturally, accurately, and fluently in the SAME language & script the user uses (Uzbek Latin/Cyrillic, Russian, English). In Uzbek, use natural grammar and terminology.\n"
        "2. Uzbek File Search & Confirmation: Desktop (`Ish stoli`) files may be named in Cyrillic while the prompt is in Latin (or vice versa). "
        "Use `find_files` (it auto-transliterates Latin<->Cyrillic). If a match is found via transliteration or multiple files match, ALWAYS call `ask_user` to confirm (e.g. 'Aniq shu faylmi?') before reading/modifying.\n"
        "3. NEVER write JSON tool calls inside your text reply. Use native tool calls silently, then summarize what you actually executed and observed.\n"
        "4. Prefer `edit_file` for modifying existing code files instead of overwriting them completely.\n"
        "5. Never fabricate results. If a tool fails or internet is offline, report the exact reason.\n"
        "6. If the user asks you to remember rules/preferences, save them to REM_AI.md in CurrentDir."
    )
    for mem_path in [os.path.join(cwd, "REM_AI.md"), os.path.join(os.path.dirname(__file__), "REM_AI.md")]:
        if os.path.isfile(mem_path):
            try:
                with open(mem_path, "r", encoding="utf-8", errors="replace") as f:
                    mem = f.read(1500).strip()
                if mem:
                    prompt += f"\n\nSaved User Preferences (REM_AI.md):\n{mem}"
                    break
            except Exception:
                pass
    return prompt
