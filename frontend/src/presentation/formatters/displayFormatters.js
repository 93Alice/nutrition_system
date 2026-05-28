/**
 * @file displayFormatters.js
 * @description 展示層格式化工具函式。
 *
 * 集中管理數值顯示邏輯，確保各元件呈現一致的格式。
 */

/**
 * 格式化關鍵營養素的顯示字串。
 * 當 valueDisplay 為空時回傳 "--"（佔位符），避免空白顯示。
 *
 * @param {string|null} valueDisplay - 後端回傳的已格式化數值字串
 * @param {string|null} unit         - 單位（如 "kcal"、"g"）
 * @returns {string} 完整顯示字串，如 "350 kcal"
 */
export function formatHighlight(valueDisplay, unit) {
    if (valueDisplay == null) return "--";
    if (!unit) return valueDisplay;
    return `${valueDisplay} ${unit}`;
}

/**
 * 計算圓弧圖的 strokeDashoffset 值。
 * 用於 SVG 圓弧進度圖（ScoreRing 元件），
 * 將 0-100 的分數轉換為 SVG stroke-dashoffset 數值。
 * offset = circumference × (1 - score/100)
 * 分數越高，offset 越小，已填充的弧長越長。
 *
 * @param {number} score         - 0-100 的分數
 * @param {number} circumference - 圓周長（SVG 圓弧總長度）
 * @returns {number} SVG stroke-dashoffset 值
 */
export function scoreToArcOffset(score, circumference) {
    return circumference * (1 - Math.max(0, Math.min(100, score)) / 100);
}

/**
 * 計算條形圖的寬度百分比。
 * 用於評分貢獻分析的水平條形圖（WaterfallBar 元件），
 * 以最大分數為基準，換算各項貢獻的相對寬度。
 *
 * @param {number} score    - 該項目的貢獻分數
 * @param {number} maxScore - 所有項目中的最大分數
 * @returns {number} 0-100 的寬度百分比
 */
export function scoreToBarPct(score, maxScore) {
    if (maxScore <= 0) return 0;
    return (score / maxScore) * 100;
}
