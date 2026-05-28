import { useState, useRef, useEffect } from "react";
import { useTopFoods } from "../../hooks/useTopFoods.js";
import { colors, typography, spacing, radii, borders } from "../../theme/tokens.js";

/**
 * @file TopFoodsPanel.jsx
 * @description Top N 食品排行榜主面板元件。
 *
 * 版面結構：
 *   PageHeader（標題與當前排行指標說明）
 *   FilterBar（篩選工具列：排行指標 / 食品分類 / 族群方案 / 乾燥食品開關 / 顯示筆數）
 *   ResultSection（排行榜結果）
 *   ├── PodiumCard（前 3 名：獎台卡片，第 1 名獨立顯示，2、3 名並排）
 *   └── ListRow（第 4 名以後：列表行）
 *
 * 篩選器 Modal 設計：
 *   FilterBar 內的各篩選器（排行指標、食品分類、族群）點擊後顯示 Modal，
 *   Modal 關閉後更新對應的 params 狀態，觸發 useTopFoods 重新請求。
 *
 * 排行審計資訊（AuditBar）：
 *   顯示此次排行共評估幾筆食品，以及各種過濾機制的說明。
 *   預設折疊，點擊「排行依據說明」展開詳細資訊，
 *   目標是讓使用者信任排行榜的資料品質。
 *
 * 乾燥食品說明：
 *   乾燥食品（如魚乾、肉乾）因為水分流失，每 100g 的蛋白質等數值
 *   遠高於同類生鮮食品，若不排除會佔據排行榜前幾名，
 *   誤導使用者認為它們是最佳選擇。預設開啟排除。
 */


// ─── 設計系統色彩（TopFoodsPanel 專用） ──────────────────────────────
// 此頁面色彩與 tokens.js 有部分重疊但不完全相同，
// 因排行榜需要更多色彩變體（深色文字、輔助背景色等），
// 故在元件內部維護獨立的色彩物件。
const D = {
  blue:        "#2563EB",
  blueDark:    "#1D4ED8",
  blueLight:   "#EFF6FF",
  blueMid:     "#DBEAFE",

  green:       "#059669",
  greenLight:  "#ECFDF5",
  greenMid:    "#A7F3D0",
  greenDark:   "#065F46",

  amber:       "#D97706",
  amberLight:  "#FFFBEB",
  amberMid:    "#FDE68A",

  red:         "#DC2626",
  redLight:    "#FEF2F2",

  bg:          "#F1F5F9",
  surface:     "#FFFFFF",
  border:      "#E2E8F0",
  borderLight: "#F1F5F9",
  text:        "#0F172A",
  textSub:     "#475569",
  textMuted:   "#94A3B8",

  shadowSm:  "0 1px 4px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
  shadowMd:  "0 4px 16px rgba(0,0,0,0.08), 0 2px 6px rgba(0,0,0,0.04)",
  shadowLg:  "0 8px 32px rgba(0,0,0,0.10), 0 4px 12px rgba(0,0,0,0.06)",

  r6:   6,
  r8:   8,
  r12:  12,
  r16:  16,
  r999: 999,
};

// ─── 排行等級對應設定 ─────────────────────────────────────────────────
// 與 tokens.js 的 variantTokens 語意相同，但色碼使用 D 物件內的值
const GRADE_CFG = {
  A:  { color: D.green,  bg: D.greenLight,  border: D.greenMid,  label: "優秀" },
  B:  { color: D.blue,   bg: D.blueLight,   border: D.blueMid,   label: "良好" },
  C:  { color: D.amber,  bg: D.amberLight,  border: D.amberMid,  label: "普通" },
  D:  { color: D.red,    bg: D.redLight,    border: "#FECACA",   label: "偏低" },
};
function gradeCfg(grade) {
  const letter = grade?.charAt(0) ?? "D";
  return GRADE_CFG[letter] ?? GRADE_CFG.D;
}

// ─── 排行指標選項 ──────────────────────────────────────────────────────
/**
 * 排行指標分組：綜合評估 / 正向營養 / 限制型目標。
 * 此陣列是前端的備用設定，實際選項由後端 getAvailableMetrics() 提供；
 * 若後端回傳空陣列，前端才使用此靜態設定。
 */
const METRIC_GROUPS = [
  {
    label: "綜合評估",
    icon: "📋",
    items: [
      { value: "score", label: "營養評分", desc: "依整體營養表現計算，綜合評估各項營養素的均衡程度" },
    ],
  },
  {
    label: "正向營養",
    icon: "💪",
    items: [
      { value: "protein",   label: "高蛋白",   desc: "蛋白質含量越高，排名越前面" },
      { value: "fiber",     label: "高纖",     desc: "膳食纖維含量越高，排名越前面" },
      { value: "calcium",   label: "高鈣",     desc: "鈣質含量越高，排名越前面" },
      { value: "iron",      label: "高鐵",     desc: "鐵含量越高，排名越前面" },
      { value: "potassium", label: "高鉀",     desc: "鉀含量越高，排名越前面" },
      { value: "vitamin_c", label: "高維生素C", desc: "維生素C含量越高，排名越前面" },
      { value: "vitamin_d", label: "高維生素D", desc: "維生素D含量越高，排名越前面" },
    ],
  },
  {
    label: "限制型目標",
    icon: "🎯",
    items: [
      { value: "low_sugar",    label: "低糖",    desc: "糖含量越低，排名越前面" },
      { value: "low_sodium",   label: "低鈉",    desc: "鈉含量越低，排名越前面" },
      { value: "low_calories", label: "低熱量",  desc: "熱量越低，排名越前面" },
    ],
  },
];

