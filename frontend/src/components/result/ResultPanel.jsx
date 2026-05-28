/**
 * @file ResultPanel.jsx
 * @description 食品分析結果的主面板展示元件。
 *
 * 版面結構：
 *   HeroSection（英雄區塊：食品名稱 + 評分卡 + 說明摘要）
 *   NutrientGrid（四大關鍵營養素快速瀏覽卡）
 *   DualPanel（主要優勢 vs 需注意 雙欄對比）
 *   TabBar + Tab 內容（總覽 / 評分分析 / 營養概覽 / 營養素 / 詳細分析）
 *
 * 設計決策：
 *   - 評分圓環（ScoreRing）、英雄區塊等在此元件內自行實作，
 *     不使用 components/result/ScoreRing.jsx，
 *     因為此頁面需要更大的尺寸（140px）和不同的樣式。
 *   - 色彩常數（D 物件）在此元件內聲明，不使用 tokens.js，
 *     因為此頁面需要更細緻的色彩控制。
 */

import { useState } from "react";
import { NutriLensTab }          from "./NutriLensTab.jsx";
import { ResultNutrientTab }     from "./ResultNutrientTab.jsx";
import { ResultExplanationTab }  from "./ResultExplanationTab.jsx";
import { ResultContributionTab } from "./ResultContributionTab.jsx";

const D = {
  pageBg:      "#F4F6F8",
  cardBg:      "#FFFFFF",
  heroBg:      "#FFFFFF",
  scoreBg:     "#F8FAFE",

  blue:        "#2563EB",
  blueDark:    "#1D4ED8",
  blueLight:   "#EFF6FF",
  blueMid:     "#DBEAFE",
  blueFaint:   "#F0F7FF",

  green:       "#16A34A",
  greenLight:  "#F0FDF4",
  greenMid:    "#DCFCE7",
  greenText:   "#15803D",

  amber:       "#D97706",
  amberLight:  "#FFFBEB",
  amberMid:    "#FEF3C7",
  amberText:   "#92400E",

  red:         "#DC2626",
  redLight:    "#FEF2F2",
  redMid:      "#FECACA",
  redText:     "#991B1B",

  border:      "#E5E9EF",
  borderLight: "#F1F5F9",
  text:        "#0F172A",
  textSub:     "#475569",
  textMuted:   "#94A3B8",
  textLight:   "#CBD5E1",

  shadowSm:    "0 1px 3px rgba(15,23,42,0.06), 0 1px 2px rgba(15,23,42,0.04)",
  shadowMd:    "0 4px 16px rgba(15,23,42,0.08), 0 2px 6px rgba(15,23,42,0.05)",
  shadowLg:    "0 8px 32px rgba(15,23,42,0.10), 0 4px 12px rgba(15,23,42,0.06)",
  shadowBlue:  "0 4px 16px rgba(37,99,235,0.18)",

  r6:   6,
  r8:   8,
  r12:  12,
  r16:  16,
  r20:  20,
  r999: 999,
};

// ─── 評分等級對應設定 ─────────────────────────────────────────────

/**
 * 將評分等級字母轉換為對應的色彩設定。
 * A → 綠（優質），B → 藍（均衡），C → 橙（普通），D → 紅（偏低）
 */
function gradeConfig(grade) {
  const map = {
    A: { color: D.green,  bg: D.greenLight,  border: D.greenMid,  label: "優質" },
    B: { color: D.blue,   bg: D.blueLight,   border: D.blueMid,   label: "均衡" },
    C: { color: D.amber,  bg: D.amberLight,  border: D.amberMid,  label: "普通" },
    D: { color: D.red,    bg: D.redLight,    border: D.redMid,    label: "偏低" },
  };
  return map[grade] ?? map.D;
}

const RING_R = 54;
const RING_C = 2 * Math.PI * RING_R;

