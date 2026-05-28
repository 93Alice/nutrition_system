from fastapi import HTTPException

from app.infrastructure.repositories.food_repository import FoodRepository

# 食品編號解析工具函式
# 功能：將使用者輸入（可能是名稱或編號）轉換為 FDA 整合編號

def resolve_food_code(fda_code: str, food_repo: FoodRepository) -> str:
    # 解析邏輯（兩步驟）：
    #   1. 若輸入符合 FDA 編號格式（以 "f" 開頭且含 "_"）→ 直接使用
    #   2. 否則視為關鍵字 → 呼叫 FoodRepository.search_by_keyword 取第一筆結果
    #      若找不到 → 拋出 HTTPException 404
    # 例：輸入 "大麥仁" → 搜尋 → 回傳 "f0_30"    
    if fda_code.startswith("f") and "_" in fda_code:
        return fda_code

    results = food_repo.search_by_keyword(keyword=fda_code, limit=1)
    if not results:
        raise HTTPException(
            status_code=404,
            detail=f"找不到與「{fda_code}」相符的食品，請確認名稱或編號是否正確。",
        )

    return results[0].integration_code