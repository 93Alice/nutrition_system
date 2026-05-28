/**
 * @file AssistantPanel.jsx
 * @description AI 營養助手面板元件。
 *
 * 版面結構：
 *   （無對話時）顯示 TaskCard（目標快速入口）+ WelcomeCard（歡迎引導）
 *   （有對話後）顯示對話歷史：
 *     - UserBubble（使用者訊息氣泡，靠右）
 *     - AssistantMessage（助手回覆，含多個子元件）
 *       ├── SummaryCard（核心建議摘要卡）
 *       ├── FoodRecommendations（推薦食品卡片網格）
 *       ├── RiskCard（品質警告區塊）
 *       └── FollowUpSection（追問建議晶片）
 *   TypingIndicator（助手思考中的動畫）
 *   InputBar（訊息輸入列）
 *   Disclaimer（免責聲明）
 *
 * Markdown 解析（parseMarkdown）：
 *   助手回覆為純文字，以自製的輕量 Markdown 解析器處理，
 *   支援：換行（\n）、清單項目（- 或 •）、粗體（**文字**）。
 *   使用輕量自製解析器而非引入 react-markdown，以控制 bundle 大小。
 *
 * 追問分組（FollowUpSection）：
 *   後端提供的追問建議依關鍵字分組（比較/換別的/針對目標/便宜替代），
 *   讓使用者快速找到相關的下一步問題。
 *
 * 食品推薦展示（FoodRecommendations）：
 *   最多顯示 5 張食品卡（FoodCard），超過 5 張時顯示「展開更多」按鈕。
 *   點擊食品卡或「看詳細分析」按鈕後呼叫 onSelectFood，
 *   切換到食品查詢 Tab 查看完整分析。
 */

import { useState, useRef } from "react";
import { useAssistant } from "../../hooks/useAssistant.js";
import botAvatarUrl from "../../assets/bot-avatar.svg";

// ─── 顏色常數（AssistantPanel 專用） ──────────────────────────────────
const C = {
  brand:       "#2563EB",
  brandDark:   "#1D4ED8",
  brandLight:  "#EFF6FF",
  brandMid:    "#DBEAFE",

  green:       "#059669",
  greenLight:  "#ECFDF5",
  greenMid:    "#A7F3D0",
  greenDark:   "#065F46",

  amber:       "#D97706",
  amberLight:  "#FFFBEB",
  amberMid:    "#FDE68A",
  amberDark:   "#92400E",

  red:         "#DC2626",
  redLight:    "#FEF2F2",
  redMid:      "#FECACA",

  bg:          "#F8FAFC",
  surface:     "#FFFFFF",
  border:      "#E2E8F0",
  borderLight: "#F1F5F9",
  text:        "#0F172A",
  textSub:     "#475569",
  textMuted:   "#94A3B8",

  shadow:      "0 1px 4px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
  shadowMd:    "0 4px 16px rgba(0,0,0,0.08), 0 2px 6px rgba(0,0,0,0.04)",
  shadowLg:    "0 8px 32px rgba(0,0,0,0.10), 0 4px 12px rgba(0,0,0,0.06)",

  r8:  8,
  r12: 12,
  r16: 16,
  r20: 20,
  r999: 999,
};

// ─── 目標快速入口卡（TaskCard）─────────────────────────────────────────

/**
 * 首頁（無對話時）顯示的四個常見目標入口卡。
 * 每張卡對應一個預設 prompt（如「我想減脂，推薦飽足感高且熱量低的食物」），
 * 點擊後自動傳送該 prompt 開始對話。
 */
const TASK_CARDS = [
  {
    icon:   "🌿",
    title:  "減脂怎麼吃",
    desc:   "低熱量、高飽足，打造健康體態",
    color:  C.green,
    bg:     C.greenLight,
    border: C.greenMid,
    prompt: "我想減脂，推薦飽足感高且熱量低的食物",
  },
  {
    icon:   "💪",
    title:  "增肌怎麼吃",
    desc:   "高蛋白、足夠熱量，支持肌肉成長",
    color:  C.brand,
    bg:     C.brandLight,
    border: C.brandMid,
    prompt: "我在健身增肌，推薦高蛋白食物",
  },
  {
    icon:   "🩺",
    title:  "控糖飲食",
    desc:   "穩定血糖、均衡營養，吃得安心",
    color:  C.amber,
    bg:     C.amberLight,
    border: C.amberMid,
    prompt: "我需要控制血糖，推薦低糖低升糖的食物",
  },
  {
    icon:   "🍱",
    title:  "外食替代建議",
    desc:   "聰明替換、減少負擔，吃得更健康",
    color:  "#7C3AED",
    bg:     "#F5F3FF",
    border: "#DDD6FE",
    prompt: "外食的時候怎麼選比較健康？推薦替代方案",
  },
];

