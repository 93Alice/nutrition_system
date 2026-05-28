/**
 * @file ResultContributionTab.jsx
 * @description 食品分析結果的「評分分析」Tab 內容元件。
 *
 * 顯示內容：
 *   - 加分項目區塊：各正向貢獻的水平條形圖（WaterfallBar）
 *   - 分隔線
 *   - 扣分項目區塊：各負向貢獻的水平條形圖
 *   - 底部統計列：正向合計 / 負向合計 / 最終評分
 *
 * 條形圖寬度計算：
 *   各項目的條形寬度 = (score / maxScore) × 100%，
 *   maxScore 由 toContributionViewModel 計算（所有項目中的最大絕對值）。
 */

import { WaterfallBar } from "./WaterfallBar.jsx";
import { colors, spacing, borders } from "../../theme/tokens.js";

export function ResultContributionTab({
  positives,    // 正向貢獻 ViewModel 陣列
  negatives,    // 負向貢獻 ViewModel 陣列
  maxScore,     // 最大分數（用於計算條形寬度比例）
  scoreDisplay, // 格式化後的最終評分字串
  posTotal,     // 正向總計
  negTotal,     // 負向總計
}) {
  return (
    <div>
      {positives.length > 0 && (
        <div style={{ marginBottom: spacing.lg }}>
          <p style={{ fontSize: 12, color: colors.text.secondary, margin: `0 0 ${spacing.md}px` }}>
            加分項（懸停查看說明）
          </p>
          {positives.map((c, i) => (
            <WaterfallBar key={i} contribution={c} maxScore={maxScore} />
          ))}
        </div>
      )}

      {negatives.length > 0 && (
        <div style={{ borderTop: borders.thin, paddingTop: spacing.lg }}>
          <p style={{ fontSize: 12, color: colors.text.secondary, margin: `0 0 ${spacing.md}px` }}>
            扣分項（懸停查看說明）
          </p>
          {negatives.map((c, i) => (
            <WaterfallBar key={i} contribution={c} maxScore={maxScore} />
          ))}
        </div>
      )}

      <div style={{
        marginTop:      spacing.lg,
        paddingTop:     spacing.lg,
        borderTop:      borders.thin,
        display:        "flex",
        justifyContent: "space-between",
        fontSize:       13,
        color:          colors.text.secondary,
      }}>
        <span>正向合計：+{posTotal}</span>
        <span>負向合計：-{negTotal}</span>
        <span style={{ fontWeight: 500, color: colors.text.primary }}>
          最終評分：{scoreDisplay}
        </span>
      </div>
    </div>
  );
}
