/**
 * @file recommendationViewModel.js
 * @description 食品推薦分析回應的 ViewModel 轉換層。
 *
 * 架構說明（Presentation Layer）：
 *   此層負責將後端 API 回應（API Schema）轉換為 UI 元件所需的 ViewModel，
 *   封裝所有 UI 呈現邏輯（顏色 token、文字格式、計算衍生值），
 *   使 UI 元件保持純展示責任，不直接處理原始 API 資料。
 *
 * 資料流：
 *   API Response → mappers → ViewModel → UI Components
 *
 * 主要轉換函式：
 *   toHeaderViewModel       — 食品標題區（名稱、評分、徽章、警示）
 *   toOverviewViewModel     — 總覽頁（關鍵營養素、主要優缺點）
 *   toContributionViewModel — 評分分析頁（加扣分條形圖）
 *   toExplanationViewModel  — 詳細分析頁（說明段落、技術備註）
 *   toNutrientViewModel     — 營養素頁（原始數值表格）
 *   groupContributions      — 將貢獻分解分組為正向/負向兩組
 */

import {
    ScoreGrade,
    WarningLevel,
    ContributionDirection,
    ProcessingLevel,
    GlycemicLoadCategory,
    ProteinQualityTier,
} from "../../api/contractLoader.js";
import { variantTokens } from "../../theme/tokens.js";

// ─── 內部輔助函式 ──────────────────────────────────────────────────

/**
 * 將後端 ScoreGrade 列舉值轉換為對應的色彩 token。
 * EXCELLENT → success（綠）, GOOD → info（藍）,
 * FAIR → warning（黃）, POOR/UNSAFE → danger（紅）
 */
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

/**
 * 將警示等級轉換為對應的色彩 token 與圖示。
 * CRITICAL → danger + 禁止圖示, HIGH/MEDIUM → warning + 警告圖示
 */
function _warningLevelToMeta(level) {
    const map = {
        [WarningLevel?.CRITICAL]: { token: variantTokens.danger, icon: "🚫" },
        [WarningLevel?.HIGH]: { token: variantTokens.danger, icon: "⚠️" },
        [WarningLevel?.MEDIUM]: { token: variantTokens.warning, icon: "⚠️" },
    };
    return map[level] ?? { token: variantTokens.warning, icon: "⚠️" };
}

/** NOVA 加工程度列舉值對應的中文標籤 */
function _processingLevelToLabel() {
    return {
        [ProcessingLevel?.UNPROCESSED]: "未加工",
        [ProcessingLevel?.CULINARY_INGREDIENT]: "廚房食材",
        [ProcessingLevel?.PROCESSED]: "加工食品",
        [ProcessingLevel?.ULTRA_PROCESSED]: "超加工",
    };
}

/** 升糖負荷分類對應的色彩 token */
function _glCategoryToToken() {
    return {
        [GlycemicLoadCategory?.LOW]: variantTokens.success,
        [GlycemicLoadCategory?.MEDIUM]: variantTokens.warning,
        [GlycemicLoadCategory?.HIGH]: variantTokens.danger,
    };
}

/** 蛋白質品質分層對應的色彩 token */
function _proteinQualityTierToToken() {
    return {
        [ProteinQualityTier?.HIGH]: variantTokens.success,
        [ProteinQualityTier?.MEDIUM]: variantTokens.info,
        [ProteinQualityTier?.LOW]: variantTokens.warning,
    };
}

/** 關鍵營養素 key → 中文顯示標籤 */
const HIGHLIGHT_LABEL = {
    calories: "熱量",
    protein: "蛋白質",
    fiber: "膳食纖維",
    sodium: "鈉",
};

// ─── 格式化工具（重新匯出，與 displayFormatters 保持一致） ──────────

/**
 * 格式化數值 + 單位的顯示字串。
 * 整數不顯示小數點，浮點數保留一位小數。
 */
export function formatHighlight(numericValue, unit) {
    if (numericValue == null) return "--";
    const formatted = Number.isInteger(numericValue)
        ? String(numericValue)
        : numericValue.toFixed(1);
    return unit ? `${formatted} ${unit}` : formatted;
}

