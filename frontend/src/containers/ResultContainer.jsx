/**
 * @file ResultContainer.jsx
 * @description 食品分析結果容器元件（Container Component）。
 *
 * 職責：
 *   - 將後端 API 回應（RecommendationResponse）透過各 mapper 轉換為 ViewModel
 *   - 管理當前 Tab 的切換狀態
 *   - 將 ViewModel 分發給 ResultPanel 展示元件
 *
 * Container / Presentational 模式：
 *   此元件只處理資料轉換與狀態管理，不包含任何樣式或 JSX UI，
 *   將所有展示責任交給 ResultPanel（Presentational Component）。
 *
 * Tab 定義：
 *   - overview      總覽（關鍵營養素 + 優缺點）
 *   - contributions 評分分析（各營養素加扣分明細）
 *   - nutrilens     NutriLens（交通燈號 + 儀表板）
 *   - nutrients     營養素（原始數值表格）
 *   - explanation   詳細分析（AI 生成的說明文字）
 */

import { useState } from "react";
import {
  toHeaderViewModel,
  toOverviewViewModel,
  toContributionViewModel,
  toExplanationViewModel,
  toNutrientViewModel,
} from "../presentation/mappers/recommendationViewModel.js";
import { ResultPanel } from "../components/result/ResultPanel.jsx";

const TABS = [
  { id: "overview",      label: "總覽"    },
  { id: "contributions", label: "評分分析" },
  { id: "nutrilens",     label: "營養概覽" },
  { id: "nutrients",     label: "營養素"  },
  { id: "explanation",   label: "詳細分析" },
];

export function ResultContainer({ response }) {
  const [activeTab, setActiveTab] = useState("overview");

    // 將 API 回應轉換為各 Tab 所需的 ViewModel
  const headerVM       = toHeaderViewModel(response);
  const overviewVM     = toOverviewViewModel(response);
  const contributionVM = toContributionViewModel(response);
  const explanationVM  = toExplanationViewModel(response);
  const nutrientVM     = toNutrientViewModel(response);

    // 為 ResultPanel 補充部分欄位的原始值
  const enrichedHeaderVM = {
    ...headerVM,
    score: {
      ...headerVM.score,
      rawValue: response.score?.raw_value ?? headerVM.score?.rawValue ?? 0,
    },
  };

    // 同步 highlight 的 numeric_value 欄位（前後端命名差異的相容處理）
  const enrichedOverviewVM = {
    ...overviewVM,
    highlights: (overviewVM.highlights ?? []).map(h => ({
      ...h,
      numeric_value: h.numericValue ?? h.numeric_value ?? null,
    })),
    topPositives: (overviewVM.topPositives ?? []).map(c => ({
      ...c,
      description: c.description ?? "",
    })),
    topNegatives: (overviewVM.topNegatives ?? []).map(c => ({
      ...c,
      description: c.description ?? "",
    })),
  };

  return (
    <ResultPanel
      tabs={TABS}
      activeTab={activeTab}
      onTabChange={setActiveTab}
      headerVM={enrichedHeaderVM}
      overviewVM={enrichedOverviewVM}
      contributionVM={contributionVM}
      explanationVM={explanationVM}
      nutrientVM={nutrientVM}
      integrationCode={response.integration_code}
      population=""
    />
  );
}