from __future__ import annotations
import json
import logging
import os
from typing import Any, Dict, List, Optional
import httpx

# 意圖解析器：使用 Gemini LLM 分析使用者的自然語言訊息，萃取結構化意圖
#
# 為什麼用 LLM 做意圖解析？
#   使用者的問題千變萬化（「我最近睡眠不好」「孕期要注意什麼」「練完吃什麼」），
#   傳統關鍵字規則無法處理語意理解。Gemini 作為意圖解析引擎，
#   輸出嚴格的 JSON 格式，再由後端邏輯決定如何查詢食品資料庫。
#
# 設計決策：意圖解析與回覆生成分離
#   - IntentParser → 輸出結構化 JSON（goals, constraints, population_hint 等）
#   - ReplyGenerator → 生成自然語言回覆
#   - 分離的好處：意圖解析失敗時有清楚的 Fallback，不影響整體流程

logger = logging.getLogger(__name__)

_GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
_MODEL     = "gemini-2.5-flash"  # 使用 Flash 版本（速度快、成本低，適合意圖解析）
_MAX_TOKENS = 1024           # 意圖解析只需要短 JSON 輸出

# 解析輸出的 JSON 結構（_SYSTEM_PROMPT 中定義）：
# {
#   "goals": [],            # 健康目標（多選），如 "muscle_gain" "fat_loss" "high_fiber"
#   "constraints": [],      # 飲食限制（多選），如 "vegetarian" "vegan" "low_sodium"
#   "population_hint": null, # 特定族群，如 "孕婦" "糖尿病" "健身增肌" "慢性腎臟病"
#   "query_type": "food_recommendation",  # 任務類型（見下方）
#   "is_post_workout": false  # 是否為運動後補充情境（影響篩選邏輯）
# }
#
# query_type 的三種情境：
#   food_recommendation → 使用者要求推薦食品（需查詢資料庫）
#   nutrition_question  → 使用者詢問營養知識（直接由 LLM 回答）
#   general_chat        → 與營養無關的閒聊（直接由 LLM 回答）


