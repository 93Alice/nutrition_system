/**
 * @file useNutritionSearch.js
 * @description 食品查詢自定義 Hook。
 *
 * 封裝食品推薦分析的請求狀態管理邏輯：
 *   - loading：請求進行中旗標，用於顯示 loading spinner
 *   - error：錯誤訊息字串，用於顯示錯誤提示
 *   - result：API 回傳的推薦分析資料（RecommendationResponse）
 *
 * 錯誤處理策略：
 *   依錯誤類別提供對應的中文說明，讓使用者能理解問題所在。
 *   - 404 → 食品編號不存在
 *   - ContractVersionError → API 版本不相容，需聯繫管理員
 *   - ApiHttpError → 伺服器錯誤
 *   - ApiNetworkError → 後端未啟動
 *   - 其他 → 一般性錯誤
 *
 * 使用範例：
 *   const { result, loading, error, search } = useNutritionSearch();
 *   search("f0_123"); // 或 search("雞胸肉")
 */

import { useState, useCallback } from "react";
import {
    getRecommendation,
    ApiNotFoundError,
    ApiHttpError,
    ApiNetworkError,
    ContractVersionError,
} from "../services/nutritionApi.js";

export function useNutritionSearch() {
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    /**
     * 執行食品推薦分析搜尋。
     * 使用 useCallback 確保函式引用穩定，避免子元件不必要的重新渲染。
     *
     * @param {string} query - 食品名稱關鍵字或整合編號
     */
    const search = useCallback(async (query) => {
        const trimmed = query?.trim();
        if (!trimmed) return;

        setLoading(true);
        setError("");
        setResult(null);

        try {
            const data = await getRecommendation(trimmed);
            setResult(data);
        } catch (err) {
            if (err instanceof ApiNotFoundError) {
                setError(
                    `找不到「${trimmed}」的食品資料，請確認編號是否正確。`,
                );
            } else if (err instanceof ContractVersionError) {
                setError("API 版本不相容，請聯繫管理員更新前端或後端版本。");
            } else if (err instanceof ApiHttpError) {
                setError(`伺服器錯誤（${err.status}），請稍後再試。`);
            } else if (err instanceof ApiNetworkError) {
                const base = import.meta.env.VITE_API_BASE ?? "未設定";
                setError(
                    `無法連線到後端，請確認後端伺服器已啟動（VITE_API_BASE=${base}）。`,
                );
            } else {
                setError("發生未預期的錯誤，請重新整理後再試。");
            }
        } finally {
            setLoading(false);
        }
    }, []);

    return { result, loading, error, search };
}
