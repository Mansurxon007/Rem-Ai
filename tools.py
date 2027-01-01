import os
import sys
import json
import re
import csv
import html
import fnmatch
import shutil
import difflib
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Union
from config import IS_WINDOWS

def read_file(path: str, start_line: int = 1, max_lines: int = 500) -> str:
    """Reads lines from a file at the given path."""
    try:
        file_path = Path(path).resolve()
        if not file_path.exists():
            return f"Error: File '{path}' does not exist."
        if not file_path.is_file():
            return f"Error: '{path}' is a directory, not a file."

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        total_lines = len(lines)
        start_idx = max(0, start_line - 1)
        end_idx = min(total_lines, start_idx + max_lines)
        
        selected_lines = lines[start_idx:end_idx]
        output = [f"--- File: {file_path} (Lines {start_idx+1}-{end_idx} of {total_lines}) ---"]
        for idx, line in enumerate(selected_lines, start=start_idx + 1):
            output.append(f"{idx:4d} | {line.rstrip()}")
        
        if end_idx < total_lines:
            output.append(f"... ({total_lines - end_idx} more lines remaining)")

        return "\n".join(output)
    except Exception as e:
        return f"Error reading file '{path}': {str(e)}"

def write_file(path: str, content: str) -> str:
    """Writes content to a file at the given path, creating parent directories if needed."""
    try:
        if not content or not str(content).strip():
            return "Error: 'content' is empty. Provide the actual non-empty content to write."
        file_path = Path(path).expanduser().resolve()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        old_lines = []
        if file_path.exists() and file_path.is_file():
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                old_lines = f.read().splitlines(keepends=True)
        new_lines = content.splitlines(keepends=True)
        diff_lines = list(
            difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile=f"a/{file_path.name}",
                tofile=f"b/{file_path.name}",
                lineterm="",
            )
        )
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        msg = f"Successfully wrote {len(content)} bytes to '{file_path}'."
        if diff_lines:
            diff_preview = "\n".join(diff_lines[:40])
            if len(diff_lines) > 40:
                diff_preview += f"\n... ({len(diff_lines) - 40} more diff lines)"
            msg += f"\n---DIFF---\n{diff_preview}\n---ENDDIFF---"
        return msg
    except Exception as e:
        return f"Error writing to file '{path}': {str(e)}"

def list_directory(path: str = ".") -> str:
    """Lists files and directories at the given path."""
    try:
        dir_path = Path(path).resolve()
        if not dir_path.exists():
            return f"Error: Directory '{path}' does not exist."
        if not dir_path.is_dir():
            return f"Error: '{path}' is a file, not a directory."

        items = list(dir_path.iterdir())
        output = [f"--- Contents of directory: {dir_path} ({len(items)} items) ---"]
        for item in sorted(items, key=lambda x: (not x.is_dir(), x.name.lower())):
            kind = "[DIR] " if item.is_dir() else "[FILE]"
            size = f"{item.stat().st_size} bytes" if item.is_file() else ""
            output.append(f"{kind:<7} {item.name:<30} {size}")
        return "\n".join(output)
    except Exception as e:
        return f"Error listing directory '{path}': {str(e)}"

def run_command(command: str) -> str:
    """Runs a shell command on the host machine (Linux bash or Windows CMD/PowerShell)."""
    try:
        if IS_WINDOWS:
            shell_cmd = ["cmd.exe", "/c", command]
        else:
            shell_cmd = ["/bin/bash", "-c", command]

        process = subprocess.run(
            shell_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=60
        )
        
        stdout = process.stdout.strip()
        stderr = process.stderr.strip()
        exit_code = process.returncode

        res = [f"Exit Code: {exit_code}"]
        if stdout:
            res.append("STDOUT:\n" + stdout)
        if stderr:
            res.append("STDERR:\n" + stderr)
        if not stdout and not stderr:
            res.append("(No output returned)")

        return "\n".join(res)
    except subprocess.TimeoutExpired:
        return "Error: Command execution timed out (60s limit)."
    except Exception as e:
        return f"Error executing command: {str(e)}"

