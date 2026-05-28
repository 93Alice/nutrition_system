/**
 * @file ScoreRing.jsx
 * @description 評分圓環 SVG 元件（ResultHeader 使用版）。
 *
 * 視覺規格：
 *   - 外圓：灰色底圈（完整圓）
 *   - 內圓：彩色弧線，長度依分數比例填充（CSS transition 動畫）
 *   - 中心：顯示分數數字 + "/100" + 等級標籤
 *
 * 動畫實作：
 *   使用 SVG stroke-dasharray + stroke-dashoffset 技術實現圓弧進度動畫，
 *   strokeDashoffset 值由 scoreToArcOffset() 計算。
 *
 * 色彩：
 *   依傳入的 score.token（variantTokens 群組）決定弧線顏色，
 *   不在此元件內硬編碼顏色，確保與設計系統一致。
 */

import { variantTokens, spacing } from "../../theme/tokens.js";
import { scoreToArcOffset } from "../../presentation/mappers/recommendationViewModel.js";

const RADIUS       = 52;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

export function ScoreRing({ score }) {
  const token  = score.token ?? variantTokens.neutral;
  const offset = scoreToArcOffset(score.rawValue, CIRCUMFERENCE);

  return (
    <div style={{ position: "relative", width: 140, height: 140, flexShrink: 0 }}>
      <svg width="140" height="140" style={{ transform: "rotate(-90deg)" }}>
        <circle cx="70" cy="70" r={RADIUS} fill="none" stroke="#e5e7eb" strokeWidth="10" />
        <circle
          cx="70" cy="70" r={RADIUS} fill="none"
          stroke={token.accent}
          strokeWidth="10"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 1s ease" }}
        />
      </svg>

      <div style={{
        position:       "absolute",
        inset:          0,
        display:        "flex",
        flexDirection:  "column",
        alignItems:     "center",
        justifyContent: "center",
      }}>
        <span style={{
          fontSize:   28,
          fontWeight: 500,
          color:      token.accent,
          lineHeight: 1,
        }}>
          {score.display}
        </span>

        <span style={{ fontSize: 11, color: "#6b7280", marginTop: 2 }}>
          /100
        </span>

        <span style={{
          fontSize:     12,
          fontWeight:   500,
          marginTop:    spacing.xs,
          background:   token.bg,
          color:        token.text,
          padding:      `2px ${spacing.sm}px`,
          borderRadius: 20,
        }}>
          {score.grade}
        </span>
      </div>
    </div>
  );
}