// ─── 食品分類選項 ──────────────────────────────────────────────────────
/** 快速分類（首頁顯示的常用分類） */
const QUICK_CATEGORIES = [
  { value: "豆類",   label: "豆魚蛋肉", icon: "🐟" },
  { value: "乳品類", label: "乳品",     icon: "🥛" },
  { value: "蔬菜類", label: "蔬菜",     icon: "🥦" },
  { value: "水果類", label: "水果",     icon: "🍎" },
  { value: "飲料類", label: "飲料",     icon: "🧃" },
];

/** 完整分類樹（含主分類和子分類，用於全類別選擇 Modal） */
const ALL_CATEGORIES = [
  { value: "穀物類",               label: "全穀雜糧", sub: ["穀類", "米類", "麥類", "雜糧類", "根莖類", "澱粉類製品", "全穀混合類", "其他穀類製品"] },
  { value: "豆類",                 label: "豆魚蛋肉", sub: [] },
  { value: "乳品類",               label: "乳品",     sub: [] },
  { value: "蔬菜類",               label: "蔬菜",     sub: [] },
  { value: "水果類",               label: "水果",     sub: [] },
  { value: "飲料類",               label: "飲料",     sub: [] },
  { value: "油脂類",               label: "油脂與堅果種子", sub: [] },
  { value: "調味料及香辛料類",     label: "調味與辛香料", sub: [] },
  { value: "糕餅點心類",           label: "甜點與零食", sub: [] },
  { value: "加工調理食品及其他類", label: "其他食品",  sub: [] },
];

// ─── 族群方案選項 ──────────────────────────────────────────────────────
/**
 * 支援的族群方案。選擇族群後，後端評分引擎會調整營養素的 DV（每日建議量）
 * 和 MRV（最大建議量），使排行榜結果更符合特定族群的需求。
 */
const PERSONAS = [
  { value: "",          label: "一般成人",   desc: "日常均衡飲食參考",     avatar: "👤" },
  { value: "健身增肌",  label: "增肌需求",   desc: "提高蛋白質與能量攝取", avatar: "💪" },
  { value: "孕婦",      label: "孕期",       desc: "重視葉酸、鐵與營養密度", avatar: "🤰" },
  { value: "糖尿病",    label: "血糖管理",   desc: "控制糖分與升糖指數",   avatar: "🩺" },
  { value: "慢性腎臟病", label: "腎臟照護",  desc: "限鉀、限磷、控蛋白",   avatar: "💊" },
];

function IconChevron({ size = 14, color = D.textMuted, dir = "down" }) {
  const rotate = { down: 0, up: 180, right: -90, left: 90 }[dir] ?? 0;
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"
      style={{ transform: `rotate(${rotate}deg)`, flexShrink: 0 }}>
      <polyline points="6 9 12 15 18 9" />
    </svg>
  );
}
function IconSearch({ size = 16, color = D.textMuted }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
      <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
    </svg>
  );
}
function IconX({ size = 16, color = D.textMuted }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
      <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  );
}
function IconCheck({ size = 16, color = D.blue }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}
function IconInfo({ size = 14, color = D.textMuted }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" />
      <line x1="12" y1="16" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12.01" y2="8" />
    </svg>
  );
}
function IconRefresh({ size = 14, color = D.textMuted }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
      <path d="M23 4v6h-6" /><path d="M1 20v-6h6" />
      <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" />
    </svg>
  );
}

function Modal({ title, onClose, children, width = 560 }) {
  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed", inset: 0, zIndex: 999,
        background: "rgba(15,23,42,0.4)",
        display: "flex", alignItems: "center", justifyContent: "center",
        padding: 24,
      }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{
          background: D.surface, borderRadius: D.r16,
          width: "100%", maxWidth: width,
          maxHeight: "80vh", overflow: "hidden",
          display: "flex", flexDirection: "column",
          boxShadow: D.shadowLg,
        }}
      >
        <div style={{
          display: "flex", alignItems: "center", justifyContent: "space-between",
          padding: "18px 24px", borderBottom: `1px solid ${D.border}`,
          flexShrink: 0,
        }}>
          <span style={{ fontSize: 17, fontWeight: 700, color: D.text }}>{title}</span>
          <button onClick={onClose} style={{ background: "none", border: "none", cursor: "pointer", display: "flex", padding: 4 }}>
            <IconX size={18} color={D.textSub} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

