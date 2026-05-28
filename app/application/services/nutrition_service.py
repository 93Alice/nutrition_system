from app.domain.interfaces.food_repository import IFoodRepository
from app.application.orchestrators.recommendation_orchestrator import RecommendationOrchestrator
from app.application.dtos.recommendation_result import RecommendationResult


# 食品營養分析服務：單一食品的完整營養評估入口
# 職責：協調 FoodRepository（資料獲取）與 RecommendationOrchestrator（評分分析）
# 這是前端查詢單一食品時（GET /recommendation/{fda_code}）的核心服務

class NutritionService:
    def __init__(self, food_repo: IFoodRepository, orchestrator: RecommendationOrchestrator):
        self.food_repo = food_repo
        self.orchestrator = orchestrator

    def get_recommendation_by_code(self, fda_code: str) -> RecommendationResult:
        # 流程：
        #   1. 透過 FoodRepository 查詢食品實體
        #   2. 若找不到 → 拋出 ValueError（API 層轉為 404）
        #   3. 呼叫 RecommendationOrchestrator 進行完整分析
        #      （包含過敏原檢測、評分、警示、說明生成）        
        food_entity = self.food_repo.get_by_code(fda_code)
        
        if not food_entity:
            raise ValueError(f"找不到編號為 {fda_code} 的食品資料，請聯繫管理員更新資料庫。")

        return self.orchestrator.get_recommendation(food_entity)