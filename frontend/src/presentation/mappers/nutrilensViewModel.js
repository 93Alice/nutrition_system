// src/presentation/mappers/nutrilensViewModel.js

/**
 * @file nutrilensViewModel.js
 * @description 營養概覽 展示層 ViewModel 轉換器。
 *
 * 職責說明：
 *   將後端 GET /recommendation/{fda_code}/nutrilens 回傳的 API Schema
 *   轉換為前端 NutriLensCardGrid 元件所需的 ViewModel 結構。
 *
 *   此層封裝所有「API 語意值 → UI 視覺 token」的映射邏輯，
 *   使 UI 元件只需接收已處理好的顯示資料，不需要知道合約常數的細節。
 *
 * 設計模式：
 *   Presentation Layer Mapper（展示層映射器），單向轉換（API → ViewModel）。
 *   - UI 元件（NutriLensCard）完全依賴 ViewModel，不直接讀取 API 回應。
 *   - 若後端 API 結構改變，只需修改此檔案，不影響 UI 元件。
 *
 * 核心映射邏輯：
 *   1. trafficLightToToken()：將燈號語意值（GREEN/AMBER/RED）
 *      映射為 tokens.js 的 variantTokens 色彩群組
 *   2. trafficLightToLabel()：依燈號值與指標性質（益處/限制）
 *      產生中文標籤文字
 *   3. toNutriLensItemViewModels()：批次轉換所有卡片資料，
 *      並計算前端環形圖所需的 dvPct（已 clamp 至 100）與 isOver（是否超標）
 *   4. toNutriLensViewModel()：頂層轉換入口，轉換整個 API 回應
 *
 * 資料流向：
 *   GET /recommendation/{code}/nutrilens（API 回應）
 *     → toNutriLensViewModel()（此檔案）
 *     → NutriLensViewModel（ViewModel 物件）
 *     → NutriLensTab → NutriLensCardGrid → NutriLensCard（UI 元件）
 *
 * 依賴說明：
 *   - TrafficLight：從 contractLoader.js 動態載入（後端合約常數），
 *     應用啟動時 loadContract() 會從後端 /api/contract 取得實際值。
 *     使用 TrafficLight?.GREEN 的可選鏈（Optional Chaining）語法，
 *     防止 loadContract() 尚未完成時的 null reference 錯誤。
 *   - variantTokens：來自 tokens.js 的設計系統色彩 token，
 *     包含 bg（背景色）、text（文字色）、border（邊框色）、accent（強調色）。
 */

import { TrafficLight } from "../../api/contractLoader.js";
import { variantTokens } from "../../theme/tokens.js";

// ── 燈號 → 色彩 Token 映射 ────────────────────────────────────────────────

/**
 * 將後端燈號語意值（TrafficLight 常數）映射為 tokens.js 的色彩 token。
 *
 * 色彩 token 包含 bg、text、border、accent 四個屬性，
 * 讓 NutriLensCard 元件直接使用 token 物件設定所有相關樣式，
 * 不需要在元件內寫死顏色值，確保視覺一致性。
 *
 * 映射關係：
 *   GREEN（安全/充足）→ variantTokens.success（綠色系，#1D9E75）
 *   AMBER（適量注意）→ variantTokens.warning（橙色系，#BA7517）
 *   RED  （需限制/不足）→ variantTokens.danger（紅色系，#E24B4A）
 *   未知值            → variantTokens.neutral（灰色系）
 *
 * 注意：使用 TrafficLight?.GREEN 的可選鏈語法，
 *       防止 contractLoader 尚未初始化時（null）發生錯誤。
 *
 * @param {string} light - TrafficLight 常數值，例如 "GREEN"、"AMBER"、"RED"
 * @returns {object} variantTokens 色彩群組物件（含 bg、text、border、accent 屬性）
 */
export function trafficLightToToken(light) {
    switch (light) {
        case TrafficLight?.GREEN:
            return variantTokens.success; // 綠色：安全（限制指標）/ 充足（益處指標）
        case TrafficLight?.AMBER:
            return variantTokens.warning; // 橙色：適量 / 部分來源
        case TrafficLight?.RED:
            return variantTokens.danger; // 紅色：需限制 / 含量不足
        default:
            return variantTokens.neutral; // 灰色：未知狀態（不應出現）
    }
}