function MetricSelectorModal({ current, onSelect, onClose, metrics }) {
  const [query, setQuery] = useState("");

  const allItems = metrics.length > 0
    ? metrics.map(m => ({ value: m.value, label: m.label, desc: "" }))
    : METRIC_GROUPS.flatMap(g => g.items);

  const filteredGroups = query
    ? [{ label: "搜尋結果", icon: "🔍", items: allItems.filter(it => it.label.includes(query) || it.desc.includes(query)) }]
    : METRIC_GROUPS;

  return (
    <Modal title="選擇排序目標" onClose={onClose} width={520}>
      <div style={{ padding: "12px 24px", borderBottom: `1px solid ${D.border}`, flexShrink: 0 }}>
        <div style={{
          display: "flex", alignItems: "center", gap: 8,
          background: "#F8FAFC", border: `1px solid ${D.border}`,
          borderRadius: D.r8, padding: "8px 12px",
        }}>
          <IconSearch />
          <input
            autoFocus
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="搜尋營養目標"
            style={{ flex: 1, border: "none", outline: "none", background: "transparent", fontSize: 14, color: D.text }}
          />
        </div>
      </div>

      <div style={{ overflowY: "auto", padding: "12px 0" }}>
        {filteredGroups.map(group => (
          <div key={group.label}>
            <div style={{
              padding: "8px 24px 4px",
              fontSize: 11, fontWeight: 700, color: D.textMuted,
              textTransform: "uppercase", letterSpacing: "0.06em",
            }}>
              {group.icon} {group.label}
            </div>
            {group.items.map(item => {
              const active = item.value === current;
              return (
                <button
                  key={item.value}
                  onClick={() => { onSelect(item.value); onClose(); }}
                  style={{
                    display: "flex", alignItems: "center", justifyContent: "space-between",
                    width: "100%", padding: "10px 24px",
                    background: active ? D.blueLight : "transparent",
                    border: "none", cursor: "pointer", textAlign: "left",
                    transition: "background 0.1s",
                  }}
                  onMouseEnter={e => { if (!active) e.currentTarget.style.background = "#F8FAFC"; }}
                  onMouseLeave={e => { if (!active) e.currentTarget.style.background = "transparent"; }}
                >
                  <div>
                    <div style={{ fontSize: 14, fontWeight: active ? 600 : 400, color: active ? D.blue : D.text }}>
                      {item.label}
                    </div>
                    {item.desc && (
                      <div style={{ fontSize: 12, color: D.textMuted, marginTop: 1 }}>{item.desc}</div>
                    )}
                  </div>
                  {active && <IconCheck />}
                </button>
              );
            })}
          </div>
        ))}
      </div>
    </Modal>
  );
}

function CategorySelectorModal({ current, onSelect, onClose }) {
  const [hoveredMain, setHoveredMain] = useState(null);

  const displayedSub = ALL_CATEGORIES.find(c => c.value === hoveredMain)?.sub ?? [];

  return (
    <Modal title="選擇食品類別" onClose={onClose} width={680}>
      <div style={{ overflowY: "auto", padding: 24, display: "flex", flexDirection: "column", gap: 20 }}>
        <div>
          <div style={{ fontSize: 12, fontWeight: 600, color: D.textMuted, marginBottom: 10 }}>常用分類</div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <CategoryChip value="" label="全部類別" icon="🏠" current={current} onSelect={onSelect} onClose={onClose} />
            {QUICK_CATEGORIES.map(c => (
              <CategoryChip key={c.value} value={c.value} label={c.label} icon={c.icon} current={current} onSelect={onSelect} onClose={onClose} />
            ))}
          </div>
        </div>

        <div>
          <div style={{ fontSize: 12, fontWeight: 600, color: D.textMuted, marginBottom: 10 }}>全部分類</div>
          <div style={{
            display: "grid", gridTemplateColumns: "1fr 1fr",
            border: `1px solid ${D.border}`, borderRadius: D.r12,
            overflow: "hidden", height: 300,
          }}>
            <div style={{ borderRight: `1px solid ${D.border}`, overflowY: "auto" }}>
              {ALL_CATEGORIES.map(cat => {
                const active = cat.value === current;
                const hovered = cat.value === hoveredMain;
                return (
                  <button
                    key={cat.value}
                    onClick={() => { onSelect(cat.value); onClose(); }}
                    onMouseEnter={() => setHoveredMain(cat.value)}
                    style={{
                      display: "flex", alignItems: "center", justifyContent: "space-between",
                      width: "100%", padding: "10px 16px",
                      background: active ? D.blueLight : hovered ? "#F8FAFC" : "transparent",
                      border: "none", cursor: "pointer", textAlign: "left",
                    }}
                  >
                    <span style={{ fontSize: 13, color: active ? D.blue : D.text, fontWeight: active ? 600 : 400 }}>
                      {cat.label}
                    </span>
                    {cat.sub.length > 0 && <IconChevron dir="right" size={12} />}
                  </button>
                );
              })}
            </div>
            <div style={{ overflowY: "auto" }}>
              {displayedSub.length === 0 ? (
                <div style={{ padding: 16, color: D.textMuted, fontSize: 13 }}>點擊左側類別查看子分類</div>
              ) : (
                displayedSub.map(sub => (
                  <button
                    key={sub}
                    onClick={() => { onSelect(hoveredMain); onClose(); }}
                    style={{
                      display: "flex", alignItems: "center", justifyContent: "space-between",
                      width: "100%", padding: "10px 16px",
                      background: "transparent", border: "none", cursor: "pointer", textAlign: "left",
                    }}
                    onMouseEnter={e => (e.currentTarget.style.background = "#F8FAFC")}
                    onMouseLeave={e => (e.currentTarget.style.background = "transparent")}
                  >
                    <span style={{ fontSize: 13, color: D.text }}>{sub}</span>
                    <IconChevron dir="right" size={12} />
                  </button>
                ))
              )}
            </div>
          </div>
        </div>

        <div style={{
          display: "flex", gap: 8, padding: "10px 14px",
          background: "#FFFBEB", border: `1px solid ${D.amberMid}`,
          borderRadius: D.r8, fontSize: 12, color: D.amber,
        }}>
          <span>💡</span>
          <span>選擇更精確的類別，可獲得更貼近需求的營養排名結果！</span>
        </div>
      </div>
    </Modal>
  );
}

