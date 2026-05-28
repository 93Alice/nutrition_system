/**
 * @file Badge.jsx
 * @description 通用徽章（標籤）UI 元件。
 *
 * 用途：
 *   - ResultHeader：顯示食品分類標籤
 *   - 各處：顯示 NOVA 加工程度、升糖負荷、蛋白質品質等特性徽章
 *
 * Props：
 *   token       — variantTokens 色彩群組（決定徽章的背景/文字/邊框色）
 *   label       — 顯示文字
 *   tooltip     — 懸停提示（非空時游標顯示 help 樣式）
 *   size        — "sm"（小）預設值
 *   useInfoToken — true 時強制使用 info（藍色）token，忽略傳入的 token
 *
 * useInfoToken 設計說明：
 *   食品分類標籤統一使用 info（藍色），不依評分等級變色，
 *   避免讓使用者誤解分類名稱本身有好壞之分。
 */

import { variantTokens, spacing } from "../../theme/tokens.js";


export function Badge({ token, label, tooltip, size = "sm", useInfoToken = false }) {
  const t = useInfoToken
    ? variantTokens.info
    : (token ?? variantTokens.neutral);
  const fontSize = size === "sm" ? 11 : 12;

  return (
    <span
      title={tooltip ?? ""}
      style={{
        display:      "inline-block",
        fontSize,
        padding:      `${spacing.xs / 2}px ${spacing.sm + 2}px`,
        borderRadius: 20,
        background:   t.bg,
        color:        t.text,
        border:       `0.5px solid ${t.border}`,
        cursor:       tooltip ? "help" : "default",
        lineHeight:   1.4,
        whiteSpace:   "nowrap",
      }}
    >
      {label}
    </span>
  );
}