/** 計算 SVG 圓弧 strokeDashoffset（同 displayFormatters.js） */
export function scoreToArcOffset(score, circumference) {
    return circumference * (1 - Math.max(0, Math.min(100, score)) / 100);
}

/** 計算條形圖寬度百分比（同 displayFormatters.js） */
export function scoreToBarPct(score, maxScore) {
    if (maxScore <= 0) return 0;
    return Math.min((score / maxScore) * 100, 100);
}

// ─── 主要 ViewModel 轉換函式 ──────────────────────────────────────

/**
 * 轉換標題區 ViewModel（ResultHeader 元件使用）。
 * 包含：食品名稱、分類、評分圓弧、特性徽章、健康警示。
 */
export function toHeaderViewModel(response) {
    const scoreToken = _gradeToToken(response.score.grade);
    return {
        integrationCode: response.integration_code,
        nameZh: response.sample_name_zh,
        categoryName: response.category_name ?? null,
        score: {
            rawValue: response.score.raw_value,
            display: String(Math.round(response.score.raw_value)),
            grade: response.score.grade,
            token: scoreToken,
        },
        badges: response.badges.map(_toBadgeViewModel),
        warnings: response.warnings.map(_toWarningViewModel),
    };
}

/**
 * 轉換總覽頁 ViewModel（ResultOverviewTab 元件使用）。
 * 包含：關鍵營養素摘要、主要優點（前4）、需注意事項（前4）。
 */
export function toOverviewViewModel(response) {
    const { positives, negatives } = groupContributions(response.contributions);
    return {
        highlights: response.highlights.map(_toHighlightViewModel),
        topPositives: positives.slice(0, 4).map(_toContributionViewModel),
        topNegatives: negatives.slice(0, 4).map(_toContributionViewModel),
    };
}

/**
 * 轉換評分分析頁 ViewModel（ResultContributionTab 元件使用）。
 * 包含：正向/負向貢獻條形圖資料、最大分數（計算條形寬度比例用）。
 */
export function toContributionViewModel(response) {
    const { positives, negatives } = groupContributions(response.contributions);
    const allContributions = [...positives, ...negatives];
    const maxScore = allContributions.reduce((m, c) => Math.max(m, c.score), 1);

    return {
        positives: positives.map(_toContributionViewModel),
        negatives: negatives.map(_toContributionViewModel),
        maxScore,
        scoreDisplay: String(Math.round(response.score.raw_value)),
        posTotal: positives.reduce((s, c) => s + c.score, 0).toFixed(1),
        negTotal: negatives.reduce((s, c) => s + c.score, 0).toFixed(1),
    };
}

/**
 * 轉換詳細分析頁 ViewModel（ResultExplanationTab 元件使用）。
 * 包含：說明段落陣列、技術備註陣列（預設折疊顯示）。
 */
export function toExplanationViewModel(response) {
    return {
        explanations: response.explanations ?? [],
        analysisNotes: response.analysis_notes ?? [],
    };
}

/**
 * 轉換營養素頁 ViewModel（ResultNutrientTab 元件使用）。
 * 包含：所有原始營養素數值的表格資料。
 */
export function toNutrientViewModel(response) {
    return {
        coreNutrients: (response.core_nutrients ?? []).map((n) => ({
            name: n.name,
            value: n.value,
            unit: n.unit ?? null,
        })),
    };
}

/**
 * 將評分貢獻分解陣列分組為正向（加分）和負向（扣分）兩組。
 * 正向組依分數降序排列（貢獻最大在前），負向組依分數升序排列（扣分最重在前）。
 *
 * @param {Array} contributions - 後端回傳的貢獻分解陣列
 * @returns {{ positives: Array, negatives: Array }}
 */
