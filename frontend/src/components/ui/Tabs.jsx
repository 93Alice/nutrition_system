/**
 * @file Tabs.jsx
 * @description 通用 Tab 切換列元件。
 *
 * 此元件為基礎 UI 元件，由 ResultHeader 區域的 Tab 列使用。
 * 注意：ResultPanel.jsx 有自己實作的 TabBar，兩者樣式不同：
 *   - Tabs.jsx（此檔）：依 tokens.js 的色彩系統
 *   - ResultPanel 的 TabBar：依 ResultPanel 內部的 D 色彩物件
 *
 * Props：
 *   tabs     — Tab 設定陣列，每項包含 { id, label }
 *   activeId — 當前選中的 Tab id
 *   onChange — Tab 切換回呼函式，傳入選中的 Tab id
 */

import { colors, typography, spacing, borders } from "../../theme/tokens";

export function TabList({ tabs, activeId, onChange }) {
  return (
    <div
      style={{
        display:      "flex",
        borderBottom: borders.base,
        overflowX:    "auto",
      }}
    >
      {tabs.map((tab) => {
        const isActive = tab.id === activeId;
        return (
          <button
            key={tab.id}
            onClick={() => onChange(tab.id)}
            style={{
              padding:      `${spacing.md}px ${spacing.xl}px`,
              fontSize:     typography.size.base,
              border:       "none",
              background:   isActive ? colors.bg.page : "transparent",
              color:        isActive ? colors.text.primary : colors.text.secondary,
              borderBottom: isActive
                ? `2px solid ${colors.brand}`
                : "2px solid transparent",
              cursor:     "pointer",
              whiteSpace: "nowrap",
              transition: "color 0.15s, border-color 0.15s",
            }}
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}
