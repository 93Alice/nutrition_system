/**
 * @file ResultExplanationTab.jsx
 * @description 食品分析結果的「詳細分析」Tab 內容元件。
 *
 * 顯示內容：
 *   - 首段摘要（OpenerCard，藍色背景，視覺強調）
 *   - 後續說明段落（ParagraphCard，淺灰背景）
 *   - 技術備註（TechnicalNotes，預設折疊，展開顯示詳細說明）
 *
 * 說明文字來源：
 *   由後端 NarrativeEngine 自動生成，依食品的評分表現、
 *   各營養素含量與族群設定組合而成，每筆食品各不相同。
 *
 * TechnicalNotes 設計：
 *   技術備註（analysis_notes）包含生物利用率校正、族群調整等資訊，
 *   適合想深入了解評分邏輯的使用者，因此預設折疊。
 */

import { useState } from "react";
import { colors, typography, spacing, radii, borders } from "../../theme/tokens";


function OpenerCard({ text }) {
  return (
    <div
      style={{
        background:   "#eff6ff",
        border:       "1px solid #93c5fd",
        borderRadius: radii.lg,
        padding:      `${spacing.md + 2}px ${spacing.lg}px`,
        marginBottom: spacing.md,
        fontSize:     typography.size.md,
        lineHeight:   typography.lineHeight.base,
        color:        colors.text.primary,
        fontWeight:   typography.weight.medium,
      }}
    >
      {text}
    </div>
  );
}

function ParagraphCard({ text }) {
  return (
    <div
      style={{
        background:   colors.bg.surface,
        border:       borders.thin,
        borderRadius: radii.md,
        padding:      `${spacing.sm + 2}px ${spacing.lg}px`,
        marginBottom: spacing.sm,
        fontSize:     typography.size.base,
        lineHeight:   typography.lineHeight.base,
        color:        colors.text.primary,
      }}
    >
      {text}
    </div>
  );
}


function TechnicalNotes({ notes }) {
  const [open, setOpen] = useState(false);

  if (!notes || notes.length === 0) return null;

  return (
    <div
      style={{
        marginTop:    spacing.xl,
        border:       borders.base,
        borderRadius: radii.md,
        overflow:     "hidden",
      }}
    >
      <button
        onClick={() => setOpen((v) => !v)}
        style={{
          display:        "flex",
          alignItems:     "center",
          justifyContent: "space-between",
          width:          "100%",
          padding:        `${spacing.sm + 2}px ${spacing.lg}px`,
          background:     colors.bg.surface,
          border:         "none",
          cursor:         "pointer",
          fontSize:       typography.size.sm,
          fontWeight:     typography.weight.medium,
          color:          colors.text.secondary,
          textAlign:      "left",
        }}
      >
        <span>技術備註（{notes.length} 條）</span>
        <span style={{ fontSize: typography.size.xs, color: colors.text.muted }}>
          {open ? "▲ 收起" : "▼ 展開"}
        </span>
      </button>

      {open && (
        <div
          style={{
            padding:    `${spacing.sm}px ${spacing.lg}px ${spacing.md}px`,
            background: colors.bg.page,
          }}
        >
          {notes.map((note, i) => (
            <div
              key={i}
              style={{
                display:      "flex",
                gap:          spacing.sm,
                paddingTop:   spacing.xs + 1,
                paddingBottom: spacing.xs + 1,
                borderBottom:
                  i < notes.length - 1
                    ? `0.5px solid ${colors.border.subtle}`
                    : "none",
                fontSize:   typography.size.sm,
                color:      colors.text.secondary,
                lineHeight: typography.lineHeight.base,
              }}
            >
              <span
                style={{
                  flexShrink: 0,
                  marginTop:  2,
                  color:      colors.text.muted,
                  fontSize:   typography.size.xs,
                }}
              >
                {i + 1}.
              </span>
              <span>{note}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function ResultExplanationTab({ explanations, analysisNotes }) {
  if (!explanations || explanations.length === 0) {
    return (
      <div
        style={{
          textAlign: "center",
          color:     colors.text.muted,
          padding:   `${spacing.xxxl}px 0`,
          fontSize:  typography.size.base,
        }}
      >
        尚無推薦說明
      </div>
    );
  }

  const [opener, ...rest] = explanations;

  return (
    <div>
      <OpenerCard text={opener} />

      {rest.map((text, i) => (
        <ParagraphCard key={i} text={text} />
      ))}

      <TechnicalNotes notes={analysisNotes} />
    </div>
  );
}