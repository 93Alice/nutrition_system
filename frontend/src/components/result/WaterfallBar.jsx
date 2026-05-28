/**
 * @file WaterfallBar.jsx
 * @description 評分貢獻水平條形圖元件（Waterfall Chart 單列）。
 *
 * 用於 ResultContributionTab 的評分分析頁，
 * 每個營養素貢獻項目對應一列條形圖。
 *
 * 互動：
 *   滑鼠懸停時顯示 tooltip（含詳細說明文字），
 *   tooltip 顯示在條形圖下方，避免遮蔽其他項目。
 *
 * 條形寬度：
 *   由 scoreToBarPct(contribution.score, maxScore) 計算，
 *   最寬的項目填滿 100%，其他依比例縮短。
 *   CSS transition 提供從 0 到目標寬度的動畫效果。
 */

import { useState } from "react";
import { spacing, radii, colors } from "../../theme/tokens.js";
import { scoreToBarPct } from "../../presentation/mappers/recommendationViewModel.js";

export function WaterfallBar({ contribution, maxScore }) {
  const [hovered, setHovered] = useState(false);
  const t   = contribution.token;
  const pct = scoreToBarPct(contribution.score, maxScore);

  return (
    <div
      style={{ marginBottom: spacing.sm - 2, cursor: "default" }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <div style={{ display: "flex", alignItems: "center", gap: spacing.sm }}>
        <span style={{
          width:      90,
          fontSize:   12,
          color:      colors.text.secondary,
          textAlign:  "right",
          flexShrink: 0,
        }}>
          {contribution.nameZh}
        </span>

        <div style={{
          flex:         1,
          background:   colors.bg.overlay,
          borderRadius: radii.sm,
          height:       20,
          overflow:     "hidden",
        }}>
          <div style={{
            width:          `${pct}%`,
            height:         "100%",
            background:     t.bg,
            border:         `1px solid ${t.border}`,
            borderRadius:   radii.sm,
            display:        "flex",
            alignItems:     "center",
            justifyContent: "flex-end",
            paddingRight:   spacing.sm - 2,
            transition:     "width 0.6s ease",
          }}>
            <span style={{
              fontSize:   11,
              fontWeight: 500,
              color:      t.accent,
            }}>
              {contribution.valueDisplay}
            </span>
          </div>
        </div>
      </div>

      {hovered && (
        <div style={{
          marginTop:    spacing.xs,
          marginLeft:   98,
          fontSize:     11,
          color:        colors.text.secondary,
          background:   colors.bg.surface,
          border:       `0.5px solid ${colors.border.base}`,
          borderRadius: radii.md - 2,
          padding:      `${spacing.xs}px ${spacing.sm}px`,
          lineHeight:   1.6,
        }}>
          {contribution.description}
        </div>
      )}
    </div>
  );
}
