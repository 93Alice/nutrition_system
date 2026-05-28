# 強制使用 Windows CMD 執行，避免 Git Bash 等環境造成語法崩潰
SHELL := cmd.exe

.PHONY: help dev check-env frontend backend start_dev

# 1. 預設指令：輸入 make 會執行這個目標，加入 chcp 65001 解決 Windows 中文亂碼
help:
	@chcp 65001 >nul
	@echo ========================================================
	@echo   執行localhost指令為     : make dev
	@echo   執行start_dev.bat指令為 : make start_dev
	@echo ========================================================

# 2. dev 指令：加入了 check-env 作為前置依賴
dev: check-env frontend backend

# 3. 檢查 .env 設定，如果沒通過，給予明確修改提示(僅限 Windows 環境)
check-env:
	@chcp 65001 >nul
	@echo [INFO] 檢查 frontend/.env 設定...
	@findstr /R /C:"^VITE_API_BASE=.*localhost" "frontend\.env" >nul 2>&1 || ( echo ======================================================== & echo [錯誤] 啟動被攔截！ & echo 提醒：請前往 frontend 資料夾開啟 .env 檔案 & echo 並確認「生效中」的 VITE_API_BASE 網址包含 localhost & echo ======================================================== & exit 1 )
	@echo [INFO] 環境變數檢查通過！

# 啟動前端 (彈出新視窗)
frontend:
	cmd /c start cmd /k "cd frontend && npm run dev"

# 啟動後端 (彈出新視窗，啟動虛擬環境並執行 uvicorn)
backend:
	cmd /c start cmd /k ".\.venv\Scripts\activate && uvicorn app.main:app --host 127.0.0.1 --port 8000"

# 4. 執行外部批次檔
start_dev:
	@call start_dev.bat