def analyze_code_vulnerability(code_snippet: str, language: str = "auto") -> str:
    """Fast local static security check for common vulnerabilities."""
    findings = []
    
    # Simple regex patterns for common security bugs
    patterns = [
        (r'eval\s*\(', "High", "Dangerous dynamic code execution (`eval`). Risk of Code Injection."),
        (r'exec\s*\(', "High", "Dangerous code execution (`exec`). Risk of Remote Code Execution."),
        (r'system\s*\(', "Medium", "OS command execution via `system()`. Ensure inputs are sanitized."),
        (r'strcpy\s*\(', "High", "Unsafe C function `strcpy`. Buffer Overflow vulnerability."),
        (r'gets\s*\(', "Critical", "Extremely unsafe C function `gets`. Severe Buffer Overflow risk."),
        (r'SELECT\s+.*\s+FROM\s+.*\+.*', "Critical", "Potential SQL Injection via string concatenation in SQL query."),
        (r'f"SELECT.*\{', "Critical", "Potential SQL Injection via Python f-string in SQL query."),
        (r'password\s*=\s*["\'][^"\']+["\']', "Medium", "Possible hardcoded password found."),
        (r'api_key\s*=\s*["\'][^"\']+["\']', "High", "Possible hardcoded API key found."),
        (r'secret\s*=\s*["\'][^"\']+["\']', "Medium", "Possible hardcoded secret token found."),
        (r'subprocess\.run\(.*shell\s*=\s*True', "High", "Subprocess execution with `shell=True`. Risk of Command Injection."),
        (r'os\.system\(', "High", "System call via `os.system()`. Risk of Command Injection.")
    ]

    for pattern, severity, desc in patterns:
        matches = re.findall(pattern, code_snippet, re.IGNORECASE)
        if matches:
            findings.append(f"[{severity}] {desc} (Matches: {len(matches)})")

    if not findings:
        return "Security Scan Result: No basic static vulnerabilities detected in snippet."
    
    return "Security Audit Findings:\n" + "\n".join(f"- {f}" for f in findings)

# Tool map for execution
def read_excel(path: str, sheet_name: str = "", max_rows: int = 100) -> str:
    """Reads sheets and rows from an Excel (.xlsx) file."""
    try:
        import openpyxl
    except ImportError:
        return "Error: 'openpyxl' is not installed. Run: pip install openpyxl"
    try:
        file_path = Path(path).expanduser().resolve()
        if not file_path.exists():
            return f"Error: Excel file '{path}' does not exist."
        wb = openpyxl.load_workbook(file_path, data_only=True)
        target_sheet = sheet_name if sheet_name and sheet_name in wb.sheetnames else wb.active.title
        ws = wb[target_sheet]
        lines = [f"--- Excel: {file_path} | Sheets: {wb.sheetnames} | Active: {target_sheet} ---"]
        for idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            if idx > max_rows:
                lines.append(f"... (truncated at {max_rows} rows)")
                break
            if any(cell is not None for cell in row):
                lines.append(f"Row {idx}: " + " | ".join("" if c is None else str(c) for c in row))
        return "\n".join(lines)
    except Exception as e:
        return f"Error reading Excel '{path}': {str(e)}"


