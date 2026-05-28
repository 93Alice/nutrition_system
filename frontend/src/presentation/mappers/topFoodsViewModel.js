/**
 * @file topFoodsViewModel.js
 * @description Top N 排行榜回應的 ViewModel 轉換層。
 *
 * 轉換後端 TopFoodsSchema 為前端展示用的 ViewModel，
 * 主要負責：
 *   1. 評分等級 → 色彩 token 與中文標籤的對應
 *   2. 數值格式化（保留適當小數位）
 *   3. 排行審計資料（audit）的說明文字組合
 *
 * Audit 說明：
 *   後端在計算排行前會進行資料品質處理（去重、排除類別、過濾乾燥食品），
 *   audit 物件記錄了各階段的篩選結果，供前端 AuditBar 元件顯示，
 *   讓使用者理解排行榜的資料品質保障機制。
 */

import { ScoreGrade } from "../../api/contractLoader.js";
import { variantTokens } from "../../theme/tokens.js";

/** ScoreGrade 列舉值 → 色彩 token 對應表 */
function _gradeToToken(grade) {
    const map = {
        [ScoreGrade?.EXCELLENT]: variantTokens.success,
        [ScoreGrade?.GOOD]: variantTokens.info,
        [ScoreGrade?.FAIR]: variantTokens.warning,
        [ScoreGrade?.POOR]: variantTokens.danger,
        [ScoreGrade?.UNSAFE]: variantTokens.danger,
    };
    return map[grade] ?? variantTokens.neutral;
}

/** ScoreGrade 列舉值 → 中文等級標籤對應表 */
function _gradeToLabel(grade) {
    const map = {
        [ScoreGrade?.EXCELLENT]: "優質",
        [ScoreGrade?.GOOD]: "均衡",
        [ScoreGrade?.FAIR]: "普通",
        [ScoreGrade?.POOR]: "偏低",
        [ScoreGrade?.UNSAFE]: "危險",
    };
    return map[grade] ?? grade;
}

/**
 * 格式化數值顯示字串。
 * null 值顯示 "--"，其他保留指定小數位並附加單位。
 */
function _fmt(value, unit, decimals = 1) {
    if (value == null) return "--";
    return `${Number(value).toFixed(decimals)} ${unit}`;
}

/**
 * 轉換後端 audit 資料為展示用的 ViewModel。
 * 組合多段說明文字，讓使用者理解排行榜的資料處理流程：
 *   1. 是否排除乾燥食品（乾/生不可直接比較）
 *   2. 是否排除重複取樣（同食品多年度/多月份取樣）
 *   3. 是否排除天然霸榜類別（某些類別因物理特性在特定指標天然排名極高）
 *
 * @param {object} audit       - 後端 RankingAuditSchema
 * @param {string} metricLabel - 排行指標的中文名稱
 */
function _toAuditVM(audit, metricLabel) {
    const caveats = [];

    if (audit.dry_filter_applied) {
        caveats.push(
            `排行以「每 100g 生重或熟重」為基準，已排除 ${audit.excluded_dry_count} 筆乾燥/脫水食品` +
                `（乾燥食品每 100g 數值因水分移除而濃縮，與生鮮食品不具可比性）。`,
        );
    } else {
        caveats.push(
            "⚠ 目前包含乾燥食品。乾燥食品每 100g 數值遠高於含水食品，排名僅反映物理密度，" +
                "非食物本身的營養優劣，請搭配類別篩選解讀。",
        );
    }

    if (audit.excluded_duplicate_count > 0) {
        caveats.push(
            `台灣 FDA 資料庫對部分食品採取多次取樣：` +
                `(1) 多年度版本（如「高筋麵粉(2021年取樣)」）已自動保留最新版本；` +
                `(2) 多月份版本（如「小白菜(土植)(1月取樣)」等季節採樣）已自動保留初始主條目，` +
                `其餘月份版本排除，避免同一食材佔據多個名次。` +
                `本次共排除 ${audit.excluded_duplicate_count} 筆重複樣本。`,
        );
    }

    if (audit.excluded_category_names.length > 0) {
        caveats.push(
            `以下類別因在「${metricLabel}」指標中天然霸榜（物理性質決定，非選食優劣），` +
                `已自動排除：${audit.excluded_category_names.join("、")}。`,
        );
    }

    const summaryText =
        `共評估 ${audit.after_scoring.toLocaleString()} 筆食品` +
        `（原始 ${audit.total_in_db.toLocaleString()} 筆，經去重與過濾後）`;

    return {
        totalInDb: audit.total_in_db,
        afterScoring: audit.after_scoring,
        excludedDuplicateCount: audit.excluded_duplicate_count,
        excludedCategoryNames: audit.excluded_category_names,
        excludedDryCount: audit.excluded_dry_count,
        dryFilterApplied: audit.dry_filter_applied,
        summaryText,
        caveats,
    };
}

/**
 * 統一入口：將後端 TopFoodsSchema 轉換為排行榜 ViewModel。
 *
 * @param {object} schema - 後端 TopFoodsSchema
 * @returns {object} 包含 items、audit、metricLabel 的展示用 ViewModel
 */
export function toTopFoodsViewModel(schema) {
    const metricLabel = schema.metric_label ?? schema.metric;
    return {
        metric: schema.metric,
        metricLabel,
        categoryFilter: schema.category_filter ?? null,
        population: schema.population,
        audit: _toAuditVM(schema.audit, metricLabel),
        items: (schema.items ?? []).map(_toItemVM),
    };
}

/** 將單筆排行食品資料轉換為 ViewModel（附加色彩 token 與格式化數值） */
function _toItemVM(item) {
    return {
        rank: item.rank,
        integrationCode: item.integration_code,
        nameZh: item.sample_name_zh,
        categoryName: item.category_name ?? null,
        score: item.score,
        scoreDisplay: String(item.score.toFixed(1)),
        grade: item.grade,
        scoreToken: _gradeToToken(item.grade),
        gradeBadgeLabel: _gradeToLabel(item.grade),
        calories: item.calories,
        protein: item.protein,
        fiber: item.fiber,
        sodium: item.sodium,
        caloriesDisplay: _fmt(item.calories, "kcal", 0),
        proteinDisplay: _fmt(item.protein, "g"),
        fiberDisplay: _fmt(item.fiber, "g"),
        sodiumDisplay: _fmt(item.sodium, "mg", 0),
    };
}