function CategoryChip({ value, label, icon, current, onSelect, onClose }) {
  const active = value === current;
  return (
    <button
      onClick={() => { onSelect(value); onClose(); }}
      style={{
        display: "flex", alignItems: "center", gap: 6,
        padding: "7px 14px", borderRadius: D.r999,
        background: active ? D.blue : D.surface,
        color: active ? "#fff" : D.textSub,
        border: `1.5px solid ${active ? D.blue : D.border}`,
        fontSize: 13, fontWeight: active ? 600 : 400, cursor: "pointer",
        transition: "all 0.15s",
      }}
    >
      <span>{icon}</span>
      <span>{label}</span>
    </button>
  );
}

function PersonaSelectorModal({ current, onSelect, onClose }) {
  return (
    <Modal title="選擇營養方案 / 對象" onClose={onClose} width={480}>
      <div style={{ overflowY: "auto", padding: 16 }}>
        <p style={{ margin: "0 8px 12px", fontSize: 13, color: D.textMuted }}>
          依不同族群營養需求，提供更精準的排序結果
        </p>
        {PERSONAS.map(p => {
          const active = p.value === current;
          return (
            <button
              key={p.value}
              onClick={() => { onSelect(p.value); onClose(); }}
              style={{
                display: "flex", alignItems: "center", gap: 14,
                width: "100%", padding: "14px 16px", marginBottom: 8,
                background: active ? D.blueLight : D.surface,
                border: `2px solid ${active ? D.blue : D.border}`,
                borderRadius: D.r12, cursor: "pointer", textAlign: "left",
                transition: "all 0.15s",
              }}
              onMouseEnter={e => { if (!active) { e.currentTarget.style.borderColor = D.blue; e.currentTarget.style.background = "#F8FAFC"; } }}
              onMouseLeave={e => { if (!active) { e.currentTarget.style.borderColor = D.border; e.currentTarget.style.background = D.surface; } }}
            >
              <div style={{
                width: 48, height: 48, borderRadius: "50%",
                background: active ? D.blueMid : "#F1F5F9",
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 24, flexShrink: 0,
              }}>
                {p.avatar}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 15, fontWeight: 600, color: active ? D.blue : D.text }}>{p.label}</div>
                <div style={{ fontSize: 12, color: D.textMuted, marginTop: 2 }}>{p.desc}</div>
              </div>
              {active && (
                <div style={{
                  width: 22, height: 22, borderRadius: "50%",
                  background: D.blue, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
                }}>
                  <IconCheck size={13} color="#fff" />
                </div>
              )}
            </button>
          );
        })}
        <div style={{
          display: "flex", gap: 8, padding: "10px 16px",
          background: "#FFFBEB", border: `1px solid ${D.amberMid}`,
          borderRadius: D.r8, fontSize: 12, color: D.amber, marginTop: 8,
        }}>
          <span>💡</span>
          <span>不同對象有不同的營養重點，排序結果會因而調整喔！</span>
        </div>
      </div>
    </Modal>
  );
}