function ScoreRing({ score, grade }) {
  const cfg    = gradeConfig(grade);
  const offset = RING_C * (1 - Math.max(0, Math.min(100, score)) / 100);

  return (
    <div style={{ position: "relative", width: 140, height: 140, flexShrink: 0 }}>
      <div style={{
        position:     "absolute",
        inset:        8,
        borderRadius: "50%",
        background:   cfg.bg,
        opacity:      0.7,
      }} />
      <svg width={140} height={140} style={{ position: "absolute", inset: 0, transform: "rotate(-90deg)" }}>
        <circle cx={70} cy={70} r={RING_R} fill="none"
          stroke={D.borderLight} strokeWidth={10} />
        <circle cx={70} cy={70} r={RING_R} fill="none"
          stroke={cfg.color} strokeWidth={10}
          strokeDasharray={RING_C} strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 1.2s cubic-bezier(0.34,1.56,0.64,1)" }}
        />
      </svg>
      <div style={{
        position:       "absolute",
        inset:          0,
        display:        "flex",
        flexDirection:  "column",
        alignItems:     "center",
        justifyContent: "center",
        gap:            2,
      }}>
        <span style={{ fontSize: 32, fontWeight: 700, color: cfg.color, lineHeight: 1 }}>
          {Math.round(score)}
        </span>
        <span style={{ fontSize: 12, color: D.textMuted, lineHeight: 1 }}>/100</span>
      </div>
    </div>
  );
}

function ScoreCard({ score, grade, summary }) {
  const cfg = gradeConfig(grade);

  return (
    <div style={{
      background:   D.scoreBg,
      border:       `1px solid ${D.border}`,
      borderRadius: D.r16,
      padding:      "28px 28px 24px",
      display:      "flex",
      flexDirection: "column",
      alignItems:   "center",
      gap:          16,
      minWidth:     240,
      boxShadow:    D.shadowSm,
    }}>
      <div style={{
        display:     "flex",
        alignItems:  "center",
        gap:         6,
        fontSize:    13,
        color:       D.textSub,
        fontWeight:  500,
        alignSelf:   "flex-start",
        width:       "100%",
      }}>
        <span>營養評分</span>
        <InfoIcon />
      </div>

      <ScoreRing score={score} grade={grade} />

      <div style={{
        display:      "flex",
        alignItems:   "center",
        gap:          8,
        fontSize:     22,
        fontWeight:   700,
        color:        D.text,
        alignSelf:    "flex-start",
        width:        "100%",
      }}>
        <span style={{ fontSize: 13, color: D.textSub, fontWeight: 500 }}>等級</span>
        <span style={{ color: cfg.color, fontSize: 26, fontWeight: 800 }}>{grade}</span>
        <span style={{ fontSize: 18 }}>
          {grade === "A" ? "🌿" : grade === "B" ? "✓" : grade === "C" ? "⚠" : "⚡"}
        </span>
      </div>

      {summary && (
        <p style={{
          margin:     0,
          fontSize:   13,
          color:      D.textSub,
          lineHeight: 1.6,
          alignSelf:  "flex-start",
        }}>
          {summary}
        </p>
      )}
    </div>
  );
}

function HeroSection({ headerVM, summaryText }) {
  const { nameZh, categoryName, integrationCode, score, badges, warnings } = headerVM;
  const grade = score.grade?.charAt(0) ?? "C";
  const gradeLetter = gradeLetterFromContract(score.grade);

  return (
    <div style={{
      background:   D.cardBg,
      borderRadius: D.r16,
      boxShadow:    D.shadowMd,
      overflow:     "hidden",
      marginBottom: 20,
    }}>
      <div style={{
        display:   "flex",
        gap:       32,
        padding:   "32px 36px",
        flexWrap:  "wrap",
        alignItems: "flex-start",
      }}>
        <div style={{ flex: 1, minWidth: 280 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8, flexWrap: "wrap" }}>
            <h1 style={{ margin: 0, fontSize: 28, fontWeight: 700, color: D.text, letterSpacing: "-0.3px" }}>
              {nameZh}
            </h1>
            {categoryName && (
              <span style={{
                fontSize:     12,
                padding:      "3px 10px",
                borderRadius: D.r999,
                background:   D.blueFaint,
                color:        D.blue,
                border:       `1px solid ${D.blueMid}`,
                fontWeight:   500,
              }}>
                {categoryName}
              </span>
            )}
          </div>

          <p style={{ margin: "0 0 16px", fontSize: 12, color: D.textMuted, fontFamily: "monospace" }}>
            {integrationCode}
          </p>

          {badges.length > 0 && (
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
              {badges.map((badge) => (
                <BadgeChip key={badge.type} badge={badge} />
              ))}
            </div>
          )}

          {summaryText && (
            <p style={{
              margin:     0,
              fontSize:   14,
              color:      D.textSub,
              lineHeight: 1.65,
              maxWidth:   520,
            }}>
              {summaryText}
            </p>
          )}

          {warnings.length > 0 && (
            <div style={{ marginTop: 16, display: "flex", flexDirection: "column", gap: 6 }}>
              {warnings.map((w, i) => (
                <WarningChip key={i} warning={w} />
              ))}
            </div>
          )}
        </div>

        <ScoreCard
          score={score.rawValue}
          grade={gradeLetter}
          summary={gradeSummaryText(gradeLetter, nameZh)}
        />
      </div>
    </div>
  );
}

