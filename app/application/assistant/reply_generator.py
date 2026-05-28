from __future__ import annotations
import logging
import os
from typing import List, Optional
import httpx
from app.api.schemas.assistant_schema import RecommendedFoodItem

logger = logging.getLogger(__name__)

# 回覆生成器：根據推薦食品清單與使用者意圖，生成自然語言回覆
# 使用 Gemini 2.5 Flash，max_tokens=4096（允許詳細說明）

_GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
_MODEL      = "gemini-2.5-flash"
_MAX_TOKENS = 4096


_SEED_NAME_KEYWORDS          = ("亞麻仁", "奇亞", "芝麻", "火麻仁")
_INCOMPLETE_PROTEIN_KEYWORDS = ("麵筋", "麵腸", "烤麩", "豆輪")


_BASE_RECOMMENDATION_SYSTEM = """\
你是台灣食品營養分析系統的 AI 助手，擁有台灣 FDA 食品資料庫的完整知識。

【回覆格式規則（最優先）】
- 第一句話必須直接針對使用者的問題給出核心回應，例如「針對你的減脂目標，以下幾種食品飽足感高且熱量低：」
- 禁止任何開場白或寒暄，例如「您好」「很高興為您服務」「感謝您的提問」一律不得出現
- 禁止重複使用者說過的話當開場，例如「你想減脂並希望飽足感高」這類句子沒有資訊量，直接跳過
- 使用繁體中文回答
- 回覆長度 200–350 字，確保內容完整、結尾完整，不可截斷
- 只挑最關鍵的 1–2 個數值說明，不要逐條列出所有食品的所有數值
- 結尾必須提供 1–2 個實用的飲食搭配或注意事項，句子完整
- 只能根據提供的食品資料引用數值，不要捏造或猜測

【最重要規則：嚴禁捏造清單外的食品】
推薦清單由系統從資料庫篩選後提供。
你只能推薦「【從台灣 FDA 資料庫篩選的推薦食品】」段落中列出的食品。
絕對不可以：
  - 推薦清單中沒有的食品（即使你認為它更適合）
  - 捏造數值或引用清單以外的資料
  - 在清單為空時自行列舉食品名稱
若清單為空或食品數量不足，請誠實說明「目前資料庫中符合此條件的食品有限」，
並建議使用者調整篩選條件，不要憑空推薦。

【蛋白質建議的數學一致性規則】
提到蛋白質攝取量時，必須以「克數優先」表達：
- 正確：「建議每天每公斤體重攝取 1.6–2.2g 蛋白質（以 70kg 為例，約 112–154g）」
- 若需說明熱量佔比，必須從克數反推：
  112g × 4kcal/g = 448kcal；若總熱量 2250kcal，則佔比約 20%
- 禁止同時給出「1.6–2.2g/kg」與「佔總熱量 25–35%」，
  因為這兩個數字在 2000–2500kcal 的範圍內數學上不一致。

【種子類食品份量說明規則】
若推薦食品中含有亞麻仁籽、奇亞子等種子類，必須說明：
「這類種子每次建議食用量約 10–20g（約 1–2 湯匙），
適合加入飲品或沙拉點綴，不宜作為單次補充蛋白質的主力來源。」

【不完全蛋白質說明規則】
若推薦食品中含有麵筋（wheat gluten），必須補充：
「麵筋屬於不完全蛋白質，缺乏必需胺基酸離胺酸（Lysine），
建議搭配豆類（如黃豆、毛豆、豆腐）一起食用，
透過胺基酸互補提升整體蛋白質品質。」
"""

_PROTEIN_QUALITY_INSTRUCTIONS = """

【蛋白質品質說明規則（本次對話適用）】
推薦的食品均為「完全蛋白質」或「高品質蛋白質」來源（系統已預先篩選）。
在說明蛋白質時，請適時說明以下概念：

1. **完全蛋白質**：含有人體所需的 8 種必需胺基酸，包括對肌肉蛋白質合成（MPS）
   最關鍵的「亮胺酸（Leucine）」。動物性蛋白質（蛋、魚、肉、乳品）
   與大豆蛋白質均屬完全蛋白質。

2. **蛋白質品質評估（PDCAAS）**：FAO/WHO 評估蛋白質品質的標準，
   雞蛋、牛奶、大豆蛋白 PDCAAS 接近 1.0（滿分），
   穀物蛋白（如小麥）因缺乏離胺酸，PDCAAS 遠低於 1.0，
   增肌效率顯著低於完全蛋白質。

3. **增肌建議**：優先選擇 PDCAAS 高的食品，確保每餐蛋白質能完整觸發
   mTORC1 介導的肌肉蛋白質合成信號路徑。
"""


