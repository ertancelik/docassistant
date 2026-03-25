@echo off
setlocal

echo.
echo ============================================================
echo   DocAssistant - Baslatiliyor
echo ============================================================
echo.

:: Sanal ortami aktif et
if not exist ".venv\Scripts\activate.bat" (
    echo  HATA: .venv bulunamadi. Once setup.bat calistirin.
    pause
    exit /b 1
)
call .venv\Scripts\activate.bat

:: Ollama arka planda baslat (zaten calissiyorsa zarari yok)
echo Ollama baslatiliyor...
start "" /B ollama serve
timeout /t 3 /nobreak >nul
echo  OK: Ollama hazir.
echo.

:: Streamlit baslat
echo  Uygulama aciliyor: http://localhost:8501
echo  Durdurmak icin bu pencerede Ctrl+C ye basin.
echo.
streamlit run app\main.py --server.port 8501 --server.headless false --browser.gatherUsageStats false

pause
