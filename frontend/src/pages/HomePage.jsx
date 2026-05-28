/**
 * @file HomePage.jsx
 * @description 應用程式首頁，包含頂部導覽、搜尋區塊與三個主要 Tab 頁面。
 *
 * 頁面結構：
 *   TopNav（黏性頂部導覽列）
 *   ├── 食品查詢 Tab → SearchTab
 *   │     ├── 無結果時：HeroSection（搜尋區塊 + 入口卡片）
 *   │     └── 有結果時：CompactSearchBar + ResultContainer
 *   ├── Top N 排行榜 Tab → RankingTab → TopFoodsPanel
 *   └── AI 營養助手 Tab → AssistantTab → AssistantPanel
 *
 * 狀態管理：
 *   - activeTab：當前選中的 Tab 索引
 *   - initialCode：從排行榜或助手點擊食品後帶入的食品編號（跨 Tab 資料傳遞）
 *   - searchKey：強制 SearchTab 重新掛載的 key（每次切換食品時遞增）
 *
 * 跨 Tab 互動：
 *   排行榜（RankingTab）和助手（AssistantTab）中點擊食品卡片後，
 *   會呼叫 handleSelectFood(code)，自動切換到食品查詢 Tab 並搜尋該食品。
 */

// ─── 頁面色彩常數（此頁面專用，不使用 tokens.js） ───────────────────
// 採用內聯色彩物件而非 tokens.js 的原因：
// 首頁使用了更豐富的漸層與陰影變體，超出 tokens.js 設計的簡化刻度。

import { useEffect, useState, useRef } from "react";
import { ResultContainer } from "../containers/ResultContainer";
import { TopFoodsPanel }   from "../components/topfoods/TopFoodsPanel.jsx";
import { AssistantPanel }  from "../components/assistant/AssistantPanel.jsx";
import { searchFoods }     from "../services/nutritionApi";
import { useNutritionSearch } from "../hooks/useNutritionSearch";
import logoUrl    from "../assets/logo.svg";
import botAvatarUrl from "../assets/bot-avatar.svg";


const T = {
  blue:        "#2563EB",
  blueDark:    "#1D4ED8",
  blueLight:   "#EFF6FF",
  blueMid:     "#DBEAFE",
  green:       "#059669",
  greenLight:  "#ECFDF5",
  greenDark:   "#065F46",
  amber:       "#D97706",
  amberLight:  "#FFFBEB",
  red:         "#DC2626",
  redLight:    "#FEF2F2",

  bg:          "#F8FAFC",
  surface:     "#FFFFFF",
  border:      "#E2E8F0",
  borderLight: "#F1F5F9",
  text:        "#0F172A",
  textSub:     "#475569",
  textMuted:   "#94A3B8",

  shadowSm:  "0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
  shadowMd:  "0 4px 16px rgba(0,0,0,0.08), 0 2px 6px rgba(0,0,0,0.04)",
  shadowLg:  "0 8px 32px rgba(0,0,0,0.10), 0 4px 12px rgba(0,0,0,0.06)",
  shadowCard:"0 2px 8px rgba(37,99,235,0.10)",

  r4:   4,
  r8:   8,
  r12:  12,
  r16:  16,
  r20:  20,
  r999: 999,
};

// ─── 頂部導覽設定 ────────────────────────────────────────────────────

/** 主導覽 Tab 設定，對應三個主要功能區域 */
const NAV_TABS = [
  { id: "search",    label: "食品查詢",     icon: SearchIcon },
  { id: "ranking",   label: "Top N 排行榜", icon: BarIcon },
  { id: "assistant", label: "AI 營養助手",  icon: BotIcon },
];