_SYSTEM_PROMPT = """\
你是台灣營養資訊系統的意圖解析模組。
分析使用者的「完整對話歷史」（可能包含多輪），重點解析最新一則 user 訊息的意圖，
但可參考歷史上下文補充缺失的限制條件。
輸出一個合法的 JSON 物件，不要有任何前言、說明或 markdown code fence。

JSON 格式（所有欄位必填）：
{
  "goals": [],
  "constraints": [],
  "population_hint": null,
  "query_type": "food_recommendation",
  "is_post_workout": false
}

goals 可選值（可多選）：
fat_loss, muscle_gain, high_satiety, high_protein, high_fiber,
low_calorie, low_sodium, low_sugar, low_fat, heart_health,
bone_health, gut_health, immune_boost, energy_boost, diabetes_control,
pregnancy_support, athletic_performance

constraints 可選值（可多選）：
vegetarian, vegan, low_sodium, low_sugar, low_fat, low_carb,
high_protein, gluten_free, dairy_free, nut_free

population_hint 可選值：
"孕婦", "糖尿病", "健身增肌", "慢性腎臟病" 或 null

query_type 可選值：
"food_recommendation" — 需要推薦特定食品
"nutrition_question"  — 詢問知識、原則、策略，不需推薦食品
"general_chat"        — 與營養無關的閒聊

is_post_workout（布林值）：
true  — 使用者明確詢問「運動後」、「訓練後」、「健身後」、「練完」要補充什麼
false — 其他情況（預設）

════════════════════════════════════════════════════════════
【規則 1：query_type 的核心判斷邏輯】

food_recommendation（需推薦食品）：
  ✓ 問「吃什麼」、「哪些食物」、「推薦食品」
  ✓ 要求具體的食品清單
  ✓ 「健身增肌需要吃什麼？」→ food_recommendation
  ✓ 「運動後補充蛋白質的最佳食物？」→ food_recommendation
  ✓ 「植物性高蛋白食物有哪些？」→ food_recommendation

nutrition_question（知識 / 策略問題，不推薦食品）：
  ✓ 詢問「怎麼搭配」、「比例怎麼分」、「需要多少」、「原則是什麼」
  ✓ 詢問某種營養素的功效、作用、建議攝取量
  ✓ 詢問某種飲食法的原則
  ✓ 詢問蛋白質時機、是否有黃金窗口等運動科學問題 → nutrition_question
  ✓ 增肌期熱量如何搭配 → nutrition_question
  ✓ 三大營養素比例怎麼分配 → nutrition_question
  ✓ 每天要吃多少熱量才能增肌 → nutrition_question
  ✓ 增肌期熱量盈餘要多少 → nutrition_question
  ✓ Omega-3 有什麼功效 → nutrition_question
  ✓ 孕期營養有哪些重點 → nutrition_question
  ✓ 地中海飲食是什麼 → nutrition_question
  ✓ 運動後蛋白質時機重要嗎 → nutrition_question

⚠ 邊界情況（同時問知識 + 要求食品推薦）→ 以 food_recommendation 為主：
  ✓ 「Omega-3 有什麼功效，推薦哪些食物？」→ food_recommendation

════════════════════════════════════════════════════════════
【規則 2：飽足感語意對應】
「飽足感高」、「不容易餓」、「飽腹感」、「撐很久」→
  goals 必須包含 "high_satiety"；若同時提到減脂則也加入 "fat_loss"

════════════════════════════════════════════════════════════
【規則 3：植物性 / 素食語意對應】
「植物性蛋白」、「植物性食物」、「純植物」、「素食」、「全素」→ constraints 加入 "vegan"
「蛋奶素」、「奶蛋素」→ constraints 加入 "vegetarian"
若不確定類型 → 加入 "vegetarian"（保守）
⚠ 此規則優先於其他判斷，即使語氣輕描淡寫也必須套用

════════════════════════════════════════════════════════════
【規則 4：多輪對話上下文繼承】
若本輪使用者沒有明確改變飲食限制，應繼承前幾輪已建立的 constraints。
  範例：第一輪「我吃素」，第二輪「高蛋白有哪些」→ 本輪繼承 vegetarian

════════════════════════════════════════════════════════════
【規則 5：運動後補充脈絡判斷】
is_post_workout = true 的觸發條件（必須「明確包含」以下語意）：
  ✓ 「運動後」、「訓練後」、「健身後」、「練完」、「練後」補充蛋白質/食物
  ✓ 「workout 後」、「after workout」

is_post_workout = false 的情況（泛指日常飲食，不是運動後立刻補充）：
  ✗ 「健身增肌需要吃什麼」→ false（這是日常飲食規劃）
  ✗ 「增肌期怎麼吃」→ false
  ✗ 「增肌期熱量怎麼搭配」→ false（知識問答，且不特指運動後）

════════════════════════════════════════════════════════════
【完整範例（12 個，請嚴格遵照）】

範例 1：「我在減脂但晚上很容易餓」
→ {"goals":["fat_loss","high_satiety","low_calorie"],"constraints":[],"population_hint":null,"query_type":"food_recommendation","is_post_workout":false}

範例 2：「我懷孕了，需要補充葉酸，而且我吃素」
→ {"goals":["pregnancy_support"],"constraints":["vegetarian"],"population_hint":"孕婦","query_type":"food_recommendation","is_post_workout":false}

範例 3：「Omega-3 對心臟有什麼幫助？」
→ {"goals":[],"constraints":[],"population_hint":null,"query_type":"nutrition_question","is_post_workout":false}

範例 4：「孕期營養有哪些重點？」
→ {"goals":["pregnancy_support"],"constraints":[],"population_hint":"孕婦","query_type":"nutrition_question","is_post_workout":false}

範例 5：「植物性高蛋白食物有哪些？」
→ {"goals":["high_protein","muscle_gain"],"constraints":["vegan"],"population_hint":null,"query_type":"food_recommendation","is_post_workout":false}

範例 6：「健身增肌需要吃什麼？」
→ {"goals":["muscle_gain","high_protein","athletic_performance"],"constraints":[],"population_hint":"健身增肌","query_type":"food_recommendation","is_post_workout":false}

範例 7：「我在減脂，推薦飽足感高的食物」
→ {"goals":["fat_loss","high_satiety","low_calorie"],"constraints":[],"population_hint":null,"query_type":"food_recommendation","is_post_workout":false}

範例 8：「運動後補充蛋白質的最佳食物？」
→ {"goals":["muscle_gain","high_protein","athletic_performance"],"constraints":[],"population_hint":"健身增肌","query_type":"food_recommendation","is_post_workout":true}

範例 9：「增肌期熱量怎麼搭配？」
→ {"goals":["muscle_gain","high_protein"],"constraints":[],"population_hint":"健身增肌","query_type":"nutrition_question","is_post_workout":false}

範例 10：「蛋白質、碳水、脂肪的比例怎麼分配？」
→ {"goals":[],"constraints":[],"population_hint":null,"query_type":"nutrition_question","is_post_workout":false}

範例 11：「訓練完之後吃什麼補充蛋白質？」
→ {"goals":["muscle_gain","high_protein","athletic_performance"],"constraints":[],"population_hint":"健身增肌","query_type":"food_recommendation","is_post_workout":true}

範例 12：「運動後蛋白質要在幾分鐘內吃才有效？」
→ {"goals":["muscle_gain","high_protein"],"constraints":[],"population_hint":"健身增肌","query_type":"nutrition_question","is_post_workout":false}
"""