/**
 * 將後端合約格式的 grade（EXCELLENT/GOOD/FAIR/POOR）
 * 轉換為前端顯示用的單字母等級（A/B/C/D）。
 */
function gradeLetterFromContract(contractGrade) {
  const map = {
    EXCELLENT: "A",
    GOOD:      "B",
    FAIR:      "C",
    POOR:      "D",
    UNSAFE:    "D",
  };
  return map[contractGrade] ?? "C";
}

function gradeSummaryText(letter, name) {
  const map = {
    A: `整體表現優秀，是日常飲食的優質選擇。`,
    B: `整體表現良好，適合日常攝取，留意部分指標。`,
    C: `營養表現普通，建議搭配其他食物均衡攝取。`,
    D: `營養密度偏低，建議減少攝取頻率。`,
  };
  return map[letter] ?? "";
}

function BadgeChip({ badge }) {
  const colorMap = {
    success: { bg: D.greenLight,  color: D.greenText,  border: D.greenMid  },
    info:    { bg: D.blueLight,   color: D.blue,       border: D.blueMid   },
    warning: { bg: D.amberLight,  color: D.amberText,  border: D.amberMid  },
    danger:  { bg: D.redLight,    color: D.redText,    border: D.redMid    },
    neutral: { bg: D.borderLight, color: D.textSub,    border: D.border    },
  };
  const variant = badge.token?.text === D.green ? "success"
    : badge.token?.text === D.blue ? "info"
    : badge.token?.text === D.amber ? "warning"
    : badge.token?.text === D.red ? "danger"
    : "neutral";
  const c = colorMap[variant] ?? colorMap.neutral;

  return (
    <span
      title={badge.tooltip ?? ""}
      style={{
        display:      "inline-flex",
        alignItems:   "center",
        fontSize:     12,
        padding:      "4px 10px",
        borderRadius: D.r999,
        background:   c.bg,
        color:        c.color,
        border:       `1px solid ${c.border}`,
        fontWeight:   500,
        cursor:       badge.tooltip ? "help" : "default",
        whiteSpace:   "nowrap",
      }}
    >
      {badge.label}
    </span>
  );
}

function WarningChip({ warning }) {
  const [expanded, setExpanded] = useState(false);
  const isLong = warning.message.length > 60;
  const display = (!expanded && isLong)
    ? warning.message.slice(0, 58) + "…"
    : warning.message;

  return (
    <div style={{
      display:      "flex",
      alignItems:   "flex-start",
      gap:          8,
      padding:      "8px 14px",
      background:   D.amberLight,
      border:       `1px solid ${D.amberMid}`,
      borderRadius: D.r8,
      fontSize:     13,
      color:        D.amberText,
      lineHeight:   1.5,
    }}>
      <span style={{ flexShrink: 0, marginTop: 1 }}>⚠</span>
      <span style={{ flex: 1 }}>
        {display}
        {isLong && (
          <button
            onClick={() => setExpanded(v => !v)}
            style={{
              marginLeft:  6,
              background:  "none",
              border:      "none",
              color:       D.amber,
              cursor:      "pointer",
              fontSize:    12,
              fontWeight:  600,
              padding:     0,
            }}
          >
            {expanded ? "收起" : "展開更多"}
          </button>
        )}
      </span>
    </div>
  );
}

const NUTRIENT_ICONS = {
  calories: { emoji: "🔥", color: "#EF4444", bg: "#FEF2F2" },
  protein:  { emoji: "💪", color: "#16A34A", bg: "#F0FDF4" },
  carb:     { emoji: "🌾", color: "#D97706", bg: "#FFFBEB" },
  fat:      { emoji: "💧", color: "#0EA5E9", bg: "#F0F9FF" },
  fiber:    { emoji: "🌿", color: "#16A34A", bg: "#F0FDF4" },
  sodium:   { emoji: "🧂", color: "#8B5CF6", bg: "#F5F3FF" },
};

