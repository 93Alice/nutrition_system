/**
 * @file NutrientTable.jsx
 * @description 食品營養素原始數值表格元件。
 *
 * 功能：
 *   - 顯示所有原始營養素名稱、每 100g 含量、單位
 *   - 內建搜尋篩選功能（filter state），輸入關鍵字即時過濾
 *   - 超過顯示高度時可捲動（maxHeight: 320px）
 *
 * 資料來源：
 *   直接使用後端回傳的 core_nutrients 陣列，未經任何格式轉換，
 *   確保數值與台灣 FDA 原始資料完全一致。
 */

import { useState } from "react";
import { colors, typography, spacing, radii, borders } from "../../theme/tokens";

export function NutrientTable({ nutrients }) {
  const [filter, setFilter] = useState("");
  const filtered = nutrients.filter((n) => !filter || n.name.includes(filter));

  return (
    <div>
      <input
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
        placeholder="搜尋營養素..."
        style={{
          width:        "100%",
          marginBottom: spacing.md,
          fontSize:     typography.size.base,
          padding:      `${spacing.sm - 2}px ${spacing.sm + 2}px`,
          border:       borders.base,
          borderRadius: radii.md - 2,
          outline:      "none",
          boxSizing:    "border-box",
        }}
      />

      <div style={{ maxHeight: 320, overflowY: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: typography.size.base }}>
          <thead>
            <tr style={{ borderBottom: borders.base }}>
              {["營養素", "每100g", "單位"].map((h, i) => (
                <th key={i} style={{
                  textAlign:  i === 1 ? "right" : "left",
                  padding:    `${spacing.xs}px ${spacing.sm}px`,
                  fontWeight: typography.weight.medium,
                  color:      colors.text.secondary,
                }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map((n, i) => (
              <tr key={i} style={{ borderBottom: `0.5px solid ${colors.border.subtle}` }}>
                <td style={{ padding: `5px ${spacing.sm}px` }}>{n.name}</td>
                <td style={{
                  padding:           `5px ${spacing.sm}px`,
                  textAlign:         "right",
                  fontVariantNumeric: "tabular-nums",
                }}>
                  {n.value}
                </td>
                <td style={{
                  padding:  `5px ${spacing.sm}px`,
                  color:    colors.text.muted,
                  fontSize: typography.size.xs,
                }}>
                  {n.unit}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