const EXAMPLE_PROMPTS = [
  "今天早餐怎麼搭比較好？",
  "高蛋白又不會太油的選擇有哪些？",
  "控糖時可以吃哪些主食？",
];

const FOLLOWUP_GROUPS = [
  { label: "進一步比較",       icon: "⚖️",  keywords: ["比較", "差異", "vs"] },
  { label: "換別的推薦",       icon: "🔄",  keywords: ["換", "其他", "替代"] },
  { label: "針對目標調整",     icon: "🎯",  keywords: ["目標", "調整", "族群"] },
  { label: "看更便宜 / 更方便取得的替代品", icon: "🛒", keywords: ["便宜", "方便", "取得"] },
];

// ─── Markdown 解析 ──────────────────────────────────────────────────────

/**
 * 將後端回傳的純文字轉換為 React JSX 元素。
 * 支援格式：
 *   - 空行 → 垂直間距
 *   - "- " 或 "• " 開頭 → 列表項目（綠色圓點）
 *   - 其他 → 一般段落
 * 各行內支援 **粗體** 語法（inlineMd 處理）。
 */
function parseMarkdown(text) {
  const lines = text.split("\n");
  const elements = [];
  let key = 0;

  for (const line of lines) {
    if (line === "") {
      elements.push(<div key={key++} style={{ height: 6 }} />);
    } else if (line.startsWith("- ") || line.startsWith("• ")) {
      elements.push(
        <div key={key++} style={{ display: "flex", gap: 8, margin: "3px 0", lineHeight: 1.6 }}>
          <span style={{ color: C.green, flexShrink: 0, marginTop: 2 }}>•</span>
          <span>{inlineMd(line.slice(2))}</span>
        </div>,
      );
    } else {
      elements.push(
        <p key={key++} style={{ margin: "3px 0", lineHeight: 1.65 }}>
          {inlineMd(line)}
        </p>,
      );
    }
  }
  return <>{elements}</>;
}

/** 解析行內 **粗體** 語法，回傳 React 節點陣列 */
function inlineMd(text) {
  const parts = text.split(/(\*\*[^*]+\*\*)/);
  return parts.map((p, i) =>
    p.startsWith("**") && p.endsWith("**")
      ? <strong key={i} style={{ fontWeight: 600 }}>{p.slice(2, -2)}</strong>
      : p,
  );
}

function parseSummaryFromReply(reply) {
  const lines = reply.split("\n").filter(l => l.trim());
  return {
    overview: lines[0] ?? "",
    body: lines.slice(1).join("\n"),
  };
}

const GRADE_CFG = {
  A: { color: C.green,  bg: C.greenLight,  border: C.greenMid,  label: "優質" },
  B: { color: C.brand,  bg: C.brandLight,  border: C.brandMid,  label: "良好" },
  C: { color: C.amber,  bg: C.amberLight,  border: C.amberMid,  label: "普通" },
  D: { color: C.red,    bg: C.redLight,    border: C.redMid,    label: "偏低" },
};
function gradeCfg(grade) {
  return GRADE_CFG[grade?.charAt(0)] ?? GRADE_CFG.D;
}


function TaskCard({ card, onSelect }) {
  const [hovered, setHovered] = useState(false);
  return (
    <button
      onClick={() => onSelect(card.prompt)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        flex:          1,
        minWidth:      160,
        display:       "flex",
        flexDirection: "column",
        alignItems:    "flex-start",
        gap:           10,
        padding:       "18px 20px",
        background:    hovered ? card.bg : C.surface,
        border:        `1.5px solid ${hovered ? card.color : C.border}`,
        borderRadius:  C.r16,
        cursor:        "pointer",
        textAlign:     "left",
        transition:    "all 0.18s ease",
        boxShadow:     hovered ? C.shadowMd : C.shadow,
        transform:     hovered ? "translateY(-2px)" : "none",
      }}
    >
      <div style={{
        width:          42,
        height:         42,
        borderRadius:   C.r12,
        background:     card.bg,
        border:         `1.5px solid ${card.border}`,
        display:        "flex",
        alignItems:     "center",
        justifyContent: "center",
        fontSize:       22,
      }}>
        {card.icon}
      </div>
      <div>
        <div style={{ fontSize: 15, fontWeight: 700, color: C.text, marginBottom: 3 }}>
          {card.title}
        </div>
        <div style={{ fontSize: 12, color: C.textMuted, lineHeight: 1.5 }}>
          {card.desc}
        </div>
      </div>
      <div style={{
        alignSelf:  "flex-end",
        marginTop:  "auto",
        fontSize:   13,
        color:      hovered ? card.color : C.textMuted,
        transition: "color 0.15s",
      }}>
        →
      </div>
    </button>
  );
}

