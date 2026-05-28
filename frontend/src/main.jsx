/**
 * @file main.jsx
 * @description 應用程式進入點（Entry Point）。
 *
 * 啟動流程：
 *   1. 呼叫 loadContract() 從後端取得 API 合約常數（列舉值定義）。
 *      這必須在 React 樹渲染前完成，確保所有子元件能正確使用列舉值。
 *   2. 若合約載入失敗，渲染啟動失敗畫面並提示錯誤原因，不進入正常應用。
 *   3. 載入成功後，渲染 App 元件（以 React.StrictMode 包裹，開發時啟用嚴格模式）。
 *
 * 設計考量：
 *   合約版本不相容（ContractVersionError）是最嚴重的問題，
 *   表示前後端版本不一致，必須阻止使用者進入應用，
 *   因為所有列舉比對都會失效，產生無法追蹤的 bug。
 */
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
import { loadContract, ContractVersionError } from "./api/contractLoader.js";

async function bootstrap() {
  const root = ReactDOM.createRoot(document.getElementById("root"));

    // 顯示載入中畫面（合約取得前不渲染主應用）
  root.render(
  <div style={{
    display: "flex", alignItems: "center", justifyContent: "center",
    height: "100vh", background: "#fff",
  }}>
    <img src="/src/assets/loading-screen.svg" alt="Loading" />
  </div>
);
  try {
    await loadContract();
  } catch (err) {
        // 組合對應的錯誤說明訊息
    const message =
      err instanceof ContractVersionError
        ? `API Contract 版本不相容（${err.message}）。請更新前端或後端版本。`
        : `無法連線到後端，請確認後端伺服器已啟動（VITE_API_BASE=${import.meta.env.VITE_API_BASE ?? "未設定"}）。`;

            // 渲染啟動失敗畫面，不進入正常應用
    root.render(
      <div style={{
        display: "flex", flexDirection: "column", alignItems: "center",
        justifyContent: "center", height: "100vh", fontFamily: "sans-serif",
        color: "#7f1d1d", background: "#fef2f2", gap: 12, padding: 24,
        textAlign: "center",
      }}>
        <h2 style={{ margin: 0 }}>啟動失敗</h2>
        <p style={{ margin: 0, maxWidth: 480, lineHeight: 1.6 }}>{message}</p>
      </div>,
    );
    return;
  }

    // 合約載入成功，渲染正式應用
  root.render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
  );
}

bootstrap();