/**
 * 依各營養素的閾值規則判斷狀態標籤與顏色。
 * 例如：熱量 < 120kcal → "低熱量"（綠）, > 400kcal → "高熱量"（紅）
 */
function getNutrientStatus(key, value) {
  const rules = {
    calories: [
      { max: 120,  label: "低熱量",  color: D.green  },
      { max: 300,  label: "表現良好", color: D.green  },
      { max: 400,  label: "偏高",    color: D.amber  },
      { max: Infinity, label: "高熱量", color: D.red },
    ],
    protein: [
      { max: 5,    label: "偏低",    color: D.amber  },
      { max: 15,   label: "表現良好", color: D.green  },
      { max: Infinity, label: "優秀", color: D.green },
    ],
    carb: [
      { max: 20,   label: "低碳",    color: D.green  },
      { max: 50,   label: "表現良好", color: D.green  },
      { max: 70,   label: "偏高",    color: D.amber  },
      { max: Infinity, label: "高碳", color: D.red  },
    ],
    fat: [
      { max: 3,    label: "低脂",    color: D.green  },
      { max: 15,   label: "表現良好", color: D.green  },
      { max: Infinity, label: "偏高", color: D.amber },
    ],
    fiber: [
      { max: 2,    label: "偏低",    color: D.amber  },
      { max: 5,    label: "表現良好", color: D.green  },
      { max: Infinity, label: "優秀", color: D.green },
    ],
    sodium: [
      { max: 100,  label: "低鈉",    color: D.green  },
      { max: 400,  label: "表現良好", color: D.green  },
      { max: 800,  label: "偏高",    color: D.amber  },
      { max: Infinity, label: "高鈉", color: D.red  },
    ],
  };
  const r = rules[key];
  if (!r || value == null) return { label: "—", color: D.textMuted };
  for (const rule of r) {
    if (value <= rule.max) return { label: rule.label, color: rule.color };
  }
  return { label: "—", color: D.textMuted };
}

// ─── 關鍵營養素卡片（NutrientCard）─────────────────────────────────

/**
 * 單一關鍵營養素的顯示卡片（熱量/蛋白質/膳食纖維/鈉）。
 * 包含 Emoji 圖示、數值、單位、和語意化狀態標籤（低熱量/高蛋白等）。
 * 狀態標籤依閾值規則自動判斷（getNutrientStatus）。
 */
function NutrientCard({ icon, label, value, unit, statusLabel, statusColor }) {
  const iconCfg = icon;
  return (
    <div style={{
      background:   D.cardBg,
      border:       `1px solid ${D.border}`,
      borderRadius: D.r12,
      padding:      "16px 18px 14px",
      display:      "flex",
      flexDirection: "column",
      gap:          10,
      flex:         1,
      minWidth:     100,
      boxShadow:    D.shadowSm,
      transition:   "box-shadow 0.15s, transform 0.15s",
    }}
    onMouseEnter={e => {
      e.currentTarget.style.boxShadow = D.shadowMd;
      e.currentTarget.style.transform = "translateY(-1px)";
    }}
    onMouseLeave={e => {
      e.currentTarget.style.boxShadow = D.shadowSm;
      e.currentTarget.style.transform = "none";
    }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <div style={{
          width:          34,
          height:         34,
          borderRadius:   D.r8,
          background:     iconCfg.bg,
          display:        "flex",
          alignItems:     "center",
          justifyContent: "center",
          fontSize:       18,
          flexShrink:     0,
        }}>
          {iconCfg.emoji}
        </div>
        <span style={{ fontSize: 13, color: D.textSub, fontWeight: 500 }}>{label}</span>
      </div>

      <div style={{ paddingLeft: 2 }}>
        <span style={{ fontSize: 26, fontWeight: 700, color: D.text, letterSpacing: "-0.5px", lineHeight: 1 }}>
          {value != null ? (Number.isInteger(value) ? value : parseFloat(value.toFixed(1))) : "—"}
        </span>
        {unit && (
          <span style={{ fontSize: 14, color: D.textMuted, marginLeft: 3, fontWeight: 400 }}>{unit}</span>
        )}
      </div>

      <div style={{
        display:      "inline-flex",
        alignSelf:    "flex-start",
        fontSize:     11,
        padding:      "2px 8px",
        borderRadius: D.r999,
        background:   `${statusColor}18`,
        color:        statusColor,
        fontWeight:   600,
        border:       `1px solid ${statusColor}30`,
      }}>
        {statusLabel}
      </div>
    </div>
  );
}

function NutrientGrid({ highlights, contributions }) {
  const findHL = (key) => highlights.find(h => h.key === key);
  const cal  = findHL("calories");
  const pro  = findHL("protein");
  const fib  = findHL("fiber");
  const sod  = findHL("sodium");

  const cards = [
    cal  && { key: "calories", label: "熱量",    value: cal.numeric_value ?? cal.numericValue, unit: "Kcal", icon: NUTRIENT_ICONS.calories },
    pro  && { key: "protein",  label: "蛋白質",  value: pro.numeric_value ?? pro.numericValue, unit: "g",    icon: NUTRIENT_ICONS.protein  },
    fib  && { key: "fiber",    label: "膳食纖維", value: fib.numeric_value ?? fib.numericValue, unit: "g",    icon: NUTRIENT_ICONS.fiber    },
    sod  && { key: "sodium",   label: "鈉",       value: sod.numeric_value ?? sod.numericValue, unit: "mg",   icon: NUTRIENT_ICONS.sodium   },
  ].filter(Boolean);

  return (
    <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 20 }}>
      {cards.map(card => {
        const status = getNutrientStatus(card.key, card.value);
        return (
          <NutrientCard
            key={card.key}
            icon={card.icon}
            label={card.label}
            value={card.value}
            unit={card.unit}
            statusLabel={status.label}
            statusColor={status.color}
          />
        );
      })}
    </div>
  );
}

