"""
AI 營養助手的 Pydantic 請求／回應 Schema。
 
資料流向：
    前端 POST /assistant/chat
        → AssistantChatRequest（解析請求體）
        → AssistantService.chat()（業務邏輯）
        → AssistantChatResponse（序列化回應）
        → 前端渲染對話氣泡與食品推薦卡片
 
設計決策：
    - 後端無狀態（Stateless）：前端每次請求都傳入完整對話歷史（messages），
      後端不在伺服器端儲存任何 session，有利於水平擴展。
    - 嚴格的角色驗證：ChatMessage.role 限定為 "user" | "assistant"，
      防止注入非法角色（如 "system"）干擾 LLM 行為。
"""

from __future__ import annotations
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):

    role: Literal["user", "assistant"] = Field(..., description="發言角色")
    content: str = Field(..., min_length=1, description="訊息內容")


class AssistantChatRequest(BaseModel):
    """
    前端傳入的聊天請求體。
 
    Attributes:
        messages:   完整對話歷史（含本輪使用者訊息），最新一則必須為 role=user。
                    後端將整份歷史傳給 Gemini LLM，使 AI 能理解上下文。
        population: 使用者所屬族群（空字串 = 一般成人）。
                    傳入後由 FoodQueryBuilder 調整食品篩選的 DV / MRV 基準，
                    例如「孕婦」會提高葉酸與鐵的每日建議量門檻。
    """

    messages: List[ChatMessage] = Field(
        ...,
        min_length=1,
        description=(
            "完整對話歷史（含本次使用者訊息），"
            "最新一則必須為 role=user"
        ),
    )
    population: str = Field(
        default="",
        description="族群名稱（空 = 一般成人），用於調整食品推薦的 DV 基準",
    )


class RecommendedFoodItem(BaseModel):
    """
    單筆推薦食品的摘要資訊，用於前端渲染食品推薦卡片（FoodCard）。
 
    數值單位皆為每 100g 可食部。
    score / grade 由 ScoringPolicy.classify_grade() 依最終標準化分數計算。
 
    Attributes:
        integration_code: FDA 整合編號（格式 "f{N}_{ID}"，例如 "f0_30"）。
        name_zh:          中文食品名稱。
        category_name:    食品分類（可為 None）。
        score:            標準化營養評分 0–100。
        grade:            等級標籤，對應 ScoreGrade 合約常數（EXCELLENT / GOOD / FAIR / POOR）。
        calories:         熱量（kcal/100g）。
        protein:          蛋白質（g/100g）。
        fiber:            膳食纖維（g/100g）。
        sodium:           鈉（mg/100g）。
        key_benefit:      最主要的營養優勢描述（由 _pick_key_benefit() 自動生成）。
    """

    integration_code: str = Field(..., description="FDA 整合編號（如 f0_30）")
    name_zh: str = Field(..., description="中文食品名稱")
    category_name: Optional[str] = Field(None, description="食品分類")
    score: float = Field(..., ge=0, le=100, description="營養評分 0–100")
    grade: str = Field(..., description="等級：A / B / C / D")
    calories: float = Field(..., description="熱量 (kcal/100g)")
    protein: float = Field(..., description="蛋白質 (g/100g)")
    fiber: float = Field(..., description="膳食纖維 (g/100g)")
    sodium: float = Field(..., description="鈉 (mg/100g)")
    key_benefit: str = Field(default="", description="最主要的營養優勢（自然語言描述）")


class DetectedIntent(BaseModel):
    """
    IntentParser 從對話歷史中萃取的結構化使用者意圖。
 
    此物件供前端記錄使用，不影響後端推薦邏輯（推薦邏輯已在 AssistantService 內執行完畢）。
 
    Attributes:
        goals:           健康目標清單，例如 ["fat_loss", "high_satiety"]。
                         完整可選值見 IntentParser._SYSTEM_PROMPT。
        constraints:     飲食限制清單，例如 ["vegetarian", "low_sodium"]。
        population_hint: 從對話語意推斷的族群（可覆蓋 request.population），
                         例如「孕婦」、「糖尿病」。
    """

    goals: List[str] = Field(
        default_factory=list,
        description="健康目標，如 ['fat_loss', 'high_satiety']",
    )
    constraints: List[str] = Field(
        default_factory=list,
        description="飲食限制，如 ['low_sodium', 'vegetarian']",
    )
    population_hint: Optional[str] = Field(
        None,
        description="從對話推斷的族群，如「孕婦」（可覆蓋 request.population）",
    )


class AssistantChatResponse(BaseModel):
    """
    AI 助手回覆的完整回應體。
 
    前端依 recommended_foods 是否有資料決定顯示模式：
        - 有食品 → 渲染 SummaryCard + FoodRecommendations + RiskCard + FollowUpSection
        - 無食品（知識問答路徑）→ 純文字顯示 reply
 
    Attributes:
        reply:                自然語言回覆（Markdown 格式），由 ReplyGenerator 透過 Gemini LLM 生成。
        intent:               解析出的使用者意圖（供前端記錄，非必要渲染欄位）。
        recommended_foods:    推薦食品清單，最多 6 筆，已通過品質審核（FoodQualityPolicy）過濾。
        follow_up_suggestions:建議的下一輪對話提示，供前端顯示快捷按鈕，最多 3 則。
        quality_warnings:     食品品質警告訊息清單（軟性警告，如種子類份量說明、
                              不完全蛋白提示），已整合進 reply 中，
                              此欄位供前端需要獨立顯示時使用（RiskCard）。
    """
    
    reply: str = Field(
        ...,
        description="自然語言回覆（Markdown 格式，前端以 prose 渲染）",
    )
    intent: DetectedIntent = Field(
        ...,
        description="解析出的使用者意圖",
    )
    recommended_foods: List[RecommendedFoodItem] = Field(
        default_factory=list,
        description="推薦食品清單（最多 6 筆，已通過品質審核過濾）",
    )
    follow_up_suggestions: List[str] = Field(
        default_factory=list,
        description="建議的下一輪對話提示（供前端顯示快捷按鈕，最多 3 則）",
    )
    quality_warnings: List[str] = Field(
        default_factory=list,
        description=(
            "食品品質警告訊息清單（如種子類份量說明、不完全蛋白提示）。"
            "這些警告已整合進 reply，此欄位供前端需要獨立顯示時使用。"
        ),
    )