function WelcomeCard({ examples, onSelect }) {
  return (
    <div style={{
      background:   `linear-gradient(135deg, ${C.brandLight} 0%, ${C.greenLight} 100%)`,
      border:       `1px solid ${C.brandMid}`,
      borderRadius: C.r16,
      padding:      "28px 32px",
      display:      "flex",
      gap:          32,
      alignItems:   "center",
      flexWrap:     "wrap",
    }}>
<img
  src={botAvatarUrl}
  alt="AI 營養助手"
  style={{
    width: 72, height: 72, borderRadius: "50%",
    flexShrink: 0, display: "block", boxShadow: C.shadowMd,
  }}
/>

      <div style={{ flex: 1, minWidth: 240 }}>
        <div style={{ fontSize: 18, fontWeight: 700, color: C.brand, marginBottom: 4 }}>
          你好！我是你的 AI 營養助手 🌿
        </div>
        <div style={{ fontSize: 13, color: C.textSub, lineHeight: 1.65, marginBottom: 14 }}>
          我會依據台灣食品資料庫與營養標準，提供你安全、可信賴的飲食建議。
          你可以先試著問我以下問題，或直接輸入你的飲食目標與情境喔！
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {examples.map((ex, i) => (
            <button
              key={i}
              onClick={() => onSelect(ex)}
              style={{
                fontSize:     12,
                padding:      "7px 14px",
                borderRadius: C.r999,
                background:   "rgba(255,255,255,0.8)",
                border:       `1px solid ${C.brandMid}`,
                color:        C.brand,
                cursor:       "pointer",
                fontWeight:   500,
                transition:   "all 0.15s",
                backdropFilter: "blur(4px)",
              }}
              onMouseEnter={e => {
                e.currentTarget.style.background = C.surface;
                e.currentTarget.style.boxShadow = C.shadow;
              }}
              onMouseLeave={e => {
                e.currentTarget.style.background = "rgba(255,255,255,0.8)";
                e.currentTarget.style.boxShadow = "none";
              }}
            >
              {ex}
            </button>
          ))}
        </div>
      </div>

      <div style={{
        fontSize:   80,
        lineHeight: 1,
        userSelect: "none",
        flexShrink: 0,
        opacity:    0.85,
      }}>
        🥗
      </div>
    </div>
  );
}

function EmptyState({ onSend }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        {TASK_CARDS.map((card) => (
          <TaskCard key={card.title} card={card} onSelect={onSend} />
        ))}
      </div>

      <WelcomeCard examples={EXAMPLE_PROMPTS} onSelect={onSend} />
    </div>
  );
}

function SummaryCard({ reply }) {
  const { overview } = parseSummaryFromReply(reply);

  return (
    <div style={{
      background:   C.surface,
      border:       `1px solid ${C.border}`,
      borderRadius: C.r16,
      overflow:     "hidden",
      boxShadow:    C.shadow,
    }}>
      <div style={{
        display:      "flex",
        alignItems:   "center",
        gap:          10,
        padding:      "14px 20px",
        background:   `linear-gradient(90deg, ${C.brandLight}, ${C.surface})`,
        borderBottom: `1px solid ${C.border}`,
      }}>
<img
  src={botAvatarUrl}
  alt="AI 助手"
  style={{
    width:        28,
    height:       28,
    borderRadius: "50%",
    flexShrink:   0,
    display:      "block",
  }}
/>
        <span style={{ fontSize: 14, fontWeight: 700, color: C.text }}>AI 營養助手</span>
        <span style={{
          marginLeft:   "auto",
          fontSize:     11,
          padding:      "3px 10px",
          borderRadius: C.r999,
          background:   C.greenLight,
          color:        C.green,
          border:       `1px solid ${C.greenMid}`,
          fontWeight:   600,
        }}>
          ✓ 基於 LLM 生成的建議 · 個人化回應
        </span>
      </div>

      {/* Two-point summary row */}
      <div style={{
        display:  "flex",
        gap:      1,
        padding:  "16px 20px",
        flexWrap: "wrap",
      }}>
        <SummaryPoint
          icon="🎯"
          title="核心建議"
          desc={overview || "優先選擇低脂高蛋白食物，搭配蔬菜與全穀，有助控制熱量並提升飽足感，以原型食物為主，減少加工品攝取。"}
          color={C.green}
          bg={C.greenLight}
        />
        <SummaryPoint
          icon="💡"
          title="一句提醒"
          desc="均衡搭配、適量攝取，持續才是健康的關鍵！"
          color={C.amber}
          bg={C.amberLight}
        />
      </div>
    </div>
  );
}

