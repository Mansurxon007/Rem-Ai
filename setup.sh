#!/usr/bin/env bash

set -e

echo "======================================================"
echo "    Rem-Ai Offline AI Agent Setup (Linux / macOS)     "
echo "======================================================"

# 1. Check Python
if ! command -v python3 &> /dev/null; then
    echo "[!] Python3 topilmadi! Iltimos, Python 3.8+ o'rnating."
    exit 1
fi

echo "[+] Python versiyasi: $(python3 --version)"

# 2. Virtualenv yaratish
if [ ! -d "venv" ]; then
    echo "[+] Virtualenv yaratilmoqda..."
    python3 -m venv venv
fi

echo "[+] Virtualenv faollashtirilmoqda..."
source venv/bin/activate

# 3. Pip kutubxonalarini o'rnatish
echo "[+] Kerakli kutubxonalar o'rnatilmoqda..."
pip install --upgrade pip
pip install -r requirements.txt

# 4. Ollama & llama-server tekshirish
if ! command -v ollama &> /dev/null || [ ! -f "/usr/local/lib/ollama/llama-server" ]; then
    echo "[!] Ollama yoki backend ('llama-server') topilmadi/to'liq o'rnatilmagan."
    echo "[!] Avtomatik rasmiy o'rnatish bajarilmoqda..."
    curl -fsSL https://ollama.com/install.sh | sudo sh || echo "[!] Sudo ruxsati berilmadi. `curl -fsSL https://ollama.com/install.sh | sudo sh` buyrug'ini o'zingiz bajaring."
else
    echo "[+] Ollama va llama-server to'liq o'rnatilgan."
fi

# 5. Ollama serverini tekshirish
if ! pgrep -x "ollama" > /dev/null; then
    echo "[+] Ollama serveri orqada ishga tushirilmoqda..."
    ollama serve > /dev/null 2>&1 &
    sleep 3
fi

# 6. Yengil modelni yuklab olish
DEFAULT_MODEL="qwen2.5-coder:1.5b"
echo "[+] '$DEFAULT_MODEL' modeli yuklab olinmoqda (kuchsiz komp uchun eng mos)..."
ollama pull $DEFAULT_MODEL

echo ""
echo "======================================================"
echo "    Setup muvaffaqiyatli yakunlandi!                 "
echo "    Rem-Ai agentini ishga tushiramiz...             "
echo "======================================================"
echo ""

python3 main.py
