# Rem-Ai: Offlayn & Kuchsiz Kompyuterlar uchun AI Agent (Linux & Windows)

**Rem-Ai** — bu **bepul**, **100% offlayn** va **kuchsiz kompyuterlarda** (4GB–8GB RAM, faqat CPU) juda tez va samarali ishlay oladigan, **Coding (Dasturlash)** hamda **Cybersecurity (Kiberxavfsizlik)** sohasiga ixtisoslashgan shaxsiy sun'iy intellekt agenti.

---

## 🌟 Asosiy Xususiyatlari

- ⚡ **Kuchsiz Kompyuterlarga Moslashtirilgan**: CPU-da juda tez ishlaydigan yengil local LLM modellari (`qwen2.5-coder:1.5b`, `deepseek-r1:1.5b`, `llama3.2:1b`).
- ⚖️ **Yengil Resurs Sozlamalari**: Kontekst 2048 token bilan cheklangan; Ollama CPU iplarining ko'pi bilan yarmini (eng ko'pi 4 ta) ishlatadi, shunda boshqa dasturlar uchun ham resurs qoladi.
- 🔒 **100% Offlayn va Xavfsiz**: Internet, API Key yoki obuna talab qilinmaydi. Barcha kodlar va ma'lumotlar o'z kompyuteringizda qoladi.
- 💻 **Cross-Platform Support**: Ham **Linux** (Ubuntu/Debian/Fedora va h.k.), ham **Windows 10/11** tizimlarida bir xil qulaylikda ishlaydi.
- 🛡️ **Cybersecurity & Vulnerability Audit**: Kodlardagi xavfsizlik zaifliklarini (SQLi, XSS, Buffer Overflow, Hardcoded API keys va b.) topish va tuzatish yordamchisi.
- 🛠️ **Agentic Tools (Asboblar)**:
  - `read_file`: Fayllarni o'qish va tahlil qilish.
  - `write_file`: Kod yoki fayllarni yaratish va tahrirlash.
  - `run_command`: Linux shell yoki Windows CMD/PowerShell buyruqlarini bajartirish.
  - `list_directory`: Papkalar tarkibini ko'rish.
  - `analyze_code_vulnerability`: Koddagi zaifliklarni tezkor statik skanerlash.

---

## 🚀 Tezkor Ishga Tushirish (Quick Start)

### 🐧 Linux / macOS Tizimlarida:

1. Terminalni oching va loyiha papkasiga o'ting:
   ```bash
   cd Rem-Ai
   ```
2. Skriptga ijro ruxsatini bering va ishga tushiring:
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```
   *Skript avtomatik ravishda Python paketlarini va Ollama platformasini o'rnatadi hamda `qwen2.5-coder:1.5b` modelini yuklab oladi.*

3. Keyingi safar ishga tushirish uchun:
   ```bash
   source venv/bin/activate
   python3 main.py
   ```

---

### 🪟 Windows Tizimlarida:

1. Avval [Ollama for Windows](https://ollama.com/download/windows) dasturini yuklab oling va o'rnating.
2. `Rem-Ai` papkasidagi `setup.bat` faylini ikki marta bosing yoki PowerShell/CMD-da ishga tushiring:
   ```cmd
   setup.bat
   ```
3. Keyingi safar ishga tushirish uchun:
   ```cmd
   venv\Scripts\activate
   python main.py
   ```

---

## 🤖 Kuchsiz Kompyuterlar Uchun Modellari Ro'yxati (Model Selector)

Agent ichida `/models` yoki `/model <model_nomi>` buyrug'i orqali istalgan modelga o'tishingiz mumkin:

| Model Nomi | RAM Talabi | Tavsif |
| :--- | :--- | :--- |
| **`qwen2.5-coder:1.5b`** *(Tavsiya etiladi)* | ~1.5 GB | Kuchsiz kompyuterlar uchun dasturlash bo'yicha eng zo'r yengil model. |
| **`qwen2.5-coder:3b`** | ~3.5 GB | Mantiqiy fikrlash va murakkab kodlarni yozish uchun baland darajali model. |
| **`deepseek-r1:1.5b`** | ~2.0 GB | Kiberxavfsizlik va mantiqiy tahlil (reasoning) uchun optimal. |
| **`llama3.2:1b`** | ~1.5 GB | Eng tezkor umumiy skript assistant. |

Buyruq misoli:
```text
Rem-Ai > /model deepseek-r1:1.5b
```

---

## 💬 Slash Buyruqlar (CLI Commands)

- `/help` — Yordam menyusini ko'rsatadi.
- `/models` — Mahalliy o'rnatilgan va tavsiya etilgan modellarni ko'rsatadi.
- `/model <nomi>` — Ishchi modelni almashtiradi.
- `/clear` — Agent muloqot xotirasini tozalaydi.
- `/exit` — Agentdan chiqish.

---

## 📂 Loyiha Fayllari Tuzilishi

- `config.py` — OS va Ollama sozlamalari, System Prompt.
- `tools.py` — Agent asboblari (fayl, terminal buyruqlari va xavfsizlik audit skanneri).
- `agent.py` — ReAct agentic mantiq va Ollama API integratsiyasi.
- `main.py` — Terminal Interfeysi (Rich UI).
- `setup.sh` / `setup.bat` — Avtomatik o'rnatgichlar.
