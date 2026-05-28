/**
 * @file NutriLensTab.jsx
 * @description 「營養概覽」Tab 的資料載入與頁面組裝元件。
 *
 * ─────────────────────────────────────────────────────────────────
 * 架構定位
 * ─────────────────────────────────────────────────────────────────
 * 此元件屬於「展示層（Presentation Layer）」，介於以下兩者之間：
 *   - API 服務層：nutritionApi.js → getNutriLens()
 *   - 純展示元件：NutriLensCard.jsx → NutriLensCardGrid
 *
 * 資料流（單向）：
 *   用戶切換至「營養概覽」Tab
 *     → NutriLensTab 發起 GET /recommendation/{code}/nutrilens
 *     → 後端 NutriLensService 計算交通燈號與每日額度百分比
 *     → toNutriLensViewModel() 將 API Schema 轉為前端 ViewModel
 *     → NutriLensCardGrid 渲染卡片網格
 *
 * ─────────────────────────────────────────────────────────────────
 * 設計決策：Lazy Loading（延遲載入）
 * ─────────────────────────────────────────────────────────────────
 * 此端點刻意與主要推薦端點（GET /recommendation/{code}）分離，
 * 原因是「營養概覽」Tab 只在用戶主動切換時才需要資料，
 * 避免每次食品查詢都計算不必要的交通燈號，提升主端點回應速度。
 *
 * ─────────────────────────────────────────────────────────────────
 * 防重複請求機制
 * ─────────────────────────────────────────────────────────────────
 * useEffect 的依賴陣列包含 [integrationCode, population]，
 * 且加入 `if (!integrationCode || vm)` 守門條件：
 *   - 同一食品切換 Tab 不會重複發請求（vm 已有值）
 *   - 切換到不同食品時，因 integrationCode 改變而重新請求
 *   - population（族群）改變時也會重新請求（影響 DV/MRV 基準）
 *
 * ─────────────────────────────────────────────────────────────────
 * 營養概覽概念說明
 * ─────────────────────────────────────────────────────────────────
 * 營養概覽是「資訊透明化」工具，非評分系統：
 *   - 益處指標（蛋白質、纖維、鈣）：顯示佔每日建議量（DV）的 %
 *   - 限制指標（鈉、糖、飽和脂肪）：顯示佔每日上限（MRV）的 %
 * 燈號（GREEN / AMBER / RED）由後端計算完畢後直接回傳，
 * 前端只負責將燈號對應至 CSS 色彩 token 並渲染卡片。
 *
 * 參考 DV / MRV 標準來源：
 *   - 蛋白質 DV 50g：IOM DRI 2006（0.8g/kg × 62kg 標準體重）
 *   - 纖維 DV 25g：IOM AI
 *   - 鈣 DV 1000mg：IOM RDA（19–50 歲）
 *   - 鈉 MRV 2000mg：WHO Guideline: Sodium intake for adults and children, 2023
 *   - 糖 MRV 50g：WHO Guideline: Sugars intake for adults and children, 2015
 *   - 飽和脂肪 MRV 20g：Sacks FM et al. Circulation 2017; AHA Dietary Guidelines
 *
 * @param {object}  props
 * @param {string}  props.integrationCode - FDA 整合編號，格式 "f{N}_{ID}"（例如 "f0_30"）
 * @param {string}  [props.population=""] - 族群名稱（空字串 = 一般成人）；
 *                                          傳入後後端使用族群專屬 DV/MRV，
 *                                          例如孕婦鐵質 DV 從 10mg 提升至 27mg
 */

import { useEffect, useState } from "react";
import { getNutriLens } from "../../services/nutritionApi.js";
import { toNutriLensViewModel } from "../../presentation/mappers/nutrilensViewModel.js";
import { NutriLensCardGrid } from "./NutriLensCard.jsx";
import { colors, typography, spacing, radii, borders } from "../../theme/tokens.js";


// ─── 載入中狀態元件 ──────────────────────────────────────────────────────────

/**
 * API 請求進行中時顯示的旋轉載入動畫。
 * 使用 CSS keyframes（@keyframes spin）實作旋轉，
 * 動畫定義內嵌在 <style> 標籤中，避免引入額外的 CSS 檔案。
 */
