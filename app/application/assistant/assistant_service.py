from __future__ import annotations
import logging
import os
from typing import List, Optional
from app.api.schemas.assistant_schema import (
    AssistantChatResponse,
    ChatMessage,
    DetectedIntent,
    RecommendedFoodItem,
)
from app.application.assistant.food_query_builder import FoodQueryBuilder, PostFilterSpec
from app.application.assistant.intent_parser import IntentParser
from app.application.assistant.reply_generator import ReplyGenerator
from app.application.services.top_foods_service import TopFoodsService
from app.domain.services.scoring_policy import ScoringPolicy
from app.engines.policy.food_quality_policy import filter_and_annotate

# AI 助手服務：整合意圖解析、食品查詢、品質審核、回覆生成的主控服務

logger = logging.getLogger(__name__)

_MAX_RECOMMENDATIONS = 6

_SEED_CATEGORY = "堅果及種子類"
_SEED_KEYWORDS  = ("亞麻仁", "奇亞", "芝麻", "火麻仁")

_INCOMPLETE_PROTEIN_KEYWORDS = ("麵筋", "麵腸", "烤麩", "豆輪")


class AssistantService:

    def __init__(
        self,
        top_foods_service: TopFoodsService,
        api_key:           Optional[str] = None,
    ) -> None:
        _key = api_key or os.getenv("GEMINI_API_KEY", "")
        self._top_foods       = top_foods_service
        self._intent_parser   = IntentParser(api_key=_key)
        self._reply_generator = ReplyGenerator(api_key=_key)

    def chat(
        self,
        messages:   List[ChatMessage],
        population: str = "",
    ) -> AssistantChatResponse:
        # 完整處理流程：
        #
        # 步驟 1：意圖解析（IntentParser）
        #   輸入：完整對話歷史
        #   輸出：goals, constraints, population_hint, query_type, is_post_workout
        #
        # 步驟 2：分流處理
        #   若 query_type 為 "nutrition_question" 或 "general_chat"：
        #     → 直接呼叫 ReplyGenerator.generate_knowledge_reply
        #     → 不查詢資料庫，直接回覆知識問題
        #   若 query_type 為 "food_recommendation"：
        #     → 繼續步驟 3
        #
        # 步驟 3：建構查詢參數（FoodQueryBuilder）
        #   根據意圖建立 TopFoodsService 的查詢參數與後過濾規則
        #
        # 步驟 4：查詢食品資料庫（TopFoodsService）
        #   取得 50 筆候選食品（limit=50，後過濾後再縮減）
        #
        # 步驟 5：後過濾（_post_filter）
        #   依 PostFilterSpec 的條件進一步篩選候選食品
        #   例如：蛋白質 ≥ 10g，非加工型態，評分 ≥ 20 分
        #
        # 步驟 6：品質審核（filter_and_annotate）
        #   透過 FoodQualityPolicy 過濾黑名單食品，並附加軟性警告
        #
        # 步驟 7：最終截斷（[:_MAX_RECOMMENDATIONS]）
        #   最多回傳 6 筆食品（避免介面過於擁擠）
        #
        # 步驟 8：生成回覆（ReplyGenerator）
        #   根據食品清單與意圖，生成個人化自然語言建議
        #
        # 步驟 9：建構追問建議（_build_recommendation_follow_ups）
        #   依目標類型提供 3 個延伸問題，引導使用者深入探索        
        raw_messages     = [{"role": m.role, "content": m.content} for m in messages]
        asked_user_texts = [m.content for m in messages if m.role == "user"]

        intent_data      = self._intent_parser.parse(raw_messages)
        goals            = intent_data.get("goals", [])
        constraints      = intent_data.get("constraints", [])
        population_hint  = intent_data.get("population_hint")
        query_type       = intent_data.get("query_type", "food_recommendation")
        is_post_workout  = intent_data.get("is_post_workout", False)
        latest_user_text = messages[-1].content if messages else ""

        intent = DetectedIntent(
            goals=goals,
            constraints=constraints,
            population_hint=population_hint,
        )

        if query_type in ("nutrition_question", "general_chat"):
            reply = self._reply_generator.generate_knowledge_reply(raw_messages)
            return AssistantChatResponse(
                reply=reply,
                intent=intent,
                recommended_foods=[],
                follow_up_suggestions=_build_knowledge_follow_ups(
                    latest_user_text=latest_user_text,
                    goals=goals,
                    population_hint=population_hint,
                    asked_texts=asked_user_texts,
                ),
            )

        query_params = FoodQueryBuilder.build(
            goals=goals,
            constraints=constraints,
            population_hint=population_hint,
            explicit_population=population,
            is_post_workout=is_post_workout,
        )

        candidates = []
        try:
            top_result = self._top_foods.get_top_foods(
                metric=query_params.metric,
                category=query_params.category or None,
                limit=query_params.limit,
                population=query_params.population,
                exclude_dry=query_params.exclude_dry,
            )
            candidates = top_result.items
        except Exception as exc:
            logger.error("[AssistantService] TopFoodsService 呼叫失敗：%s", exc)

        filtered        = _post_filter(candidates, query_params.post_filter)
        recommended_raw = [_to_recommended_item(item) for item in filtered]

        recommended_foods, quality_warnings = filter_and_annotate(
            items=recommended_raw,
            context_post_workout=is_post_workout,
        )
        recommended_foods = recommended_foods[:_MAX_RECOMMENDATIONS]

        reply = self._reply_generator.generate_recommendation_reply(
            messages=raw_messages,
            goals=goals,
            constraints=constraints,
            foods=recommended_foods,
            population=query_params.population,
            is_post_workout=is_post_workout,
            quality_warnings=quality_warnings if quality_warnings else None,
        )

        return AssistantChatResponse(
            reply=reply,
            intent=intent,
            recommended_foods=recommended_foods,
            follow_up_suggestions=_build_recommendation_follow_ups(
                goals=goals,
                constraints=constraints,
                population_hint=population_hint,
                asked_texts=asked_user_texts,
            ),
            quality_warnings=quality_warnings,
        )


