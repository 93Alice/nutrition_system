/**
 * @file nutritionApi.js
 * @description 後端 API 請求層（Service Layer）。
 *
 * 負責：
 *   1. 集中管理所有對後端的 HTTP 請求，元件不直接呼叫 fetch。
 *   2. 統一錯誤處理，將 HTTP 錯誤轉換為語意化的自定義錯誤類別。
 *   3. 驗證 API 合約版本（assertContractVersion）。
 *
 * 環境設定：
 *   VITE_API_BASE — 後端 URL，需在 .env.local 中設定，
 *   例如 VITE_API_BASE=http://localhost:8000。
 *   若未設定，所有請求會發到空字串路徑（相對路徑），開發時會失敗。
 *
 * 錯誤類別：
 *   ApiNotFoundError  — HTTP 404，食品編號不存在
 *   ApiHttpError      — 其他 HTTP 錯誤（5xx 等）
 *   ApiNetworkError   — 網路層錯誤（後端未啟動、CORS 等）
 *   ContractVersionError（從 contractLoader 重新 export）
 */

import {
    assertContractVersion,
    ContractVersionError,
} from "../api/contractLoader.js";

export { ContractVersionError };

const _raw = import.meta.env.VITE_API_BASE ?? "";
const API_BASE = _raw.replace(/\/$/, "");

if (!API_BASE) {
    console.error(
        "[nutritionApi] VITE_API_BASE 未設定。\n" +
            "請在專案根目錄建立 .env.local 並加入：\n" +
            "VITE_API_BASE=http://localhost:8000",
    );
}

/** 食品不存在錯誤（HTTP 404） */
export class ApiNotFoundError extends Error {
    constructor(path) {
        super(`NOT_FOUND: ${path}`);
        this.name = "ApiNotFoundError";
        this.status = 404;
    }
}

/** HTTP 層錯誤（非 404 的其他 4xx/5xx） */
export class ApiHttpError extends Error {
    constructor(status, path) {
        super(`HTTP_ERROR ${status}: ${path}`);
        this.name = "ApiHttpError";
        this.status = status;
    }
}

/** 網路層錯誤（後端未啟動、連線逾時、CORS 等） */
export class ApiNetworkError extends Error {
    constructor(cause) {
        super("NETWORK_ERROR");
        this.name = "ApiNetworkError";
        this.cause = cause;
        this.status = null;
    }
}

/**
 * 通用 API 請求函式（內部使用）。
 * 統一處理 fetch 的成功/失敗，並轉換為對應的自定義錯誤。
 *
 * @param {string} path - API 路徑（如 "/recommendation/f0_123"）
 * @param {RequestInit} [options] - fetch 選項
 * @returns {Promise<any>} 解析後的 JSON 回應
 * @throws {ApiNotFoundError|ApiHttpError|ApiNetworkError}
 */
async function apiFetch(path, options = {}) {
    const url = `${API_BASE}${path}`;

    let res;
    try {
        res = await fetch(url, options);
    } catch (networkErr) {
        console.error(`[nutritionApi] 網路層失敗 ${url}`, networkErr);
        throw new ApiNetworkError(networkErr);
    }

    if (res.status === 404) throw new ApiNotFoundError(path);
    if (!res.ok) throw new ApiHttpError(res.status, path);

    try {
        return await res.json();
    } catch {
        throw new ApiHttpError(502, path);
    }
}

/**
 * 取得單一食品的完整推薦分析。
 * 支援食品整合編號（f0_xxx）或食品名稱關鍵字（後端會自動搜尋第一筆）。
 *
 * @param {string} code - 食品整合編號或名稱關鍵字
 * @returns {Promise<RecommendationResponse>}
 */
export async function getRecommendation(code) {
    const data = await apiFetch(
        `/recommendation/${encodeURIComponent(code.trim())}`,
    );
    return assertContractVersion(data);
}

/**
 * 取得單一食品的 營養概覽 視覺化資料。
 * 營養概覽 包含：交通燈號、評分天秤、每日額度儀表板。
 *
 * @param {string} code       - 食品整合編號
 * @param {string} population - 族群名稱（空字串 = 一般成人）
 * @returns {Promise<NutriLensSchema>}
 */
export async function getNutriLens(code, population = "") {
    const params = new URLSearchParams();
    if (population) params.set("population", population);

    const qs = params.toString();
    const path = `/recommendation/${encodeURIComponent(code.trim())}/nutrilens${qs ? `?${qs}` : ""}`;

    const data = await apiFetch(path);
    return assertContractVersion(data);
}

/**
 * 食品名稱自動完成搜尋。
 * 支援中文名稱、中文俗名、整合編號模糊搜尋。
 *
 * @param {string} query - 搜尋關鍵字
 * @param {number} limit - 最多回傳筆數
 * @returns {Promise<FoodSuggestionResponse[]>}
 */
export async function searchFoods(query = "", limit = 10) {
    const params = new URLSearchParams({ q: query, limit: String(limit) });
    return apiFetch(`/foods/search?${params}`);
}

/**
 * 取得 Top N 食品排行榜。
 *
 * @param {object} options
 * @param {string} options.metric      - 排行指標（score/protein/fiber/low_sodium 等）
 * @param {string} options.category    - 食品分類篩選（空字串 = 不篩選）
 * @param {number} options.limit       - 回傳筆數上限
 * @param {string} options.population  - 族群名稱（空字串 = 一般成人）
 * @param {boolean} options.excludeDry - 是否排除乾燥食品
 * @returns {Promise<TopFoodsSchema>}
 */
export async function getTopFoods({
    metric = "score",
    category = "",
    limit = 10,
    population = "",
    excludeDry = true,
} = {}) {
    const params = new URLSearchParams({
        metric,
        limit: String(limit),
        exclude_dry: String(excludeDry),
    });
    if (category) params.set("category", category);
    if (population) params.set("population", population);

    const data = await apiFetch(`/foods/top?${params}`);
    return assertContractVersion(data);
}

/**
 * 取得排行榜可用的排行指標列表。
 * 用於動態生成篩選器選項，避免前端硬編碼指標名稱。
 *
 * @returns {Promise<Array<{value: string, label: string}>>}
 */
export async function getAvailableMetrics() {
    return apiFetch("/foods/top/metrics");
}

/**
 * 傳送訊息給 AI 營養助手並取得回覆。
 * 每次呼叫需傳入完整對話歷史（後端無狀態，不記憶先前對話）。
 *
 * @param {object} options
 * @param {Array<{role: string, content: string}>} options.messages  - 完整對話歷史
 * @param {string} options.population - 使用者族群（影響推薦邏輯）
 * @returns {Promise<AssistantChatResponse>}
 */
export async function sendAssistantMessage({ messages, population = "" }) {
    return apiFetch("/assistant/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages, population }),
    });
}