def write_excel(
    path: str,
    rows: List[List[Any]] = None,
    cells: Dict[str, Any] = None,
    sheet_name: str = "Sheet1",
    mode: str = "overwrite",
) -> str:
    """Creates or edits an Excel (.xlsx) file using rows (2D list) and/or cells (e.g. {'A1': 'Title'})."""
    try:
        import openpyxl
    except ImportError:
        return "Error: 'openpyxl' is not installed. Run: pip install openpyxl"
    try:
        file_path = Path(path).expanduser().resolve()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        if file_path.exists() and mode in ("append", "update"):
            wb = openpyxl.load_workbook(file_path)
            ws = wb[sheet_name] if sheet_name in wb.sheetnames else wb.create_sheet(title=sheet_name)
        else:
            wb = openpyxl.load_workbook(file_path) if file_path.exists() else openpyxl.Workbook()
            if sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                ws.delete_rows(1, ws.max_row)
            else:
                ws = wb.active
                ws.title = sheet_name

        if rows:
            for row in rows:
                ws.append(row if isinstance(row, list) else [row])
        if cells:
            for coord, val in cells.items():
                ws[coord] = val

        wb.save(file_path)
        return f"Successfully saved Excel file '{file_path}' (sheet: '{sheet_name}')."
    except Exception as e:
        return f"Error writing Excel '{path}': {str(e)}"


def read_word(path: str) -> str:
    """Reads paragraphs and tables from a Word (.docx) file."""
    try:
        import docx
    except ImportError:
        return "Error: 'python-docx' is not installed. Run: pip install python-docx"
    try:
        file_path = Path(path).expanduser().resolve()
        if not file_path.exists():
            return f"Error: Word file '{path}' does not exist."
        doc = docx.Document(file_path)
        parts = [f"--- Word: {file_path} ---"]
        for p in doc.paragraphs:
            if p.text.strip():
                parts.append(p.text)
        for t_idx, table in enumerate(doc.tables, start=1):
            parts.append(f"\n[Table {t_idx}]")
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(parts)
    except Exception as e:
        return f"Error reading Word '{path}': {str(e)}"


def write_word(path: str, content: str, mode: str = "overwrite") -> str:
    """Creates or appends text to a Word (.docx) document."""
    try:
        import docx
    except ImportError:
        return "Error: 'python-docx' is not installed. Run: pip install python-docx"
    try:
        file_path = Path(path).expanduser().resolve()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        doc = docx.Document(file_path) if (file_path.exists() and mode == "append") else docx.Document()
        for line in content.splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                doc.add_heading(stripped[2:], level=1)
            elif stripped.startswith("## "):
                doc.add_heading(stripped[3:], level=2)
            else:
                doc.add_paragraph(line)
        doc.save(file_path)
        return f"Successfully saved Word document '{file_path}'."
    except Exception as e:
        return f"Error writing Word '{path}': {str(e)}"


def read_pptx(path: str) -> str:
    """Reads slide titles and text from a PowerPoint (.pptx) file."""
    try:
        from pptx import Presentation
    except ImportError:
        return "Error: 'python-pptx' is not installed. Run: pip install python-pptx"
    try:
        file_path = Path(path).expanduser().resolve()
        if not file_path.exists():
            return f"Error: PowerPoint file '{path}' does not exist."
        prs = Presentation(file_path)
        parts = [f"--- PowerPoint: {file_path} ({len(prs.slides)} slides) ---"]
        for i, slide in enumerate(prs.slides, start=1):
            texts = [sh.text.strip() for sh in slide.shapes if sh.has_text_frame and sh.text.strip()]
            parts.append(f"[Slide {i}] " + " | ".join(texts))
        return "\n".join(parts)
    except Exception as e:
        return f"Error reading PowerPoint '{path}': {str(e)}"


def write_pptx(path: str, slides: List[Dict[str, str]], mode: str = "overwrite") -> str:
    """Creates or appends slides ([{'title': '...', 'body': '...'}]) to a PowerPoint (.pptx) file."""
    try:
        from pptx import Presentation
    except ImportError:
        return "Error: 'python-pptx' is not installed. Run: pip install python-pptx"
    try:
        file_path = Path(path).expanduser().resolve()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        prs = Presentation(file_path) if (file_path.exists() and mode == "append") else Presentation()
        layout = prs.slide_layouts[1] if len(prs.slide_layouts) > 1 else prs.slide_layouts[0]
        for s in slides:
            slide = prs.slides.add_slide(layout)
            if slide.shapes.title:
                slide.shapes.title.text = str(s.get("title", ""))
            if len(slide.placeholders) > 1:
                slide.placeholders[1].text = str(s.get("body", ""))
        prs.save(file_path)
        return f"Successfully saved PowerPoint '{file_path}' ({len(prs.slides)} slides)."
    except Exception as e:
        return f"Error writing PowerPoint '{path}': {str(e)}"