function SummaryPoint({ icon, title, desc, color, bg }) {
  return (
    <div style={{
      flex:         1,
      minWidth:     200,
      padding:      "14px 16px",
      background:   bg,
      borderRadius: C.r12,
      margin:       4,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 7, marginBottom: 6 }}>
        <span style={{ fontSize: 18 }}>{icon}</span>
        <span style={{ fontSize: 12, fontWeight: 700, color, letterSpacing: "0.02em" }}>{title}</span>
      </div>
      <p style={{ margin: 0, fontSize: 12, color: C.textSub, lineHeight: 1.65 }}>{desc}</p>
    </div>
  );
}




function FoodCard({ food, onSelectFood }) {
  const [hovered, setHovered] = useState(false);
  const cfg = gradeCfg(food.grade);

  const tags = food.key_benefit
    ? food.key_benefit.split(/[、，,]/g).slice(0, 3).map(t => t.trim()).filter(Boolean)
    : [];

  return (
    <div style={{
      display:       "flex",
      flexDirection: "column",
      gap:           12,
      padding:       "16px",
      background:    hovered ? cfg.bg : C.surface,
      border:        `1.5px solid ${hovered ? cfg.color : C.border}`,
      borderRadius:  C.r16,
      cursor:        "pointer",
      transition:    "all 0.18s ease",
      boxShadow:     hovered ? C.shadowMd : C.shadow,
      transform:     hovered ? "translateY(-2px)" : "none",
    }}
      onClick={() => onSelectFood(food.integration_code)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <div style={{ display: "flex", alignItems: "flex-start", gap: 10 }}>
        <div style={{
          width:          40,
          height:         40,
          borderRadius:   "50%",
          background:     cfg.bg,
          border:         `2px solid ${cfg.border}`,
          display:        "flex",
          alignItems:     "center",
          justifyContent: "center",
          fontSize:       18,
          fontWeight:     800,
          color:          cfg.color,
          flexShrink:     0,
        }}>
          {food.grade?.charAt(0) ?? "C"}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 14, fontWeight: 700, color: C.text, lineHeight: 1.3, marginBottom: 2 }}>
            {food.name_zh}
          </div>
          <div style={{ fontSize: 11, color: C.textMuted }}>
            {food.category_name ?? ""}
          </div>
        </div>
      </div>

      <div style={{ textAlign: "center" }}>
        <div style={{ fontSize: 11, color: C.textMuted, marginBottom: 2 }}>{cfg.label}</div>
        <div style={{ fontSize: 30, fontWeight: 800, color: cfg.color, lineHeight: 1 }}>
          {Math.round(food.score)}
        </div>
        <div style={{ fontSize: 11, color: C.textMuted }}>/100</div>
      </div>

      <div style={{ display: "flex", gap: 4, flexWrap: "wrap", justifyContent: "center" }}>
        {tags.length > 0
          ? tags.map((tag, i) => (
            <span key={i} style={{
              fontSize:     11,
              padding:      "3px 8px",
              borderRadius: C.r999,
              background:   cfg.bg,
              color:        cfg.color,
              border:       `1px solid ${cfg.border}`,
              fontWeight:   600,
            }}>
              {tag}
            </span>
          ))
          : (
            <span style={{
              fontSize: 11, padding: "3px 8px", borderRadius: C.r999,
              background: C.brandLight, color: C.brand, border: `1px solid ${C.brandMid}`,
            }}>
              {`評分 ${Math.round(food.score)}/100`}
            </span>
          )
        }
      </div>

      <button
        onClick={e => { e.stopPropagation(); onSelectFood(food.integration_code); }}
        style={{
          width:        "100%",
          padding:      "8px",
          background:   hovered ? cfg.color : C.surface,
          color:        hovered ? "#fff" : cfg.color,
          border:       `1.5px solid ${cfg.color}`,
          borderRadius: C.r8,
          fontSize:     12,
          fontWeight:   600,
          cursor:       "pointer",
          transition:   "all 0.15s",
        }}
      >
        看詳細分析
      </button>
    </div>
  );
}

