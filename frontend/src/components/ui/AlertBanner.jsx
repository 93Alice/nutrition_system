/**
 * @file AlertBanner.jsx
 * @description 警示橫幅 UI 元件。
 *
 * 用於顯示食品分析的健康警示（如：含反式脂肪、NOVA4 超加工食品、高升糖負荷等）。
 *
 * Props：
 *   token   — variantTokens 色彩群組（決定背景/文字/邊框色，對應警示嚴重程度）
 *   icon    — 警示圖示（如 "🚫" 或 "⚠️"，後端決定）
 *   message — 警示說明文字
 *
 * 樣式：
 *   警示橫幅的顏色完全由 token 決定，danger（紅色）表示嚴重警示，
 *   warning（黃色）表示需注意但不嚴重。
 */

import { spacing, radii } from "../../theme/tokens.js";

export function AlertBanner({ token, icon, message }) {
  return (
    <div style={{
      background:   token.bg,
      border:       `0.5px solid ${token.border}`,
      borderRadius: radii.md,
      padding:      `${spacing.sm}px ${spacing.md}px`,
      fontSize:     13,
      color:        token.darkText,
      marginBottom: spacing.sm - 2,
      lineHeight:   1.6,
    }}>
      {icon && <span style={{ marginRight: spacing.xs }}>{icon}</span>}
      {message}
    </div>
  );
}