function SearchIcon({ size = 16, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
    </svg>
  );
}
function BarIcon({ size = 16, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="18" y1="20" x2="18" y2="10"/>
      <line x1="12" y1="20" x2="12" y2="4"/>
      <line x1="6"  y1="20" x2="6"  y2="14"/>
    </svg>
  );
}
function BotIcon({ size = 16, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="11" width="18" height="10" rx="2"/>
      <circle cx="12" cy="5" r="2"/>
      <line x1="12" y1="7" x2="12" y2="11"/>
      <line x1="8"  y1="16" x2="8"  y2="16" strokeWidth="3" strokeLinecap="round"/>
      <line x1="16" y1="16" x2="16" y2="16" strokeWidth="3" strokeLinecap="round"/>
    </svg>
  );
}
function ShieldIcon({ size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
      <polyline points="9 12 11 14 15 10"/>
    </svg>
  );
}
function CpuIcon({ size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="4" y="4" width="16" height="16" rx="2"/>
      <rect x="9" y="9" width="6" height="6"/>
      <line x1="9"  y1="1"  x2="9"  y2="4"/>
      <line x1="15" y1="1"  x2="15" y2="4"/>
      <line x1="9"  y1="20" x2="9"  y2="23"/>
      <line x1="15" y1="20" x2="15" y2="23"/>
      <line x1="20" y1="9"  x2="23" y2="9"/>
      <line x1="20" y1="14" x2="23" y2="14"/>
      <line x1="1"  y1="9"  x2="4"  y2="9"/>
      <line x1="1"  y1="14" x2="4"  y2="14"/>
    </svg>
  );
}
function LockIcon({ size = 14 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
      <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
    </svg>
  );
}
function ArrowIcon({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <line x1="5" y1="12" x2="19" y2="12"/>
      <polyline points="12 5 19 12 12 19"/>
    </svg>
  );
}
function CheckIcon({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12"/>
    </svg>
  );
}

