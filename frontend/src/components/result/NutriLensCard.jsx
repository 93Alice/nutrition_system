/**
 * 營養概覽 交通燈號卡片元件群組。
 *
 * 此檔案包含三個元件：
 *   1. NutriLensCard  — 單張交通燈號卡片（含環形圖、燈號 pill、數值、tooltip）
 *   2. CardGrid       — 卡片的響應式網格容器（auto-fill，最小寬度 160px）
 *   3. NutriLensCardGrid — 頂層元件，將卡片分為「益處指標」與「限制指標」兩區塊
 *
 * 設計決策：
 *   - 所有色彩與樣式均透過 ViewModel 的 token 欄位注入，
 *     元件本身不包含任何燈號判斷邏輯（判斷邏輯在 nutrilensViewModel.js）。
 *   - 環形圖使用 SVG stroke-dasharray + stroke-dashoffset 技術，
 *     百分比由 dvPct（已 clamp 至 100）計算，
 *     超標時以紅色閃爍動畫（nutriLensOverPulse）提示。
 *
 * Props（NutriLensCardGrid）：
 *   items {NutriLensItemViewModel[]} - toNutriLensItemViewModels() 的輸出結果
 *
 * NutriLensItemViewModel 結構（由 nutrilensViewModel.js 定義）：
 *   key, nameZh, token, label, isLimit,
 *   displayValue, dvPct, rawDvPct, isOver,
 *   refValue, unit, tooltipZh, contextLabel
 */

import { useState } from "react";
import { colors, typography, spacing, radii, borders } from "../../theme/tokens.js";

// ── 環形圖常數 ────────────────────────────────────────────────────────────────
// SVG 環形圖的幾何參數，固定於此統一調整尺寸。
const RING_SIZE   = 52;                                   // 環形圖外框尺寸（px）
const RING_STROKE = 6;                                    // 環形線條寬度（px）
const RING_R      = (RING_SIZE - RING_STROKE * 2) / 2;   // 環形半徑（px）
const RING_C      = 2 * Math.PI * RING_R;                 // 環形周長（px），用於計算 stroke-dashoffset


// ── 單張交通燈號卡片 ──────────────────────────────────────────────────────────

/**
 * NutriLensCard — 單張交通燈號卡片。
 *
 * 視覺結構（由上到下）：
 *   ┌─────────────────────────────┐
 *   │ 名稱          [燈號 pill]   │  ← 頂部：nameZh + label（GREEN/AMBER/RED 對應中文標籤）
 *   │ [環形圖] 數值（displayValue）│  ← 中部：SVG 環形進度圖 + 原始數值
 *   │ 已用/達標 X%  參考值 Xmg    │  ← 底部：contextLabel + pctText + refValue + unit
 *   └─────────────────────────────┘
 *   （hover 時顯示 tooltip，說明燈號判斷標準）
 *
 * 環形圖計算：
 *   stroke-dashoffset = RING_C × (1 - dvPct / 100)
 *   dvPct 已 clamp 至 100（由 ViewModel 保證），環形不會超出一圈。
 *   超標（isOver=true）時，環形以紅色閃爍動畫提示使用者注意。
 *
 * @param {{ item: object }} props - NutriLensItemViewModel
 */
