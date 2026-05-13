@echo off
title ThreadGuard Backend
echo.
echo  ████████╗██╗  ██╗██████╗ ███████╗ █████╗ ██████╗
echo  ╚══██╔══╝██║  ██║██╔══██╗██╔════╝██╔══██╗██╔══██╗
echo     ██║   ███████║██████╔╝█████╗  ███████║██║  ██║
echo     ██║   ██╔══██║██╔══██╗██╔══╝  ██╔══██║██║  ██║
echo     ██║   ██║  ██║██║  ██║███████╗██║  ██║██████╔╝
echo     ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═════╝
echo   ██████╗ ██╗   ██╗ █████╗ ██████╗ ██████╗
echo  ██╔════╝ ██║   ██║██╔══██╗██╔══██╗██╔══██╗
echo  ██║  ███╗██║   ██║███████║██████╔╝██║  ██║
echo  ██║   ██║██║   ██║██╔══██║██╔══██╗██║  ██║
echo  ╚██████╔╝╚██████╔╝██║  ██║██║  ██║██████╔╝
echo   ╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝
echo.
echo  🧵 AI-Powered Labour Rights Protection Platform
echo  ─────────────────────────────────────────────────
echo.
cd backend
if exist venv\Scripts\python.exe (
    echo ✅ Using venv Python
    echo 🚀 Starting server on http://localhost:8000
    echo 📖 API Docs at http://localho+st:8000/docs
    echo.
    venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
) else (
    echo ⚠️  venv not found — using system Python
    echo    TIP: Run setup: python -m venv venv ^&^& venv\Scripts\activate ^&^& pip install -r requirements.txt
    echo.
    python -m uvicorn app.main:app --reload --port 8000
)
pause