// ── 燈號 → 中文標籤映射 ──────────────────────────────────────────────────

/**
 * 依燈號值與指標性質（益處/限制）產生卡片右上角的中文標籤文字。
 *
 * 標籤文字因指標性質不同而有差異：
 *   限制指標（is_limit=true，如鈉/糖/飽和脂肪）：
 *     GREEN → "安全"（含量低，安全攝取）
 *     AMBER → "適量"（需注意份量）
 *     RED   → "需限制"（含量偏高，建議減少）
 *
 *   益處指標（is_limit=false，如蛋白質/纖維/鈣）：
 *     GREEN → "良好來源"（含量充足，≥15% DV）
 *     AMBER → "部分來源"（含量中等，5–15% DV）
 *     RED   → "不足"（含量偏低，<5% DV）
 *
 * 此設計讓同一個 GREEN 燈號在不同指標類型下有不同的語意文字，
 * 避免混淆使用者（鈉的 GREEN ≠ 蛋白質的 GREEN，語意完全相反）。
 *
 * @param {string} light    - TrafficLight 常數值："GREEN" / "AMBER" / "RED"
 * @param {boolean} isLimit - true = 限制指標（越低越好）；false = 益處指標（越高越好）
 * @returns {string} 中文標籤文字，直接顯示於 NutriLensCard 右上角
 */
export function trafficLightToLabel(light, isLimit) {
    if (isLimit) {
        // 限制指標的標籤（鈉/糖/飽和脂肪/熱量）
        switch (light) {
            case TrafficLight?.GREEN:
                return "安全"; // 含量低，無需擔心
            case TrafficLight?.AMBER:
                return "適量"; // 需注意份量控制
            case TrafficLight?.RED:
                return "需限制"; // 含量偏高，建議減少攝取
            default:
                return "";
        }
    }
    // 益處指標的標籤（蛋白質/纖維/鈣）
    switch (light) {
        case TrafficLight?.GREEN:
            return "良好來源"; // ≥15% DV，充足的營養來源
        case TrafficLight?.AMBER:
            return "部分來源"; // 5–15% DV，有一定含量但不算豐富
        case TrafficLight?.RED:
            return "不足"; // <5% DV，此食品該營養素含量偏低
        default:
            return "";
    }
}

// ── 單一卡片 ViewModel 轉換 ─────────────────────────────────────────────

/**
 * 將後端 NutriLensItemSchema 陣列批次轉換為前端 NutriLensCard 所需的 ViewModel 陣列。
 *
 * 轉換重點：
 *   1. light → token：燈號語意值轉換為色彩 token（trafficLightToToken）
 *   2. light + is_limit → label：依指標性質產生中文標籤（trafficLightToLabel）
 *   3. dv_pct → dvPct（clamp 至 100）+ rawDvPct（原始值）+ isOver（超標旗標）
 *      - dvPct：前端環形圖的弧長計算使用此值（clamp 後不會超過一整圈）
 *      - rawDvPct：顯示在卡片底部的實際百分比文字（可能超過 100%）
 *      - isOver：true 時觸發紅色閃爍動畫，提示使用者超出每日限制
 *   4. contextLabel：依 is_limit 決定底部文字前綴
 *      - 限制指標 → "已用"（已使用每日上限的 X%）
 *      - 益處指標 → "達標"（已達每日建議量的 X%）
 *
 * 後端欄位命名（snake_case）→ 前端 ViewModel 欄位命名（camelCase）對應：
 *   item.key          → key
 *   item.name_zh      → nameZh
 *   item.light        → light（原值保留）、token（轉換後）、label（轉換後）
 *   item.is_limit     → isLimit
 *   item.display_value → displayValue
 *   item.dv_pct       → dvPct（clamp 至 100）、rawDvPct（原始值）、isOver
 *   item.ref_value    → refValue
 *   item.unit         → unit
 *   item.tooltip_zh   → tooltipZh
 *
 * @param {Array} items - 後端 NutriLensItemSchema 陣列（來自 API 回應的 items 欄位）
 * @returns {Array} NutriLensItemViewModel 陣列，供 NutriLensCardGrid 使用
 */