def _post_filter(candidates: list, spec: PostFilterSpec) -> list:
    # 後過濾的核心邏輯：
    #   - protein_category_allowlist：蛋白質推薦只保留蛋白質類別食品
    #     （避免推薦「調味料中的高蛋白」，那些不是實際的蛋白質來源）
    #   - excluded_name_keywords：過濾特定加工或濃縮形態
    #     例如：「奶粉」每 100g 的數值是沖泡後 700–800ml 的等效值，不具代表性
    #   - exclude_incomplete_protein：排除不完全蛋白質
    #     （麵筋缺乏離胺酸，不適合作為蛋白質主要來源）
    #   - max_fiber（運動後情境）：高纖維延緩蛋白質消化，運動後不適合    
    result = []
    for item in candidates:
        category = item.category_name or ""
        name     = item.sample_name_zh or ""

        if spec.protein_category_allowlist is not None:
            if category not in spec.protein_category_allowlist:
                continue

        if spec.excluded_categories and category in spec.excluded_categories:
            continue

        if spec.excluded_name_keywords:
            exempt = category in spec.name_filter_exempt_categories
            if not exempt and any(kw in name for kw in spec.excluded_name_keywords):
                continue

        if spec.exclude_incomplete_protein:
            if any(kw in name for kw in _INCOMPLETE_PROTEIN_KEYWORDS):
                continue

        if spec.exclude_concentrated_forms:
            if any(kw in name for kw in spec.concentrated_name_keywords):
                continue

        if spec.min_protein is not None and item.protein < spec.min_protein:
            continue
        if spec.min_fiber is not None and item.fiber < spec.min_fiber:
            continue
        if spec.max_fiber is not None and item.fiber > spec.max_fiber:
            continue
        if spec.max_sodium is not None and item.sodium > spec.max_sodium:
            continue
        if spec.max_calories is not None and item.calories > spec.max_calories:
            continue

        if spec.min_score is not None and item.score < spec.min_score:
            continue

        result.append(item)
    return result


def _to_recommended_item(item) -> RecommendedFoodItem:
    grade, _ = ScoringPolicy.classify_grade(item.score)
    return RecommendedFoodItem(
        integration_code=item.integration_code,
        name_zh=item.sample_name_zh,
        category_name=item.category_name,
        score=round(item.score, 1),
        grade=grade,
        calories=round(item.calories, 1),
        protein=round(item.protein, 1),
        fiber=round(item.fiber, 1),
        sodium=round(item.sodium, 1),
        key_benefit=_pick_key_benefit(item),
    )