function LoadingState() {
    return (
        <div style={{
            display:       "flex",
            flexDirection: "column",
            alignItems:    "center",
            gap:           spacing.lg,
            padding:       `${spacing.xxxl * 2}px 0`,
            color:         colors.text.muted,
        }}>
            {/* 旋轉圓環：使用 border + borderTopColor 製造缺口視覺效果 */}
            <div style={{
                width:          36,
                height:         36,
                borderRadius:   "50%",
                border:         `3px solid ${colors.border.base}`,
                borderTopColor: colors.brand,       // 僅頂部邊框使用品牌色，製造旋轉感
                animation:      "spin 0.8s linear infinite",
            }} />
            <p style={{ margin: 0, fontSize: typography.size.base }}>載入 營養概覽 資料中...</p>
            {/* spin keyframes：0.8 秒一圈，線性速度曲線（不加減速） */}
            <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
        </div>
    );
}


// ─── 錯誤狀態元件 ──────────────────────────────────────────────────────────

/**
 * API 請求失敗時顯示的錯誤訊息區塊。
 * 紅色背景配合 tokens.js 的語意色彩系統，與全站其他錯誤提示保持一致。
 *
 * @param {object} props
 * @param {string} props.message - 來自 catch 區塊的錯誤訊息字串
 */
function ErrorState({ message }) {
    return (
        <div style={{
            textAlign:    "center",
            padding:      `${spacing.xxxl}px 0`,
            color:        "#e24b4a",     // 對應 tokens.js raw.red500
            background:   "#fef2f2",     // 對應 tokens.js raw.red50
            borderRadius: radii.md,
            fontSize:     typography.size.base,
        }}>
            {message}
        </div>
    );
}


// ─── 份量換算提示元件 ─────────────────────────────────────────────────────────

/**
 * 顯示份量換算提示（由後端 NutriLensService._build_serving_note() 生成）。
 *
 * 背景說明：
 *   營養概覽的所有數值皆以每 100g 可食部為基準，
 *   但部分食品的典型攝取量遠不足 100g（如堅果 30g、奶粉 30g），
 *   若用戶直接用卡片上的數字估算每日攝取，容易高估影響。
 *   此提示文字由後端依食品類別自動生成，例如：
 *     「此類食品典型一份為一份(30g)，以實際份量換算，每份熱量約 49kcal。」
 *
 * 後端份量對照表（PortionContext.PORTIONS）：
 *   堅果及種子類 → 30g；乳品類 → 240ml；蛋類 → 55g 等
 *   若典型份量恰好等於 100g，後端回傳 null，此元件不渲染任何內容。
 *
 * @param {object}      props
 * @param {string|null} props.note - 後端回傳的份量換算提示文字（null 則不渲染）
 */
function ServingNote({ note }) {
    // note 為 null 時，後端判斷典型份量 = 100g，無需提示
    if (!note) return null;
    return (
        <div style={{
            marginBottom: spacing.lg,
            padding:      `${spacing.sm}px ${spacing.md}px`,
            background:   "#eff6ff",     // 藍色淺底，視覺上屬於「資訊」而非「警告」
            border:       "0.5px solid #93c5fd",
            borderRadius: radii.md,
            fontSize:     typography.size.xs,
            color:        "#1d4ed8",
            lineHeight:   typography.lineHeight.base,
        }}>
            ℹ {note}
        </div>
    );
}


// ─── 區塊標題元件 ─────────────────────────────────────────────────────────────

/**
 * 「營養概覽」區塊的 h3 標題，帶底部分隔線。
 * 用於視覺上將不同資訊區塊分隔清楚。
 *
 * @param {object}    props
 * @param {ReactNode} props.children - 標題文字內容
 */
function SectionTitle({ children }) {
    return (
        <h3 style={{
            margin:        `0 0 ${spacing.md}px`,
            fontSize:      typography.size.md,
            fontWeight:    "semibold",
            color:         colors.text.primary,
            paddingBottom: spacing.sm,
            borderBottom:  borders.thin,     // 0.5px 細線，來自 tokens.js borders.thin
        }}>
            {children}
        </h3>
    );
}


// ─── 主要元件（對外匯出） ─────────────────────────────────────────────────────