export function groupContributions(contributions) {
    const positives = (contributions ?? [])
        .filter((c) => c.direction === ContributionDirection?.POSITIVE)
        .sort((a, b) => b.score - a.score);
    const negatives = (contributions ?? [])
        .filter((c) => c.direction === ContributionDirection?.NEGATIVE)
        .sort((a, b) => a.score - b.score);
    return { positives, negatives };
}

// ─── 內部 ViewModel 轉換子函式 ──────────────────────────────────

/** 將後端 badge 資料轉換為展示用的徽章 ViewModel */
function _toBadgeViewModel(badge) {
    let token = variantTokens.neutral;

    if (badge.type === "nova") {
        const novaTokenMap = {
            [ProcessingLevel?.UNPROCESSED]: variantTokens.success,
            [ProcessingLevel?.CULINARY_INGREDIENT]: variantTokens.info,
            [ProcessingLevel?.PROCESSED]: variantTokens.warning,
            [ProcessingLevel?.ULTRA_PROCESSED]: variantTokens.danger,
        };
        token = novaTokenMap[badge.semantic_value] ?? variantTokens.neutral;
    } else if (badge.type === "glycemic_load") {
        token =
            _glCategoryToToken()[badge.semantic_value] ?? variantTokens.neutral;
    } else if (badge.type === "protein_quality") {
        token =
            _proteinQualityTierToToken()[badge.semantic_value] ??
            variantTokens.neutral;
    }

    return {
        type: badge.type,
        label: _buildBadgeLabel(badge),
        tooltip: badge.description,
        token,
    };
}

/**
 * 依徽章類型組合顯示標籤文字。
 * - NOVA 徽章：顯示等級號碼 + 中文加工程度，如 "NOVA 1 · 未加工"
 * - GL 徽章：顯示 GL 數值 + 升糖描述，如 "GL 5.2 · 低升糖"
 * - 蛋白質品質徽章：顯示評分，如 "蛋白質品質 PQ 92/100"
 */
function _buildBadgeLabel(badge) {
    if (badge.type === "nova") {
        const suffix = _processingLevelToLabel()[badge.semantic_value] ?? "";
        return suffix
            ? `${badge.display_code} · ${suffix}`
            : badge.display_code;
    }
    if (badge.type === "glycemic_load") {
        const glLabels = {
            [GlycemicLoadCategory?.LOW]: "低升糖",
            [GlycemicLoadCategory?.MEDIUM]: "中升糖",
            [GlycemicLoadCategory?.HIGH]: "高升糖",
        };
        return `${badge.display_code} · ${glLabels[badge.semantic_value] ?? ""}`;
    }
    if (badge.type === "protein_quality") {
        return `蛋白質品質 ${badge.display_code}`;
    }
    return badge.display_code;
}

/** 將後端警示資料轉換為展示用的警示 ViewModel */
function _toWarningViewModel(warning) {
    const { token, icon } = _warningLevelToMeta(warning.level);
    return {
        level: warning.level,
        warningCode: warning.warning_code,
        message: warning.message,
        icon,
        token,
    };
}

/** 將後端關鍵營養素摘要轉換為展示用的 ViewModel */
function _toHighlightViewModel(highlight) {
    return {
        key: highlight.key,
        label: HIGHLIGHT_LABEL[highlight.key] ?? highlight.key,
        display: formatHighlight(highlight.numeric_value, highlight.unit),
        numericValue: highlight.numeric_value ?? null,
        numeric_value: highlight.numeric_value ?? null,
        unit: highlight.unit ?? null,
    };
}

/** 將後端貢獻分解項目轉換為展示用的 ViewModel（含色彩 token 與格式化數值） */
function _toContributionViewModel(contribution) {
    const isPositive =
        contribution.direction === ContributionDirection?.POSITIVE;
    const token = isPositive ? variantTokens.success : variantTokens.danger;
    const sign = isPositive ? "+" : "-";

    return {
        nutrientKey: contribution.nutrient_key,
        nameZh: contribution.name_zh,
        score: contribution.score,
        direction: contribution.direction,
        valueDisplay: `${sign}${contribution.score.toFixed(1)}`,
        description: contribution.description ?? "",
        token,
    };
}