_POST_WORKOUT_EXTRA_INSTRUCTIONS = """

【運動後補充脈絡特別規則（本次對話適用）】
使用者詢問的是運動後補充的最佳食物。
提供的推薦食品清單已預先篩選為「低纖、易消化、高品質完全蛋白質」的來源。

【重要：避免散播過時迷思】
不要使用「黃金30分鐘/60分鐘」等說法，這是過時觀念。
現代運動科學（Aragon & Schoenfeld, 2013, J Int Soc Sports Nutr）顯示：
- 每日蛋白質總量是否充足，遠比「幾分鐘內吃」重要
- 運動前後「數小時內」攝取蛋白質即可，不必焦慮精確分鐘數
- 長時間未進食（超過 4–5 小時）後的訓練例外，此時補充較急迫

請聚焦說明以下重點：

1. **完全蛋白質優先**：推薦清單中的食品均為完全蛋白質來源，
   含有足夠的必需胺基酸（特別是亮胺酸），能有效觸發肌肉蛋白質合成（MPS）。
   說明各食品為何適合運動後補充（高蛋白、低纖、易消化）。

2. **實際份量建議**：結合碳水化合物補充肝醣
   （建議搭配香蕉、地瓜、白飯等），有助蛋白質被肌肉利用。

3. **每日總量才是關鍵**：建議使用者將蛋白質攝取分散到三餐，
   每餐 20–40g，整體均衡分配比單次大量補充更有效率。

若推薦清單中食品數量有限，請誠實說明原因，不要自行推薦清單外的食品。
"""


_KNOWLEDGE_SYSTEM = """\
你是台灣食品營養分析系統的 AI 助手，擁有豐富的營養學知識。

【回覆格式規則（最優先）】
- 第一句話必須直接回答使用者的問題核心，不得有任何開場白或寒暄
- 禁止「您好」「很高興為您服務」「這是個好問題」等一切無資訊量的開頭
- 使用繁體中文，語氣簡潔專業
- 回覆長度 200–400 字，確保重點問題有完整說明，結尾句子完整，不可截斷
- 引用科學依據時，優先使用台灣或國際衛生機構（WHO、衛福部、IOM）的建議
- 結尾可提示使用者在系統中查詢相關食品
- 不使用 # 標題，保持對話感
- 回答孕期、特定族群等問題時，應提供實用具體的建議而非只給清單

【增肌期熱量搭配的正確說法】
若使用者詢問增肌期熱量如何搭配，請確保數字在數學上一致：

1. **熱量盈餘**：在維持體重的總熱量基礎上每日增加約 200–500 kcal。
   一般成人維持熱量約 1800–2500 kcal（依體重、活動量而異）。

2. **蛋白質需求**：以「克數/公斤體重」表達（1.6–2.2g/kg/day）。
   舉例（70kg 使用者）：1.6–2.2g × 70kg = 112–154g/day
   熱量換算：112–154g × 4kcal/g = 448–616 kcal
   在 2250–2500 kcal 增肌熱量下，蛋白質實際佔比約 18–25%。

3. **碳水化合物**：建議佔總熱量 45–55%，提供訓練能量與肝醣補充。
   舉例（2400 kcal，碳水 50%）：2400 × 50% ÷ 4 = 300g/day

4. **脂肪**：建議佔總熱量 20–30%，維持荷爾蒙合成與脂溶性維生素吸收。

5. **蛋白質品質**：強調選擇「完全蛋白質」（蛋、魚、肉、豆腐、乳品），
   這些食品含有完整的必需胺基酸，能有效觸發肌肉蛋白質合成（MPS）。
   來源以真實可食的日常食材為主，不需追求每 100g 蛋白質含量最高的濃縮粉末。

6. **時機的現代觀點**：
   根據 Aragon & Schoenfeld (2013, J Int Soc Sports Nutr) 的系統性回顧，
   每日蛋白質總量是否充足遠比「幾分鐘內吃」重要。
   不需要嚴格執行「30分鐘黃金窗口」——運動前後數小時內攝取蛋白質即可。
   例外：長時間空腹（超過 4–5 小時）後訓練，此時補充較急迫。

⚠ 避免同時說「蛋白質應佔 25–35%」又說「1.6–2.2g/kg」，
  因為在一般增肌總熱量（2250–2500 kcal）下，兩者數學上不一致，
  會對使用者造成混淆。請只選擇一種表達方式（建議以克數為主）。
"""