// ─── 優缺點雙欄面板（DualPanel）─────────────────────────────────────

/**
 * 並排顯示「主要優勢」和「需注意」兩欄。
 * 各欄列出前幾項最顯著的加分/扣分項目，
 * 說明文字從 contribution.description 擷取（去除評分前綴）。
 */
function DualPanel({ topPositives, topNegatives }) {
  return (
    <div style={{ display: "flex", gap: 16, marginBottom: 20, flexWrap: "wrap" }}>
      <div style={{
        flex:         1,
        minWidth:     240,
        background:   D.greenLight,
        borderRadius: D.r12,
        padding:      "20px 24px",
        border:       `1px solid ${D.greenMid}`,
        position:     "relative",
        overflow:     "hidden",
      }}>
        <div style={{
          position:   "absolute",
          right:      -10,
          bottom:     -10,
          fontSize:   72,
          opacity:    0.08,
          lineHeight: 1,
          userSelect: "none",
        }}>🌿</div>

        <div style={{
          display:      "flex",
          alignItems:   "center",
          gap:          6,
          marginBottom: 14,
          fontSize:     14,
          fontWeight:   700,
          color:        D.greenText,
        }}>
          <span style={{ fontSize: 16 }}>🌿</span>
          主要優勢
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {topPositives.length > 0 ? topPositives.map((c, i) => (
            <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 8, fontSize: 13, color: D.text }}>
              <span style={{
                width:          18,
                height:         18,
                borderRadius:   "50%",
                background:     D.green,
                display:        "flex",
                alignItems:     "center",
                justifyContent: "center",
                flexShrink:     0,
                marginTop:      1,
                fontSize:       10,
                color:          "#fff",
              }}>✓</span>
              <span style={{ lineHeight: 1.5 }}>
                <strong style={{ color: D.greenText }}>{c.nameZh}</strong>
                {c.description && (
                  <span style={{ color: D.textSub }}>，{c.description.replace(/^\+[\d.]+分：/, "")}</span>
                )}
              </span>
            </div>
          )) : (
            <span style={{ fontSize: 13, color: D.textSub }}>無明顯優勢成分</span>
          )}
        </div>
      </div>

      <div style={{
        flex:         1,
        minWidth:     240,
        background:   "#FFFBF0",
        borderRadius: D.r12,
        padding:      "20px 24px",
        border:       `1px solid #FDE68A`,
        position:     "relative",
        overflow:     "hidden",
      }}>
        <div style={{
          position:   "absolute",
          right:      -10,
          bottom:     -10,
          fontSize:   72,
          opacity:    0.08,
          lineHeight: 1,
          userSelect: "none",
        }}>⚠️</div>

        <div style={{
          display:      "flex",
          alignItems:   "center",
          gap:          6,
          marginBottom: 14,
          fontSize:     14,
          fontWeight:   700,
          color:        D.amberText,
        }}>
          <span style={{ fontSize: 16 }}>⚠️</span>
          需注意
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {topNegatives.length > 0 ? topNegatives.map((c, i) => (
            <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 8, fontSize: 13, color: D.text }}>
              <span style={{
                width:          6,
                height:         6,
                borderRadius:   "50%",
                background:     D.amber,
                flexShrink:     0,
                marginTop:      6,
              }} />
              <span style={{ lineHeight: 1.5 }}>
                <strong style={{ color: D.amberText }}>{c.nameZh}</strong>
                {c.description && (
                  <span style={{ color: D.textSub }}>，{c.description.replace(/^-[\d.]+分：/, "")}</span>
                )}
              </span>
            </div>
          )) : (
            <span style={{ fontSize: 13, color: D.greenText }}>無明顯限制成分 ✓</span>
          )}
        </div>
      </div>
    </div>
  );
}