function TopNav({ activeTab, onChange, onLogoClick }) {
  return (
    <nav style={{
      position:      "sticky",
      top:           0,
      zIndex:        100,
      background:    T.surface,
      borderBottom:  `1px solid ${T.border}`,
      boxShadow:     T.shadowSm,
    }}>
      <div style={{
        maxWidth:       1120,
        margin:         "0 auto",
        padding:        "0 24px",
        display:        "flex",
        alignItems:     "center",
        justifyContent: "space-between",
        height:         64,
      }}>
        {/* Logo */}
        <div
  onClick={onLogoClick}
  style={{ display: "flex", alignItems: "center", gap: 10, flexShrink: 0, cursor: "pointer" }}
>
<img
  src={logoUrl}
  alt="logo"
  style={{ width: 36, height: 36, borderRadius: T.r8, display: "block" }}
/>
          <div>
            <div style={{ fontSize: 15, fontWeight: 700, color: T.text, lineHeight: 1.2 }}>
              食品營養分析系統
            </div>
            <div style={{ fontSize: 11, color: T.textMuted, lineHeight: 1 }}>
              看懂營養・聰明選擇・吃得更安心
            </div>
          </div>
        </div>

        {/* Tabs */}
        <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
          {NAV_TABS.map((tab) => {
            const active = tab.id === activeTab;
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => onChange(tab.id)}
                style={{
                  display:      "flex",
                  alignItems:   "center",
                  gap:          6,
                  padding:      "20px 16px",
                  border:       "none",
                  background:   active ? T.blueLight : "transparent",
                  color:        active ? T.blue : T.textSub,
                  fontSize:     14,
                  fontWeight:   active ? 600 : 400,
                  cursor:       "pointer",
                  borderBottom: active ? `2px solid ${T.blue}` : "2px solid transparent",
                  borderRadius: 0,
                  transition:   "all 0.15s",
                }}
                onMouseEnter={e => {
                  if (!active) {
                    e.currentTarget.style.background = T.borderLight;
                    e.currentTarget.style.color = T.text;
                  }
                }}
                onMouseLeave={e => {
                  if (!active) {
                    e.currentTarget.style.background = "transparent";
                    e.currentTarget.style.color = T.textSub;
                  }
                }}
              >
                <Icon size={15} color="currentColor" />
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>
    </nav>
  );
}


const HOT_SEARCHES = ["燕麥", "地瓜", "豆漿", "雞胸肉", "白飯"];

const TRUST_BADGES = [
  { icon: null,   label: "2,200+ 食品資料" },
  { icon: ShieldIcon, label: "台灣 FDA 資料來源" },
  { icon: CpuIcon,    label: "NRF 評估模型" },
];

function HeroSearchCard({ onSearch }) {
  const [query,       setQuery]     = useState("");
  const [focused,     setFocused]   = useState(false);
  const [suggestions, setSugg]      = useState([]);
  const [showSugg,    setShowSugg]  = useState(false);
  const debounceRef = useRef(null);
  const inputRef    = useRef(null);

  useEffect(() => {
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      searchFoods(query, 6).then(setSugg).catch(() => setSugg([]));
    }, query ? 300 : 100);
    return () => clearTimeout(debounceRef.current);
  }, [query]);

  const doSearch = (q) => {
    if (!q.trim()) return;
    onSearch(q.trim());
    setShowSugg(false);
  };

  return (
    <div style={{
      background:   T.surface,
      borderRadius: T.r16,
      padding:      "32px 36px",
      boxShadow:    focused
        ? `0 0 0 3px ${T.blue}33, ${T.shadowLg}`
        : T.shadowLg,
      transition:   "box-shadow 0.2s",
      width:        "100%",
      maxWidth:     680,
      margin:       "0 auto",
    }}>
      <div style={{
        display:      "flex",
        alignItems:   "center",
        gap:          12,
        background:   focused ? T.blueLight : "#F8FAFC",
        border:       `1.5px solid ${focused ? T.blue : T.border}`,
        borderRadius: T.r12,
        padding:      "4px 4px 4px 16px",
        transition:   "all 0.2s",
        position:     "relative",
      }}>
        <div style={{ color: focused ? T.blue : T.textMuted, flexShrink: 0 }}>
          <SearchIcon size={20} color="currentColor" />
        </div>
        <input
          ref={inputRef}
          value={query}
          onChange={e => { setQuery(e.target.value); setShowSugg(true); }}
          onFocus={() => { setFocused(true); setShowSugg(true); }}
          onBlur={() => { setFocused(false); setTimeout(() => setShowSugg(false), 150); }}
          onKeyDown={e => e.key === "Enter" && doSearch(query)}
          placeholder="輸入食品名稱、關鍵字或 FDA 編號"
          style={{
            flex:       1,
            border:     "none",
            outline:    "none",
            background: "transparent",
            fontSize:   16,
            color:      T.text,
            padding:    "10px 0",
            fontFamily: "inherit",
          }}
        />
        <button
          onClick={() => doSearch(query)}
          style={{
            padding:      "10px 24px",
            background:   query.trim() ? T.blue : T.textMuted,
            color:        "#fff",
            border:       "none",
            borderRadius: T.r8,
            fontSize:     15,
            fontWeight:   600,
            cursor:       query.trim() ? "pointer" : "not-allowed",
            transition:   "background 0.15s",
            whiteSpace:   "nowrap",
            flexShrink:   0,
          }}
          onMouseEnter={e => { if (query.trim()) e.currentTarget.style.background = T.blueDark; }}
          onMouseLeave={e => { if (query.trim()) e.currentTarget.style.background = T.blue; }}
        >
          開始分析
        </button>

        {showSugg && suggestions.length > 0 && (
          <div style={{
            position:     "absolute",
            top:          "calc(100% + 8px)",
            left:         0,
            right:        0,
            background:   T.surface,
            border:       `1px solid ${T.border}`,
            borderRadius: T.r12,
            boxShadow:    T.shadowMd,
            zIndex:       200,
            overflow:     "hidden",
          }}>
            {suggestions.map((s) => (
              <div
                key={s.code}
                onMouseDown={() => { setQuery(s.code); doSearch(s.code); }}
                style={{
                  display:        "flex",
                  justifyContent: "space-between",
                  alignItems:     "center",
                  padding:        "10px 16px",
                  cursor:         "pointer",
                  fontSize:       14,
                  borderBottom:   `1px solid ${T.borderLight}`,
                  transition:     "background 0.1s",
                }}
                onMouseEnter={e => (e.currentTarget.style.background = T.blueLight)}
                onMouseLeave={e => (e.currentTarget.style.background = "transparent")}
              >
                <span style={{ color: T.text }}>{s.name}</span>
                <span style={{ fontSize: 12, color: T.textMuted }}>{s.code} · {s.category}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 16, flexWrap: "wrap" }}>
        <span style={{ fontSize: 13, color: T.textMuted, whiteSpace: "nowrap" }}>熱門搜尋：</span>
        {HOT_SEARCHES.map((kw) => (
          <button
            key={kw}
            onClick={() => { setQuery(kw); doSearch(kw); }}
            style={{
              padding:      "4px 12px",
              background:   T.surface,
              border:       `1px solid ${T.border}`,
              borderRadius: T.r999,
              fontSize:     13,
              color:        T.textSub,
              cursor:       "pointer",
              transition:   "all 0.15s",
            }}
            onMouseEnter={e => {
              e.currentTarget.style.borderColor = T.blue;
              e.currentTarget.style.color = T.blue;
              e.currentTarget.style.background = T.blueLight;
            }}
            onMouseLeave={e => {
              e.currentTarget.style.borderColor = T.border;
              e.currentTarget.style.color = T.textSub;
              e.currentTarget.style.background = T.surface;
            }}
          >
            {kw}
          </button>
        ))}
      </div>
    </div>
  );
}

// ─── 搜尋區塊（SearchCard）─────────────────────────────────

/**
 * 首頁搜尋輸入框。
 * 包含自動完成功能（debounce 300ms 後觸發搜尋）和熱門搜尋快捷按鈕。
 * 點擊「開始分析」或按 Enter 鍵後觸發 onSearch 回呼。
 */

// ─── 入口卡片（EntryCard）───────────────────────────────────────────

/**
 * ENTRY_CARDS：首頁三個功能入口卡片的設定。
 * 每張卡片包含靜態預覽 UI（展示各功能的視覺化效果），
 * 點擊後導航到對應 Tab。
 */
const ENTRY_CARDS = [
    /* 食品查詢、排行榜、AI 助手 */
  {
    icon: "📋", title: "查單一食品",
    desc: "看分數、營養素與提醒\n快速掌握食品營養重點",
    preview: (
      <div style={{ marginTop: 12 }}>
        <div style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
          <div style={{ background: T.blueLight, borderRadius: T.r8, padding: "8px 12px", minWidth: 80 }}>
            <div style={{ fontSize: 11, color: T.textMuted }}>綜合評分</div>
            <div style={{ fontSize: 28, fontWeight: 700, color: T.blue, lineHeight: 1.2 }}>82</div>
            <div style={{ fontSize: 10, color: T.textMuted }}>/100</div>
            <div style={{ marginTop: 4, background: T.green, color: "#fff", fontSize: 11, borderRadius: T.r4, padding: "2px 6px", display: "inline-block" }}>良好</div>
          </div>
          <div style={{ flex: 1 }}>
            <div style={{ fontSize: 11, color: T.textMuted, marginBottom: 4 }}>關鍵營養素（每份）</div>
            {[{ name: "蛋白質", val: "22 g" }, { name: "膳食纖維", val: "3.6 g" }, { name: "鈉", val: "320 mg" }].map(n => (
              <div key={n.name} style={{ display: "flex", justifyContent: "space-between", fontSize: 12, color: T.textSub, marginBottom: 3 }}>
                <span>{n.name}</span><span style={{ fontWeight: 500, color: T.text }}>{n.val}</span>
              </div>
            ))}
          </div>
        </div>
        <div style={{ marginTop: 12, display: "flex", justifyContent: "flex-end" }}>
          <div style={{ color: T.blue, fontSize: 13, display: "flex", alignItems: "center", gap: 4 }}>查看完整分析 <ArrowIcon size={14} /></div>
        </div>
      </div>
    ),
    tab: "search",
  },
  {
    icon: "📊", title: "看排行榜",
    desc: "找高蛋白、低鈉、低糖食品\n依照營養指標快速比較",
    preview: (
      <div style={{ marginTop: 12 }}>
        {[
          { rank: "🥇", name: "雞胸肉（熟）", tag: "高蛋白", score: 92, tagColor: T.green },
          { rank: "🥈", name: "無糖豆漿",     tag: "低糖",   score: 89, tagColor: T.blue },
          { rank: "🥉", name: "燕麥片",       tag: "高纖",   score: 87, tagColor: T.amber },
        ].map(item => (
          <div key={item.name} style={{ display: "flex", alignItems: "center", gap: 10, padding: "8px 0", borderBottom: `1px solid ${T.borderLight}` }}>
            <span style={{ fontSize: 18 }}>{item.rank}</span>
            <span style={{ flex: 1, fontSize: 13, color: T.text, fontWeight: 500 }}>{item.name}</span>
            <span style={{ fontSize: 11, padding: "2px 8px", borderRadius: T.r999, background: `${item.tagColor}15`, color: item.tagColor, fontWeight: 600 }}>{item.tag}</span>
            <span style={{ fontSize: 14, fontWeight: 700, color: item.tagColor, minWidth: 26, textAlign: "right" }}>{item.score}</span>
          </div>
        ))}
        <div style={{ marginTop: 8, display: "flex", justifyContent: "flex-end" }}>
          <div style={{ color: T.blue, fontSize: 13, display: "flex", alignItems: "center", gap: 4 }}>查看完整排行 <ArrowIcon size={14} /></div>
        </div>
      </div>
    ),
    tab: "ranking",
  },
{
  icon: null,
  botAvatar: true,
  title: "問 AI 助手",
  desc: "用目標導向方式\n找適合的吃法與組合建議",
  preview: (
    <div style={{ marginTop: 12 }}>
      {/* 對話泡泡前加入頭像行，但這裡是靜態 JSX，botAvatarUrl 可直接用 */}
      <div style={{ background: T.blueLight, borderRadius: `${T.r8}px ${T.r8}px ${T.r8}px 2px`, padding: "8px 12px", fontSize: 13, color: T.blue, marginBottom: 8 }}>
        我想增肌減脂，午餐適合吃什麼？
      </div>
      <div style={{ background: T.greenLight, borderRadius: `${T.r8}px ${T.r8}px 2px ${T.r8}px`, padding: "8px 12px", fontSize: 13, color: T.greenDark, lineHeight: 1.5 }}>
        <span style={{ color: T.green, marginRight: 4 }}>✦</span>為你推薦 3 個高蛋白、低熱量的組合
      </div>
      <div style={{ marginTop: 10, display: "flex", justifyContent: "flex-end" }}>
        <div style={{ color: T.blue, fontSize: 13, display: "flex", alignItems: "center", gap: 4 }}>開始對話 <ArrowIcon size={14} /></div>
      </div>
    </div>
  ),
  tab: "assistant",
},
];

function EntryCard({ card, onNavigate }) {
  const [hovered, setHovered] = useState(false);
  return (
    <div
      onClick={() => onNavigate(card.tab)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        background:   T.surface,
        border:       `1.5px solid ${hovered ? T.blue : T.border}`,
        borderRadius: T.r16,
        padding:      "24px",
        cursor:       "pointer",
        flex:         1,
        minWidth:     0,
        boxShadow:    hovered ? T.shadowCard : T.shadowSm,
        transition:   "all 0.2s",
        transform:    hovered ? "translateY(-2px)" : "none",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
        {card.botAvatar
          ? <img
              src={botAvatarUrl}
              alt="AI 助手"
              style={{ width: 50, height: 50, borderRadius: "50%", display: "block", flexShrink: 0 }}
            />
          : <span style={{ fontSize: 24 }}>{card.icon}</span>
        }
        <div style={{ fontSize: 17, fontWeight: 700, color: T.text }}>{card.title}</div>
      </div>
      <div style={{ fontSize: 13, color: T.textSub, lineHeight: 1.6, whiteSpace: "pre-line" }}>{card.desc}</div>
      {card.preview}
    </div>
  );
}


function HeroSection({ onSearch, onNavigate }) {
  return (
    <div style={{ background: `linear-gradient(180deg, #EFF6FF 0%, ${T.bg} 60%)`, padding: "64px 24px 48px" }}>
      <div style={{ maxWidth: 1080, margin: "0 auto" }}>
        <div style={{ textAlign: "center", marginBottom: 40 }}>
          <h1 style={{ fontSize: 40, fontWeight: 800, color: T.text, margin: "0 0 12px", lineHeight: 1.2, letterSpacing: "-0.5px" }}>
            看懂食品營養，吃得更有方向
          </h1>
          <p style={{ fontSize: 17, color: T.textSub, margin: "0 0 24px", lineHeight: 1.6 }}>
            整合台灣 FDA 食品資料與營養評估模型，快速查詢、比較與獲得建議
          </p>
          <div style={{ display: "flex", justifyContent: "center", gap: 12, flexWrap: "wrap" }}>
{TRUST_BADGES.map((b) => {
  const Icon = b.icon;
  return (
    <div key={b.label} style={{
      display: "flex", alignItems: "center", gap: 6,
      padding: "6px 14px", background: T.surface,
      border: `1px solid ${T.border}`, borderRadius: T.r999,
      fontSize: 13, color: T.textSub, boxShadow: T.shadowSm,
    }}>
      {Icon
        ? <span style={{ color: T.blue }}><Icon size={15} /></span>
        : <img src={logoUrl} alt="" style={{ width: 15, height: 15, display: "block" }} />
      }
      {b.label}
    </div>
  );
})}
          </div>
        </div>

        <HeroSearchCard onSearch={onSearch} />

        <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 20, paddingRight: 20 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, background: T.surface, border: `1px solid ${T.border}`, borderRadius: T.r12, padding: "10px 16px", boxShadow: T.shadowSm, fontSize: 13 }}>
            <div style={{ width: 24, height: 24, borderRadius: "50%", background: T.green, display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", flexShrink: 0 }}>
              <CheckIcon size={13} />
            </div>
            <div>
              <div style={{ fontWeight: 600, color: T.text }}>做出更好的選擇</div>
              <div style={{ color: T.textMuted, fontSize: 12 }}>從了解營養開始</div>
            </div>
          </div>
        </div>

        <div style={{ display: "flex", gap: 20, marginTop: 48, flexWrap: "wrap" }}>
          {ENTRY_CARDS.map((card) => (
            <EntryCard key={card.title} card={card} onNavigate={onNavigate} />
          ))}
        </div>

        <div style={{ textAlign: "center", marginTop: 32, fontSize: 13, color: T.textMuted, display: "flex", alignItems: "center", justifyContent: "center", gap: 6 }}>
          <LockIcon size={13} />
          資料來自台灣 FDA 公開資料
        </div>
      </div>
    </div>
  );
}


function LoadingSpinner() {
  return (
    <div style={{ textAlign: "center", padding: "64px 0" }}>
      <div style={{ width: 36, height: 36, borderRadius: "50%", border: `3px solid ${T.border}`, borderTopColor: T.blue, margin: "0 auto 16px", animation: "spin 0.8s linear infinite" }} />
      <p style={{ color: T.textSub, fontSize: 15 }}>分析中...</p>
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}

function ErrorBanner({ message }) {
  return (
    <div style={{ margin: "24px 0", background: T.amberLight, border: `1px solid #FDE68A`, borderRadius: T.r12, padding: "14px 20px", fontSize: 14, color: "#92400E" }}>
      {message}
    </div>
  );
}

/**
 * 食品查詢 Tab。
 * 無搜尋結果時顯示 HeroSection（英雄搜尋區塊）；
 * 有結果時顯示 CompactSearchBar + ResultContainer。
 *
 * initialCode prop：若從排行榜/助手帶入食品編號，掛載時自動觸發搜尋。
 */
function SearchTab({ initialCode, onNavigate }) {
  const { result, loading, error, search } = useNutritionSearch();

  useEffect(() => {
    if (initialCode) {
      search(initialCode);
    }
  }, [initialCode]);

  const showHero = !result && !loading && !error;

  if (showHero) {
    return <HeroSection onSearch={search} onNavigate={onNavigate} />;
  }

  return (
    <div style={{ maxWidth: 760, margin: "0 auto", padding: "32px 24px" }}>
      <div style={{ display: "flex", gap: 10, marginBottom: 24 }}>
        <CompactSearchBar onSearch={search} />
      </div>
      {loading && <LoadingSpinner />}
      {error   && <ErrorBanner message={error} />}
      {result  && <ResultContainer response={result} />}
    </div>
  );
}

/**
 * 精簡版搜尋列（進入搜尋結果頁後顯示）。
 * 相比 HeroSearchCard，去掉了大尺寸樣式。
 */
function CompactSearchBar({ onSearch }) {
  const [query,       setQuery]    = useState("");
  const [suggestions, setSugg]     = useState([]);
  const [showSugg,    setShowSugg] = useState(false);
  const debounceRef = useRef(null);

  useEffect(() => {
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      searchFoods(query, 6).then(setSugg).catch(() => setSugg([]));
    }, query ? 300 : 100);
    return () => clearTimeout(debounceRef.current);
  }, [query]);

  const doSearch = (q) => {
    if (!q.trim()) return;
    onSearch(q.trim());
    setShowSugg(false);
  };

  return (
    <div style={{ position: "relative", display: "flex", gap: 10, flex: 1 }}>
      <div style={{ flex: 1, display: "flex", alignItems: "center", gap: 10, background: T.surface, border: `1.5px solid ${T.border}`, borderRadius: T.r8, padding: "6px 12px" }}>
        <SearchIcon size={16} color={T.textMuted} />
        <input
          value={query}
          onChange={e => { setQuery(e.target.value); setShowSugg(true); }}
          onFocus={() => setShowSugg(true)}
          onBlur={() => setTimeout(() => setShowSugg(false), 150)}
          onKeyDown={e => e.key === "Enter" && doSearch(query)}
          placeholder="搜尋食品名稱或編號..."
          style={{ flex: 1, border: "none", outline: "none", background: "transparent", fontSize: 14, color: T.text, fontFamily: "inherit" }}
        />
      </div>
      <button
        onClick={() => doSearch(query)}
        style={{ padding: "0 20px", background: T.blue, color: "#fff", border: "none", borderRadius: T.r8, fontSize: 14, fontWeight: 600, cursor: "pointer", whiteSpace: "nowrap" }}
      >
        查詢
      </button>
      {showSugg && suggestions.length > 0 && (
        <div style={{ position: "absolute", top: "calc(100% + 6px)", left: 0, width: "calc(100% - 80px)", background: T.surface, border: `1px solid ${T.border}`, borderRadius: T.r8, boxShadow: T.shadowMd, zIndex: 100, overflow: "hidden" }}>
          {suggestions.map(s => (
            <div
              key={s.code}
              onMouseDown={() => { setQuery(s.code); doSearch(s.code); }}
              style={{ display: "flex", justifyContent: "space-between", padding: "9px 14px", cursor: "pointer", fontSize: 13, borderBottom: `1px solid ${T.borderLight}` }}
              onMouseEnter={e => e.currentTarget.style.background = T.blueLight}
              onMouseLeave={e => e.currentTarget.style.background = "transparent"}
            >
              <span style={{ color: T.text }}>{s.name}</span>
              <span style={{ fontSize: 11, color: T.textMuted }}>{s.code}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/** 排行榜 Tab（直接渲染 TopFoodsPanel） */
function RankingTab({ onSelectFood }) {
  return (
    <div style={{ maxWidth: 1080, margin: "0 auto", padding: "32px 24px" }}>
      <TopFoodsPanel onSelectFood={onSelectFood} />
    </div>
  );
}

/** AI 助手 Tab（直接渲染 AssistantPanel） */
function AssistantTab({ onSelectFood }) {
  return (
    <div style={{ maxWidth: 1080, margin: "0 auto", padding: "24px 24px 40px" }}>
      <AssistantPanel
        onSelectFood={onSelectFood}
        population=""
        style={{ maxWidth: "100%", minHeight: 680 }}
      />
    </div>
  );
}

// ─── 主頁元件（HomePage）───────────────────────────────────────────
export function HomePage() {
  const [activeTab,   setActiveTab]   = useState("search");
    // 從其他 Tab 帶入的食品編號（用於跨 Tab 查詢食品）
  const [initialCode, setInitialCode] = useState(null);
    // 計數器，確保每次選擇新食品時 SearchTab 都重新掛載（清除舊結果
  const selectCountRef = useRef(0);
  const [searchKey, setSearchKey] = useState("default");

    /** 點擊 Logo 回首頁（清除搜尋結果，回到英雄區塊） */
  const handleLogoClick = () => {
    setActiveTab("search");
    setInitialCode(null);
    setSearchKey(`home-${Date.now()}`);
  };

    /**
   * 從排行榜或助手點擊食品後的處理函式。
   * 自動切換到食品查詢 Tab 並搜尋該食品。
   *
   * @param {string} code - 食品整合編號
   */
  const handleSelectFood = (code) => {
    selectCountRef.current += 1;
    setInitialCode(code);
    setSearchKey(`${code}-${selectCountRef.current}`);
    setActiveTab("search");
  };

  return (
    <div style={{ minHeight: "100vh", background: T.bg, fontFamily: "'PingFang TC', 'Noto Sans TC', 'Microsoft JhengHei', sans-serif" }}>
      <TopNav activeTab={activeTab} onChange={setActiveTab} onLogoClick={handleLogoClick} />

      {activeTab === "search" && (
        <SearchTab
          key={searchKey}
          initialCode={initialCode}
          onNavigate={setActiveTab}
        />
      )}
      {activeTab === "ranking" && (
        <RankingTab onSelectFood={handleSelectFood} />
      )}
      {activeTab === "assistant" && (
        <AssistantTab onSelectFood={handleSelectFood} />
      )}
    </div>
  );
}