function NutriLensCard({ item }) {
    const [hovered, setHovered] = useState(false);
    const {
        nameZh, token, label, isLimit,
        displayValue, dvPct, rawDvPct, isOver,
        refValue, unit, tooltipZh, contextLabel,
    } = item;

    // 環形圖偏移量：偏移越大，已填充的弧長越短
    const offset = RING_C * (1 - dvPct / 100);

    // 百分比顯示文字：小於 1% 顯示一位小數，否則取整
    const pctText = rawDvPct >= 1
        ? `${Math.round(rawDvPct)}%`
        : `${rawDvPct.toFixed(1)}%`;

    return (
        <div
            onMouseEnter={() => setHovered(true)}
            onMouseLeave={() => setHovered(false)}
            style={{
                position:      "relative",
                // hover 時切換為 token 的背景色，提供視覺回饋
                background:    hovered ? token.bg : colors.bg.page,
                border:        `1px solid ${hovered ? token.border : colors.border.base}`,
                borderRadius:  radii.lg,
                padding:       `${spacing.md}px ${spacing.md}px ${spacing.sm + 2}px`,
                display:       "flex",
                flexDirection: "column",
                gap:           spacing.sm,
                // tooltipZh 存在時以 help 游標提示使用者可懸停查看說明
                cursor:        tooltipZh ? "help" : "default",
                transition:    "background 0.15s ease, border-color 0.15s ease",
            }}
        >
            {/* 頂部：營養素名稱 + 燈號 pill */}
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <span style={{
                    fontSize:   typography.size.sm,
                    color:      colors.text.secondary,
                    fontWeight: typography.weight.medium,
                }}>
                    {nameZh}
                </span>
                {/* 燈號 pill：以 token 的 bg / text / border 呈現綠 / 黃 / 紅三色 */}
                <span style={{
                    fontSize:     typography.size.xs,
                    padding:      "2px 8px",
                    borderRadius: radii.pill,
                    background:   token.bg,
                    color:        token.text,
                    border:       `0.5px solid ${token.border}`,
                    fontWeight:   typography.weight.semibold,
                    whiteSpace:   "nowrap",
                }}>
                    {label}
                </span>
            </div>

            {/* 中部：SVG 環形圖 + 原始數值 */}
            <div style={{ display: "flex", alignItems: "center", gap: spacing.md }}>
                {/* 環形圖 SVG（rotate -90deg 使弧線從 12 點鐘方向開始填充） */}
                <div style={{ position: "relative", width: RING_SIZE, height: RING_SIZE, flexShrink: 0 }}>
                    <svg
                        width={RING_SIZE}
                        height={RING_SIZE}
                        viewBox={`0 0 ${RING_SIZE} ${RING_SIZE}`}
                        style={{ position: "absolute", inset: 0, transform: "rotate(-90deg)" }}
                    >
                        {/* 底層灰色軌道（完整圓） */}
                        <circle
                            cx={RING_SIZE / 2} cy={RING_SIZE / 2} r={RING_R}
                            fill="none"
                            stroke={colors.bg.overlay}
                            strokeWidth={RING_STROKE}
                        />
                        {/* 有色弧線（實際進度），超標時以紅色閃爍動畫提示 */}
                        <circle
                            cx={RING_SIZE / 2} cy={RING_SIZE / 2} r={RING_R}
                            fill="none"
                            stroke={token.accent}
                            strokeWidth={RING_STROKE}
                            strokeDasharray={RING_C}
                            strokeDashoffset={offset}
                            strokeLinecap="round"
                            style={{
                                // 進場動畫：cubic-bezier 產生彈性回彈效果
                                transition: "stroke-dashoffset 0.8s cubic-bezier(0.34, 1.56, 0.64, 1)",
                                // 超標時套用 CSS 閃爍動畫（keyframes 定義於 NutriLensCardGrid）
                                animation:  isOver ? "nutriLensOverPulse 1.5s ease-in-out infinite" : undefined,
                            }}
                        />
                    </svg>
                    {/* 環形中心：顯示百分比數值 */}
                    <div style={{
                        position:       "absolute",
                        inset:          0,
                        display:        "flex",
                        alignItems:     "center",
                        justifyContent: "center",
                        fontSize:       typography.size.xs,
                        fontWeight:     typography.weight.semibold,
                        // 超標時中心文字也變紅（與弧線顏色一致）
                        color:          isOver ? "#ef4444" : token.accent,
                    }}>
                        {pctText}
                    </div>
                </div>

                {/* 右側：原始數值（如 "31g"、"320mg"） */}
                <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{
                        fontSize:   18,
                        fontWeight: typography.weight.medium,
                        color:      colors.text.primary,
                        lineHeight: 1.1,
                    }}>
                        {displayValue}
                    </div>
                </div>
            </div>

            {/* 底部：參考值標示（左：語境標籤 + 百分比；右：參考基準值 + 單位） */}
            <div style={{
                display:        "flex",
                justifyContent: "space-between",
                fontSize:       typography.size.xs,
                // 超標時整行文字變紅並加粗，強調需要注意
                color:          isOver ? "#ef4444" : colors.text.muted,
                fontWeight:     isOver ? typography.weight.semibold : typography.weight.normal,
            }}>
                <span>{contextLabel} {pctText}{isOver ? "　超標" : ""}</span>
                <span>{refValue}{unit}</span>
            </div>

            {/* Tooltip：hover 時顯示，說明燈號判斷標準與參考來源 */}
            {hovered && tooltipZh && (
                <div style={{
                    position:     "absolute",
                    top:          "calc(100% + 6px)",
                    left:         0,
                    right:        0,
                    zIndex:       50,
                    background:   colors.bg.page,
                    border:       borders.base,
                    borderRadius: radii.md,
                    padding:      `${spacing.sm}px ${spacing.md}px`,
                    fontSize:     typography.size.xs,
                    color:        colors.text.secondary,
                    lineHeight:   typography.lineHeight.base,
                    boxShadow:    "0 4px 12px rgba(0,0,0,0.10)",
                    whiteSpace:   "normal",
                }}>
                    {tooltipZh}
                </div>
            )}
        </div>
    );
}