def read_pdf(path: str, max_pages: int = 30) -> str:
    """Extracts text from a PDF (.pdf) file."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return "Error: 'pypdf' is not installed. Run: pip install pypdf"
    try:
        file_path = Path(path).expanduser().resolve()
        if not file_path.exists():
            return f"Error: PDF file '{path}' does not exist."
        reader = PdfReader(str(file_path))
        parts = [f"--- PDF: {file_path} ({len(reader.pages)} pages) ---"]
        for i, page in enumerate(reader.pages[:max_pages], start=1):
            parts.append(f"[Page {i}]\n{(page.extract_text() or '').strip()}")
        return "\n".join(parts)
    except Exception as e:
        return f"Error reading PDF '{path}': {str(e)}"


def write_pdf(path: str, content: str) -> str:
    """Creates a PDF (.pdf) file with the given text content."""
    try:
        from fpdf import FPDF
    except ImportError:
        return "Error: 'fpdf2' is not installed. Run: pip install fpdf2"
    try:
        file_path = Path(path).expanduser().resolve()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        font_loaded = False
        for font_path in [
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]:
            if os.path.exists(font_path):
                pdf.add_font("UniFont", "", font_path, uni=True)
                pdf.set_font("UniFont", size=11)
                font_loaded = True
                break
        if not font_loaded:
            pdf.set_font("Helvetica", size=11)
        for line in content.splitlines():
            pdf.multi_cell(0, 7, txt=line if line else " ")
        pdf.output(str(file_path))
        return f"Successfully created PDF '{file_path}'."
    except Exception as e:
        return f"Error writing PDF '{path}': {str(e)}"


def read_csv(path: str, max_rows: int = 100) -> str:
    """Reads rows from a CSV (.csv) file."""
    try:
        file_path = Path(path).expanduser().resolve()
        if not file_path.exists():
            return f"Error: CSV file '{path}' does not exist."
        lines = [f"--- CSV: {file_path} ---"]
        with open(file_path, "r", encoding="utf-8", errors="replace", newline="") as f:
            for idx, row in enumerate(csv.reader(f), start=1):
                if idx > max_rows:
                    lines.append(f"... (truncated at {max_rows} rows)")
                    break
                lines.append(f"Row {idx}: " + " | ".join(row))
        return "\n".join(lines)
    except Exception as e:
        return f"Error reading CSV '{path}': {str(e)}"


def write_csv(path: str, rows: List[List[Any]], mode: str = "overwrite") -> str:
    """Creates or appends rows to a CSV (.csv) file."""
    try:
        file_path = Path(path).expanduser().resolve()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        open_mode = "a" if (file_path.exists() and mode == "append") else "w"
        with open(file_path, open_mode, encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        return f"Successfully saved CSV '{file_path}' ({len(rows)} rows)."
    except Exception as e:
        return f"Error writing CSV '{path}': {str(e)}"


_UZ_LAT_TO_CYR = [
    ("o'", "ў"), ("o‘", "ў"), ("o’", "ў"), ("o`", "ў"), ("oʻ", "ў"),
    ("g'", "ғ"), ("g‘", "ғ"), ("g’", "ғ"), ("g`", "ғ"), ("gʻ", "ғ"),
    ("sh", "ш"), ("ch", "ч"), ("ng", "нг"), ("ya", "я"), ("yo", "ё"), ("yu", "ю"), ("ye", "е"), ("ts", "ц"),
    ("a", "а"), ("b", "б"), ("d", "д"), ("e", "е"), ("f", "ф"), ("g", "г"),
    ("h", "ҳ"), ("i", "и"), ("j", "ж"), ("k", "к"), ("l", "л"), ("m", "м"),
    ("n", "н"), ("o", "о"), ("p", "п"), ("q", "қ"), ("r", "р"), ("s", "с"),
    ("t", "т"), ("u", "у"), ("v", "в"), ("x", "х"), ("y", "й"), ("z", "з"),
    ("'", "ъ"), ("’", "ъ"), ("‘", "ъ"),
]

_UZ_CYR_TO_LAT = {
    "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h",
    "ш": "sh", "ч": "ch", "я": "ya", "ё": "yo", "ю": "yu", "ц": "ts",
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ж": "j",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n",
    "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
    "х": "x", "ъ": "'", "ь": "", "э": "e", "ы": "i",
}


def uz_latin_to_cyrillic(text: str) -> str:
    s = text.lower()
    for lat, cyr in _UZ_LAT_TO_CYR:
        s = s.replace(lat, cyr)
    return s


def uz_cyrillic_to_latin(text: str) -> str:
    return "".join(_UZ_CYR_TO_LAT.get(ch, ch) for ch in text.lower())


def uz_normalize(text: str) -> str:
    lat = uz_cyrillic_to_latin(text.lower())
    return re.sub(r"[^a-z0-9]", "", lat)


def _resolve_uz_dir(directory: str) -> Path:
    d = directory.strip().lower()
    home = Path.home()
    if d in ("desktop", "ish stoli", "ish_stoli", "иш столи", "~/desktop"):
        for cand in (home / "Desktop", home / "Ish stoli", home / "Иш столи"):
            if cand.exists():
                return cand.resolve()
        return (home / "Desktop").resolve()
    if d in ("downloads", "yuklamalar", "юкламалар"):
        return (home / "Downloads").resolve()
    if d in ("documents", "hujjatlar", "ҳужжатлар"):
        return (home / "Documents").resolve()
    return Path(directory).expanduser().resolve()


def find_files(directory: str = ".", pattern: str = "*", max_results: int = 100) -> str:
    """Recursively searches for files matching a glob or Uzbek Latin/Cyrillic name."""
    try:
        root = _resolve_uz_dir(directory)
        if not root.exists():
            return f"Error: Directory '{directory}' does not exist."

        raw_q = pattern.strip()
        clean_q = raw_q.replace("*", "").replace("?", "").strip()
        q_lower = clean_q.lower()
        q_cyr = uz_latin_to_cyrillic(clean_q)
        q_lat = uz_cyrillic_to_latin(clean_q)
        q_norm = uz_normalize(clean_q)

        exact_matches = []
        translit_matches = []

        for p in root.rglob("*"):
            if p.name.startswith(".") and not raw_q.startswith("."):
                continue
            name_lower = p.name.lower()
            if raw_q == "*" or fnmatch.fnmatch(name_lower, raw_q.lower()) or (q_lower and q_lower in name_lower):
                exact_matches.append(str(p))
            elif q_norm:
                name_norm = uz_normalize(p.stem + p.suffix)
                if (
                    (q_cyr and q_cyr in name_lower)
                    or (q_lat and q_lat in name_lower)
                    or (q_norm in name_norm)
                ):
                    translit_matches.append(f"{p}  [Uzbek Latin/Cyrillic match]")
            if len(exact_matches) + len(translit_matches) >= max_results:
                break

        matches = exact_matches + translit_matches
        if not matches:
            return f"No files matching '{pattern}' found in '{root}'."
        return "\n".join(matches[:max_results])
    except Exception as e:
        return f"Error searching files in '{directory}': {str(e)}"


def edit_file(path: str, target: str, replacement: str) -> str:
    """Surgically replaces exact target text in a file and returns a unified diff."""
    try:
        file_path = Path(path).expanduser().resolve()
        if not file_path.exists() or not file_path.is_file():
            return f"Error: File '{path}' does not exist."
        old_text = file_path.read_text(encoding="utf-8", errors="replace")
        if target not in old_text:
            return f"Error: Target block not found in '{file_path}'. Read the exact lines first."
        count = old_text.count(target)
        new_text = old_text.replace(target, replacement, 1)
        diff_lines = list(
            difflib.unified_diff(
                old_text.splitlines(keepends=True),
                new_text.splitlines(keepends=True),
                fromfile=f"a/{file_path.name}",
                tofile=f"b/{file_path.name}",
                lineterm="",
            )
        )
        file_path.write_text(new_text, encoding="utf-8")
        msg = f"Successfully edited '{file_path}' (replaced 1 of {count} occurrence(s))."
        if diff_lines:
            diff_preview = "\n".join(diff_lines[:40])
            if len(diff_lines) > 40:
                diff_preview += f"\n... ({len(diff_lines) - 40} more diff lines)"
            msg += f"\n---DIFF---\n{diff_preview}\n---ENDDIFF---"
        return msg
    except Exception as e:
        return f"Error editing '{path}': {str(e)}"


def grep_search(directory: str = ".", query: str = "", file_pattern: str = "*", max_results: int = 50) -> str:
    """Searches for text/regex inside files in a directory."""
    try:
        if not query:
            return "Error: 'query' is required."
        root = _resolve_uz_dir(directory)
        if not root.exists():
            return f"Error: Directory '{directory}' does not exist."
        regex = re.compile(query, re.IGNORECASE)
        hits = []
        skip_dirs = {".git", "node_modules", "venv", "__pycache__", ".venv", "dist", "build"}
        for p in root.rglob(file_pattern):
            if any(part in skip_dirs for part in p.parts) or not p.is_file():
                continue
            if p.stat().st_size > 1_000_000:
                continue
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    for lineno, line in enumerate(f, start=1):
                        if regex.search(line):
                            hits.append(f"{p}:{lineno}: {line.rstrip()[:160]}")
                            if len(hits) >= max_results:
                                return "\n".join(hits)
            except Exception:
                continue
        return "\n".join(hits) if hits else f"No matches for '{query}' in '{root}'."
    except Exception as e:
        return f"Error in grep_search: {str(e)}"


def audit_project_security(directory: str = ".", max_files: int = 50) -> str:
    """Runs a static security audit across code files in a directory."""
    try:
        root = _resolve_uz_dir(directory)
        if not root.exists():
            return f"Error: Directory '{directory}' does not exist."
        exts = {".py", ".js", ".ts", ".jsx", ".tsx", ".php", ".sh", ".sql", ".env"}
        skip_dirs = {".git", "node_modules", "venv", "__pycache__", ".venv"}
        scanned = 0
        report = []
        for p in root.rglob("*"):
            if any(part in skip_dirs for part in p.parts) or not p.is_file():
                continue
            if p.suffix.lower() not in exts and p.name != ".env":
                continue
            if p.stat().st_size > 500_000:
                continue
            scanned += 1
            content = p.read_text(encoding="utf-8", errors="replace")
            res = analyze_code_vulnerability(content)
            if "Security Audit Findings:" in res:
                report.append(f"[{p}]\n" + res.replace("Security Audit Findings:\n", ""))
            if scanned >= max_files:
                break
        if not report:
            return f"Security Audit ({scanned} files scanned in '{root}'): No static vulnerabilities detected."
        return f"Security Audit ({scanned} files scanned):\n\n" + "\n\n".join(report)
    except Exception as e:
        return f"Error in audit_project_security: {str(e)}"


def web_search(query: str, max_results: int = 5) -> str:
    """Searches the internet using DuckDuckGo if internet is available."""
    try:
        import httpx
    except ImportError:
        return "Error: 'httpx' is not installed."
    try:
        with httpx.Client(timeout=12.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
            resp = client.post("https://html.duckduckgo.com/html/", data={"q": query})
            if resp.status_code != 200:
                return f"Web search failed with status {resp.status_code}."
            body = resp.text
        links = re.findall(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.DOTALL)
        snippets = re.findall(r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>', body, re.DOTALL)
        if not links:
            return f"No web results found for '{query}'."
        out = [f"--- Web Search: {query} ---"]
        for i, (href, raw_title) in enumerate(links[:max_results]):
            title = html.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()
            snip = html.unescape(re.sub(r"<[^>]+>", "", snippets[i])).strip() if i < len(snippets) else ""
            out.append(f"{i+1}. {title}\n   URL: {href}\n   {snip}")
        return "\n".join(out)
    except Exception as e:
        return f"Internet mavjud emas yoki ulanishda xato (offline): {str(e)}"


def fetch_webpage(url: str, max_chars: int = 6000) -> str:
    """Fetches and extracts readable text from a webpage URL."""
    try:
        import httpx
    except ImportError:
        return "Error: 'httpx' is not installed."
    try:
        if not url.startswith(("http://", "https://")):
            return "Error: URL must start with http:// or https://"
        with httpx.Client(timeout=15.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
            resp = client.get(url)
            resp.raise_for_status()
            raw = resp.text
        cleaned = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub(r"<[^>]+>", " ", cleaned)
        cleaned = html.unescape(re.sub(r"\s+", " ", cleaned)).strip()
        return cleaned[:max_chars] + ("... [truncated]" if len(cleaned) > max_chars else "")
    except Exception as e:
        return f"Error fetching '{url}': {str(e)}"


def load_skill(skill_name: str) -> str:
    """Loads a specialized skill guide (coding, cybersecurity, design, ui_engine, 3d_web, office, uzbek_research)."""
    try:
        safe_name = re.sub(r"[^a-zA-Z0-9_-]", "", skill_name.strip().lower())
        skill_path = Path(__file__).parent / "skills" / f"{safe_name}.md"
        if not skill_path.exists():
            avail = [p.stem for p in (Path(__file__).parent / "skills").glob("*.md")] if (Path(__file__).parent / "skills").exists() else []
            return f"Skill '{skill_name}' not found. Available: {', '.join(sorted(avail))}"
        return skill_path.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error loading skill '{skill_name}': {str(e)}"


def manage_file(action: str, src: str, dst: str = "") -> str:
    """Copies, moves/renames, deletes a file/folder, or creates a directory."""
    try:
        src_path = Path(src).expanduser().resolve()
        if action == "mkdir":
            src_path.mkdir(parents=True, exist_ok=True)
            return f"Created directory '{src_path}'."
        if not src_path.exists():
            return f"Error: Source '{src}' does not exist."
        if action == "delete":
            if src_path.is_dir():
                shutil.rmtree(src_path)
            else:
                src_path.unlink()
            return f"Deleted '{src_path}'."
        if not dst:
            return "Error: 'dst' path is required for copy/move."
        dst_path = Path(dst).expanduser().resolve()
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        if action == "copy":
            if src_path.is_dir():
                shutil.copytree(src_path, dst_path, dirs_exist_ok=True)
            else:
                shutil.copy2(src_path, dst_path)
            return f"Copied '{src_path}' to '{dst_path}'."
        if action == "move":
            shutil.move(str(src_path), str(dst_path))
            return f"Moved '{src_path}' to '{dst_path}'."
        return f"Error: Unknown action '{action}'. Use copy, move, delete, or mkdir."
    except Exception as e:
        return f"Error managing file ({action}): {str(e)}"


TOOLS_MAP = {
    "read_file": read_file,
    "write_file": write_file,
    "edit_file": edit_file,
    "list_directory": list_directory,
    "grep_search": grep_search,
    "run_command": run_command,
    "analyze_code_vulnerability": analyze_code_vulnerability,
    "audit_project_security": audit_project_security,
    "read_excel": read_excel,
    "write_excel": write_excel,
    "read_word": read_word,
    "write_word": write_word,
    "read_pptx": read_pptx,
    "write_pptx": write_pptx,
    "read_pdf": read_pdf,
    "write_pdf": write_pdf,
    "read_csv": read_csv,
    "write_csv": write_csv,
    "find_files": find_files,
    "manage_file": manage_file,
    "web_search": web_search,
    "fetch_webpage": fetch_webpage,
    "load_skill": load_skill,
}

# Declarations for Ollama tool calling API
OLLAMA_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read file lines.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer"},
                    "max_lines": {"type": "integer"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text to file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List dir files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run shell command.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"}
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_code_vulnerability",
            "description": "Scan security vulnerabilities in code.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code_snippet": {"type": "string"}
                },
                "required": ["code_snippet"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_excel",
            "description": "Read rows and sheets from an Excel (.xlsx) file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "sheet_name": {"type": "string"},
                    "max_rows": {"type": "integer"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_excel",
            "description": "Create or edit an Excel (.xlsx) file with 2D rows and/or cell map.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "rows": {"type": "array", "items": {"type": "array"}},
                    "cells": {"type": "object"},
                    "sheet_name": {"type": "string"},
                    "mode": {"type": "string", "enum": ["overwrite", "append", "update"]}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_word",
            "description": "Read text and tables from a Word (.docx) document.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_word",
            "description": "Create or append content to a Word (.docx) document.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                    "mode": {"type": "string", "enum": ["overwrite", "append"]}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_pptx",
            "description": "Read slides from a PowerPoint (.pptx) presentation.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_pptx",
            "description": "Create or append slides to a PowerPoint (.pptx) presentation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "slides": {"type": "array", "items": {"type": "object"}},
                    "mode": {"type": "string", "enum": ["overwrite", "append"]}
                },
                "required": ["path", "slides"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_pdf",
            "description": "Extract text from a PDF (.pdf) file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "max_pages": {"type": "integer"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_pdf",
            "description": "Create a PDF (.pdf) document with text content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_csv",
            "description": "Read rows from a CSV (.csv) file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "max_rows": {"type": "integer"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_csv",
            "description": "Create or append rows to a CSV (.csv) file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "rows": {"type": "array", "items": {"type": "array"}},
                    "mode": {"type": "string", "enum": ["overwrite", "append"]}
                },
                "required": ["path", "rows"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "find_files",
            "description": "Search recursively for files matching a glob pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {"type": "string"},
                    "pattern": {"type": "string"},
                    "max_results": {"type": "integer"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "manage_file",
            "description": "Copy, move/rename, delete a file/folder, or create a directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["copy", "move", "delete", "mkdir"]},
                    "src": {"type": "string"},
                    "dst": {"type": "string"}
                },
                "required": ["action", "src"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Surgically replace an exact text block in a file (returns diff).",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "target": {"type": "string"},
                    "replacement": {"type": "string"}
                },
                "required": ["path", "target", "replacement"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "grep_search",
            "description": "Search text or regex inside files in a directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {"type": "string"},
                    "query": {"type": "string"},
                    "file_pattern": {"type": "string"},
                    "max_results": {"type": "integer"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "audit_project_security",
            "description": "Run a static security audit across code files in a directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {"type": "string"},
                    "max_files": {"type": "integer"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the internet via DuckDuckGo when online.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "max_results": {"type": "integer"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_webpage",
            "description": "Fetch and extract readable text from a webpage URL.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string"},
                    "max_chars": {"type": "integer"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "load_skill",
            "description": "Load a specialized skill guide: coding, cybersecurity, design, office, uzbek_research.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {"type": "string"}
                },
                "required": ["skill_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "ask_user",
            "description": "Ask the user a clarifying question (e.g. confirm if a found Cyrillic/fuzzy file is the exact target).",
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["question"]
            }
        }
    }
]
