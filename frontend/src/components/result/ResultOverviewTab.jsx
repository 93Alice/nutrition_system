/**
 * @file ResultOverviewTab.jsx
 * @description 食品分析結果的「總覽」Tab 內容元件。
 *
 * 顯示內容：
 *   1. 關鍵營養素快速瀏覽（熱量、蛋白質、纖維、鈉，依 HIGHLIGHT_ORDER 排序）
 *   2. 主要優勢欄（topPositives）
 *   3. 需注意欄（topNegatives）
 *
 * 設計說明：
 *   HIGHLIGHT_ORDER 控制快速瀏覽卡的顯示順序，
 *   即使後端回傳的陣列順序不同，前端一律依此順序顯示。
 */

import { variantTokens, spacing, radii, colors, borders } from "../../theme/tokens.js";

const HIGHLIGHT_ORDER = ["calories", "protein", "fiber", "sodium"];

function MetaCard({ label, display }) {
  return (
    <div style={{
      display:       "flex",
      flexDirection: "column",
      alignItems:    "center",
      background:    colors.bg.surface,
      border:        borders.thin,
      borderRadius:  radii.md,
      padding:       `${spacing.sm + 2}px ${spacing.md}px`,
      flex:          1,
      gap:           spacing.xs,
      minWidth:      80,
    }}>
      <span style={{ fontSize: 11, color: colors.text.secondary }}>{label}</span>
      <span style={{ fontSize: 13, fontWeight: 500 }}>{display}</span>
    </div>
  );
}

function ContributorDot({ token, name }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: spacing.sm - 2, marginBottom: spacing.xs - 1 }}>
      <span style={{
        width: 6, height: 6, borderRadius: "50%",
        background: token.accent, flexShrink: 0,
      }} />
      <span style={{ fontSize: 13 }}>{name}</span>
    </div>
  );
}

export function ResultOverviewTab({ highlights, topPositives, topNegatives }) {
  const orderedHighlights = HIGHLIGHT_ORDER
    .map((key) => highlights.find((h) => h.key === key))
    .filter(Boolean);

  return (
    <div>
      <div style={{ display: "flex", gap: spacing.sm + 2, marginBottom: spacing.xl, flexWrap: "wrap" }}>
        {orderedHighlights.map((h) => (
          <MetaCard key={h.key} label={h.label} display={h.display} />
        ))}
      </div>

      <div style={{
        display:             "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
        gap:                 spacing.md,
      }}>
        <div style={{
          background:   variantTokens.success.bg,
          borderRadius: radii.md,
          padding:      `${spacing.md}px ${spacing.lg}px`,
        }}>
          <p style={{
            margin:     `0 0 ${spacing.sm}px`,
            fontSize:   11,
            color:      variantTokens.success.darkText,
            fontWeight: 500,
          }}>
            主要優勢
          </p>
          {topPositives.length > 0
            ? topPositives.map((c, i) => (
                <ContributorDot key={i} token={c.token} name={c.nameZh} />
              ))
            : <span style={{ fontSize: 13, color: colors.text.secondary }}>無明顯優勢成分</span>
          }
        </div>
        <div style={{
          background:   "#fff7ed",
          borderRadius: radii.md,
          padding:      `${spacing.md}px ${spacing.lg}px`,
        }}>
          <p style={{
            margin:     `0 0 ${spacing.sm}px`,
            fontSize:   11,
            color:      variantTokens.danger.darkText,
            fontWeight: 500,
          }}>
            需注意
          </p>
          {topNegatives.length > 0
            ? topNegatives.map((c, i) => (
                <ContributorDot key={i} token={c.token} name={c.nameZh} />
              ))
            : <span style={{ fontSize: 13, color: variantTokens.success.text }}>無明顯限制成分</span>
          }
        </div>
      </div>
    </div>
  );
}
