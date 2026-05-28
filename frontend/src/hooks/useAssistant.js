/**
 * @file useAssistant.js
 * @description AI 營養助手對話自定義 Hook。
 *
 * 管理助手對話的雙軌狀態：
 *   1. apiMessages（API 訊息歷史）：傳送給後端的純文字訊息陣列，
 *      後端需要完整歷史才能理解上下文（後端無狀態設計）。
 *   2. displayItems（展示訊息列表）：包含 UI 所需的額外資訊
 *      （推薦食品卡片、追問建議、品質警告），不傳給後端。
 *
 * 初始歡迎訊息：
 *   Hook 初始化時預設一則 WELCOME_DISPLAY_ITEM，
 *   讓使用者在未輸入前就能看到引導提示。
 *
 * 錯誤回復：
 *   API 請求失敗時，從 displayItems 移除剛加入的使用者訊息，
 *   並顯示對應的錯誤提示，保持對話歷史一致性。
 *
 * 自動捲動：
 *   每次新訊息加入後，透過 scrollRef 自動捲動到對話底部。
 *
 * 使用範例：
 *   const { displayItems, loading, sendMessage, scrollRef } = useAssistant();
 *   sendMessage("我想減脂，推薦飽足感高的食物");
 */

import { useState, useCallback, useRef } from "react";
import { sendAssistantMessage } from "../services/nutritionApi.js";

// 初始歡迎訊息（展示用，不送至後端 API）
const WELCOME_DISPLAY_ITEM = {
    role: "assistant",
    content:
        "你好！我是你的 AI 營養助手 🥗\n\n" +
        "告訴我你的健康目標或飲食困擾，我會從台灣 FDA 食品資料庫中為你挑選最適合的食品，並給出個人化建議。\n\n" +
        "例如：",
    foods: null,
    followUps: [
        "健身增肌需要吃什麼？",
        "我在減脂，推薦飽足感高的食物",
        "孕期營養有哪些重點？",
    ],
    qualityWarnings: [],
    intent: null,
};

export function useAssistant({ population = "" } = {}) {
    // 傳送給後端的純文字訊息歷史（role + content 格式）
    const [apiMessages, setApiMessages] = useState([]);
    // 展示層訊息列表（包含 foods、followUps 等 UI 專屬欄位）
    const [displayItems, setDisplayItems] = useState([WELCOME_DISPLAY_ITEM]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    // 用於自動捲動到對話底部的 DOM 參考
    const scrollRef = useRef(null);

    /** 自動捲動到對話最底部（延遲 50ms 確保 DOM 已更新） */
    const scrollToBottom = useCallback(() => {
        setTimeout(() => {
            scrollRef.current?.scrollIntoView({ behavior: "smooth" });
        }, 50);
    }, []);

    /**
     * 傳送使用者訊息並取得助手回覆。
     * 流程：
     *   1. 立即將使用者訊息加入 displayItems（樂觀更新，提升感知速度）
     *   2. 組合新的 apiMessages 歷史
     *   3. 呼叫後端 API
     *   4a. 成功：將助手回覆（含推薦食品等）加入 displayItems，更新 apiMessages
     *   4b. 失敗：移除步驟1加入的使用者訊息，顯示錯誤提示
     *
     * @param {string} userText - 使用者輸入的訊息
     */
    const sendMessage = useCallback(
        async (userText) => {
            const trimmed = userText.trim();
            if (!trimmed || loading) return;

            const userItem = {
                role: "user",
                content: trimmed,
                foods: null,
                followUps: null,
                qualityWarnings: [],
                intent: null,
            };
            setDisplayItems((prev) => [...prev, userItem]);
            scrollToBottom();

            const nextApiMessages = [
                ...apiMessages,
                { role: "user", content: trimmed },
            ];

            setLoading(true);
            setError("");

            try {
                const resp = await sendAssistantMessage({
                    messages: nextApiMessages,
                    population,
                });

                const assistantItem = {
                    role: "assistant",
                    content: resp.reply,
                    foods: resp.recommended_foods ?? [],
                    followUps: resp.follow_up_suggestions ?? [],
                    qualityWarnings: resp.quality_warnings ?? [],
                    intent: resp.intent ?? null,
                };
                setDisplayItems((prev) => [...prev, assistantItem]);

                // 更新 API 訊息歷史，下次傳送時一併附上
                setApiMessages([
                    ...nextApiMessages,
                    { role: "assistant", content: resp.reply },
                ]);
            } catch (err) {
                // 失敗時移除剛加入的使用者訊息，保持對話歷史一致
                setDisplayItems((prev) => prev.slice(0, -1));

                const msg =
                    err?.name === "ApiNetworkError"
                        ? "無法連線到伺服器，請確認後端已啟動。"
                        : "AI 助手暫時無法回應，請稍後再試。";
                setError(msg);
            } finally {
                setLoading(false);
                scrollToBottom();
            }
        },
        [apiMessages, loading, population, scrollToBottom],
    );

    /** 清除所有對話歷史，回復初始歡迎狀態 */
    const clearHistory = useCallback(() => {
        setApiMessages([]);
        setDisplayItems([WELCOME_DISPLAY_ITEM]);
        setError("");
    }, []);

    return {
        displayItems,
        loading,
        error,
        scrollRef,
        sendMessage,
        clearHistory,
    };
}
