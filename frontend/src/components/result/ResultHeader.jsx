/**
 * @file ResultHeader.jsx
 * @description 食品分析結果的標題列元件。
 *
 * 顯示內容：
 *   - 評分圓環（ScoreRing）
 *   - 食品名稱、分類標籤、整合編號
 *   - 特性徽章陣列（NOVA 加工程度、升糖負荷、蛋白質品質）
 *   - 健康警示橫幅（AlertBanner）
 *
 * Props 說明：
 *   headerVM 已由 toHeaderViewModel() 轉換完成，
 *   此元件只負責展示，不處理資料邏輯。
 */

import { ScoreRing }   from "./ScoreRing.jsx";
import { Badge }       from "../ui/Badge.jsx";
import { AlertBanner } from "../ui/AlertBanner.jsx";
import { colors, borders, spacing } from "../../theme/tokens.js";

/**
 * @param {object}  props
 * @param {string}  props.integrationCode
 * @param {string}  props.nameZh
 * @param {string|null} props.categoryName
 * @param {import('@/api/types').ScoreResponse} props.score
 * @param {Array}   props.badges    
 * @param {Array}   props.warnings 
 */
export function ResultHeader({ 
  integrationCode,  // 食品整合編號（顯示於名稱下方，供查詢識別用）
  nameZh,           // 食品中文名稱
  categoryName,     // 食品分類名稱（可為空）
  score,            // 評分 ViewModel（含 rawValue、grade、token）
  badges,           // 徽章 ViewModel 陣列
  warnings,         // 警示 ViewModel 陣列 
}) {
  return (
    <div style={{
      background:   colors.bg.surface,
      padding:      `${spacing.xl}px ${spacing.xxl}px`,
      borderBottom: borders.base,
    }}>
      <div style={{ display: "flex", alignItems: "flex-start", gap: spacing.xl, flexWrap: "wrap" }}>
        <ScoreRing score={score} />

        <div style={{ flex: 1, minWidth: 200 }}>
          <div style={{
            display:    "flex",
            alignItems: "center",
            gap:        spacing.sm,
            marginBottom: spacing.sm - 2,
            flexWrap:   "wrap",
          }}>
            <h2 style={{
              margin:     0,
              fontSize:   20,
              fontWeight: 500,
              color:      colors.text.primary,
            }}>
              {nameZh}
            </h2>
            {categoryName && (
              <Badge token={null} label={categoryName} size="sm" useInfoToken />
            )}
          </div>

          <p style={{
            margin:   `0 0 ${spacing.md}px`,
            fontSize: 11,
            color:    colors.text.muted,
          }}>
            {integrationCode}
          </p>

          {badges.length > 0 && (
            <div style={{ display: "flex", gap: spacing.sm, flexWrap: "wrap" }}>
              {badges.map((badge) => (
                <Badge
                  key={badge.type}
                  token={badge.token}
                  label={badge.label}
                  tooltip={badge.tooltip}
                  size="sm"
                />
              ))}
            </div>
          )}
        </div>
      </div>

      {warnings.length > 0 && (
        <div style={{ marginTop: spacing.md }}>
          {warnings.map((w, i) => (
            <AlertBanner
              key={i}
              token={w.token}
              icon={w.icon}
              message={w.message}
            />
          ))}
        </div>
      )}
    </div>
  );
}
