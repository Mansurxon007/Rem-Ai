param(
    [string]$Model = "qwen2.5:7b",
    [string[]]$ExtraModels = @("qwen2.5-coder:7b"),
    [switch]$NoRun
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

function Refresh-Path {
    $machinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"
}

function Test-Command($Name) {
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "   Rem-Ai Windows 10 Avtomatik O'rnatish (i5 10C/12T)" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan

function Get-RealPython {
    $candidates = @()
    $cmd = Get-Command "python" -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notlike "*\WindowsApps\*") {
        $candidates += $cmd.Source
    }
    $pyCmd = Get-Command "py" -ErrorAction SilentlyContinue
    if ($pyCmd) {
        try {
            $pyPath = & py -3 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $pyPath) { $candidates += $pyPath.Trim() }
        } catch {}
    }
    $searchDirs = @(
        "$env:LOCALAPPDATA\Programs\Python\Python3*",
        "C:\Program Files\Python3*",
        "C:\Python3*"
    )
    foreach ($pattern in $searchDirs) {
        Get-Item $pattern -ErrorAction SilentlyContinue | Sort-Object Name -Descending | ForEach-Object {
            $exe = Join-Path $_.FullName "python.exe"
            if (Test-Path $exe) { $candidates += $exe }
        }
    }
    foreach ($exe in ($candidates | Select-Object -Unique)) {
        try {
            $null = & $exe -c "import sys, venv" 2>$null
            if ($LASTEXITCODE -eq 0) { return $exe }
        } catch {}
    }
    return $null
}

# 1. Python tekshirish va o'rnatish (WindowsApps stub ni chetlab o'tish)
$PythonExe = Get-RealPython
if (-not $PythonExe) {
    Write-Host "[*] Haqiqiy Python topilmadi. Avtomatik o'rnatilmoqda..." -ForegroundColor Yellow
    if (Test-Command "winget") {
        winget install --id Python.Python.3.11 -e --silent --accept-package-agreements --accept-source-agreements
    } else {
        $pyInstaller = Join-Path $env:TEMP "python-3.11.9-amd64.exe"
        Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe" -OutFile $pyInstaller
        Start-Process -FilePath $pyInstaller -ArgumentList "/quiet InstallAllUsers=0 PrependPath=1 Include_test=0" -Wait
        Remove-Item $pyInstaller -Force -ErrorAction SilentlyContinue
    }
    Refresh-Path
    $PythonExe = Get-RealPython
    if (-not $PythonExe) {
        Write-Host "[!] Python o'rnatildi, lekin topilmadi. Terminalni qayta ochib setup.bat ni ishga tushiring." -ForegroundColor Red
        exit 1
    }
}
Write-Host "[+] Python tayyor: $(& $PythonExe --version) ($PythonExe)" -ForegroundColor Green

# 2. Ollama tekshirish va o'rnatish
if (-not (Test-Command "ollama")) {
    $ollamaDefault = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
    if (Test-Path $ollamaDefault) {
        $env:Path = "$($env:Path);$(Split-Path $ollamaDefault)"
    } else {
        Write-Host "[*] Ollama topilmadi. Avtomatik yuklab olinmoqda va o'rnatilmoqda..." -ForegroundColor Yellow
        if (Test-Command "winget") {
            winget install --id Ollama.Ollama -e --silent --accept-package-agreements --accept-source-agreements
        } else {
            $ollamaInstaller = Join-Path $env:TEMP "OllamaSetup.exe"
            Invoke-WebRequest -Uri "https://ollama.com/download/OllamaSetup.exe" -OutFile $ollamaInstaller
            Start-Process -FilePath $ollamaInstaller -ArgumentList "/SILENT" -Wait
            Remove-Item $ollamaInstaller -Force -ErrorAction SilentlyContinue
        }
        Refresh-Path
        if (-not (Test-Command "ollama") -and (Test-Path $ollamaDefault)) {
            $env:Path = "$($env:Path);$(Split-Path $ollamaDefault)"
        }
        if (-not (Test-Command "ollama")) {
            Write-Host "[!] Ollama topilmadi. Tizimni qayta ishga tushiring yoki https://ollama.com/download/windows dan o'rnating." -ForegroundColor Red
            exit 1
        }
    }
}
Write-Host "[+] Ollama tayyor: $(ollama --version)" -ForegroundColor Green

# 3. Ollama xizmatini ishga tushirish
function Test-OllamaRunning {
    try {
        $null = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -Method Get -TimeoutSec 2
        return $true
    } catch {
        try {
            $null = & ollama list 2>$null
            return ($LASTEXITCODE -eq 0)
        } catch {
            return $false
        }
    }
}