function FilterBar({ params, setParams, metrics }) {
  const [openModal, setOpenModal] = useState(null);

  const currentMetricLabel = (() => {
    const all = metrics.length > 0
      ? metrics.map(m => ({ value: m.value, label: m.label }))
      : METRIC_GROUPS.flatMap(g => g.items);
    return all.find(m => m.value === params.metric)?.label ?? "營養評分";
  })();

  const currentCategoryLabel = params.category
    ? ALL_CATEGORIES.find(c => c.value === params.category)?.label ?? params.category
    : "全部類別";

  const currentPersonaLabel = PERSONAS.find(p => p.value === params.population)?.label ?? "一般成人";
  const currentPersonaAvatar = PERSONAS.find(p => p.value === params.population)?.avatar ?? "👤";

  return (
    <>
      <div style={{
        display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap",
        padding: "16px 20px",
        background: D.surface, border: `1px solid ${D.border}`,
        borderRadius: D.r16, boxShadow: D.shadowSm,
        marginBottom: 20,
      }}>

        <FilterChip
          label="排序依據"
          value={currentMetricLabel}
          onClick={() => setOpenModal("metric")}
          active={false}
        />

        <div style={{ width: 1, height: 28, background: D.border, flexShrink: 0 }} />

        <FilterChip
          label="食品類別"
          value={currentCategoryLabel}
          onClick={() => setOpenModal("category")}
          active={!!params.category}
        />

        <div style={{ width: 1, height: 28, background: D.border, flexShrink: 0 }} />

        <button
          onClick={() => setOpenModal("persona")}
          style={{
            display: "flex", alignItems: "center", gap: 8,
            padding: "8px 14px", background: params.population ? D.blueLight : D.surface,
            border: `1.5px solid ${params.population ? D.blue : D.border}`,
            borderRadius: D.r8, cursor: "pointer",
            transition: "all 0.15s",
          }}
          onMouseEnter={e => { e.currentTarget.style.borderColor = D.blue; }}
          onMouseLeave={e => { e.currentTarget.style.borderColor = params.population ? D.blue : D.border; }}
        >
          <span style={{ fontSize: 16 }}>{currentPersonaAvatar}</span>
          <div style={{ textAlign: "left" }}>
            <div style={{ fontSize: 10, color: D.textMuted, lineHeight: 1 }}>方案</div>
            <div style={{ fontSize: 13, fontWeight: 600, color: params.population ? D.blue : D.text }}>
              {currentPersonaLabel}
            </div>
          </div>
          <IconChevron />
        </button>

        <div style={{ width: 1, height: 28, background: D.border, flexShrink: 0 }} />

        <label style={{
          display: "flex", alignItems: "center", gap: 7,
          cursor: "pointer", userSelect: "none", fontSize: 13, color: D.textSub,
        }}
          title="乾燥食品每 100g 數值因水分移除濃縮，與生鮮不具可比性"
        >
          <div
            onClick={() => setParams({ excludeDry: !params.excludeDry })}
            style={{
              width: 36, height: 20, borderRadius: D.r999,
              background: params.excludeDry ? D.blue : D.border,
              position: "relative", transition: "background 0.2s", cursor: "pointer",
              flexShrink: 0,
            }}
          >
            <div style={{
              position: "absolute", top: 3, left: params.excludeDry ? 18 : 3,
              width: 14, height: 14, borderRadius: "50%",
              background: "#fff", transition: "left 0.2s",
              boxShadow: "0 1px 3px rgba(0,0,0,0.2)",
            }} />
          </div>
          <span>排除乾燥食品</span>
          <IconInfo size={13} />
        </label>

        <div style={{ flex: 1, minWidth: 8 }} />

        <SegmentedControl
          options={[5, 10, 20, 50]}
          value={params.limit}
          onChange={v => setParams({ limit: v })}
        />
      </div>

      {openModal === "metric" && (
        <MetricSelectorModal
          current={params.metric}
          onSelect={v => setParams({ metric: v })}
          onClose={() => setOpenModal(null)}
          metrics={metrics}
        />
      )}
      {openModal === "category" && (
        <CategorySelectorModal
          current={params.category}
          onSelect={v => setParams({ category: v })}
          onClose={() => setOpenModal(null)}
        />
      )}
      {openModal === "persona" && (
        <PersonaSelectorModal
          current={params.population}
          onSelect={v => setParams({ population: v })}
          onClose={() => setOpenModal(null)}
        />
      )}
    </>
  );
}

function FilterChip({ label, value, onClick, active }) {
  return (
    <button
      onClick={onClick}
      style={{
        display: "flex", flexDirection: "column", alignItems: "flex-start",
        padding: "6px 12px", gap: 1,
        background: active ? D.blueLight : D.surface,
        border: `1.5px solid ${active ? D.blue : D.border}`,
        borderRadius: D.r8, cursor: "pointer", transition: "all 0.15s",
      }}
      onMouseEnter={e => { e.currentTarget.style.borderColor = D.blue; }}
      onMouseLeave={e => { e.currentTarget.style.borderColor = active ? D.blue : D.border; }}
    >
      <span style={{ fontSize: 10, color: D.textMuted, lineHeight: 1 }}>{label}</span>
      <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
        <span style={{ fontSize: 13, fontWeight: 600, color: active ? D.blue : D.text }}>{value}</span>
        <IconChevron size={12} />
      </div>
    </button>
  );
}

function SegmentedControl({ options, value, onChange }) {
  return (
    <div style={{
      display: "flex",
      background: "#F1F5F9",
      borderRadius: D.r8,
      padding: 3,
      gap: 2,
    }}>
      {options.map(opt => {
        const active = opt === value;
        return (
          <button
            key={opt}
            onClick={() => onChange(opt)}
            style={{
              padding: "5px 14px",
              borderRadius: D.r6,
              border: "none",
              background: active ? D.surface : "transparent",
              color: active ? D.blue : D.textSub,
              fontSize: 13, fontWeight: active ? 700 : 400,
              cursor: "pointer",
              boxShadow: active ? D.shadowSm : "none",
              transition: "all 0.15s",
              whiteSpace: "nowrap",
            }}
          >
            Top {opt}
          </button>
        );
      })}
    </div>
  );
}

function ScoreRingMini({ score, grade, size = 54 }) {
  const cfg = gradeCfg(grade);
  const r   = (size - 8) / 2;
  const c   = 2 * Math.PI * r;
  const offset = c * (1 - Math.min(score, 100) / 100);
  return (
    <div style={{ position: "relative", width: size, height: size, flexShrink: 0 }}>
      <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#E2E8F0" strokeWidth={7} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none"
          stroke={cfg.color} strokeWidth={7}
          strokeDasharray={c} strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 0.8s ease" }}
        />
      </svg>
      <div style={{
        position: "absolute", inset: 0,
        display: "flex", alignItems: "center", justifyContent: "center",
        fontSize: size > 80 ? 20 : 13, fontWeight: 700, color: cfg.color,
      }}>
        {Math.round(score)}
      </div>
    </div>
  );
}

const MEDAL = {
  1: { emoji: "🥇", bg: "#FEF3C7", border: "#FCD34D", color: "#92400E" },
  2: { emoji: "🥈", bg: "#F1F5F9", border: "#94A3B8", color: "#475569" },
  3: { emoji: "🥉", bg: "#FEF2F2", border: "#FCA5A5", color: "#7F1D1D" },
};