function FoodRecommendations({ foods, onSelectFood, total }) {
  const [expanded, setExpanded] = useState(false);
  const visible = expanded ? foods : foods.slice(0, 5);

  if (!foods || foods.length === 0) return null;

  return (
    <div>
      <div style={{
        display:      "flex",
        alignItems:   "center",
        gap:          8,
        marginBottom: 12,
      }}>
        <span style={{ fontSize: 16 }}>🏆</span>
        <span style={{ fontSize: 15, fontWeight: 700, color: C.text }}>
          推薦食品（依營養適合度排序）
        </span>
        <div style={{
          width:          18,
          height:         18,
          borderRadius:   "50%",
          background:     C.brandLight,
          border:         `1px solid ${C.brandMid}`,
          display:        "flex",
          alignItems:     "center",
          justifyContent: "center",
          fontSize:       10,
          color:          C.brand,
          cursor:         "help",
          flexShrink:     0,
        }}
          title="評分標準：以你的目標為依據的綜合分數（滿分 100）"
        >
          ?
        </div>
        <span style={{
          marginLeft:   "auto",
          fontSize:     11,
          color:        C.textMuted,
        }}>
          評分標準：以你的目標為依據的綜合分數（滿分 100）
        </span>
      </div>

      <div style={{
        display:             "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))",
        gap:                 12,
      }}>
        {visible.map((food) => (
          <FoodCard key={food.integration_code} food={food} onSelectFood={onSelectFood} />
        ))}
      </div>

      {foods.length > 5 && (
        <button
          onClick={() => setExpanded(v => !v)}
          style={{
            display:      "flex",
            alignItems:   "center",
            justifyContent: "center",
            gap:          6,
            width:        "100%",
            marginTop:    12,
            padding:      "10px",
            background:   "transparent",
            border:       `1px solid ${C.border}`,
            borderRadius: C.r8,
            fontSize:     13,
            color:        C.brand,
            cursor:       "pointer",
            fontWeight:   500,
            transition:   "background 0.15s",
          }}
          onMouseEnter={e => e.currentTarget.style.background = C.brandLight}
          onMouseLeave={e => e.currentTarget.style.background = "transparent"}
        >
          {expanded
            ? "收起"
            : `展開更多推薦（共 ${foods.length} 項）`}
          <span style={{ fontSize: 10 }}>{expanded ? "▲" : "▼"}</span>
        </button>
      )}
    </div>
  );
}


function RiskCard({ warnings }) {
  const [expanded, setExpanded] = useState(false);
  if (!warnings || warnings.length === 0) return null;

  const visible = expanded ? warnings : warnings.slice(0, 2);

  return (
    <div style={{
      background:   C.amberLight,
      border:       `1px solid ${C.amberMid}`,
      borderRadius: C.r12,
      overflow:     "hidden",
    }}>
      <div style={{
        display:        "flex",
        alignItems:     "center",
        justifyContent: "space-between",
        padding:        "12px 16px",
        borderBottom:   expanded ? `1px solid ${C.amberMid}` : "none",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13, fontWeight: 700, color: C.amberDark }}>
          <span>⚠️</span>
          <span>風險與注意事項</span>
        </div>
        {warnings.length > 2 && (
          <button
            onClick={() => setExpanded(v => !v)}
            style={{
              background:   "none",
              border:       "none",
              cursor:       "pointer",
              fontSize:     11,
              color:        C.amber,
              fontWeight:   600,
              display:      "flex",
              alignItems:   "center",
              gap:          4,
            }}
          >
            {expanded ? "收起" : "展開更多"} <span style={{ fontSize: 9 }}>{expanded ? "▲" : "▼"}</span>
          </button>
        )}
      </div>

      <div style={{ padding: "10px 16px", display: "flex", flexDirection: "column", gap: 6 }}>
        {visible.map((w, i) => (
          <div key={i} style={{
            display:    "flex",
            gap:        8,
            fontSize:   12,
            color:      C.amberDark,
            lineHeight: 1.65,
          }}>
            <span style={{ flexShrink: 0, marginTop: 1 }}>
              {w.startsWith("ℹ") ? "ℹ" : "⚠"}
            </span>
            <span>{w.replace(/^[ℹ⚠️⚠]\s*/, "")}</span>
          </div>
        ))}
      </div>

      <div style={{
        margin:       "0 12px 12px",
        padding:      "10px 14px",
        background:   "#FFFDF5",
        border:       `1px solid ${C.amberMid}`,
        borderRadius: C.r8,
        display:      "flex",
        gap:          8,
        fontSize:     12,
        color:        C.amberDark,
        lineHeight:   1.6,
      }}>
        <span style={{ flexShrink: 0 }}>💡</span>
        <span>
          若有運動習慣，可適度增加蛋白質攝取並分散到三餐，有助於肌肉修復與飽足感。
        </span>
      </div>
    </div>
  );
}