if (-not (Test-OllamaRunning)) {
    Write-Host "[*] Ollama serveri ishga tushirilmoqda..." -ForegroundColor Yellow
    $OllamaExe = (Get-Command "ollama").Source
    $OllamaDir = Split-Path $OllamaExe
    $OllamaApp = Join-Path $OllamaDir "ollama app.exe"
    $ErrLog = Join-Path $env:TEMP "ollama_serve_err.log"

    if (Test-Path $OllamaApp) {
        Start-Process -FilePath $OllamaApp -WindowStyle Hidden
    } else {
        Start-Process -FilePath $OllamaExe -ArgumentList "serve" -WindowStyle Hidden -RedirectStandardError $ErrLog
    }

    $retries = 0
    while (-not (Test-OllamaRunning) -and $retries -lt 45) {
        Start-Sleep -Seconds 1
        $retries++
    }

    # Agar ollama app.exe bilan ishlamasa, to'g'ridan-to'g'ri ollama serve ni sinab ko'rish
    if (-not (Test-OllamaRunning) -and (Test-Path $OllamaApp)) {
        Start-Process -FilePath $OllamaExe -ArgumentList "serve" -WindowStyle Hidden -RedirectStandardError $ErrLog
        $retries = 0
        while (-not (Test-OllamaRunning) -and $retries -lt 20) {
            Start-Sleep -Seconds 1
            $retries++
        }
    }

    if (-not (Test-OllamaRunning)) {
        Write-Host "[!] Ollama serverini ishga tushirib bo'lmadi." -ForegroundColor Red
        if (Test-Path $ErrLog) {
            Get-Content $ErrLog -Tail 10 | Write-Host -ForegroundColor DarkYellow
        }
        exit 1
    }
}
Write-Host "[+] Ollama serveri faol (http://127.0.0.1:11434)" -ForegroundColor Green

# 4. Virtualenv va kutubxonalar
$VenvDir = Join-Path $ProjectDir "venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    if (Test-Path $VenvDir) {
        Write-Host "[*] Eski/noto'g'ri venv tozalanmoqda..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force $VenvDir
    }
    Write-Host "[*] Virtualenv yaratilmoqda..." -ForegroundColor Yellow
    & $PythonExe -m venv $VenvDir
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $VenvPython)) {
        Write-Host "[!] Virtualenv yaratib bo'lmadi ($VenvPython topilmadi)." -ForegroundColor Red
        exit 1
    }
}

Write-Host "[*] Kutubxonalar o'rnatilmoqda..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip --quiet
& $VenvPython -m pip install -r requirements.txt

# 5. Modellarni yuklab olish (Core i5 10 yadro / 12 patok uchun)
$ModelsToPull = @($Model) + $ExtraModels | Select-Object -Unique
foreach ($m in $ModelsToPull) {
    Write-Host "[*] '$m' modeli yuklab olinmoqda..." -ForegroundColor Yellow
    ollama pull $m
}

# 6. Global 'rem-ai' buyrug'ini yaratish (CMD va PowerShell uchun)
$BinDir = Join-Path $env:LOCALAPPDATA "Rem-Ai\bin"
if (-not (Test-Path $BinDir)) {
    New-Item -ItemType Directory -Path $BinDir -Force | Out-Null
}

$Utf8NoBom = New-Object System.Text.UTF8Encoding $false

$RemAiCmd = @"
@echo off
chcp 65001 >nul
if not defined REM_AI_MODEL set REM_AI_MODEL=$Model
"$VenvPython" "$ProjectDir\main.py" %*
"@
[System.IO.File]::WriteAllText((Join-Path $BinDir "rem-ai.cmd"), $RemAiCmd, $Utf8NoBom)

# User PATH ga qo'shish
$userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
$pathEntries = @()
if ($userPath) {
    $pathEntries = $userPath -split ";" | Where-Object { $_ -ne "" }
}
if ($pathEntries -notcontains $BinDir) {
    $newUserPath = (@($pathEntries) + $BinDir) -join ";"
    [System.Environment]::SetEnvironmentVariable("Path", $newUserPath, "User")
    $env:Path = "$($env:Path);$BinDir"
}

# 7. Lokal run.bat yaratish
$RunBat = @"
@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not defined REM_AI_MODEL set REM_AI_MODEL=$Model
"%~dp0venv\Scripts\python.exe" "%~dp0main.py" %*
pause
"@
[System.IO.File]::WriteAllText((Join-Path $ProjectDir "run.bat"), $RunBat, $Utf8NoBom)

Write-Host ""
Write-Host "======================================================" -ForegroundColor Green
Write-Host "   O'rnatish yakunlandi!" -ForegroundColor Green
Write-Host "   Endi CMD yoki PowerShell da 'rem-ai' deb yozing." -ForegroundColor Green
Write-Host "======================================================" -ForegroundColor Green

if (-not $NoRun) {
    $env:REM_AI_MODEL = $Model
    & $VenvPython main.py
}
