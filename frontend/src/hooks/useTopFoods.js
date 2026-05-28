/**
 * @file useTopFoods.js
 * @description Top N 食品排行榜自定義 Hook。
 *
 * 管理排行榜的查詢參數狀態與資料請求：
 *   - params：當前篩選參數（指標、分類、筆數、族群、是否排除乾燥食品）
 *   - vm：排行榜 ViewModel（經 toTopFoodsViewModel 轉換後的展示用資料）
 *   - loading/error：請求狀態
 *   - metrics：可用排行指標列表（動態從後端取得）
 *
 * 防抖（Debounce）機制：
 *   篩選參數變更後等待 300ms 才發出請求，避免使用者快速切換選項時
 *   產生大量並發請求。
 *
 * 初始化：
 *   Hook 掛載時自動取得可用排行指標列表（getAvailableMetrics），
 *   同時依預設參數載入排行榜資料。
 *
 * 使用範例：
 *   const { vm, loading, error, params, setParams } = useTopFoods();
 *   setParams({ metric: "protein", limit: 20 }); // 切換排行指標
 */

import { useState, useCallback, useEffect } from "react";
import { getTopFoods, getAvailableMetrics } from "../services/nutritionApi.js";
import { toTopFoodsViewModel } from "../presentation/mappers/topFoodsViewModel.js";

export function useTopFoods() {
    // 排行榜查詢參數，修改任一參數都會觸發重新請求
    const [params, setParamsState] = useState({
        metric: "score", // 排行指標
        category: "", // 食品分類篩選（空 = 全部）
        limit: 10, // 顯示筆數
        population: "", // 族群（空 = 一般成人）
        excludeDry: true, // 是否排除乾燥食品（乾燥食品與生鮮不可直接比較）
    });

    const [vm, setVm] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [metrics, setMetrics] = useState([]);

    // 應用程式載入時取得可用的排行指標列表，用於篩選器 UI 的選項
    useEffect(() => {
        getAvailableMetrics()
            .then(setMetrics)
            .catch(() => setMetrics([]));
    }, []);

    // 當任一篩選參數變更時，延遲 300ms 後重新請求排行榜資料（防抖）
    useEffect(() => {
        setLoading(true);
        setError("");

        const timer = setTimeout(() => {
            getTopFoods({
                metric: params.metric,
                category: params.category,
                limit: params.limit,
                population: params.population,
                excludeDry: params.excludeDry,
            })
                .then((schema) => setVm(toTopFoodsViewModel(schema)))
                .catch((err) => setError(err?.message ?? "排行榜資料載入失敗"))
                .finally(() => setLoading(false));
        }, 300);

        return () => clearTimeout(timer); // 元件卸載或參數再次變更時清除計時器
    }, [params]);

    /**
     * 部分更新篩選參數（支援 Partial update）。
     * 使用 useCallback 確保函式引用穩定。
     *
     * @param {Partial<typeof params>} patch - 需要更新的參數片段
     */
    const setParams = useCallback((patch) => {
        setParamsState((prev) => ({ ...prev, ...patch }));
    }, []);

    return { vm, loading, error, params, setParams, metrics };
}