def _pick_key_benefit(item) -> str:
    name     = item.sample_name_zh or ""
    category = item.category_name  or ""

    if category == _SEED_CATEGORY or any(kw in name for kw in _SEED_KEYWORDS):
        if item.protein >= 15:
            return (
                f"蛋白質 {item.protein:.1f}g/100g"
                "（典型食用量 10–20g，每次約補充 2–4g 蛋白質）"
            )

    if any(kw in name for kw in _INCOMPLETE_PROTEIN_KEYWORDS):
        if item.protein >= 20:
            return (
                f"高蛋白（{item.protein:.1f}g/100g）"
                "──不完全蛋白，建議搭配豆類互補離胺酸"
            )

    if category in {"肉類", "魚貝類", "蛋類", "乳品類"} and item.protein >= 15:
        source_map = {
            "肉類":   "動物性完全蛋白質",
            "魚貝類": "海鮮完全蛋白質",
            "蛋類":   "完全蛋白質（含所有必需胺基酸）",
            "乳品類": "乳蛋白（完全蛋白質）",
        }
        label = source_map.get(category, "完全蛋白質")
        return f"高蛋白（{item.protein:.1f}g/100g）──{label}"

    if category == "豆類" and item.protein >= 15:
        return f"高蛋白（{item.protein:.1f}g/100g）──植物性完全蛋白質"
    if item.protein >= 20:
        return f"高蛋白（{item.protein:.1f}g/100g）"

    if item.fiber >= 5:
        return f"高纖維（{item.fiber:.1f}g/100g）"

    if item.sodium <= 50 and item.calories <= 100:
        return "低鈉低熱量"

    if item.calories <= 80:
        return f"低熱量（{item.calories:.0f}kcal/100g）"

    if item.sodium <= 80:
        return "低鈉"

    if item.score >= 75:
        return "整體營養優質"

    return f"評分 {item.score:.0f}/100"


def _dedup_follow_ups(
    candidates:  List[str],
    asked_texts: List[str],
    limit:       int = 3,
) -> List[str]:
    result: List[str] = []
    seen:   set[str]  = set()

    for suggestion in candidates:
        if suggestion in seen:
            continue
        already_asked = any(
            suggestion in asked or asked in suggestion
            for asked in asked_texts
        )
        if already_asked:
            continue
        result.append(suggestion)
        seen.add(suggestion)
        if len(result) >= limit:
            break

    return result


def _build_knowledge_follow_ups(
    latest_user_text: str,
    goals:            List[str],
    population_hint:  Optional[str],
    asked_texts:      List[str],
) -> List[str]:
    candidates: List[str] = []

    if population_hint == "孕婦" or any(
        kw in latest_user_text for kw in ["孕", "懷孕", "孕期", "產前"]
    ):
        candidates += [
            "推薦孕期適合的高葉酸食物",
            "孕期補鐵的食物有哪些？",
            "孕期鈣質怎麼補充？",
        ]
    elif any(kw in latest_user_text for kw in ["睡眠", "入眠", "失眠", "睡不好"]):
        candidates += [
            "哪些食物富含色胺酸有助睡眠？",
            "睡前適合吃什麼？",
            "推薦有助放鬆的天然食物",
        ]
    elif any(kw in latest_user_text for kw in ["免疫", "抵抗力", "感冒"]):
        candidates += [
            "推薦富含維生素C的食物",
            "哪些食物含有豐富的鋅？",
            "推薦高整體評分的蔬菜類食物",
        ]
    elif any(kw in latest_user_text for kw in ["omega", "Omega", "心血管", "心臟", "膽固醇"]):
        candidates += [
            "推薦富含Omega-3的魚貝類食物",
            "哪些植物性食物含有ALA（植物性Omega-3）？",
            "推薦對心血管有益的食物",
        ]
    elif any(kw in latest_user_text for kw in ["蛋白質", "胺基酸", "增肌"]):
        candidates += [
            "推薦高蛋白質的食物",
            "植物性高蛋白食物有哪些？",
            "健身增肌期如何搭配飲食？",
        ]
    elif any(kw in latest_user_text for kw in ["纖維", "腸道", "消化", "便秘"]):
        candidates += [
            "推薦高膳食纖維的食物",
            "哪些蔬菜的膳食纖維特別豐富？",
            "益生元食物有哪些選擇？",
        ]
    elif any(kw in latest_user_text for kw in ["血糖", "糖尿病", "升糖", "GI", "GL"]):
        candidates += [
            "推薦低糖的食物",
            "糖尿病族群的飲食原則是什麼？",
            "哪些主食的升糖指數較低？",
        ]
    elif any(
        kw in latest_user_text
        for kw in ["熱量", "熱量搭配", "熱量比例", "卡路里", "盈餘", "增肌期"]
    ):
        candidates += [
            "推薦高蛋白質的食物",
            "植物性高蛋白食物有哪些？",
            "運動後補充蛋白質的最佳食物？",
        ]
    else:
        goals_set = set(goals)
        if goals_set & {"muscle_gain", "high_protein", "athletic_performance"}:
            candidates.append("推薦高蛋白質的食物")
        if "gut_health" in goals_set or "high_fiber" in goals_set:
            candidates.append("推薦高膳食纖維的食物")
        if "heart_health" in goals_set:
            candidates.append("推薦富含Omega-3的食物")

    defaults = [
        "推薦整體營養均衡的食物",
        "幫我推薦適合減脂的食物",
        "高蛋白食物有哪些？",
    ]
    candidates.extend(d for d in defaults if d not in candidates)

    return _dedup_follow_ups(candidates, asked_texts, limit=3)


