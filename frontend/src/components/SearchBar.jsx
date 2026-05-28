/**
 * @file SearchBar.jsx
 * @description 食品搜尋列元件（含自動完成）。
 *
 * 功能：
 *   - 文字輸入 + 查詢按鈕
 *   - 自動完成下拉選單（debounce 300ms，最多 6 筆建議）
 *   - 點擊建議項目後直接觸發搜尋（使用建議的整合編號，非顯示名稱）
 *   - 按 Enter 觸發搜尋
 *   - 失去焦點後 150ms 關閉下拉（延遲以確保點擊事件可完成）
 *
 * initialQuery：
 *   若傳入 initialQuery，掛載時自動執行一次搜尋，
 *   用於從其他 Tab 帶入食品編號的場景。
 *
 * 注意：此元件的自動完成搜尋使用食品名稱/俗名/編號模糊比對，
 * 點擊建議項目後以整合編號（code）作為查詢值，
 * 確保搜尋結果唯一且準確。
 */

import { useState, useEffect, useRef } from "react";
import { searchFoods } from "../services/nutritionApi";
import { colors, typography, spacing, radii, borders, shadows } from "../theme/tokens";

export function SearchBar({ onSearch, initialQuery = "" }) {
    const [query,       setQuery]       = useState(initialQuery);
    const [suggestions, setSuggestions] = useState([]);
    const [showSugg,    setShowSugg]    = useState(false);
    const debounceRef = useRef(null);

    useEffect(() => {
        if (initialQuery) {
            onSearch(initialQuery);
        }
    }, []);

    useEffect(() => {
        clearTimeout(debounceRef.current);
        debounceRef.current = setTimeout(
            () => {
                searchFoods(query, 6)
                    .then(setSuggestions)
                    .catch(() => setSuggestions([]));
            },
            query ? 300 : 100,
        );
        return () => clearTimeout(debounceRef.current);
    }, [query]);

    const doSearch = (q) => {
        onSearch(q);
        setShowSugg(false);
    };

    return (
        <div style={{ position: "relative", maxWidth: 500, margin: "0 auto" }}>
            <div style={{ display: "flex", gap: spacing.sm }}>
                <input
                    value={query}
                    onChange={(e) => { setQuery(e.target.value); setShowSugg(true); }}
                    onFocus={() => setShowSugg(true)}
                    onBlur={() => setTimeout(() => setShowSugg(false), 150)}
                    onKeyDown={(e) => e.key === "Enter" && doSearch(query)}
                    placeholder="輸入食品名稱或編號（e.g. f0_30）"
                    style={{
                        flex:         1,
                        fontSize:     typography.size.md,
                        padding:      `${spacing.sm}px ${spacing.md}px`,
                        border:       borders.base,
                        borderRadius: radii.md,
                        outline:      "none",
                    }}
                />
                <button
                    onClick={() => doSearch(query)}
                    style={{
                        padding:      `${spacing.sm}px ${spacing.xl}px`,
                        background:   colors.brand,
                        color:        colors.text.inverted,
                        border:       "none",
                        borderRadius: radii.md,
                        cursor:       "pointer",
                        fontWeight:   typography.weight.medium,
                        fontSize:     typography.size.md,
                    }}
                >
                    查詢
                </button>
            </div>

            {showSugg && suggestions.length > 0 && (
                <div style={{
                    position:     "absolute",
                    top:          "100%",
                    left:         0,
                    right:        0,
                    background:   colors.bg.page,
                    border:       borders.base,
                    borderRadius: radii.md,
                    marginTop:    spacing.xs,
                    zIndex:       100,
                    boxShadow:    shadows.md,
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
                                padding:        `${spacing.sm}px ${spacing.md}px`,
                                cursor:         "pointer",
                                fontSize:       typography.size.base,
                                borderBottom:   `0.5px solid ${colors.border.subtle}`,
                            }}
                            onMouseEnter={(e) => (e.currentTarget.style.background = colors.bg.surface)}
                            onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
                        >
                            <span>{s.name}</span>
                            <span style={{ fontSize: typography.size.xs, color: colors.text.muted }}>
                                {s.code} · {s.category}
                            </span>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}