// ── 卡片網格容器 ──────────────────────────────────────────────────────────────

/**
 * 區塊標題元件（「益處指標（越高越好）」、「限制指標（越低越好）」）。
 *
 * @param {{ children: ReactNode }} props
 */
function SectionLabel({ children }) {
    return (
        <div style={{
            fontSize:      typography.size.xs,
            fontWeight:    typography.weight.medium,
            color:         colors.text.muted,
            textTransform: "uppercase",
            letterSpacing: "0.06em",
            marginBottom:  spacing.sm,
        }}>
            {children}
        </div>
    );
}

/**
 * 響應式卡片網格。
 * 使用 CSS Grid auto-fill 自動決定每列卡片數量，
 * 每張卡片最小寬度 160px，避免在窄螢幕下過度壓縮。
 *
 * @param {{ items: object[] }} props - NutriLensCard ViewModel 陣列
 */
function CardGrid({ items }) {
    return (
        <div style={{
            display:             "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))",
            gap:                 spacing.sm,
        }}>
            {items.map((item) => (
                <NutriLensCard key={item.key} item={item} />
            ))}
        </div>
    );
}


// ── 圖例 ─────────────────────────────────────────────────────────────────────

/**
 * 燈號顏色圖例，說明三種顏色對應的語意。
 * 固定顯示在卡片網格上方，幫助使用者快速理解色彩含義。
 */
function Legend() {
    const entries = [
        { color: "#1D9E75", label: "益處：良好來源 / 安全" },
        { color: "#BA7517", label: "適量 / 部分來源" },
        { color: "#E24B4A", label: "限制：需注意 / 不足" },
    ];
    return (
        <div style={{
            display:        "flex",
            gap:            spacing.xl,
            marginBottom:   spacing.lg,
            fontSize:       typography.size.xs,
            color:          colors.text.muted,
            flexWrap:       "wrap",
            justifyContent: "center",
        }}>
            {entries.map(({ color, label }) => (
                <div key={label} style={{ display: "flex", alignItems: "center", gap: spacing.xs }}>
                    <span style={{
                        width:      8,
                        height:     8,
                        borderRadius: "50%",
                        background:   color,
                        flexShrink:   0,
                    }} />
                    {label}
                </div>
            ))}
        </div>
    );
}


// ── 頂層元件（對外匯出） ──────────────────────────────────────────────────────

/**
 * NutriLensCardGrid — NutriLensTab 使用的頂層展示元件。
 *
 * 依 isLimit 欄位將 items 分為兩個區塊：
 *   「益處指標（越高越好）」：蛋白質、膳食纖維、鈣等
 *   「限制指標（越低越好）」：鈉、糖、飽和脂肪等
 *
 * 注意：
 *   超標動畫的 keyframes（nutriLensOverPulse）定義於此元件的 <style> 標籤中，
 *   以確保整個 營養概覽 卡片網格共用同一份動畫定義，
 *   避免每張卡片各自注入重複的 keyframes。
 *
 * @param {{ items: object[] }} props - toNutriLensItemViewModels() 的輸出結果
 */
export function NutriLensCardGrid({ items }) {
    if (!items || items.length === 0) return null;

    // 依 isLimit 分組
    const benefitItems = items.filter((i) => !i.isLimit);
    const limitItems   = items.filter((i) => i.isLimit);

    return (
        <div>
            {/* 超標閃爍動畫 keyframes（opacity 0.25 → 1 → 0.25，週期 1.5 秒） */}
            <style>{`
                @keyframes nutriLensOverPulse {
                    0%, 100% { opacity: 1; }
                    50%       { opacity: 0.45; }
                }
            `}</style>

            {/* 圖例（說明三色語意） */}
            <Legend />

            {/* 益處指標區塊（如蛋白質、纖維、鈣） */}
            {benefitItems.length > 0 && (
                <div style={{ marginBottom: spacing.lg }}>
                    <SectionLabel>益處指標（越高越好）</SectionLabel>
                    <CardGrid items={benefitItems} />
                </div>
            )}

            {/* 限制指標區塊（如鈉、糖、飽和脂肪） */}
            {limitItems.length > 0 && (
                <div>
                    <SectionLabel>限制指標（越低越好）</SectionLabel>
                    <CardGrid items={limitItems} />
                </div>
            )}
        </div>
    );
}