_PROTEIN_GOALS = {"muscle_gain", "high_protein", "athletic_performance"}
_FIBER_GOALS   = {"gut_health", "high_fiber"}


def _build_recommendation_follow_ups(
    goals:           List[str],
    constraints:     List[str],
    population_hint: Optional[str],
    asked_texts:     List[str],
) -> List[str]:
    goals_set       = set(goals)
    constraints_set = set(constraints)
    candidates:     List[str] = []

    if population_hint == "孕婦" or "pregnancy_support" in goals_set:
        candidates += [
            "孕期補鐵的食物有哪些？",
            "孕期鈣質怎麼補充？",
            "孕期還需要注意哪些營養素？",
        ]
    elif population_hint == "糖尿病" or "diabetes_control" in goals_set:
        candidates += [
            "升糖指數低的主食有哪些選擇？",
            "糖尿病族群適合的點心有哪些？",
            "哪些食物有助於穩定血糖？",
        ]
    elif population_hint == "慢性腎臟病":
        candidates += [
            "慢性腎臟病族群應避免哪些食物？",
            "低鉀低磷的食物有哪些？",
            "腎臟病族群的蛋白質攝取建議？",
        ]
    elif population_hint == "健身增肌" or goals_set & _PROTEIN_GOALS:
        candidates += [
            "植物性高蛋白食物有哪些？",
            "運動後補充蛋白質的最佳食物？",
            "增肌期熱量怎麼搭配？",
        ]
    elif goals_set & {"fat_loss", "low_calorie"}:
        candidates += [
            "哪些食物飽足感高但熱量低？",
            "減脂期間的蛋白質需求多少？",
            "哪些蔬菜適合大量食用？",
        ]
    elif goals_set & _FIBER_GOALS:
        candidates += [
            "哪些蔬菜的膳食纖維特別豐富？",
            "有益腸道菌相的食物有哪些？",
            "每日膳食纖維建議攝取量是多少？",
        ]
    elif "heart_health" in goals_set:
        candidates += [
            "富含Omega-3的食物有哪些？",
            "有助降低膽固醇的食物？",
            "地中海飲食的核心食材有哪些？",
        ]
    elif "bone_health" in goals_set:
        candidates += [
            "哪些食物含鈣量最高？",
            "維生素D的食物來源有哪些？",
            "素食者如何補充鈣質？",
        ]
    elif "vegan" in constraints_set or "vegetarian" in constraints_set:
        candidates += [
            "植物性高蛋白食物有哪些？",
            "純素飲食如何確保鐵質充足？",
            "素食者容易缺乏哪些營養素？",
        ]
    elif "low_sodium" in goals_set or "low_sodium" in constraints_set:
        candidates += [
            "日常飲食如何減少鈉的攝取？",
            "低鈉飲食的調味料替代方案？",
            "哪些加工食品的鈉含量特別高需要避免？",
        ]
    elif "high_satiety" in goals_set:
        candidates += [
            "哪些食物飽足感高但熱量低？",
            "增加飽足感的飲食技巧有哪些？",
            "哪些蛋白質食物有助於控制食慾？",
        ]
    else:
        candidates += [
            "我最近睡眠不好，吃什麼可以幫助入眠？",
            "推薦適合早餐的高營養食物",
            "怎麼吃可以提升免疫力？",
        ]

    return _dedup_follow_ups(candidates, asked_texts, limit=3)