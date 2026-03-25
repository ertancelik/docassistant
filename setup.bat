@echo off
setlocal EnableDelayedExpansion

echo.
echo ============================================================
echo   DocAssistant - Kurulum Scripti
echo   Veri disari cikmaz. Tamamen yerel calisir.
echo ============================================================
echo.

:: ── 1. Python kontrolu ──────────────────────────────────────────────────────
echo [1/5] Python kontrol ediliyor...
python --version >nul 2>&1
if errorlevel 1 (
    echo  HATA: Python bulunamadi.
    echo  Lutfen https://www.python.org/downloads/ adresinden Python 3.10+ indirin.
    pause
    exit /b 1
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PY_VER=%%v
echo  OK: Python %PY_VER% bulundu.
echo.

:: ── 2. Sanal ortam ───────────────────────────────────────────────────────────
echo [2/5] Sanal ortam olusturuluyor (.venv)...
if not exist ".venv" (
    python -m venv .venv
    echo  OK: .venv olusturuldu.
) else (
    echo  OK: .venv zaten mevcut, atlanıyor.
)
echo.

:: ── 3. pip guncelleme + bagimliliklar ───────────────────────────────────────
echo [3/5] Gerekli kutuphane paketi yukleniyor...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo  HATA: Paket yuklemesi basarisiz oldu. Internet baglantinizi kontrol edin.
    pause
    exit /b 1
)
echo  OK: Tum paketler yuklendi.
echo.

:: ── 4. Ollama kontrolu ───────────────────────────────────────────────────────
echo [4/5] Ollama kontrol ediliyor...
ollama --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  UYARI: Ollama bulunamadi!
    echo  Lutfen https://ollama.com adresinden Ollama'yi indirip kurun,
    echo  ardindan su komutu calistirin:
    echo.
    echo     ollama pull llama3.1
    echo.
    echo  Ollama kurulduktan sonra bu scripti tekrar calistirmaniza gerek yok.
    echo  Sadece run.bat ile uygulamayi baslatin.
    echo.
) else (
    echo  OK: Ollama mevcut.
    echo.
    echo  Llama3.1 modeli indiriliyor (ilk seferinde ~4-5 GB, bekleyiniz)...
    ollama pull llama3.1
    echo  OK: Model hazir.
)
echo.

:: ── 5. Klasor yapisi ─────────────────────────────────────────────────────────
echo [5/5] Klasor yapisi olusturuluyor...
if not exist "db_storage"     mkdir db_storage
if not exist "uploaded_docs"  mkdir uploaded_docs
if not exist "logs"           mkdir logs
if not exist "feedback"       mkdir feedback
echo  OK: Klasorler hazir.
echo.

echo ============================================================
echo   Kurulum tamamlandi!
echo   Uygulamayi baslatmak icin:  run.bat
echo ============================================================
echo.
pause