const TABS = [
  { id: "overview",      label: "總覽"    },
  { id: "contributions", label: "評分分析" },
  { id: "nutrilens",     label: "營養概覽" },
  { id: "nutrients",     label: "營養素"  },
  { id: "explanation",   label: "詳細分析" },
];

// ─── Tab 列（TabBar）────────────────────────────────────────────────

/**
 * 水平 Tab 切換列。
 * 依 TABS 陣列渲染各 Tab 按鈕，active 狀態以底線樣式標示。
 */
function TabBar({ activeTab, onChange }) {
  return (
    <div style={{
      display:      "flex",
      borderBottom: `2px solid ${D.border}`,
      overflowX:    "auto",
      overflowY:    "hidden",
      gap:          0,
    }}>
      {TABS.map(tab => {
        const active = tab.id === activeTab;
        return (
          <button
            key={tab.id}
            onClick={() => onChange(tab.id)}
            style={{
              padding:      "14px 22px",
              fontSize:     14,
              fontWeight:   active ? 700 : 500,
              color:        active ? D.blue : D.textSub,
              border:       "none",
              background:   "transparent",
              borderBottom: active ? `2px solid ${D.blue}` : "2px solid transparent",
              marginBottom: -2,
              cursor:       "pointer",
              whiteSpace:   "nowrap",
              transition:   "color 0.15s, border-color 0.15s",
            }}
            onMouseEnter={e => { if (!active) e.currentTarget.style.color = D.text; }}
            onMouseLeave={e => { if (!active) e.currentTarget.style.color = D.textSub; }}
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}

// ─── 總覽 Tab 內容（OverviewTab）────────────────────────────────────

/**
 * 總覽 Tab 的主要內容。
 * 包含：首條警示訊息、首段說明摘要、資料來源說明。
 * 其他內容（NutrientGrid、DualPanel）已在 ResultPanel 主體中渲染。
 */
function OverviewTab({ overviewVM, warnings, explanations, analysisNotes }) {
  const [notesOpen, setNotesOpen] = useState(false);

  const firstWarning = warnings?.[0];

  return (
    <div style={{ padding: "24px 0 8px" }}>
      {firstWarning && (
        <div style={{
          display:      "flex",
          alignItems:   "flex-start",
          gap:          10,
          padding:      "12px 16px",
          background:   D.amberLight,
          border:       `1px solid ${D.amberMid}`,
          borderRadius: D.r8,
          fontSize:     13,
          color:        D.amberText,
          marginBottom: 20,
          lineHeight:   1.6,
        }}>
          <span style={{ flexShrink: 0, fontWeight: 700 }}>⚠</span>
          <div style={{ flex: 1 }}>
            <span>{firstWarning.message}</span>
          </div>
          <button
            onClick={() => setNotesOpen(v => !v)}
            style={{
              background: "none", border: "none", cursor: "pointer",
              fontSize: 12, color: D.amber, whiteSpace: "nowrap", fontWeight: 600,
            }}
          >
            {notesOpen ? "收起" : "展開更多"}
          </button>
        </div>
      )}

      {explanations?.[0] && (
        <div style={{
          display:      "flex",
          alignItems:   "flex-start",
          gap:          14,
          padding:      "16px 20px",
          background:   D.cardBg,
          border:       `1px solid ${D.border}`,
          borderRadius: D.r12,
          marginBottom: 20,
          boxShadow:    D.shadowSm,
        }}>
          <div style={{
            width:          36,
            height:         36,
            borderRadius:   D.r8,
            background:     D.blueLight,
            display:        "flex",
            alignItems:     "center",
            justifyContent: "center",
            fontSize:       18,
            flexShrink:     0,
          }}>📋</div>
          <div>
            <div style={{ fontSize: 13, fontWeight: 600, color: D.text, marginBottom: 4 }}>總覽摘要</div>
            <p style={{ margin: 0, fontSize: 13, color: D.textSub, lineHeight: 1.65 }}>
              {explanations[0]}
            </p>
            <div style={{
              display:      "flex",
              gap:          20,
              marginTop:    12,
              paddingTop:   12,
              borderTop:    `1px solid ${D.borderLight}`,
              fontSize:     12,
              color:        D.textMuted,
            }}>
              <span><strong style={{ color: D.textSub }}>資料來源</strong>　台灣 FDA 食品資料庫</span>
              <span><strong style={{ color: D.textSub }}>每份參考量</strong>　100 g（可食部）</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function InfoIcon() {
  return (
    <svg width={14} height={14} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"
      style={{ color: D.textMuted }}>
      <circle cx={12} cy={12} r={10} />
      <line x1={12} y1={16} x2={12} y2={12} />
      <line x1={12} y1={8} x2="12.01" y2={8} />
    </svg>
  );
}

// ─── 主要展示元件（ResultPanel）──────────────────────────────────────

export function ResultPanel({
  tabs,         // Tab 設定陣列
  activeTab,    // 當前選中的 Tab id
  onTabChange,  // Tab 切換回呼
  headerVM,     // 標題區 ViewModel（名稱、評分、徽章、警示）
  overviewVM,   // 總覽 ViewModel（關鍵營養素、優缺點）
  contributionVM, // 評分分析 ViewModel（貢獻分解）
  explanationVM, // 詳細分析 ViewModel（說明段落）
  nutrientVM,   // 營養素 ViewModel（原始數值）
  integrationCode, // 食品整合編號（傳給 NutriLensTab 用）
  population,   // 族群（傳給 NutriLensTab 用）
}) {
  const gradeLetter = gradeLetterFromContract(headerVM.score.grade);

  return (
    <div style={{ fontFamily: "'PingFang TC', 'Noto Sans TC', 'Microsoft JhengHei', sans-serif" }}>
      <HeroSection
        headerVM={{ ...headerVM, score: { ...headerVM.score, rawValue: headerVM.score.rawValue } }}
        summaryText={explanationVM?.explanations?.[0] ?? ""}
      />

      <NutrientGrid
        highlights={overviewVM.highlights}
        contributions={overviewVM.topPositives}
      />

      <DualPanel
        topPositives={overviewVM.topPositives}
        topNegatives={overviewVM.topNegatives}
      />

      <div style={{
        background:   D.cardBg,
        border:       `1px solid ${D.border}`,
        borderRadius: D.r16,
        overflow:     "hidden",
        boxShadow:    D.shadowSm,
      }}>
        <TabBar activeTab={activeTab} onChange={onTabChange} />

        <div style={{ padding: "0 28px 28px" }}>
          {activeTab === "overview" && (
            <OverviewTab
              overviewVM={overviewVM}
              warnings={headerVM.warnings}
              explanations={explanationVM?.explanations}
              analysisNotes={explanationVM?.analysisNotes}
            />
          )}
          {activeTab === "contributions" && (
            <div style={{ paddingTop: 24 }}>
              <ResultContributionTab {...contributionVM} />
            </div>
          )}
          {activeTab === "nutrilens" && (
            <div style={{ paddingTop: 24 }}>
              <NutriLensTab integrationCode={integrationCode} population={population} />
            </div>
          )}
          {activeTab === "nutrients" && (
            <div style={{ paddingTop: 24 }}>
              <ResultNutrientTab {...nutrientVM} />
            </div>
          )}
          {activeTab === "explanation" && (
            <div style={{ paddingTop: 24 }}>
              <ResultExplanationTab {...explanationVM} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}