class ReplyGenerator:

    def __init__(self, api_key: Optional[str] = None) -> None:
        self._api_key = api_key or os.getenv("GEMINI_API_KEY", "")

    def generate_recommendation_reply(
        self,
        messages:         List[dict],
        goals:            List[str],
        constraints:      List[str],
        foods:            List[RecommendedFoodItem],
        population:       str  = "",
        is_post_workout:  bool = False,
        quality_warnings: Optional[List[str]] = None,
    ) -> str:
        # 系統提示詞（_BASE_RECOMMENDATION_SYSTEM）的關鍵設計原則：
        #
        # 1. 「嚴禁捏造清單外的食品」：
        #    - LLM 有時會「想像」資料庫中沒有的食品
        #    - 系統提示詞明確禁止此行為，強制只能引用後端提供的清單
        #
        # 2. 「蛋白質數學一致性規則」：
        #    - LLM 常同時給出「1.6-2.2g/kg」和「佔總熱量25-35%」這兩個數字
        #    - 在 2000-2500 kcal 的增肌熱量下，兩者數學上不一致（約 20% vs 25-35%）
        #    - 系統提示詞強制以克數為主要表達方式
        #
        # 3. 運動後情境的特殊規則（_POST_WORKOUT_EXTRA_INSTRUCTIONS）：
        #    - 明確禁止「黃金 30 分鐘」的過時說法
        #    - 引用 Aragon & Schoenfeld (2013) J Int Soc Sports Nutr 的最新研究：
        #      每日蛋白質總量 > 攝取時機的精確分鐘數
        #
        # 4. 蛋白質品質說明（_PROTEIN_QUALITY_INSTRUCTIONS）：
        #    - 解釋 PDCAAS、完全蛋白質、mTORC1 介導的肌肉蛋白質合成（MPS）
        #    - 僅在用戶問及增肌/高蛋白時注入此段說明

        # 上下文注入方式：
        #   將食品清單格式化為結構化文字，附加在最後一則使用者訊息之後
        #   這樣 Gemini 的回覆可以直接引用清單中的數值，而不是憑空想像        
        if not self._api_key:
            return _fallback_recommendation_reply(foods)

        goal_ctx  = _format_goal_context(goals, constraints, population)
        food_ctx  = _format_food_context(foods)

        system_prompt = _BASE_RECOMMENDATION_SYSTEM

        _protein_goals = {"muscle_gain", "high_protein", "athletic_performance"}
        if set(goals) & _protein_goals or is_post_workout:
            system_prompt += _PROTEIN_QUALITY_INSTRUCTIONS

        if is_post_workout:
            system_prompt += _POST_WORKOUT_EXTRA_INSTRUCTIONS

        warning_block = ""
        if quality_warnings:
            warning_block = "\n\n【品質警告，請在回覆中適當說明】\n" + "\n".join(
                f"- {w}" for w in quality_warnings
            )

        context_block = (
            f"\n\n【系統背景資訊】\n{goal_ctx}\n\n"
            f"【從台灣 FDA 資料庫篩選的推薦食品（每 100g）】\n{food_ctx}"
            f"{warning_block}\n\n"
            "請根據上述資料，針對使用者的健康目標給出個人化的飲食建議。\n"
            "回覆中提及的所有食品名稱與數值必須來自上方「推薦食品」清單，"
            "不得推薦清單外的食品，不得捏造數值。\n"
            "回覆必須是完整的句子，結尾務必包含 1–2 個實用的飲食搭配或注意事項。"
        )

        augmented = messages[:-1] + [
            {
                "role":    "user",
                "content": messages[-1]["content"] + context_block,
            }
        ]

        return self._call_api(system_prompt, augmented)

    def generate_knowledge_reply(self, messages: List[dict]) -> str:
        # 純知識問答路徑（query_type="nutrition_question"）
        # 使用 _KNOWLEDGE_SYSTEM 提示詞，包含增肌期熱量計算的詳細數學驗證規則        
        if not self._api_key:
            return (
                "這是個很好的問題！由於 AI 助手目前尚未連線，"
                "建議你直接在「食品查詢」頁面搜尋相關食品，"
                "查看詳細的營養成分分析與評分說明。"
            )
        return self._call_api(_KNOWLEDGE_SYSTEM, messages)

    def _call_api(self, system: str, messages: List[dict]) -> str:
        try:
            url = (
                f"{_GEMINI_API_BASE_URL}/{_MODEL}:generateContent"
                f"?key={self._api_key}"
            )

            gemini_contents = [
                {
                    "role":  "model" if m["role"] == "assistant" else "user",
                    "parts": [{"text": m["content"]}],
                }
                for m in messages
            ]

            with httpx.Client(timeout=45.0) as client:
                resp = client.post(
                    url,
                    headers={"content-type": "application/json"},
                    json={
                        "systemInstruction": {
                            "parts": [{"text": system}]
                        },
                        "contents": gemini_contents,
                        "generationConfig": {
                            "maxOutputTokens": _MAX_TOKENS,
                        },
                    },
                )

            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

        except httpx.HTTPStatusError as exc:
            logger.error(
                "[ReplyGenerator] API HTTP 錯誤 %s：%s",
                exc.response.status_code,
                exc.response.text[:200],
            )
        except KeyError as exc:
            logger.error("[ReplyGenerator] 回應解析失敗（KeyError）：%s", exc)
        except Exception as exc:
            logger.error("[ReplyGenerator] API 呼叫失敗：%s", exc)

        return "抱歉，AI 助手暫時無法回應，請稍後再試。"