// ─── 獎台卡片（PodiumCard）──────────────────────────────────────────────

/**
 * 前 3 名食品的獎台卡片。
 * 第 1 名（isFirst=true）獨立佔一列，較大尺寸顯示更多資訊；
 * 第 2、3 名並排顯示，尺寸較小。
 * 點擊任一卡片後呼叫 onSelectFood，切換到食品查詢 Tab 查看詳細分析。
 */
function PodiumCard({ item, onSelectFood, isFirst }) {
  const [hovered, setHovered] = useState(false);
  const cfg  = gradeCfg(item.grade);
  const med  = MEDAL[item.rank];

  return (
    <div
      onClick={() => onSelectFood(item.integration_code)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        position:      "relative",
        background:    D.surface,
        border:        `2px solid ${isFirst && hovered ? D.blue : isFirst ? D.blueMid : hovered ? D.border : D.border}`,
        borderRadius:  D.r16,
        padding:       isFirst ? "28px 24px" : "20px 20px",
        cursor:        "pointer",
        transition:    "all 0.2s",
        boxShadow:     hovered ? D.shadowLg : isFirst ? D.shadowMd : D.shadowSm,
        transform:     hovered ? "translateY(-2px)" : "none",
        display:       "flex",
        flexDirection: "column",
        gap:           12,
        flex:          isFirst ? "0 0 auto" : 1,
        width:         isFirst ? "100%" : "auto",
        minWidth:      0,
      }}
    >
      <div style={{
        position: "absolute", top: isFirst ? 16 : 12, left: isFirst ? 16 : 12,
        width: isFirst ? 40 : 32, height: isFirst ? 40 : 32,
        borderRadius: "50%",
        background: med?.bg ?? "#F9FAFB", border: `1.5px solid ${med?.border ?? D.border}`,
        display: "flex", alignItems: "center", justifyContent: "center",
        fontSize: isFirst ? 22 : 16,
      }}>
        {med?.emoji ?? `#${item.rank}`}
      </div>

      <div style={{ display: "flex", justifyContent: isFirst ? "flex-end" : "center" }}>
        <ScoreRingMini score={item.score} grade={item.grade} size={isFirst ? 72 : 54} />
      </div>

      <div style={{ display: "flex", justifyContent: isFirst ? "flex-start" : "center" }}>
        <span style={{
          fontSize: 12, padding: "3px 10px", borderRadius: D.r999,
          background: cfg.bg, color: cfg.color, border: `1px solid ${cfg.border}`,
          fontWeight: 600,
        }}>
          {item.grade?.charAt(0)} {cfg.label}
        </span>
      </div>

      <div style={{ textAlign: isFirst ? "left" : "center" }}>
        <div style={{ fontSize: isFirst ? 20 : 15, fontWeight: 700, color: D.text, lineHeight: 1.3 }}>
          {item.sample_name_zh}
        </div>
        {item.category_name && (
          <div style={{ fontSize: 12, color: D.textMuted, marginTop: 3 }}>{item.category_name}</div>
        )}
      </div>

      <div style={{
        display: "grid",
        gridTemplateColumns: isFirst ? "repeat(3,1fr)" : "1fr 1fr",
        gap: 8,
        marginTop: 4,
      }}>
        {[
          { label: "熱量", value: `${Math.round(item.calories)} kcal`, color: "#EF4444" },
          { label: "蛋白質", value: `${item.protein?.toFixed(1)} g`, color: D.green },
          ...(isFirst ? [{ label: "鈉", value: `${Math.round(item.sodium)} mg`, color: "#8B5CF6" }] : []),
        ].map(n => (
          <div key={n.label} style={{
            background: "#F8FAFC", borderRadius: D.r8, padding: "8px 10px", textAlign: "center",
          }}>
            <div style={{ fontSize: 11, color: D.textMuted }}>{n.label}</div>
            <div style={{ fontSize: isFirst ? 16 : 13, fontWeight: 700, color: n.color, marginTop: 2 }}>{n.value}</div>
          </div>
        ))}
      </div>

      {isFirst && (
        <div style={{
          display: "flex", alignItems: "center", gap: 6,
          padding: "8px 12px", background: D.greenLight,
          borderRadius: D.r8, fontSize: 12, color: D.greenDark,
          border: `1px solid ${D.greenMid}`,
        }}>
          <span>✅</span>
          <span>高蛋白低脂肪，幫助肌肉維持與體重管理</span>
        </div>
      )}

      <div style={{
        position: "absolute", top: isFirst ? 16 : 12, right: isFirst ? 16 : 12,
        fontSize: 14, color: hovered ? D.blue : D.textMuted,
        transition: "color 0.15s",
      }}>
        →
      </div>
    </div>
  );
}

// ─── 列表行（ListRow）─────────────────────────────────────────────────

/**
 * 第 4 名以後的食品列表行（較緊湊的橫向佈局）。
 * 顯示：排名徽章 / 評分圓環 / 食品名稱 / 等級標籤 / 分類 / 四大營養素數值。
 */