/**
 * NutriLensTab — 「營養概覽」Tab 的頂層組裝元件。
 *
 * 狀態管理（三個 useState）：
 *   vm      → 從 API 取得並經 ViewModel 轉換後的資料，初始為 null
 *   loading → true 時顯示 LoadingState，false 時顯示內容或錯誤
 *   error   → 非空字串時顯示 ErrorState
 *
 * 請求時機（useEffect）：
 *   僅在下列條件同時成立時發出 API 請求：
 *     1. integrationCode 不為空（有合法食品編號）
 *     2. vm 尚未有值（同一食品不重複請求）
 *   當 integrationCode 或 population 改變時，Effect 重新執行。
 *
 * 渲染優先順序：
 *   loading → LoadingState
 *   error   → ErrorState
 *   vm 為空 → null（避免渲染空白元件）
 *   正常    → ServingNote + 說明文字 + NutriLensCardGrid
 */
export function NutriLensTab({ integrationCode, population = "" }) {
    const [vm,      setVm]      = useState(null);
    const [loading, setLoading] = useState(false);
    const [error,   setError]   = useState(null);

    useEffect(() => {
        // 守門條件：integrationCode 必須存在，且尚未取得資料
        // 防止切換 Tab 時重複發送相同請求
        if (!integrationCode || vm) return;

        setLoading(true);
        setError(null);

        // 呼叫 API → 轉換 ViewModel → 儲存至 state
        // getNutriLens() 位於 nutritionApi.js，呼叫 GET /recommendation/{code}/nutrilens
        // toNutriLensViewModel() 位於 nutrilensViewModel.js，將 NutriLensSchema 轉為前端 ViewModel：
        //   - 燈號字串（GREEN/AMBER/RED）→ variantTokens 色彩 token 物件
        //   - is_limit 欄位 → contextLabel（「已用」或「達標」）
        //   - dv_pct clamped 至 100 → 供環形圖計算弧長（超標時前端顯示閃爍動畫）
        getNutriLens(integrationCode, population)
            .then((schema) => setVm(toNutriLensViewModel(schema)))
            .catch((err)   => setError(err?.message ?? "營養概覽 資料載入失敗"))
            .finally(()    => setLoading(false));
    }, [integrationCode, population]);  // 食品編號或族群改變時重新請求

    // 狀態一：載入中
    if (loading) return <LoadingState />;

    // 狀態二：載入失敗
    if (error)   return <ErrorState message={error} />;

    // 狀態三：尚未取得資料（初始狀態，避免渲染空殼）
    if (!vm)     return null;

    // 狀態四：正常渲染
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: spacing.xxxl }}>

            {/*
              * 份量換算提示（可選）
              * vm.servingNote 由後端 NutriLensService._build_serving_note() 依食品類別生成，
              * 告知用戶卡片數值為每 100g 基準，實際一份份量可能不同。
              * 若典型份量 = 100g（如雞胸肉），後端回傳 null，此元件不渲染。
              */}
            <ServingNote note={vm.servingNote} />

            <section>
                <SectionTitle>營養概覽</SectionTitle>

                {/*
                  * 功能說明文字：向用戶解釋卡片數值的計算基準
                  *   - 每日建議量（DV）：IOM DRI 2006 / 台灣 DRI 第八版
                  *   - 每日上限（MRV）：WHO / AHA / ADA 相關指引
                  * 燈號代表食品本身含量的安全性，非評分高低。
                  */}
                <p style={{
                    margin:     `0 0 ${spacing.lg}px`,
                    fontSize:   typography.size.sm,
                    color:      colors.text.secondary,
                    lineHeight: typography.lineHeight.base,
                }}>
                    依每 100g 含量對照每日建議量（DV）或上限（MRV）。
                    燈號呈現食品本身的安全性，環形圖顯示佔用每日額度的比例。
                </p>

                {/*
                  * NutriLensCardGrid：依 is_limit 欄位將 vm.items 分為兩個區塊渲染：
                  *   「益處指標（越高越好）」：蛋白質、纖維、鈣
                  *   「限制指標（越低越好）」：熱量、鈉、糖、飽和脂肪
                  * 燈號色彩已由 toNutriLensViewModel() 轉換為 variantTokens token 物件，
                  * NutriLensCardGrid 直接使用 token.bg / token.accent 等屬性渲染樣式。
                  */}
                <NutriLensCardGrid items={vm.items} />
            </section>
        </div>
    );
}