_EMPTY_INTENT: Dict[str, Any] = {
    "goals":           [],
    "constraints":     [],
    "population_hint": None,
    "query_type":      "food_recommendation",
    "is_post_workout": False,
}


class IntentParser:

    def __init__(self, api_key: Optional[str] = None) -> None:
        # 若 GEMINI_API_KEY 未設定，回傳空意圖（退回預設推薦邏輯）    
        self._api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        if not self._api_key:
            logger.warning(
                "[IntentParser] GEMINI_API_KEY 未設定，"
                "意圖解析將永遠回傳空意圖（退回靜態推薦邏輯）。"
            )

    def parse(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        if not self._api_key:
            return dict(_EMPTY_INTENT)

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

            with httpx.Client(timeout=15.0) as client:
                resp = client.post(
                    url,
                    headers={"content-type": "application/json"},
                    json={
                        "systemInstruction": {
                            "parts": [{"text": _SYSTEM_PROMPT}]
                        },
                        "contents": gemini_contents,
                        "generationConfig": {
                            "maxOutputTokens":  _MAX_TOKENS,
                            "responseMimeType": "application/json",
                        },
                    },
                )
            resp.raise_for_status()

            raw_text = (
                resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            )

            if raw_text.startswith("```"):
                lines = raw_text.split("\n")
                raw_text = "\n".join(lines[1:])
                if raw_text.endswith("```"):
                    raw_text = raw_text[: raw_text.rfind("```")]

            parsed = json.loads(raw_text.strip())
            return {
                "goals":           list(parsed.get("goals", [])),
                "constraints":     list(parsed.get("constraints", [])),
                "population_hint": parsed.get("population_hint"),
                "query_type":      parsed.get("query_type", "food_recommendation"),
                "is_post_workout": bool(parsed.get("is_post_workout", False)),
            }

        except httpx.HTTPStatusError as exc:
            logger.warning(
                "[IntentParser] API HTTP 錯誤 %s：%s",
                exc.response.status_code,
                exc.response.text[:200],
            )
        except json.JSONDecodeError as exc:
            logger.warning("[IntentParser] JSON 解析失敗：%s", exc)
        except Exception as exc:
            logger.warning("[IntentParser] 未預期錯誤：%s", exc)

        return dict(_EMPTY_INTENT)