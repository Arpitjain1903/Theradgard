#!/bin/bash

echo ""
echo "  ████████╗██╗  ██╗██████╗ ███████╗ █████╗ ██████╗"
echo "  ╚══██╔══╝██║  ██║██╔══██╗██╔════╝██╔══██╗██╔══██╗"
echo "     ██║   ███████║██████╔╝█████╗  ███████║██║  ██║"
echo "     ██║   ██╔══██║██╔══██╗██╔══╝  ██╔══██║██║  ██║"
echo "     ██║   ██║  ██║██║  ██║███████╗██║  ██║██████╔╝"
echo "     ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═════╝"
echo ""
echo "  🧵 AI-Powered Labour Rights Protection Platform"
echo "  ─────────────────────────────────────────────────"
echo ""

cd backend

if [ -f "venv/bin/python" ]; then
    echo "✅ Using venv Python"
    echo "🚀 Starting server on http://localhost:8000"
    echo "📖 API Docs at http://localhost:8000/docs"
    echo ""
    ./venv/bin/python -m uvicorn app.main:app \
        --reload --port 8000
else
    echo "⚠️  venv not found — using system Python"
    echo "   TIP: Run setup: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    echo ""
    python3 -m uvicorn app.main:app --reload --port 8000
fi