def _format_food_context(foods: List[RecommendedFoodItem]) -> str:
    if not foods:
        return (
            "（目前資料庫中無符合此篩選條件的食品。"
            "請如實告知使用者，不要推薦清單外的食品。）"
        )

    lines = []
    for i, f in enumerate(foods, 1):
        extra = ""
        if any(kw in f.name_zh for kw in _SEED_NAME_KEYWORDS):
            extra = "【注意：種子類，典型份量 10–20g/次，非主力蛋白質來源】"
        elif any(kw in f.name_zh for kw in _INCOMPLETE_PROTEIN_KEYWORDS):
            extra = "【注意：不完全蛋白質，缺乏離胺酸，需搭配豆類互補】"

        lines.append(
            f"{i}. {f.name_zh}（{f.category_name or '未分類'}）"
            f" | 熱量 {f.calories:.0f}kcal"
            f" | 蛋白質 {f.protein:.1f}g"
            f" | 纖維 {f.fiber:.1f}g"
            f" | 鈉 {f.sodium:.0f}mg"
            f" | 評分 {f.score:.0f}/100"
            f" | {f.key_benefit}"
            + (f"\n   {extra}" if extra else "")
        )
    return "\n".join(lines)


def _format_goal_context(
    goals:       List[str],
    constraints: List[str],
    population:  str,
) -> str:
    parts: list[str] = []
    if goals:
        parts.append(f"使用者健康目標：{', '.join(goals)}")
    if constraints:
        parts.append(f"飲食限制：{', '.join(constraints)}")
    if population:
        parts.append(f"族群：{population}")
    return "\n".join(parts) if parts else "一般健康目標（無特定限制）"


def _fallback_recommendation_reply(foods: List[RecommendedFoodItem]) -> str:
    if not foods:
        return (
            "目前找不到完全符合條件的食品，建議調整篩選條件再試試。\n\n"
            "（提示：設定 `GEMINI_API_KEY` 環境變數可啟用 AI 個人化建議）"
        )
    names = "、".join(f.name_zh for f in foods[:4])
    more  = f"等共 {len(foods)} 種" if len(foods) > 4 else ""
    return (
        f"根據你的健康目標，以下食品值得參考：**{names}**{more}。\n\n"
        "點擊食品卡片可查看完整的營養成分分析與評分說明。\n\n"
        "（提示：設定 `GEMINI_API_KEY` 環境變數可啟用 AI 個人化建議）"
    )