function FollowUpSection({ suggestions, onSelect }) {
  if (!suggestions || suggestions.length === 0) return null;

  const categorized = FOLLOWUP_GROUPS.map(group => ({
    ...group,
    chips: suggestions.filter(s =>
      group.keywords.some(kw => s.includes(kw)),
    ),
  }));
  const categorizedChips = new Set(categorized.flatMap(g => g.chips));
  const uncategorized = suggestions.filter(s => !categorizedChips.has(s));

  const hasCategories = categorized.some(g => g.chips.length > 0);

  return (
    <div style={{
      background:   C.surface,
      border:       `1px solid ${C.border}`,
      borderRadius: C.r12,
      padding:      "14px 16px",
    }}>
      {hasCategories ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {categorized.filter(g => g.chips.length > 0).map((group) => (
            <div key={group.label}>
              <div style={{
                display:      "flex",
                alignItems:   "center",
                gap:          6,
                marginBottom: 6,
                fontSize:     12,
                fontWeight:   600,
                color:        C.textSub,
              }}>
                <span>{group.icon}</span>
                <span>{group.label}</span>
              </div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {group.chips.map((s, i) => (
                  <FollowUpChip key={i} text={s} onSelect={onSelect} />
                ))}
              </div>
            </div>
          ))}
          {uncategorized.length > 0 && (
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {uncategorized.map((s, i) => (
                <FollowUpChip key={i} text={s} onSelect={onSelect} />
              ))}
            </div>
          )}
        </div>
      ) : (
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {suggestions.map((s, i) => (
            <FollowUpChip key={i} text={s} onSelect={onSelect} />
          ))}
        </div>
      )}
    </div>
  );
}

function FollowUpChip({ text, onSelect }) {
  return (
    <button
      onClick={() => onSelect(text)}
      style={{
        fontSize:     12,
        padding:      "7px 14px",
        borderRadius: C.r999,
        background:   C.brandLight,
        border:       `1px solid ${C.brandMid}`,
        color:        C.brand,
        cursor:       "pointer",
        fontWeight:   500,
        transition:   "all 0.12s",
        lineHeight:   1.4,
      }}
      onMouseEnter={e => {
        e.currentTarget.style.background = C.brand;
        e.currentTarget.style.color = "#fff";
      }}
      onMouseLeave={e => {
        e.currentTarget.style.background = C.brandLight;
        e.currentTarget.style.color = C.brand;
      }}
    >
      {text}
    </button>
  );
}


function UserBubble({ content }) {
  return (
    <div style={{ display: "flex", justifyContent: "flex-end" }}>
      <div style={{
        maxWidth:     "70%",
        background:   C.brand,
        color:        "#fff",
        borderRadius: `${C.r16}px ${C.r16}px ${C.r8}px ${C.r16}px`,
        padding:      "12px 16px",
        fontSize:     14,
        lineHeight:   1.6,
        wordBreak:    "break-word",
        boxShadow:    C.shadow,
      }}>
        {content}
      </div>
    </div>
  );
}

// ─── 助手訊息元件（AssistantMessage）──────────────────────────────────

/**
 * 助手回覆訊息的複合元件。
 * 依回覆類型選擇不同的渲染方式：
 *   - 歡迎訊息（無 intent、無食品）→ 漸層歡迎卡
 *   - 正常推薦回覆 → SummaryCard + FoodRecommendations + RiskCard + FollowUpSection
 */