function ListRow({ item, onSelectFood }) {
  const [hovered, setHovered] = useState(false);
  const cfg = gradeCfg(item.grade);
  const med = MEDAL[item.rank];

  return (
    <div
      onClick={() => onSelectFood(item.integration_code)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        display: "flex", alignItems: "center", gap: 16,
        padding: "14px 20px",
        background: hovered ? "#F8FAFC" : D.surface,
        border: `1px solid ${hovered ? D.blue : D.border}`,
        borderRadius: D.r12, cursor: "pointer",
        transition: "all 0.15s",
        boxShadow: hovered ? D.shadowSm : "none",
      }}
    >
      <div style={{
        width: 36, height: 36, borderRadius: "50%", flexShrink: 0,
        background: med?.bg ?? "#F1F5F9",
        border: `1px solid ${med?.border ?? D.border}`,
        display: "flex", alignItems: "center", justifyContent: "center",
        fontSize: med ? 18 : 13, fontWeight: 700,
        color: med?.color ?? D.textSub,
      }}>
        {med?.emoji ?? item.rank}
      </div>

      <ScoreRingMini score={item.score} grade={item.grade} size={44} />

      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          <span style={{ fontSize: 14, fontWeight: 600, color: D.text }}>{item.sample_name_zh}</span>
          <span style={{
            fontSize: 11, padding: "2px 8px", borderRadius: D.r999,
            background: cfg.bg, color: cfg.color, border: `0.5px solid ${cfg.border}`,
            fontWeight: 600,
          }}>
            {item.grade?.charAt(0)} {cfg.label}
          </span>
        </div>
        {item.category_name && (
          <div style={{ fontSize: 12, color: D.textMuted, marginTop: 2 }}>
            {item.category_name}
          </div>
        )}
      </div>

      <div style={{ display: "flex", gap: 8, flexShrink: 0 }}>
        {[
          { label: "熱量",  value: `${Math.round(item.calories)} kcal` },
          { label: "蛋白質", value: `${item.protein?.toFixed(1)} g` },
          { label: "纖維",  value: `${item.fiber?.toFixed(1)} g` },
          { label: "鈉",    value: `${Math.round(item.sodium)} mg` },
        ].map(n => (
          <div key={n.label} style={{ textAlign: "right", minWidth: 60 }}>
            <div style={{ fontSize: 11, color: D.textMuted }}>{n.label}</div>
            <div style={{ fontSize: 13, fontWeight: 600, color: D.text }}>{n.value}</div>
          </div>
        ))}
      </div>

      <div style={{ fontSize: 14, color: hovered ? D.blue : D.textMuted, transition: "color 0.15s" }}>→</div>
    </div>
  );
}

// ─── 排行審計資訊列（AuditBar）─────────────────────────────────────────

/**
 * 顯示本次排行的資料品質說明。
 * 包含：評估食品總數、各種過濾機制（乾燥食品/去重/類別排除）的說明。
 * 預設折疊，點擊展開以說明排行依據，增加使用者信任度。
 */