export function toNutriLensItemViewModels(items) {
    return (items ?? []).map((item) => {
        // 燈號 → 色彩 token（決定卡片顏色主題）
        const token = trafficLightToToken(item.light);

        // 燈號 + 指標性質 → 中文標籤（右上角 pill 文字）
        const label = trafficLightToLabel(item.light, item.is_limit);

        // dv_pct 處理：
        //   clampedPct：clamp 至最大 100，用於 SVG 環形圖弧長計算
        //               防止超標時弧線超過一整圈（視覺上不合理）
        //   isOver：    原始值超過 100% 即代表超標，觸發閃爍動畫
        const clampedPct = Math.min(item.dv_pct, 100);
        const isOver = item.dv_pct > 100;

        return {
            key: item.key, // 系統鍵名，例如 "protein"
            nameZh: item.name_zh, // 中文名稱，例如「蛋白質」
            light: item.light, // 原始燈號值（GREEN/AMBER/RED），供除錯用
            token, // 色彩 token 物件，決定卡片視覺主題
            label, // 中文標籤，右上角 pill 顯示
            isLimit: item.is_limit, // true = 限制指標；false = 益處指標

            displayValue: item.display_value, // 已格式化數值，例如 "31.0g"
            dvPct: clampedPct, // 環形圖弧長用（已 clamp 至 100）
            rawDvPct: item.dv_pct, // 底部百分比文字用（可超過 100%）
            isOver, // true 時觸發紅色閃爍動畫

            refValue: item.ref_value, // 參考基準值（DV 或 MRV），例如 50（蛋白質 DV）
            unit: item.unit, // 單位，例如 "g"
            tooltipZh: item.tooltip_zh, // hover 說明文字

            // 底部文字前綴：限制指標顯示「已用 X%」；益處指標顯示「達標 X%」
            contextLabel: item.is_limit ? "已用" : "達標",
        };
    });
}

// ── 頂層 ViewModel 轉換入口 ──────────────────────────────────────────────

/**
 * 將後端 NutriLensSchema（完整 API 回應）轉換為 NutriLensTab 所需的頂層 ViewModel。
 *
 * 此函式是 NutriLensTab 呼叫的唯一入口，
 * 負責將 API 回應的所有欄位映射為前端元件所需的 camelCase 屬性，
 * 並呼叫 toNutriLensItemViewModels() 批次處理卡片清單。
 *
 * 欄位命名轉換（snake_case → camelCase）：
 *   schema.integration_code → vm.integrationCode
 *   schema.sample_name_zh  → vm.nameZh
 *   schema.category_name   → vm.categoryName
 *   schema.calories        → vm.calories（數值，用於份量換算）
 *   schema.serving_note    → vm.servingNote（可為 null）
 *   schema.items           → vm.items（批次轉換後的 ViewModel 陣列）
 *
 * 使用範例（NutriLensTab.jsx）：
 *   const vm = toNutriLensViewModel(schema);
 *   // vm.items → 傳給 NutriLensCardGrid
 *   // vm.servingNote → 傳給 ServingNote 元件
 *
 * @param {object} schema - 後端 GET /recommendation/{code}/nutrilens 的完整 JSON 回應
 * @returns {object} NutriLensViewModel，供 NutriLensTab 使用
 */
export function toNutriLensViewModel(schema) {
    return {
        integrationCode: schema.integration_code, // FDA 整合編號
        nameZh: schema.sample_name_zh, // 食品中文名稱
        categoryName: schema.category_name ?? null, // 食品分類（可為 null）
        calories: schema.calories ?? 0, // 每 100g 熱量（kcal）
        servingNote: schema.serving_note ?? null, // 份量換算提示（可為 null）

        // 批次轉換所有交通燈號卡片資料
        // toNutriLensItemViewModels 負責燈號→token、命名轉換、超標計算等所有映射邏輯
        items: toNutriLensItemViewModels(schema.items),
    };
}