function AssistantMessage({ item, onSelectFood, onFollowUp }) {
  const isWelcome = !item.intent && (!item.foods || item.foods.length === 0)
    && item.followUps && item.followUps.length > 0 && !item.qualityWarnings?.length;

  if (isWelcome) {
    return (
      <div style={{
        background:   `linear-gradient(135deg, ${C.brandLight} 0%, ${C.greenLight} 100%)`,
        border:       `1px solid ${C.brandMid}`,
        borderRadius: C.r16,
        padding:      "24px 28px",
        display:      "flex",
        gap:          24,
        alignItems:   "center",
        flexWrap:     "wrap",
      }}>
<img
  src={botAvatarUrl}
  alt="AI 助手"
  style={{
    width: 60, height: 60, borderRadius: "50%",
    flexShrink: 0, display: "block",
  }}
/>
        <div style={{ flex: 1, minWidth: 200 }}>
          <div style={{ fontSize: 15, color: C.textSub, lineHeight: 1.65, marginBottom: 12 }}>
            {parseMarkdown(item.content)}
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {item.followUps.map((s, i) => (
              <FollowUpChip key={i} text={s} onSelect={onFollowUp} />
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <SummaryCard reply={item.content} />

      {item.foods && item.foods.length > 0 && (
        <FoodRecommendations
          foods={item.foods}
          onSelectFood={onSelectFood}
          total={item.foods.length}
        />
      )}

      {item.qualityWarnings && item.qualityWarnings.length > 0 && (
        <RiskCard warnings={item.qualityWarnings} />
      )}

      {item.followUps && item.followUps.length > 0 && (
        <FollowUpSection suggestions={item.followUps} onSelect={onFollowUp} />
      )}
    </div>
  );
}


function TypingIndicator() {
  return (
    <div style={{
      display:      "flex",
      alignItems:   "center",
      gap:          10,
      padding:      "14px 18px",
      background:   C.surface,
      border:       `1px solid ${C.border}`,
      borderRadius: C.r16,
      width:        "fit-content",
    }}>
<img
  src={botAvatarUrl}
  alt="AI 助手"
  style={{
    width: 28, height: 28, borderRadius: "50%",
    flexShrink: 0, display: "block",
  }}
/>
      <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
        <style>{`
          @keyframes assistant-dot {
            0%,80%,100% { opacity:.25; transform:scale(0.85); }
            40%         { opacity:1;   transform:scale(1.1); }
          }
        `}</style>
        {[0, 1, 2].map(i => (
          <div key={i} style={{
            width:        8,
            height:       8,
            borderRadius: "50%",
            background:   C.brand,
            animation:    `assistant-dot 1.2s ease-in-out ${i * 0.2}s infinite`,
          }} />
        ))}
      </div>
      <span style={{ fontSize: 12, color: C.textMuted }}>AI 助手分析中...</span>
    </div>
  );
}

/**
 * 訊息輸入列元件。
 * 功能：
 *   - 多行文字輸入（textarea，最高 120px，超過可捲動）
 *   - Enter 傳送，Shift+Enter 換行
 *   - 傳送中（loading=true）顯示載入圖示，禁用按鈕
 *   - 空白訊息不可傳送
 *   - 傳送後自動清空並重置 textarea 高度
 */
function InputBar({ onSend, loading }) {
  const [text, setText] = useState("");
  const textareaRef = useRef(null);

  const canSend = text.trim() && !loading;

  const handleSend = () => {
    if (!canSend) return;
    onSend(text.trim());
    setText("");
    if (textareaRef.current) textareaRef.current.style.height = "auto";
    textareaRef.current?.focus();
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div style={{
      display:      "flex",
      alignItems:   "flex-end",
      gap:          10,
      padding:      "14px 16px",
      borderTop:    `1px solid ${C.border}`,
      background:   C.surface,
      flexShrink:   0,
    }}>
      <button style={{
        background: "none", border: "none", cursor: "pointer",
        color: C.textMuted, fontSize: 18, padding: "4px", flexShrink: 0,
        marginBottom: 4,
      }}>
        📎
      </button>

      <div style={{
        flex:         1,
        background:   C.bg,
        border:       `1.5px solid ${C.border}`,
        borderRadius: C.r12,
        padding:      "10px 14px",
        display:      "flex",
        alignItems:   "flex-end",
        gap:          8,
        transition:   "border-color 0.15s",
      }}
        onFocusCapture={e => e.currentTarget.style.borderColor = C.brand}
        onBlurCapture={e => e.currentTarget.style.borderColor = C.border}
      >
        <textarea
          ref={textareaRef}
          value={text}
          onChange={e => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="輸入你的飲食目標或問題...（Enter 送出・Shift+Enter 換行）"
          rows={1}
          style={{
            flex:       1,
            resize:     "none",
            border:     "none",
            outline:    "none",
            background: "transparent",
            fontSize:   14,
            color:      C.text,
            lineHeight: 1.6,
            fontFamily: "inherit",
            maxHeight:  120,
            overflowY:  "auto",
          }}
          onInput={e => {
            e.target.style.height = "auto";
            e.target.style.height = `${Math.min(e.target.scrollHeight, 120)}px`;
          }}
        />
      </div>

      <button
        onClick={handleSend}
        disabled={!canSend}
        style={{
          width:          44,
          height:         44,
          borderRadius:   "50%",
          background:     canSend ? C.brand : C.border,
          border:         "none",
          display:        "flex",
          alignItems:     "center",
          justifyContent: "center",
          cursor:         canSend ? "pointer" : "not-allowed",
          transition:     "all 0.15s",
          flexShrink:     0,
          boxShadow:      canSend ? `0 2px 8px ${C.brand}44` : "none",
        }}
        onMouseEnter={e => { if (canSend) e.currentTarget.style.background = C.brandDark; }}
        onMouseLeave={e => { if (canSend) e.currentTarget.style.background = C.brand; }}
      >
        {loading
          ? <span style={{ fontSize: 16 }}>⏳</span>
          : <span style={{ color: "#fff", fontSize: 18 }}>✈</span>
        }
      </button>
    </div>
  );
}


function Disclaimer() {
  return (
    <div style={{
      display:        "flex",
      alignItems:     "center",
      justifyContent: "center",
      gap:            6,
      padding:        "8px 16px",
      fontSize:       11,
      color:          C.green,
      background:     C.greenLight,
      borderTop:      `1px solid ${C.greenMid}`,
      flexShrink:     0,
    }}>
      <span style={{ fontSize: 14 }}>🛡</span>
      本服務內容僅供參考，不能取代專業醫療建議。如有特殊疾病或飲食需求，請諮詢專業人員。
    </div>
  );
}


export function AssistantPanel({ onSelectFood, population = "", style = {} }) {
  const {
    displayItems,
    loading,
    error,
    scrollRef,
    sendMessage,
    clearHistory,
  } = useAssistant({ population });

  const hasUserMessages = displayItems.some(item => item.role === "user");

  return (
    <div style={{
      display:       "flex",
      flexDirection: "column",
      background:    C.surface,
      border:        `1px solid ${C.border}`,
      borderRadius:  C.r16,
      overflow:      "hidden",
      boxShadow:     C.shadowLg,
      fontFamily:    "'PingFang TC', 'Noto Sans TC', 'Microsoft JhengHei', sans-serif",
      ...style,
    }}>

      {!hasUserMessages && (
        <div style={{
          padding:      "32px 32px 24px",
          background:   C.bg,
          borderBottom: `1px solid ${C.border}`,
        }}>
          <div style={{ marginBottom: 20 }}>
            <h2 style={{ margin: "0 0 4px", fontSize: 28, fontWeight: 800, color: C.text }}>
              AI 營養助手
            </h2>
            <p style={{ margin: 0, fontSize: 13, color: C.textSub }}>
              根據你的飲食目標，提供食品建議、替代方案與營養解讀
            </p>
          </div>

          <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
            {TASK_CARDS.map(card => (
              <TaskCard key={card.title} card={card} onSelect={sendMessage} />
            ))}
          </div>
        </div>
      )}

      <div style={{
        flex:          1,
        overflowY:     "auto",
        padding:       hasUserMessages ? "20px 24px" : "20px 32px",
        display:       "flex",
        flexDirection: "column",
        gap:           20,
        minHeight:     0,
        maxHeight:     hasUserMessages ? "none" : 420,
      }}>
        {displayItems.map((item, i) =>
          item.role === "user"
            ? <UserBubble key={i} content={item.content} />
            : (
              <AssistantMessage
                key={i}
                item={item}
                onSelectFood={onSelectFood}
                onFollowUp={sendMessage}
              />
            ),
        )}

        {loading && <TypingIndicator />}

        {error && (
          <div style={{
            padding:      "12px 16px",
            background:   C.redLight,
            border:       `1px solid ${C.redMid}`,
            borderRadius: C.r8,
            fontSize:     13,
            color:        C.red,
          }}>
            ⚠ {error}
          </div>
        )}

        <div ref={scrollRef} />
      </div>

     <InputBar onSend={sendMessage} loading={loading} />

      <Disclaimer />
    </div>
  );
}