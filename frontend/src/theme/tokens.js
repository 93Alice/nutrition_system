/**
 * @file tokens.js
 * @description 全域設計令牌（Design Tokens）。
 *
 * 集中管理色彩、間距、字體大小、圓角、邊框、陰影等視覺常數，
 * 確保整個應用程式的視覺語言一致。
 * 修改此檔案即可全域調整設計風格，無需逐一修改元件。
 *
 * 架構說明：
 *   raw        → 原始色彩調色盤（不直接使用）
 *   variantTokens → 語意化色彩群組（success/info/warning/danger/neutral）
 *   colors     → 依功能分類的色彩（文字、背景、邊框、品牌色）
 *   spacing    → 間距刻度（xs～xxxl）
 *   typography → 字體大小、字重、行高
 *   radii      → 圓角大小
 *   borders    → 邊框樣式
 *   shadows    → 陰影樣式
 */

// 原始色彩調色盤：定義所有可用的原始顏色，供上層語意色彩引用
const raw = {
    green50: "#f0fdf4",
    green100: "#dcfce7",
    green500: "#1D9E75",
    green800: "#166534",

    blue50: "#eff6ff",
    blue500: "#378ADD",
    blue800: "#1d4ed8",

    amber50: "#fffbeb",
    amber500: "#BA7517",
    amber800: "#78350f",

    red50: "#fef2f2",
    red100: "#fca5a5",
    red500: "#E24B4A",
    red900: "#7f1d1d",

    gray50: "#f9fafb",
    gray100: "#f3f4f6",
    gray200: "#e5e7eb",
    gray400: "#9ca3af",
    gray500: "#6b7280",
    gray700: "#374151",
    gray900: "#111827",

    white: "#ffffff",
};

/**
 * 語意化色彩群組。
 * 每組包含 bg（背景）、text（文字）、border（邊框）、accent（強調）、darkText（深色文字）。
 * 對應後端 API 回傳的 UIVariant 語意值：success / info / warning / danger / neutral。
 */

export const variantTokens = {
    success: {
        bg: raw.green50,
        text: raw.green500,
        border: `${raw.green500}55`,
        accent: raw.green500,
        darkText: raw.green800,
    },
    info: {
        bg: raw.blue50,
        text: raw.blue500,
        border: `${raw.blue500}55`,
        accent: raw.blue500,
        darkText: raw.blue800,
    },
    warning: {
        bg: raw.amber50,
        text: raw.amber500,
        border: `${raw.amber500}55`,
        accent: raw.amber500,
        darkText: raw.amber800,
    },
    danger: {
        bg: raw.red50,
        text: raw.red500,
        border: raw.red100,
        accent: raw.red500,
        darkText: raw.red900,
    },
    neutral: {
        bg: raw.gray50,
        text: raw.gray700,
        border: raw.gray200,
        accent: raw.gray500,
        darkText: raw.gray900,
    },
};

/** 間距刻度（px）：xs=4, sm=8, md=12, lg=16, xl=20, xxl=24, xxxl=32 */
export const spacing = {
    xs: 4,
    sm: 8,
    md: 12,
    lg: 16,
    xl: 20,
    xxl: 24,
    xxxl: 32,
};

/** 字體大小（px）、字重、行高刻度 */
export const typography = {
    size: {
        xs: 11,
        sm: 12,
        base: 13,
        md: 14,
        lg: 16,
        xl: 20,
        xxl: 22,
        display: 28,
    },
    weight: {
        normal: 400,
        medium: 500,
        semibold: 600,
    },
    lineHeight: {
        tight: 1.4,
        base: 1.6,
        loose: 1.8,
    },
};

/** 圓角大小（px）：sm=6, md=8, lg=12, pill=20（膠囊形）, full=9999（圓形） */
export const radii = {
    sm: 6,
    md: 8,
    lg: 12,
    pill: 20,
    full: 9999,
};

/** 常用邊框樣式 */
export const borders = {
    thin: `0.5px solid ${raw.gray200}`,
    base: `1px solid ${raw.gray200}`,
    focus: `1px solid ${raw.blue500}`,
};

/**
 * 依功能分類的色彩令牌。
 * 元件優先使用此處的語意色彩，而非直接引用 raw 調色盤，
 * 以確保未來主題切換時只需修改此處。
 */
export const colors = {
    raw,
    text: {
        primary: raw.gray900,
        secondary: raw.gray500,
        muted: raw.gray400,
        inverted: raw.white,
    },
    bg: {
        page: raw.white,
        surface: raw.gray50,
        overlay: raw.gray100,
    },
    border: {
        base: raw.gray200,
        subtle: raw.gray100,
    },
    brand: raw.blue500,
};

/** 陰影樣式：sm（細微）/ md（中等）/ lg（強調） */
export const shadows = {
    sm: "0 1px 3px rgba(0,0,0,0.06)",
    md: "0 4px 12px rgba(0,0,0,0.10)",
    lg: "0 8px 24px rgba(0,0,0,0.12)",
};