function AuditBar({ audit, metricLabel }) {
  const [expanded, setExpanded] = useState(false);

  if (!audit) return null;

  const total   = audit.total_in_db ?? audit.totalInDb ?? 0;
  const scored  = audit.after_scoring ?? audit.afterScoring ?? 0;
  const dryCount = audit.excluded_dry_count ?? audit.excludedDryCount ?? 0;
  const dupCount = audit.excluded_duplicate_count ?? audit.excludedDuplicateCount ?? 0;

  const caveats = [];
  const dryApplied = audit.dry_filter_applied ?? audit.dryFilterApplied;
  if (dryApplied) {
    caveats.push(`已排除 ${dryCount} 筆乾燥/脫水食品（乾燥食品數值因水分移除而濃縮，與生鮮食品不具可比性）`);
  }
  if (dupCount > 0) {
    caveats.push(`已排除 ${dupCount} 筆重複樣本（多年度或多月份取樣已保留代表版本）`);
  }
  const excludedCats = audit.excluded_category_names ?? audit.excludedCategoryNames ?? [];
  if (excludedCats.length > 0) {
    caveats.push(`以下類別在「${metricLabel}」指標中天然霸榜，已自動排除：${excludedCats.join("、")}`);
  }

  return (
    <div style={{
      marginBottom: 16, border: `1px solid ${D.border}`,
      borderRadius: D.r12, overflow: "hidden",
    }}>
      <div style={{
        display: "flex", alignItems: "center", justifyContent: "space-between",
        padding: "10px 16px", background: "#F8FAFC",
        fontSize: 13, color: D.textSub,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <div style={{ width: 8, height: 8, borderRadius: "50%", background: D.green }} />
          <span>共評估 <strong style={{ color: D.text }}>{scored.toLocaleString()}</strong> 筆食品</span>
          <span style={{ color: D.textMuted }}>（原始 {total.toLocaleString()} 筆，經去重與過濾）</span>
        </div>
        {caveats.length > 0 && (
          <button onClick={() => setExpanded(v => !v)} style={{
            background: "none", border: "none", cursor: "pointer",
            fontSize: 12, color: D.blue, display: "flex", alignItems: "center", gap: 4,
          }}>
            排行依據說明
            <IconChevron size={12} color={D.blue} dir={expanded ? "up" : "down"} />
          </button>
        )}
      </div>
      {expanded && caveats.length > 0 && (
        <div style={{ padding: "10px 16px", background: "#FFFBEB", borderTop: `1px solid ${D.amberMid}` }}>
          {caveats.map((c, i) => (
            <div key={i} style={{
              display: "flex", gap: 8, fontSize: 12, color: "#78350F",
              marginBottom: i < caveats.length - 1 ? 6 : 0, lineHeight: 1.6,
            }}>
              <span style={{ flexShrink: 0 }}>•</span>
              <span>{c}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function ResultSection({ schema, params, onSelectFood }) {
  const items       = schema?.items ?? [];
  const metricLabel = schema?.metric_label ?? params.metric;
  const audit       = schema?.audit;

  if (items.length === 0) return (
    <div style={{ textAlign: "center", padding: "64px 0", color: D.textMuted, fontSize: 15 }}>
      目前沒有符合條件的食品資料
    </div>
  );

  const top3 = items.slice(0, 3);
  const rest = items.slice(3);

  const [first, ...runners] = top3;

  return (
    <div>
      <div style={{
        display: "flex", alignItems: "baseline", gap: 10, marginBottom: 16,
      }}>
        <h2 style={{ margin: 0, fontSize: 22, fontWeight: 700, color: D.text }}>
          排行榜結果
        </h2>
        <span style={{ fontSize: 13, color: D.textMuted }}>
          依{metricLabel}排序（更新時間：{new Date().toLocaleDateString("zh-TW")} {new Date().toLocaleTimeString("zh-TW", { hour: "2-digit", minute: "2-digit" })}）
        </span>
        <IconInfo />
      </div>

      <AuditBar audit={audit} metricLabel={metricLabel} />

      <div style={{ display: "flex", flexDirection: "column", gap: 12, marginBottom: 16 }}>
        {first && <PodiumCard item={first} onSelectFood={onSelectFood} isFirst />}
        {runners.length > 0 && (
          <div style={{ display: "flex", gap: 12 }}>
            {runners.map(item => (
              <PodiumCard key={item.rank} item={item} onSelectFood={onSelectFood} isFirst={false} />
            ))}
          </div>
        )}
      </div>

      {rest.length > 0 && (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {rest.map(item => (
            <ListRow key={item.rank} item={item} onSelectFood={onSelectFood} />
          ))}
        </div>
      )}

      <div style={{
        textAlign: "center", marginTop: 20, padding: "10px 0",
        fontSize: 13, color: D.blue, cursor: "default",
        borderTop: `1px solid ${D.border}`,
      }}>
        點擊任一食品卡片查看完整分析 →
      </div>
    </div>
  );
}

function LoadingState() {
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 16, padding: "80px 0", color: D.textMuted }}>
      <div style={{
        width: 36, height: 36, borderRadius: "50%",
        border: `3px solid ${D.border}`, borderTopColor: D.blue,
        animation: "spin 0.8s linear infinite",
      }} />
      <span style={{ fontSize: 15 }}>排行計算中...</span>
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}

function ErrorState({ message }) {
  return (
    <div style={{
      padding: "24px", background: D.redLight,
      border: `1px solid #FECACA`, borderRadius: D.r12,
      color: D.red, fontSize: 14, textAlign: "center",
    }}>
      {message}
    </div>
  );
}

function PageHeader({ params }) {
  const metricName = METRIC_GROUPS.flatMap(g => g.items).find(m => m.value === params.metric)?.label ?? "營養評分";
  const personaName = PERSONAS.find(p => p.value === params.population)?.label;

  return (
    <div style={{ marginBottom: 24 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 6 }}>
        <h1 style={{ margin: 0, fontSize: 32, fontWeight: 800, color: D.text, letterSpacing: "-0.5px" }}>
          Top N 食品排行榜
        </h1>
        {params.metric !== "score" && (
          <span style={{
            fontSize: 12, padding: "4px 12px", borderRadius: D.r999,
            background: "#ECFDF5", color: D.greenDark,
            border: `1px solid ${D.greenMid}`, fontWeight: 600,
          }}>
            ✓ 正在顯示：{metricName}食品排行
          </span>
        )}
      </div>
      <p style={{ margin: 0, fontSize: 14, color: D.textSub, lineHeight: 1.6 }}>
        依營養目標、食品類別與族群需求，快速找出更好的選擇
        {personaName ? `（${personaName}需求）` : ""}
      </p>
    </div>
  );
}

export function TopFoodsPanel({ onSelectFood }) {
  const { vm, loading, error, params, setParams, metrics } = useTopFoods();

  const rawSchema = vm ? {
    items: (vm.items ?? []).map(it => ({
      rank:             it.rank,
      integration_code: it.integrationCode,
      sample_name_zh:   it.nameZh,
      category_name:    it.categoryName,
      score:            it.score,
      grade:            it.grade,
      calories:         it.calories,
      protein:          it.protein,
      fiber:            it.fiber,
      sodium:           it.sodium,
    })),
    metric_label: vm.metricLabel,
    audit: vm.audit,
  } : null;

  return (
    <div style={{
      fontFamily: "'PingFang TC', 'Noto Sans TC', 'Microsoft JhengHei', sans-serif",
    }}>
      <PageHeader params={params} />

      <FilterBar params={params} setParams={setParams} metrics={metrics} />

      {loading && <LoadingState />}
      {!loading && error && <ErrorState message={error} />}
      {!loading && !error && rawSchema && (
        <ResultSection schema={rawSchema} params={params} onSelectFood={onSelectFood} />
      )}
    </div>
  );
}