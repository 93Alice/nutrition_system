@echo off
:: 設定終端機為 UTF-8 編碼，避免中文亂碼
chcp 65001 >nul

echo ===================================================
echo  🚀 啟動 Nutrition System 開發環境
echo ===================================================
echo.

:: 1. 啟動 FastAPI 後端伺服器 (開啟新視窗)
echo [1/5] 正在啟動 FastAPI 後端伺服器...
:: 假設你的虛擬環境資料夾為 .venv，若不同請自行修改
start "FastAPI Backend" cmd /k "call .venv\Scripts\activate && uvicorn app.main:app --host 127.0.0.1 --port 8000"

:: 2. 啟動後端 Cloudflare 通道 (開啟新視窗)
echo [2/5] 正在啟動後端 Cloudflare 通道...
start "Backend Tunnel" cmd /k "cloudflared tunnel --url http://localhost:8000"

:: 3. 等待使用者輸入網址並寫入前端 .env
echo.
echo ===================================================
echo ⚠️ 請至剛彈出的「Backend Tunnel」視窗中
echo    複製類似 https://your-random-words.trycloudflare.com 的網址。
echo ===================================================
set /p BACKEND_URL="👉 請在此貼上後端網址: "

echo VITE_API_BASE=%BACKEND_URL% > frontend\.env
echo [3/5] 已成功將網址寫入 frontend\.env！
echo.

:: 4. 啟動 React 前端伺服器 (開啟新視窗)
echo [4/5] 正在啟動 React 前端伺服器...
start "Vite Frontend" cmd /k "cd frontend && npm run dev"

:: 5. 啟動前端 Cloudflare 通道 (開啟新視窗)
echo [5/5] 正在啟動前端 Cloudflare 通道...
start "Frontend Tunnel" cmd /k "cloudflared tunnel --url http://localhost:5173"

echo.
echo ===================================================
echo  ✅ 所有服務皆已啟動！
echo  請至「Frontend Tunnel」視窗查看提供給外部的前端網址。
echo ===================================================
pause